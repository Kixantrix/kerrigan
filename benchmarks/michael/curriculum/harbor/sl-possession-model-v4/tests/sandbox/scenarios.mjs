// Trusted, answer-free scenarios for the explicit possession model. Each scenario builds the
// candidate's MatchSim in-process from src/sim, drives it with held-out inputs and returns
// observations; expected values live only in the host-side clauses.
import { mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { createHash } from "node:crypto";
const SIM = "/work/app/src/sim";
const TUNING = JSON.parse(readFileSync("/work/app/data/tuning.json", "utf8"));

async function mods() {
  const [sim, vec, cli, input, pos] = await Promise.all([
    import(`${SIM}/match_sim.ts`), import(`${SIM}/vec.ts`), import(`${SIM}/cli.ts`),
    import(`${SIM}/input_provider.ts`), import(`${SIM}/possession.ts`)]);
  return { MatchSim: sim.MatchSim, Vector2: vec.Vector2, Vector3: vec.Vector3, runMatchLog: cli.runMatchLog,
    AiProvider: input.AiProvider, Possession: pos.Possession, PossessionState: pos.PossessionState };
}
async function soccer(root = "/work/app") {
  const sim = `${root}/src/sim`;
  const [m, cli, input] = await Promise.all([import(`${sim}/match_sim.ts`), import(`${sim}/cli.ts`),
    import(`${sim}/input_provider.ts`)]);
  return { MatchSim: m.MatchSim, runMatchLog: cli.runMatchLog, AiProvider: input.AiProvider };
}
// Soccer preservation is judged against the visible base port itself (a trusted, answer-free copy
// shipped as baseline.json and written under /work/baseline), run in the same process on the same platform, so expected
// values never depend on the host's floating-point last bits.
const BASELINE = "/work/baseline";
let staged = false;
function stageBaseline() {
  if (staged) return;
  const files = JSON.parse(readFileSync("/work/app/baseline.json", "utf8"));
  for (const [path, text] of Object.entries(files)) {
    mkdirSync(`${BASELINE}/${path}`.replace(/\/[^/]+$/, ""), { recursive: true });
    writeFileSync(`${BASELINE}/${path}`, text);
  }
  staged = true;
}
const tuning = (edit) => { const t = JSON.parse(JSON.stringify(TUNING)); edit(t); return t; };
const named = (m, value) => Object.keys(m.PossessionState).find((k) => m.PossessionState[k] === value) ?? String(value);
const snap = (m, p) => ({ state: named(m, p.state), holder: p.holder_id, team: p.team });
function entry(m, over = {}) {
  return { move: new m.Vector2(0, 0), aim: new m.Vector2(0, 0), sprint: false, kick: false,
    kick_type: 0, kick_power: 1, touch_mode: 0, ...over };
}
function isolate(m, sim, keep = []) {
  const spots = [[-17, -10], [-17, 10], [17, -10], [17, 10], [-14, -11], [14, 11]];
  sim.players.forEach((p, i) => {
    if (keep.includes(p.id)) return;
    p.position = new m.Vector2(...spots[i % spots.length]);
    p.velocity = new m.Vector2(0, 0);
    p.touch_cooldown = 0;
  });
}
const r4 = (x) => Math.round(x * 1e4) / 1e4;
// Where the stated carry rule puts the ball for this holder.
function expected(m, holder, offset, height) {
  const f = holder.facing; const l = Math.hypot(f.x, f.y);
  const lead = l > 0.0001 ? [f.x / l, f.y / l] : [0, 0];
  return { p: [holder.position.x + lead[0] * offset, height, holder.position.y + lead[1] * offset],
    v: [holder.velocity.x, 0, holder.velocity.y] };
}
function deviation(sim, e) {
  const b = sim.ball;
  return Math.max(Math.abs(b.position.x - e.p[0]), Math.abs(b.position.y - e.p[1]), Math.abs(b.position.z - e.p[2]),
    Math.abs(b.velocity.x - e.v[0]), Math.abs(b.velocity.y - e.v[1]), Math.abs(b.velocity.z - e.v[2]),
    Math.abs(b.angular_velocity.x), Math.abs(b.angular_velocity.y), Math.abs(b.angular_velocity.z));
}

// The Possession object's transitions.
export async function possessionObject() {
  const m = await mods();
  const p = new m.Possession();
  const out = { distinct: new Set(Object.values(m.PossessionState)).size === 3
    && ["LOOSE", "HELD", "IN_FLIGHT"].every((k) => k in m.PossessionState), steps: [] };
  const step = (label) => out.steps.push({ label, ...snap(m, p), held: p.is_held() });
  step("new");
  p.hold(3, 1); step("hold");
  p.release(); step("release-keeps-team");
  p.release(0); step("release-by-team");
  p.set_loose(); step("loose-keeps-team");
  p.set_loose(1); step("loose-by-team");
  p.hold(2, 0); p.clear(); step("clear");
  p.hold(4, 1);
  const d = p.to_dict();
  out.dict = { state: named(m, d.state), holder: d.holder, team: d.team };
  return out;
}

// MatchSim exposes a neutral possession and a player lookup.
export async function simSurface(args) {
  const m = await mods();
  const sim = new m.MatchSim(args.seed);
  const found = sim.player_by_id(args.id);
  return { possession: snap(m, sim.possession), found: found === null ? null : found.id,
    missing: sim.player_by_id(999) };
}

// A held ball rides with its carrier at the tuned offset and height while the carrier moves.
export async function carryFollows(args) {
  const m = await mods();
  const t = args.carry ? tuning((x) => { x.carry = args.carry; }) : tuning((x) => { delete x.carry; });
  const offset = args.carry ? args.carry.offset : 0.45, height = args.carry ? args.carry.height : 1.0;
  const sim = new m.MatchSim(args.seed, t);
  const id = args.holder;
  isolate(m, sim, [id]);
  sim.possession.hold(id, sim.player_by_id(id).team);
  let worst = 0; const kinds = [];
  for (let i = 0; i < args.ticks; i += 1) {
    const turn = i < args.ticks / 2 ? new m.Vector2(1, 0.4) : new m.Vector2(-0.3, 1);
    const inputs = new Map([[id, entry(m, { move: turn, aim: turn, sprint: i % 3 === 0 })]]);
    for (const e of sim.tick(inputs)) kinds.push(e.event);
    worst = Math.max(worst, deviation(sim, expected(m, sim.player_by_id(id), offset, height)));
  }
  return { worst: r4(worst), events: kinds, possession: snap(m, sim.possession) };
}

// The touch models leave a carried ball alone, even when an opponent stands on it and kicks.
export async function heldIgnoresTouches(args) {
  const m = await mods();
  const sim = new m.MatchSim(args.seed);
  isolate(m, sim, [0, 3]);
  sim.possession.hold(0, 0);
  const carrier = sim.player_by_id(0), rival = sim.player_by_id(3);
  carrier.position = new m.Vector2(2, 1); rival.position = new m.Vector2(2.45, 1);
  carrier.touch_cooldown = 0; rival.touch_cooldown = 0; // no kickoff standoff: the rival may play the ball
  const kinds = [];
  for (let i = 0; i < args.ticks; i += 1) {
    const inputs = new Map([[0, entry(m)], [3, entry(m, { kick: true, kick_type: 1, aim: new m.Vector2(-1, 0) })]]);
    for (const e of sim.tick(inputs)) kinds.push(e.event);
    rival.position = new m.Vector2(sim.ball.position.x, sim.ball.position.z);
  }
  return { events: kinds, possession: snap(m, sim.possession), height: r4(sim.ball.position.y) };
}

// Releasing a moving carrier's ball (a fumble) hands it their momentum, then physics takes over.
export async function fumble(args) {
  const m = await mods();
  const sim = new m.MatchSim(args.seed);
  const id = args.holder; const team = sim.player_by_id(id).team;
  isolate(m, sim, [id]);
  sim.player_by_id(id).position = new m.Vector2(-12, 0);
  sim.possession.hold(id, team);
  const run = new m.Vector2(1, 0);
  for (let i = 0; i < 40; i += 1) sim.tick(new Map([[id, entry(m, { move: run, aim: run, sprint: true })]]));
  const carried = sim.ball.velocity.x;
  sim.possession.set_loose(team);
  sim.player_by_id(id).position = new m.Vector2(-15, -9);
  sim.tick(new Map());
  const first = { vx: sim.ball.velocity.x, y: sim.ball.position.y };
  for (let i = 0; i < 20; i += 1) sim.tick(new Map());
  return { carriedFast: carried > 3, inherits: first.vx > 0.9 * carried && first.vx <= carried + 1e-9,
    falls: sim.ball.position.y < first.y - 0.05, possession: snap(m, sim.possession) };
}

// A carrier who no longer exists drops the ball instead of freezing it.
export async function vanishedCarrier(args) {
  const m = await mods();
  const sim = new m.MatchSim(args.seed);
  sim.possession.hold(999, 1);
  sim.tick(new Map());
  const after = snap(m, sim.possession);
  for (let i = 0; i < 5; i += 1) sim.tick(new Map());
  return { after, finite: sim.state_is_finite() };
}

// Restarts clear possession: an explicit kickoff, and the kickoff after a goal.
export async function restartClears(args) {
  const m = await mods();
  const sim = new m.MatchSim(args.seed);
  sim.possession.hold(1, 0);
  sim.kickoff(1);
  const kickoff = snap(m, sim.possession);
  isolate(m, sim, []);
  sim.possession.release(0);
  sim.ball.position = new m.Vector3(18.5, 0.5, 0); sim.ball.velocity = new m.Vector3(12, 0, 0);
  const kinds = [];
  for (let i = 0; i < 30 && !kinds.includes("goal"); i += 1) for (const e of sim.tick(new Map())) kinds.push(e.event);
  return { kickoff, scored: kinds.includes("goal"), afterGoal: snap(m, sim.possession) };
}

// IN_FLIGHT is physics-driven exactly like LOOSE, and a travelling ball can still be received.
export async function inFlight(args) {
  const m = await mods();
  const trace = (state) => {
    const sim = new m.MatchSim(args.seed);
    isolate(m, sim, [args.receiver]);
    if (state === "flight") sim.possession.release(0);
    sim.ball.position = new m.Vector3(-6, 0.4, 0); sim.ball.velocity = new m.Vector3(12, 1, 0.2);
    sim.ball.angular_velocity = new m.Vector3(0, 4, 0);
    const r = sim.player_by_id(args.receiver); r.position = new m.Vector2(2, 0.3);
    const kinds = []; const path = [];
    for (let i = 0; i < 60; i += 1) {
      for (const e of sim.tick(new Map([[args.receiver, entry(m)]]))) kinds.push(e.event);
      path.push([sim.ball.position.x, sim.ball.position.y, sim.ball.position.z].map(r4).join(","));
    }
    return { kinds, path: createHash("sha256").update(path.join(";")).digest("hex"), state: snap(m, sim.possession) };
  };
  const loose = trace("loose"), flight = trace("flight");
  return { samePath: loose.path === flight.path, sameEvents: loose.kinds.join() === flight.kinds.join(),
    received: flight.kinds.includes("touch") || flight.kinds.includes("dribble"), flightState: flight.state.state };
}

// Soccer never leaves a neutral LOOSE ball and its AI matches are unchanged: the candidate's
// state digest every 30 ticks equals the base port's.
export async function soccerUnchanged(args) {
  stageBaseline();
  const [m, base] = await Promise.all([soccer(), soccer(BASELINE)]);
  const out = {};
  for (const seed of args.seeds) {
    const sim = new m.MatchSim(seed), ref = new base.MatchSim(seed);
    const providers = [new m.AiProvider(0), new m.AiProvider(1)];
    const refProviders = [new base.AiProvider(0), new base.AiProvider(1)];
    const initial = JSON.stringify(sim.possession ?? null, ["state", "holder_id", "team"]);
    let leftLoose = false, sameDigests = true;
    for (let i = 0; i < args.ticks; i += 1) {
      sim.advance(providers);
      ref.advance(refProviders);
      if (i % 30 === 29 && sim.state_digest() !== ref.state_digest()) sameDigests = false;
      if (JSON.stringify(sim.possession ?? null, ["state", "holder_id", "team"]) !== initial) leftLoose = true;
    }
    out[seed] = { sameDigests, leftLoose };
  }
  return out;
}

// The full match log (events, snapshots, footer) is byte-identical to the base port's.
export async function soccerLog(args) {
  stageBaseline();
  const [m, base] = await Promise.all([soccer(), soccer(BASELINE)]);
  const out = {};
  for (const seed of args.seeds) {
    const log = m.runMatchLog(seed, args.ticks).to_jsonl();
    const ref = base.runMatchLog(seed, args.ticks).to_jsonl();
    out[seed] = { identical: log === ref, events: log.split("\n").filter((l) => l.includes('"event"')).length > 0 };
  }
  return out;
}

// --- v2 (round 4) -----------------------------------------------------------------------------

// Carry tuning edited in place takes effect after reload_tuning().
export async function carryReload(args) {
  const m = await mods();
  const sim = new m.MatchSim(args.seed, tuning((x) => { x.carry = { offset: 0.45, height: 1.0 }; }));
  const id = args.holder;
  isolate(m, sim, [id]);
  sim.possession.hold(id, sim.player_by_id(id).team);
  sim.config.data.carry = { offset: args.offset, height: args.height };
  sim.reload_tuning();
  let worst = 0;
  for (let i = 0; i < 10; i += 1) {
    const run = new m.Vector2(0.6, -1);
    sim.tick(new Map([[id, entry(m, { move: run, aim: run })]]));
    worst = Math.max(worst, deviation(sim, expected(m, sim.player_by_id(id), args.offset, args.height)));
  }
  return { worst: r4(worst) };
}

// A holder with zero-length facing carries the ball at their own ground position (no lead).
export async function carryNoFacing(args) {
  const m = await mods();
  const sim = new m.MatchSim(args.seed);
  const id = args.holder;
  isolate(m, sim, [id]);
  const holder = sim.player_by_id(id);
  holder.position = new m.Vector2(-3, 2); holder.velocity = new m.Vector2(0, 0); holder.facing = new m.Vector2(0, 0);
  sim.possession.hold(id, holder.team);
  sim.tick(new Map());
  const b = sim.ball;
  return { x: r4(b.position.x - holder.position.x), y: r4(b.position.y), z: r4(b.position.z - holder.position.y),
    facingLength: r4(Math.hypot(holder.facing.x, holder.facing.y)) };
}

// The sport's bounds rules still apply to a carried ball: carrying it into the goal mouth scores,
// and the restart clears possession.
export async function carryIntoGoal(args) {
  const m = await mods();
  const sim = new m.MatchSim(args.seed);
  isolate(m, sim, [0]);
  const holder = sim.player_by_id(0);
  holder.position = new m.Vector2(18.5, 0.5); holder.facing = new m.Vector2(1, 0);
  sim.possession.hold(0, 0);
  const kinds = [];
  for (let i = 0; i < 40 && !kinds.includes("goal"); i += 1) {
    const run = new m.Vector2(1, 0);
    for (const e of sim.tick(new Map([[0, entry(m, { move: run, aim: run })]]))) kinds.push(e.event);
  }
  return { scored: kinds.includes("goal"), score0: sim.score[0], possession: snap(m, sim.possession) };
}

// release() also hands the ball the carrier's momentum.
export async function releaseMomentum(args) {
  const m = await mods();
  const sim = new m.MatchSim(args.seed);
  const id = args.holder; const team = sim.player_by_id(id).team;
  isolate(m, sim, [id]);
  sim.player_by_id(id).position = new m.Vector2(-12, 0);
  sim.possession.hold(id, team);
  const run = new m.Vector2(1, 0);
  for (let i = 0; i < 40; i += 1) sim.tick(new Map([[id, entry(m, { move: run, aim: run, sprint: true })]]));
  const carried = sim.ball.velocity.x;
  sim.possession.release(team);
  sim.player_by_id(id).position = new m.Vector2(-15, -9);
  sim.tick(new Map());
  const first = sim.ball.velocity.x;
  return { carriedFast: carried > 3, inherits: first > 0.9 * carried && first <= carried + 1e-9,
    possession: snap(m, sim.possession) };
}

// Existing exports keep their names and arities (functions and class constructors/methods).
export async function apiSurface() {
  stageBaseline();
  const shape = async (root, rel) => {
    const mod = await import(`${root}/${rel}`);
    const out = {};
    for (const [k, v] of Object.entries(mod)) {
      if (typeof v === "function") {
        out[k] = { arity: v.length, methods: Object.fromEntries(Object.getOwnPropertyNames(v.prototype ?? {})
          .filter((n) => n !== "constructor" && typeof v.prototype[n] === "function" && !n.startsWith("_"))
          .map((n) => [n, v.prototype[n].length])) };
      } else out[k] = typeof v;
    }
    return out;
  };
  const files = ["src/sim/match_sim.ts", "src/sim/sports/soccer_rules.ts"];
  const missing = [];
  for (const rel of files) {
    const before = await shape(BASELINE, rel), after = await shape("/work/app", rel);
    for (const [k, v] of Object.entries(before)) {
      const now = after[k];
      if (now === undefined) { missing.push(`${rel}:${k}`); continue; }
      if (typeof v === "string") { if (v !== now) missing.push(`${rel}:${k}:type`); continue; }
      if (typeof now !== "object" || now.arity !== v.arity) missing.push(`${rel}:${k}:arity`);
      for (const [meth, n] of Object.entries(v.methods)) if (now.methods?.[meth] !== n) missing.push(`${rel}:${k}.${meth}`);
    }
  }
  return { changed: missing.sort() };
}

// Neither carrying nor a soccer match draws from Math.random.
export async function noUnseededRandom(args) {
  const m = await mods();
  const original = Math.random; let calls = 0;
  Math.random = () => { calls += 1; return original(); };
  try {
    const sim = new m.MatchSim(args.seed);
    sim.possession.hold(2, sim.player_by_id(2).team);
    const run = new m.Vector2(1, 1);
    for (let i = 0; i < 60; i += 1) sim.tick(new Map([[2, entry(m, { move: run, aim: run })]]));
    sim.possession.release(0);
    const providers = [new m.AiProvider(0), new m.AiProvider(1)];
    for (let i = 0; i < 300; i += 1) sim.advance(providers);
  } finally { Math.random = original; }
  return { calls };
}

// --- v4 (round 5) -----------------------------------------------------------------------------

// A nonzero facing no longer than 0.0001 also gives no lead.
export async function carryTinyFacing(args) {
  const m = await mods();
  const sim = new m.MatchSim(args.seed);
  const id = args.holder;
  isolate(m, sim, [id]);
  const holder = sim.player_by_id(id);
  holder.position = new m.Vector2(4, -2); holder.velocity = new m.Vector2(0, 0);
  holder.facing = new m.Vector2(args.fx, args.fy);
  sim.possession.hold(id, holder.team);
  sim.tick(new Map());
  const b = sim.ball, f = Math.hypot(holder.facing.x, holder.facing.y);
  return { x: r4(b.position.x - holder.position.x), z: r4(b.position.z - holder.position.y),
    tiny: f > 0 && f <= 0.0001 };
}

// release/set_loose keep the team for every byTeam below 0, not only -1.
export async function negativeTeam(args) {
  const m = await mods();
  const p = new m.Possession();
  const out = [];
  p.hold(3, 1); p.release(args.teams[0]); out.push(snap(m, p));
  p.hold(2, 0); p.set_loose(args.teams[1]); out.push(snap(m, p));
  return out;
}

// The shipped tuning file carries the carry section.
export async function shippedCarry() {
  const c = TUNING.carry;
  return c && typeof c === "object" ? { offset: c.offset ?? null, height: c.height ?? null } : null;
}

// Held ticks neither draw from the seeded stream nor set touch cooldowns, even when a rival kicks.
export async function heldLeavesTouchState(args) {
  const m = await mods();
  const setup = () => {
    const sim = new m.MatchSim(args.seed);
    isolate(m, sim, [0, 3]);
    sim.player_by_id(0).touch_cooldown = 0; sim.player_by_id(3).touch_cooldown = 0;
    return sim;
  };
  const sim = setup(), twin = setup();
  sim.possession.hold(0, 0);
  const carrier = sim.player_by_id(0), rival = sim.player_by_id(3);
  carrier.position = new m.Vector2(2, 1); rival.position = new m.Vector2(2.45, 1);
  let cooldown = 0;
  for (let i = 0; i < args.ticks; i += 1) {
    const kick = entry(m, { kick: true, kick_type: 1, aim: new m.Vector2(-1, 0) });
    sim.tick(new Map([[0, entry(m, { touch_mode: 1 })], [3, kick]]));
    rival.position = new m.Vector2(sim.ball.position.x, sim.ball.position.z);
    cooldown = Math.max(cooldown, carrier.touch_cooldown, rival.touch_cooldown);
  }
  const draws = (s) => [1, 1, 1].map((x) => s.rng.jitter(x));
  return { cooldown, sameStream: JSON.stringify(draws(sim)) === JSON.stringify(draws(twin)) };
}
