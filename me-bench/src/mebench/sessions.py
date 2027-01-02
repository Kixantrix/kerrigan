"""Parse agent session logs into one normalized shape.

Sources (all paths are given explicitly by the user; nothing is read from a default location):
- Copilot CLI / app: ``<session-state>/<id>/events.jsonl`` (+ ``workspace.yaml``). Each line is
  ``{type, data, id, timestamp, parentId}``; types used: session.start, user.message, assistant.message,
  tool.execution_start, tool.execution_complete, session.shutdown (modelMetrics), session.task_complete, abort.
  Public references: github/copilot-cli#3551 (unversioned format), microsoft/What-I-Did-Copilot, RockNoggin gist.
  Fields marked UNVERIFIED there (assistant text in ``data.content``) are read defensively.
- Copilot session store (SQLite): tables ``sessions``, ``turns``, ``session_refs``, ``session_files``; opened read-only.
- Claude Code: ``<projects>/<encoded-cwd>/<session>.jsonl`` (shape per daaain/claude-code-log models):
  user/assistant lines with ``message.content`` blocks (text, tool_use, tool_result) and ``message.usage``;
  usage is de-duplicated by ``message.id``; sidechain (sub-agent) lines are skipped.
"""

from __future__ import annotations

import json
import re
import sqlite3
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterator

import yaml


@dataclass
class Turn:
    role: str  # user | assistant | tool
    text: str = ""
    tool: str | None = None
    args: Any = None
    result: str | None = None
    success: bool | None = None
    timestamp: str | None = None
    origin: str | None = None  # user messages: human | agent | autopilot
    delivery: str | None = None  # Copilot: idle | steering | queued
    images: int = 0  # image attachments on this user message (metadata only; never their content)
    attachment_types: list[str] = field(default_factory=list)  # declared attachment types, for diagnostics


@dataclass
class Session:
    source: str
    id: str
    path: str
    cwd: str | None = None
    repo: str | None = None
    branch: str | None = None
    started: str | None = None
    ended: str | None = None
    models: list[str] = field(default_factory=list)
    turns: list[Turn] = field(default_factory=list)
    usage: dict = field(default_factory=dict)
    completed: bool | None = None  # explicit completion marker seen
    aborted: bool = False
    commits: list[str] = field(default_factory=list)  # commit shas referenced as outcomes
    files: list[str] = field(default_factory=list)  # files the agent edited

    @property
    def user_messages(self) -> list[Turn]:
        return [t for t in self.turns if t.role == "user"]

    @property
    def tool_calls(self) -> list[Turn]:
        return [t for t in self.turns if t.role == "tool"]


EDIT_TOOLS = {"edit", "create", "write", "apply_patch", "str_replace_editor", "Edit", "Write", "MultiEdit",
              "NotebookEdit"}
COMMIT_OUT = re.compile(r"\[[^\]\s]+(?: \(root-commit\))? ([0-9a-f]{7,40})\]")


def _edited_path(args: Any) -> str | None:
    if isinstance(args, dict):
        for key in ("path", "file_path", "filePath", "notebook_path"):
            if isinstance(args.get(key), str):
                return args[key]
    return None


def _command(args: Any) -> str:
    if isinstance(args, dict):
        return str(args.get("command") or args.get("cmd") or "")
    return str(args or "")


def _finish_tools(session: Session) -> None:
    for turn in session.tool_calls:
        if turn.tool in EDIT_TOOLS and (path := _edited_path(turn.args)):
            if path not in session.files:
                session.files.append(path)
        if "git commit" in _command(turn.args) and turn.success is not False and turn.result:
            for sha in COMMIT_OUT.findall(turn.result):
                if sha not in session.commits:
                    session.commits.append(sha)


def _text(content: Any) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "\n".join(b.get("text", "") if isinstance(b, dict) else str(b) for b in content)
    if isinstance(content, dict):
        return str(content.get("content") or content.get("text") or "")
    return ""


class Stats:
    """Parse problems, counted without keeping any content."""

    def __init__(self):
        self.bad_lines = 0
        self.failed_sessions = 0
        self.failed_sources: list[str] = []
        self.app_sessions = self.app_without_transcript = self.app_remote = None


