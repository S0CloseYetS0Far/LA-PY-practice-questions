// Validate questions.js.  Run:  node tools/validate.js
// Checks: unique ids; every ch / sub / source exists; types and answer indexes are valid;
// options are non-empty; required fields are present; HTML tags are balanced; no drafting
// shorthand is left; and every \( \) and \[ \] formula renders with the vendored KaTeX.
"use strict";
const fs = require("fs");
const path = require("path");
const vm = require("vm");

const root = path.resolve(__dirname, "..");
const ctx = { window: {} };
vm.createContext(ctx);
vm.runInContext(fs.readFileSync(path.join(root, "questions.js"), "utf8"), ctx);
const D = ctx.window.QDATA;

const katexCtx = { window: {}, document: undefined };
katexCtx.self = katexCtx.window;
vm.createContext(katexCtx);
vm.runInContext(fs.readFileSync(path.join(root, "vendor/katex/katex.min.js"), "utf8"), katexCtx);
const katex = katexCtx.katex || katexCtx.window.katex;
if (!katex) throw new Error("vendor/katex/katex.min.js did not load");

const errors = [];
const err = (q, msg) => errors.push(`${q && q.id ? q.id : "?"}: ${msg}`);
const ids = new Set();
const TYPES = ["mcq", "tf", "short"], SRCS = ["assess", "past", "ai", "shot", "recall", "sqb"], DIFFS = ["easy", "medium", "hard"];
const TAGS = ["b", "i", "sub", "sup", "code", "pre", "br", "u", "em", "strong", "span", "table", "tr", "td", "th"];
let formulas = 0;

function fields(q) {
  const out = [["q", q.q], ["e", q.e]];
  if (Array.isArray(q.o)) q.o.forEach((o, i) => out.push(["o" + i, o]));
  if (typeof q.a === "string") out.push(["a", q.a]);
  if (q.note) out.push(["note", q.note]);
  return out;
}

function checkHtml(q, name, s) {
  const stack = [];
  const re = /<(\/?)([a-zA-Z]+)[^>]*?(\/?)>/g;
  let m;
  while ((m = re.exec(s))) {
    const [, close, tag, self] = m;
    const t = tag.toLowerCase();
    if (!TAGS.includes(t)) { err(q, `${name}: unexpected tag <${tag}>`); continue; }
    if (t === "br" || self) continue;
    if (!close) stack.push(t);
    else if (stack.pop() !== t) { err(q, `${name}: unbalanced </${t}>`); return; }
  }
  if (stack.length) err(q, `${name}: unclosed <${stack.join(">, <")}>`);
}

function checkMath(q, name, s) {
  const re = /\\\(([\s\S]*?)\\\)|\\\[([\s\S]*?)\\\]/g;
  let m;
  while ((m = re.exec(s))) {
    const tex = m[1] !== undefined ? m[1] : m[2];
    formulas++;
    try { katex.renderToString(tex, { throwOnError: true, displayMode: m[2] !== undefined, strict: "error" }); }
    catch (e) { err(q, `${name}: KaTeX: ${e.message.split("\n")[0]}  in  ${tex.slice(0, 60)}`); }
  }
  // a lone delimiter means a formula was not closed
  const rest = s.replace(re, "");
  if (/\\\(|\\\)|\\\[|\\\]/.test(rest)) err(q, `${name}: unmatched math delimiter`);
}

