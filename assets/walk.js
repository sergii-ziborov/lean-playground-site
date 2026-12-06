/* Lean Playground: the step-by-step walkthrough (site-walkthrough.md §3). Draws the live view from walk.json (what
   Lean answered when the page was prepared) and the page's <template>s; loads and stores nothing else. Without it
   the page keeps All steps. ?state=split|left|error|done jumps to a state (screenshots). */
(() => {
"use strict";
const $ = (s, r = document) => r.querySelector(s);
const live = $("#live"), all = $("#all-steps"), sw = $(".view-switch"), back = $("#w-back");
if (!live || !all || !sw || !back || !window.fetch) return;
// st: a key of walk.json's states, and the focused goal ("root", a branch index or "done").
let W, S, F, st, hist = [], sel = null, open = false, card = 0, from = "", strip = "", changed = [];

const esc = t => String(t).replace(/[&<>"]/g, c => `&#${c.charCodeAt(0)};`);
const fill = (t, v) => t.replace(/\{(\w+)\}/g, (m, k) => (k in v ? v[k] : m));
const tpl = id => $("#w-" + id.replace(".", "-")).innerHTML;
const state = () => W.states[st.key];
const bare = l => l.replace(/^\s*·?\s*/, "");
const hl = s => (s.match(/[A-Za-z_][\w'!?.]*|[^]/gu) || []).map(w => {
  const c = w == "sorry" ? "sorry" : /^(theorem|by)$/.test(w) ? "keyword" : /^(constructor|exact)$/.test(w) ? "tactic"
    : /^[^\0-~]$/.test(w) ? "symbol" : "";
  return c ? `<span class="syn-${c}">${esc(w)}</span>` : esc(w);
}).join("");

// A formula from its tokens; `chips` maps a token to its step; a selected chip shades its span.
function ro(text, chips) {
  const f = F[text], tk = f.tokens, op = chips && sel && sel.op != null ? tk[sel.op] : null;
  if (f.spoken == text && !chips) return esc(text);
  return `<span class="vh">${esc(f.spoken)}</span>` + tk.map((t, i) => {
    const g = i && tk[i - 1][0] != "(" && t[0] != ")" ? " " : "", inn = op && i >= op[1] && i <= op[2];
    const cl = (t.length == 3 ? "sym" : "") + (inn ? ` in${i == op[1] ? " s0" : ""}${i == op[2] ? " s1" : ""}` : "");
    return chips && i in chips
      ? `${g && `<span aria-hidden="true"${inn ? ' class="in"' : ""}>${g}</span>`}<button type="button" class="chip-op" data-op="${i}" aria-pressed="${!!op && sel.op == i}" aria-label="${esc(S.selGoal)}"><span>${esc(t[0])}</span></button>`
      : `<span aria-hidden="true" class="${cl}">${g}${esc(t[0])}</span>`;
  }).join("");
}

function tree() {
  const s = state(), root = W.states[W.start].goals[0], split = st.key != W.start, top = bare(s.lines[0]);
  const row = (i, name, cur, d, lead, goal, line, x) => `<li${i < 0 ? "" : ` class="branch${i ? "" : " first"}"><span class="rail" aria-hidden="true"></span`}><button type="button" class="trow" data-row="${i}" aria-label="${esc(name)}"${cur ? ' aria-current="step"' : ""}><span class="disc disc-${d}" aria-hidden="true">${d == "error" ? "✕" : d == "open" ? "" : "<i></i>"}</span>${lead}<span class="t-goal">${ro(goal)}</span><span class="t-line">${x == "error" ? `<span class="t-fail">${esc(line)}</span>` : line == "sorry" ? '<span class="t-sorry">sorry</span>' : hl(line)}</span></button></li>`;
  let h = row(-1, fill(S.treeRoot, {goal: F[root.target].spoken}) + " " + (split ? fill(S.treeSplit, {line: top}) : S.treeCurrent),
    !split, split ? "done" : "current", '<span class="t-turn" aria-hidden="true">⊢</span>', root.target, top);
  if (split) s.goals.forEach((g, i) => {
    const c = bare(s.lines[i + 1]), cur = st.focus === i, x = g.status;
    h += row(i, fill(S.treeBranch, {i: i + 1, case: g.case, goal: F[g.target].spoken}) + " " +
      (x == "closed" ? fill(S.treeProved, {line: c}) : x == "error" ? fill(S.treeError, {line: c}) : cur ? S.treeCurrent : S.treeOpen),
      cur, x == "closed" ? "done" : x == "error" ? "error" : cur ? "current" : "open", `<span class="case-chip">${esc(g.case)}</span>`, g.target, c, x);
  });
  return h;
}

function code() {
  const err = {};
  state().goals.forEach(g => { if (g.error) err[g.error.line] = g.error.range; });
  return W.head.concat(state().lines).map((l, i) => {
    const n = i + 1, r = err[n], c = [...l], part = (a, b) => hl(c.slice(a, b).join(""));
    return `<span class="ln${r ? " ln-x" : ""}${changed.includes(n) ? " chg" : ""}"><span class="gut" aria-hidden="true">${r ? "✕" : n}</span>${r ? part(0, r[0]) + `<span class="err-range">${part(r[0], r[1])}</span>` + part(r[1]) : hl(l)}</span>`;
  }).join("");
}

// The step the selection offers (none if it would rewrite the failing line as it is).
const act = () => sel && (typeof st.focus != "number" || bare(state().lines[st.focus + 1]) != "exact " + sel.act) ? sel.act : "";

function focusArea() {
  let h = card ? tpl("step-" + card) : "";
  if (st.focus == "done") return h + tpl("done");
  const start = st.key == W.start, g = state().goals[start ? 0 : st.focus], err = g.status == "error", a = act();
  if (strip && !card) h += tpl(strip);
  if (err) h += tpl("err-" + g.line);
  return h + `<div class="goal-card l2${err ? " compact" : ""}">${tpl(start ? "known0" : "known1")}<hr class="gc-sep"><p class="prove-head"><span class="label">${esc(S.prove)}</span>${g.case ? `<span class="gc-case">case ${esc(g.case)}</span>` : ""}</p><p class="gc-goal">${ro(g.target, start && state().chips)}</p></div><div class="next"><div class="next-head"><p class="label">${esc(err ? S.change : S.next)}</p>${sel ? tpl("cap-" + sel.act) : ""}</div><div class="actions">${a ? tpl("act-" + a) : `<p class="hint">${esc(start ? S.hintGoal : err ? S.hintOther : open ? S.hintPart : S.hintH)}</p>`}</div><p class="footnote under">${esc(S.under)}</p></div>`;
}

function render(f, fade) {
  const s = state(), count = x => s.goals.filter(g => g.status == x).length;
  const n = (st.key != W.start) + count("closed"), e = count("error"), p = $("#w-pill"), fa = $("#w-focus");
  $("#w-progress").textContent = fill(S.progress, {n, total: 3});
  live.querySelectorAll(".progress span").forEach((x, i) => x.classList.toggle("done", i < n));
  back.disabled = !hist.length;
  if (hist.length) {
    const a = W.states[hist[hist.length - 1].key].lines, i = s.lines.findIndex((l, j) => l != a[j]);
    back.setAttribute("aria-label", fill(S.backName, {line: bare(s.lines[Math.max(i, 0)])}));
  } else back.removeAttribute("aria-label");
  $("#w-tree").innerHTML = tree();
  p.className = "code-pill " + (s.proved ? "pill-proved" : e ? "pill-error" : "pill-draft");
  p.textContent = s.proved ? S.pillProved : e ? (e > 1 ? S.pillError2 : S.pillError1) : count("open") > 1 ? S.pillDraft2 : S.pillDraft1;
  $("#w-code").innerHTML = code();
  fa.innerHTML = focusArea();
  const h = $("[data-h]", fa);
  if (h) {
    h.setAttribute("aria-expanded", open);
    $("#w-parts").hidden = !open;
    fa.querySelectorAll("[data-part]").forEach(b => b.setAttribute("aria-pressed", !!sel && sel.act == b.dataset.part));
  }
  if (!s.proved) fa.querySelectorAll(".none-left").forEach(x => x.remove());
  if (fade) { fa.classList.remove("fade"); void fa.offsetWidth; fa.classList.add("fade"); }
  if (st.focus == "done") shareable(fa);
  const t = f && $(f, live);
  if (t) t.focus({preventScroll: true});
}

function go(next, f) {
  const x = W.states[st.key].lines;
  changed = W.states[next.key].lines.map((l, i) => (l != x[i] ? i + 3 : 0)).filter(Boolean);
  st = next; sel = null; card = 0;
  render(f, true);
}

// A step: the line changes at once, and focus moves to Lean's answer.
function choose(id) {
  let key = "sorry/sorry", focus = 0;
  strip = "r-split";
  if (id != "and") {
    const parts = st.key.split("/"), g = W.states[(parts[st.focus] = id, key = parts.join("/"))].goals;
    focus = st.focus; strip = "";
    if (g[focus].status == "closed") {
      let k = g.findIndex(x => x.status == "open");
      if (k < 0) k = g.findIndex(x => x.status == "error");
      if (k >= 0) strip = "r-" + focus;
      focus = k < 0 ? "done" : k;
    }
  }
  hist.push(st);
  go({key, focus}, focus == "done" ? "#w-proved" : strip ? "#w-result" : "#w-err");
  const fa = $("#w-focus"), r = fa.getBoundingClientRect();
  if (r.top < 0 || r.top > innerHeight)
    fa.scrollIntoView({block: "start", behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth"});
}

function pick(x, f) {
  sel = x; strip = "";
  render(f);
  if (act()) $("#w-say").textContent = fill(S.liveOne, {title: W.actions[act()].title});
}
const selected = () => (sel.op != null ? `[data-op="${sel.op}"]` : `[data-part="${sel.act}"]`);
const closeCard = () => { card = 0; render(from); };

function click(e) {
  const b = e.target.closest("button"), d = b && b.dataset;
  if (!b) return;
  if (b == back) {
    if (!hist.length) return;
    strip = "";
    return go(hist.pop(), hist.length ? "#w-back" : '[data-row="-1"]');
  }
  if ("row" in d) {
    const i = +d.row;
    from = `[data-row="${i}"]`;
    if (i < 0 ? st.key != W.start : state().goals[i].status == "closed") { card = i < 0 ? 1 : i + 2; return render(".step-card"); }
    if (i >= 0 && st.focus !== i) { st = {key: st.key, focus: i}; sel = null; strip = ""; card = 0; render(from, true); }
    return;
  }
  if ("op" in d) return pick(sel && sel.op == +d.op ? null : {op: +d.op, act: state().chips[d.op]}, `[data-op="${d.op}"]`);
  if ("h" in d) { open = !open; return render("[data-h]"); }
  if ("part" in d) return pick(sel && sel.act == d.part ? null : {act: d.part}, `[data-part="${d.part}"]`);
  if ("clear" in d) return pick(null, selected());
  if ("act" in d) return choose(d.act);
  if ("close" in d) return closeCard();
  if ("rewind" in d) {
    // To the last moment this line was unwritten; later choices are dropped.
    const k = +d.rewind, seq = hist.concat([st]), w = x => x.key != W.start && (k == 3 || x.key.split("/")[k - 4] != "sorry");
    let i = seq.length - 1;
    while (i > 0 && w(seq[i])) i--;
    hist = seq.slice(0, i); strip = "";
    return go(seq[i], '[aria-current="step"]');
  }
  if ("restart" in d) { hist = []; strip = ""; go({key: W.start, focus: "root"}, '[data-row="-1"]'); }
}

// iPhone or iPad, after release, if the file can be shared: the share sheet instead of the panel.
function shareable(root) {
  const ua = navigator.userAgent, d = $(".open-app", root);
  if (!d || $("#main").dataset.released != "true" || !navigator.share || !navigator.canShare ||
      !(/iPhone|iPad/.test(ua) || (navigator.maxTouchPoints > 1 && /Macintosh/.test(ua)))) return;
  const file = new File([W.head.concat(W.states[W.done].lines).join("\n") + "\n"], W.file, {type: "text/plain"});
  if (!navigator.canShare({files: [file]})) return;
  const b = document.createElement("button");
  b.type = "button"; b.className = "btn btn-secondary"; b.textContent = S.openApp;
  b.onclick = () => navigator.share({files: [file]}).catch(x => { if (x.name != "AbortError") { d.hidden = false; d.open = true; } });
  d.hidden = true; d.before(b);
  d.parentNode.insertAdjacentHTML("afterend", `<p class="footnote share-hint">${esc(S.shareHint)}</p>`);
}

function view(v, first) {
  live.hidden = v == "all"; all.hidden = v != "all";
  sw.querySelectorAll("button").forEach(b => b.setAttribute("aria-pressed", b.dataset.view == v));
  if (!first) history.replaceState(null, "", v == "all" ? "#all-steps" : location.pathname + location.search);
}

fetch("walk.json").then(r => { if (!r.ok) throw r.status; return r.json(); }).then(d => {
  W = d; S = d.strings; F = d.formulas; st = {key: d.start, focus: "root"};
  render();
  live.addEventListener("click", click);
  sw.addEventListener("click", e => { const b = e.target.closest("[data-view]"); if (b) view(b.dataset.view); });
  document.addEventListener("keydown", e => {
    if (e.key != "Escape" || live.hidden) return;
    if (card) closeCard(); else if (sel) pick(null, selected());
  });
  $("#all-steps-title").classList.add("vh");
  sw.hidden = false;
  view(location.hash == "#all-steps" ? "all" : "live", 1);
  const n = ["split", "left", "error", "done"].indexOf(new URLSearchParams(location.search).get("state")) + 1;
  if (n) { open = n > 1; ["and", "h.right", "h.right", "h.left"].slice(0, n).forEach(a => choose(a)); }
}).catch(() => {});
})();