IMAGE_SUFFIXES = (".png", ".jpg", ".jpeg", ".gif", ".webp", ".bmp", ".heic", ".tif", ".tiff")


def _attachments(data: dict) -> tuple[int, list[str]]:
    """Image count and declared types of a Copilot user message's attachments, from metadata only
    (type, mimeType, file extension); attachment content is never read."""
    images, types = 0, []
    for item in data.get("attachments") or []:
        if not isinstance(item, dict):
            continue
        kind = str(item.get("type") or "unknown")
        types.append(kind)
        mime = str(item.get("mimeType") or item.get("mime_type") or item.get("mediaType") or "")
        name = str(item.get("path") or item.get("displayName") or item.get("name") or "").lower()
        if "image" in kind.lower() or mime.startswith("image/") or name.endswith(IMAGE_SUFFIXES):
            images += 1
    return images, types


def parse_copilot(session_dir: Path, stats: "Stats | None" = None) -> Session | None:
    events_path = Path(session_dir) / "events.jsonl"
    if not events_path.is_file():
        return None
    session = Session(source="copilot-cli", id=Path(session_dir).name, path=str(events_path))
    workspace = Path(session_dir) / "workspace.yaml"
    if workspace.is_file():
        meta = yaml.safe_load(workspace.read_text()) or {}
        session.cwd, session.repo, session.branch = meta.get("cwd"), meta.get("repository"), meta.get("branch")
        session.started = str(meta.get("created_at") or "") or None
    pending: dict[str, Turn] = {}
    for line in events_path.read_text(errors="replace").splitlines():
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            if stats and line.strip():
                stats.bad_lines += 1
            continue
        if not isinstance(event, dict):
            continue
        kind, data, ts = event.get("type"), event.get("data") or {}, event.get("timestamp")
        if kind == "session.start":
            ctx = data.get("context") or {}
            session.id = data.get("sessionId") or session.id
            session.cwd = session.cwd or ctx.get("cwd")
            session.repo = session.repo or ctx.get("repository")
            session.branch = session.branch or ctx.get("branch")
            session.started = session.started or data.get("startTime") or ts
        elif kind == "user.message":
            src = str(data.get("source") or "")
            origin = "agent" if src.startswith("agent-") else "autopilot" if src == "autopilot" else "human"
            images, types = _attachments(data)
            session.turns.append(Turn("user", _text(data.get("content")), timestamp=ts, origin=origin,
                                      delivery=data.get("delivery"), images=images, attachment_types=types))
        elif kind == "assistant.message":
            text = _text(data.get("content"))
            if text:
                session.turns.append(Turn("assistant", text, timestamp=ts))
        elif kind == "tool.execution_start":
            turn = Turn("tool", tool=data.get("toolName"), args=data.get("arguments"), timestamp=ts)
            pending[data.get("toolCallId")] = turn
            session.turns.append(turn)
        elif kind == "tool.execution_complete":
            turn = pending.get(data.get("toolCallId"))
            if turn is not None:
                turn.success = data.get("success")
                turn.result = _text(data.get("result"))
            if data.get("model") and data["model"] not in session.models:
                session.models.append(data["model"])
        elif kind == "session.model_change":
            model = data.get("newModel") or data.get("model")
            if model and model not in session.models:
                session.models.append(model)
        elif kind == "session.task_complete":
            session.completed = True
        elif kind == "abort":
            session.aborted = True
        elif kind == "session.shutdown":
            session.ended = ts
            usage = {"input_tokens": 0, "output_tokens": 0, "cached_input_tokens": 0}
            for model, metrics in (data.get("modelMetrics") or {}).items():
                u = metrics.get("usage") or {}
                usage["input_tokens"] += u.get("inputTokens", 0)
                usage["output_tokens"] += u.get("outputTokens", 0)
                usage["cached_input_tokens"] += u.get("cacheReadTokens", 0)
                if model not in session.models:
                    session.models.append(model)
            if data.get("modelMetrics"):
                session.usage = usage
        session.ended = ts or session.ended
    _finish_tools(session)
    return session


