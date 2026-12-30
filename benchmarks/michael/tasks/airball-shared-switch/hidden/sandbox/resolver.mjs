// Trusted module server for browser-runtime tasks: serves ES modules to Chromium from a virtual origin, compiling
// .svelte and .svelte.js files with the pinned Svelte compiler and rewriting import specifiers (relative, package
// exports/imports with browser conditions, workspace aliases) to absolute virtual URLs. Parses with acorn (a Svelte
// dependency), so specifiers inside comments are left alone.
import { readFileSync, existsSync, statSync } from "node:fs";
import { dirname, join, resolve as presolve } from "node:path";
import { parse } from "acorn";
import { compile, compileModule } from "svelte/compiler";

export const ORIGIN = "http://mb.local";
const CONDITIONS = ["browser", "production", "import", "default"];
const pick = (target) => {
  if (typeof target === "string") return target;
  if (Array.isArray(target)) { for (const t of target) { const r = pick(t); if (r) return r; } return null; }
  if (target && typeof target === "object") for (const c of CONDITIONS) if (c in target) { const r = pick(target[c]); if (r) return r; }
  return null;
};
const pkgRoot = (file) => { for (let d = dirname(file); d !== "/"; d = dirname(d)) if (existsSync(join(d, "package.json"))) return d; return null; };
const asFile = (p) => {
  for (const c of [p, `${p}.js`, `${p}.mjs`, join(p, "index.js")]) if (existsSync(c) && statSync(c).isFile()) return c;
  throw new Error(`unresolved ${p}`);
};

export function makeServer({ aliases = {}, nodeModules = "/node_modules" } = {}) {
  const bare = (spec) => {
    for (const [name, target] of Object.entries(aliases)) {
      if (spec === name) return asFile(target);
    }
    const parts = spec.split("/");
    const name = spec.startsWith("@") ? parts.slice(0, 2).join("/") : parts[0];
    const sub = `.${spec.slice(name.length)}`;
    const root = join(nodeModules, name);
    const pkg = JSON.parse(readFileSync(join(root, "package.json"), "utf8"));
    let target;
    if (pkg.exports) target = pick(typeof pkg.exports === "string" ? pkg.exports : (pkg.exports[sub] ?? (sub === "." ? pkg.exports : null)));
    else target = sub === "." ? pkg.module || pkg.main || "index.js" : sub;
    if (!target) throw new Error(`no export ${spec}`);
    return asFile(join(root, target));
  };
  const resolveSpec = (spec, from) => {
    if (spec.startsWith("./") || spec.startsWith("../") || spec.startsWith("/")) return asFile(presolve(dirname(from), spec));
    if (spec.startsWith("#")) {
      const root = pkgRoot(from);
      const target = pick(JSON.parse(readFileSync(join(root, "package.json"), "utf8")).imports?.[spec]);
      if (!target) throw new Error(`no import ${spec}`);
      return asFile(join(root, target));
    }
    return bare(spec);
  };
  const rewrite = (code, from) => {
    const ast = parse(code, { ecmaVersion: "latest", sourceType: "module" });
    const edits = [];
    const visit = (node) => {
      if (!node || typeof node.type !== "string") return;
      if ((node.type === "ImportDeclaration" || node.type === "ExportAllDeclaration" || node.type === "ExportNamedDeclaration") && node.source) edits.push(node.source);
      if (node.type === "ImportExpression" && node.source.type === "Literal") edits.push(node.source);
      for (const value of Object.values(node)) {
        if (Array.isArray(value)) value.forEach(visit); else if (value && typeof value === "object") visit(value);
      }
    };
    visit(ast);
    edits.sort((a, b) => b.start - a.start);
    for (const literal of edits) {
      const target = resolveSpec(literal.value, from);
      const url = target.endsWith(".css") ? null : `${ORIGIN}/fs${target}`;
      code = url ? code.slice(0, literal.start) + JSON.stringify(url) + code.slice(literal.end)
        : code.slice(0, literal.start) + JSON.stringify(`${ORIGIN}/empty.js`) + code.slice(literal.end);
    }
    return code;
  };
  const cache = new Map();
  const load = (file) => {
    if (cache.has(file)) return cache.get(file);
    let code = readFileSync(file, "utf8");
    if (file.endsWith(".svelte")) code = compile(code, { filename: file, generate: "client", css: "injected", dev: false }).js.code;
    else if (file.endsWith(".svelte.js")) code = compileModule(code, { filename: file, generate: "client", dev: false }).js.code;
    code = rewrite(code, file);
    if (!file.startsWith("/work/app/fixtures/main-")) cache.set(file, code);
    return code;
  };
  return { load, resolveSpec };
}