for (const q of D.questions) {
  if (!q.id) err(q, "missing id");
  else if (ids.has(q.id)) err(q, "duplicate id"); else ids.add(q.id);
  const ch = D.chapters[q.ch];
  if (!ch) err(q, `unknown chapter ${q.ch}`);
  else {
    if (ch.course !== q.course) err(q, `course ${q.course} does not match chapter ${q.ch}`);
    if (q.course === "la" && !ch.subs.some(s => s.id === q.sub)) err(q, `unknown section ${q.sub} in ${q.ch}`);
    if (q.course === "py" && q.sub !== null) err(q, "Python question with a section");
  }
  if (!SRCS.includes(q.src)) err(q, `bad src ${q.src}`);
  if (!TYPES.includes(q.t)) err(q, `bad type ${q.t}`);
  for (const k of ["q", "e", "tp", "ref"]) if (typeof q[k] !== "string" || !q[k].trim()) err(q, `empty ${k}`);
  if (q.src === "ai" && !DIFFS.includes(q.d)) err(q, `AI question without a valid difficulty`);
  if (q.src !== "ai" && q.d !== undefined) err(q, "difficulty on a non-AI question");
  if (!Array.isArray(q.from) || !q.from.length) err(q, "missing from");
  else q.from.forEach(f => { if (!D.sources[f.s]) err(q, `unknown source ${f.s}`); if (!f.qn) err(q, "from without qn"); });

  if (q.t === "mcq") {
    if (!Array.isArray(q.o) || q.o.length < 2) err(q, "mcq needs at least 2 options");
    else {
      q.o.forEach((o, i) => { if (typeof o !== "string" || !o.trim()) err(q, `empty option ${i}`); });
      if (new Set(q.o.map(o => o.trim())).size !== q.o.length) err(q, "duplicate options");
      if (q.o.includes(q.e)) err(q, "the explanation is listed as an option");
      if (!Number.isInteger(q.a) || q.a < 0 || q.a >= q.o.length) err(q, `answer index ${q.a} out of range`);
    }
  } else if (q.t === "tf") {
    if (q.o !== undefined && (q.o.length !== 2)) err(q, "tf options must be 2");
    if (q.a !== 0 && q.a !== 1) err(q, `tf answer ${q.a} is not 0 or 1`);
  } else if (q.t === "short") {
    if (typeof q.a !== "string" || !q.a.trim()) err(q, "short answer is empty");
  }

  for (const [name, s] of fields(q)) {
    checkHtml(q, name, s);
    checkMath(q, name, s);
    if (/\*\*|\^T\b|\^-1|(^|[^\w])_[A-Za-z]+_($|[^\w])/.test(s.replace(/<pre>[\s\S]*?<\/pre>|<code>[\s\S]*?<\/code>|\\\([\s\S]*?\\\)/g, "")))
      err(q, `${name}: drafting shorthand left in the text`);
    if (/[-]/.test(s)) err(q, `${name}: private-use glyph (PDF debris)`);
  }
}

// AI-made questions must not copy an assessment question.
const norm = s => s.replace(/<[^>]+>/g, "").replace(/\s+/g, " ").trim().toLowerCase();
const assessQ = new Map(D.questions.filter(q => q.src !== "ai").map(q => [norm(q.q), q.id]));
for (const q of D.questions.filter(q => q.src === "ai"))
  if (assessQ.has(norm(q.q))) err(q, `same wording as ${assessQ.get(norm(q.q))}`);

// Every chapter / section has questions of each source it should have.
for (const [id, ch] of Object.entries(D.chapters)) {
  const n = D.questions.filter(q => q.ch === id);
  if (ch.course !== "ex" && !n.some(q => q.src === "assess")) err({ id }, "chapter without assessment questions");
  if (ch.course === "ex" && !n.length) err({ id }, "exam part without questions");
  for (const s of ch.subs) if (D.questions.filter(q => q.ch === id && q.sub === s.id && q.src === "ai").length !== 10)
    err({ id }, `section ${s.id} does not have 10 AI-made questions`);
  if (ch.course === "py" && n.filter(q => q.src === "ai").length !== 10) err({ id }, "lecture does not have 10 AI-made questions");
}

const count = (f) => D.questions.filter(f).length;
console.log(`${D.questions.length} questions (${count(q => q.src === "assess")} assessment, ${count(q => q.src === "past")} past, ` +
  `${count(q => q.src === "ai")} AI-made); ${formulas} formulas rendered with KaTeX ${katex.version}.`);
if (errors.length) {
  console.log(`${errors.length} problem(s):`);
  errors.forEach(e => console.log("  " + e));
  process.exit(1);
}
console.log("All checks pass.");