def parse_claude(path: Path, stats: "Stats | None" = None) -> Session | None:
    session = Session(source="claude-code", id=Path(path).stem, path=str(path))
    tools: dict[str, Turn] = {}
    usage_by_message: dict[str, dict] = {}
    for line in Path(path).read_text(errors="replace").splitlines():
        try:
            row = json.loads(line)
        except json.JSONDecodeError:
            if stats and line.strip():
                stats.bad_lines += 1
            continue
        if row.get("isSidechain") or row.get("type") not in ("user", "assistant"):
            continue
        session.id = row.get("sessionId") or session.id
        session.cwd = session.cwd or row.get("cwd")
        session.branch = session.branch or row.get("gitBranch")
        ts = row.get("timestamp")
        session.started = session.started or ts
        session.ended = ts or session.ended
        message = row.get("message") or {}
        content = message.get("content")
        blocks = content if isinstance(content, list) else [{"type": "text", "text": content or ""}]
        if row["type"] == "assistant":
            if message.get("model") and message["model"] not in session.models:
                session.models.append(message["model"])
            if message.get("usage"):
                usage_by_message[message.get("id") or row.get("uuid")] = message["usage"]
        if row["type"] == "user":
            images = sum(1 for b in blocks if isinstance(b, dict) and b.get("type") == "image")
            if images:  # image blocks are counted, never decoded or kept
                session.turns.append(Turn("user", "", timestamp=ts, images=images,
                                          attachment_types=["image"] * images))
        for block in blocks:
            kind = block.get("type") if isinstance(block, dict) else "text"
            if kind == "text" and (block.get("text") or "").strip():
                role = "assistant" if row["type"] == "assistant" else "user"
                if role == "user" and row.get("isMeta"):
                    continue
                session.turns.append(Turn(role, block["text"], timestamp=ts))
            elif kind == "tool_use":
                turn = Turn("tool", tool=block.get("name"), args=block.get("input"), timestamp=ts)
                tools[block.get("id")] = turn
                session.turns.append(turn)
            elif kind == "tool_result" and block.get("tool_use_id") in tools:
                turn = tools[block["tool_use_id"]]
                turn.result = _text(block.get("content"))
                turn.success = not block.get("is_error", False)
    if usage_by_message:
        u = list(usage_by_message.values())
        cached = sum(x.get("cache_read_input_tokens") or 0 for x in u)
        session.usage = {
            "input_tokens": sum((x.get("input_tokens") or 0) + (x.get("cache_read_input_tokens") or 0)
                                + (x.get("cache_creation_input_tokens") or 0) for x in u),
            "output_tokens": sum(x.get("output_tokens") or 0 for x in u), "cached_input_tokens": cached}
    _finish_tools(session)
    return session if session.turns else None


def parse_store(db: Path, exclude: set[str] = frozenset()) -> list[Session]:
    """Copilot session store (read-only): sessions + turns, with commit refs and edited files."""
    conn = sqlite3.connect(f"file:{Path(db).resolve()}?mode=ro", uri=True)
    conn.row_factory = sqlite3.Row
    try:
        found = []
        for s in conn.execute("SELECT id, cwd, repository, branch, created_at, updated_at FROM sessions"):
            if s["id"] in exclude:
                continue
            session = Session(source="copilot-store", id=s["id"], path=str(db), cwd=s["cwd"], repo=s["repository"],
                              branch=s["branch"], started=s["created_at"], ended=s["updated_at"])
            for t in conn.execute("SELECT user_message, assistant_response, timestamp FROM turns "
                                  "WHERE session_id = ? ORDER BY turn_index", (s["id"],)):
                if t["user_message"]:
                    session.turns.append(Turn("user", t["user_message"], timestamp=t["timestamp"]))
                if t["assistant_response"]:
                    session.turns.append(Turn("assistant", t["assistant_response"], timestamp=t["timestamp"]))
            session.commits = [r["ref_value"] for r in conn.execute(
                "SELECT ref_value FROM session_refs WHERE session_id = ? AND ref_type = 'commit'", (s["id"],))]
            session.files = [r["file_path"] for r in conn.execute(
                "SELECT DISTINCT file_path FROM session_files WHERE session_id = ?", (s["id"],))]
            if session.turns:
                found.append(session)
        return found
    finally:
        conn.close()


