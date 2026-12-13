"""Redact secrets and personal data before any session text leaves the importer.

Patterns cover common credential formats (GitHub, OpenAI, Anthropic, AWS, Google, Slack, private keys,
JWTs, bearer tokens, URLs with passwords, ``key=value`` secrets) and personal data (emails, phone
numbers, IP addresses other than loopback, home-directory user names, and any extra terms the user
lists such as their name or employer). Only counts per kind are kept, never the redacted values.
"""

from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass, field
from typing import Any

SECRET_PATTERNS = [
    ("private-key", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----.*?-----END [A-Z ]*PRIVATE KEY-----", re.S)),
    ("github-token", re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{40,})\b")),
    ("anthropic-key", re.compile(r"\bsk-ant-[A-Za-z0-9_-]{20,}")),
    ("openai-key", re.compile(r"\bsk-(?:proj-)?[A-Za-z0-9_-]{20,}")),
    ("aws-access-key", re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b")),
    ("aws-secret", re.compile(r"(?i)(aws_secret_access_key\s*[=:]\s*)[A-Za-z0-9/+=]{40}")),
    ("google-key", re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b")),
    ("slack-token", re.compile(r"\bxox[abprs]-[A-Za-z0-9-]{10,}")),
    ("jwt", re.compile(r"\beyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}")),
    ("bearer", re.compile(r"(?i)(\bbearer\s+)[A-Za-z0-9._~+/-]{16,}=*")),
    ("url-password", re.compile(r"(\b[a-z][a-z0-9+.-]*://[^\s:/@]+:)[^\s@/]+(@)")),
    ("assigned-secret", re.compile(
        r"(?i)(\b[A-Za-z0-9_]*(?:api[_-]?key|secret|token|passw(?:or)?d|credential)[A-Za-z0-9_]*\b\s*[=:]\s*[\"']?)"
        r"(?!<redacted)[^\s\"',;]{8,}")),
]
PERSONAL_PATTERNS = [
    ("email", re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")),
    ("phone", re.compile(r"(?<![\w.])\+?\d{1,3}[ .-]?\(?\d{3}\)?[ .-]\d{3}[ .-]\d{4}\b")),
    ("ip-address", re.compile(r"\b(?!127\.0\.0\.1\b)(?!0\.0\.0\.0\b)(?:\d{1,3}\.){3}\d{1,3}\b")),
    ("home-user", re.compile(r"(/(?:Users|home)/)(?!<user>)[^/\s\"']+")),
    ("windows-user", re.compile(r"([A-Za-z]:\\\\?Users\\\\?)(?!<user>)[^\\\s\"']+")),
]
KEEP_PREFIX = {"aws-secret", "bearer", "url-password", "assigned-secret", "home-user", "windows-user"}


@dataclass
class Redactor:
    extra_terms: list[str] = field(default_factory=list)
    counts: Counter = field(default_factory=Counter)

    def text(self, value: str) -> str:
        for kind, pattern in SECRET_PATTERNS + PERSONAL_PATTERNS:
            def repl(m, kind=kind):
                self.counts[kind] += 1
                if kind == "home-user" or kind == "windows-user":
                    return m.group(1) + "<user>"
                if kind == "url-password":
                    return m.group(1) + "<redacted:password>" + m.group(2)
                if kind in KEEP_PREFIX:
                    return m.group(1) + f"<redacted:{kind}>"
                return f"<redacted:{kind}>"
            value = pattern.sub(repl, value)
        for term in self.extra_terms:
            if term:
                value, n = re.subn(re.escape(term), "<redacted:term>", value, flags=re.I)
                self.counts["term"] += n
        return value

    def any(self, value: Any) -> Any:
        if isinstance(value, str):
            return self.text(value)
        if isinstance(value, list):
            return [self.any(v) for v in value]
        if isinstance(value, dict):
            return {k: self.any(v) for k, v in value.items()}
        return value