def parse_app_db(db: Path, exclude: set[str] = frozenset()) -> dict[str, dict]:
    """GitHub Copilot app metadata (``data.db`` table ``sessions``): model and token totals only, no content.
    Transcripts for local app sessions are the session-state ``events.jsonl``; remote ones live on their host."""
    conn = sqlite3.connect(f"file:{Path(db).resolve()}?mode=ro", uri=True)
    try:
        cols = {r[1] for r in conn.execute("PRAGMA table_info(sessions)")}
        want = [c for c in ("id", "model", "session_type", "execution_location", "total_input_tokens",
                            "total_output_tokens", "total_cached_tokens", "total_nano_aiu") if c in cols]
        out = {}
        for row in conn.execute(f"SELECT {', '.join(want)} FROM sessions"):
            rec = dict(zip(want, row))
            if rec["id"] not in exclude:
                out[rec["id"]] = rec
        return out
    finally:
        conn.close()


def discover(copilot: list[Path] = (), claude: list[Path] = (), stores: list[Path] = (),
             exclude: set[str] = frozenset(), stats: Stats | None = None,
             app_dbs: list[Path] = (), exclude_prefixes: tuple[str, ...] = ()) -> Iterator[Session]:
    """Sessions from explicit roots: Copilot session-state dirs, Claude projects dirs, store databases.

    Only ``events.jsonl`` and ``workspace.yaml`` are opened in a Copilot session directory; nothing below it
    (e.g. ``files/``) is read. ``exclude`` holds session ids or directory names never opened at all. A session
    present in both events.jsonl and the store keeps the events and gains the store's refs."""
    stats = stats or Stats()
    by_id: dict[str, Session] = {}
    for root in map(Path, copilot):
        for child in sorted(p for p in root.iterdir() if p.is_dir()):
            if child.name in exclude or child.name.startswith(tuple(exclude_prefixes)):
                continue
            try:
                s = parse_copilot(child, stats)
            except Exception:
                stats.failed_sessions += 1
                continue
            if s and s.turns and s.id not in exclude and not s.id.startswith(tuple(exclude_prefixes)):
                by_id[s.id] = s
    for root in map(Path, claude):
        for path in sorted(root.rglob("*.jsonl")):
            if "subagents" in path.parts or path.stem in exclude or path.stem.startswith(tuple(exclude_prefixes)):
                continue
            try:
                s = parse_claude(path, stats)
            except Exception:
                stats.failed_sessions += 1
                continue
            if s and s.id not in exclude and not s.id.startswith(tuple(exclude_prefixes)):
                by_id[s.id] = s
    for db in map(Path, stores):
        try:
            found = parse_store(db, exclude)
        except Exception as exc:
            stats.failed_sources.append(f"{Path(db).name}: {type(exc).__name__}")
            continue
        for s in found:
            if s.id.startswith(tuple(exclude_prefixes)):
                continue
            if s.id in by_id:
                known = by_id[s.id]
                known.commits += [c for c in s.commits if c not in known.commits]
                known.files += [f for f in s.files if f not in known.files]
            else:
                by_id[s.id] = s
    for db in map(Path, app_dbs):
        try:
            meta = parse_app_db(db, exclude)
        except Exception as exc:
            stats.failed_sources.append(f"{Path(db).name}: {type(exc).__name__}")
            continue
        stats.app_sessions = len(meta)
        stats.app_without_transcript = sum(1 for sid in meta if sid not in by_id)
        stats.app_remote = sum(1 for m in meta.values() if "remote" in str(m.get("execution_location") or ""))
        for sid, m in meta.items():
            if sid in by_id:
                session = by_id[sid]
                if m.get("model") and m["model"] not in session.models:
                    session.models.append(m["model"])
                if not session.usage and m.get("total_input_tokens") is not None:
                    session.usage = {"input_tokens": m["total_input_tokens"], "output_tokens": m.get("total_output_tokens"),
                                     "cached_input_tokens": m.get("total_cached_tokens"),
                                     "nano_aiu": m.get("total_nano_aiu"), "source": "app data.db"}
    yield from by_id.values()
