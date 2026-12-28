"use strict";
const el = (id) => document.getElementById(id);
const pct = new Intl.NumberFormat("en-US", {
  style: "percent",
  maximumFractionDigits: 2,
  minimumFractionDigits: 2,
  roundingMode: "halfEven",
}).format;
const points = (v) => (v > 0 ? "+" : "") + v.toFixed(2) + " pp";
const policies = {
  random: ["Random", "Draw an equal number of questions from each project."],
  hard: [
    "Hardest",
    "Start with questions that produced the most mistakes across all 20 pilot responses.",
  ],
  split: [
    "Cloud split",
    "Start where pairs of hosted models most often disagreed on correctness in the pilot.",
  ],
  local: [
    "Local hard",
    "Rank by mistakes from the six local pilot models alone.",
  ],
  easy: ["Easiest", "Start with the fewest pilot mistakes."],
};
function node(tag, text, parent) {
  const n = document.createElement(tag);
  n.textContent = text;
  parent.append(n);
  return n;
}
function button(parent, label, selected, action) {
  const b = node("button", label, parent);
  b.setAttribute("aria-pressed", selected);
  b.onclick = action;
  return b;
}
async function load(s, n) {
  const response = await fetch("experiment023" + s + ".jsonl");
  if (!response.ok) throw Error(s);
  const rows = (await response.text())
    .trim()
    .split("\n")
    .map((x) => JSON.parse(x));
  if (rows.length !== n) throw Error(s);
  return rows;
}
async function start() {
  const [bank, results, scores, freq] = await Promise.all([
    load("-cases", 128),
    load("-results", 125),
    load("-scores", 10),
    load("-frequency", 128),
  ]);
  let size = 20,
    policy = "hard",
    baselineSelected = false,
    calls,
    index = bank.findIndex(
      (c) => c.errors === Math.max(...bank.map((x) => x.errors)),
    );
  const name = (m) => m.replace(/-4bit$/, "");
  function inspect() {
    const c = bank[index],
      f = freq[index];
    el("case").selectedIndex = index;
    const cells = el("map").querySelectorAll("button");
    cells.forEach((b, i) => b.setAttribute("aria-pressed", i === index));
    const d = el("caseinfo");
    d.replaceChildren();
    node(
      "b",
      c.id +
        " · " +
        policies[policy][0] +
        " selected this question " +
        pct(f[policy] / f.eligible) +
        " of the times it was eligible.",
      d,
    );
    node("p", c.symptom, d);
    node(
      "p",
      c.errors +
        "/20 pilot errors · " +
        c.local_errors +
        "/12 local errors · " +
        c.cloud_disagreements +
        " hosted pair disagreements across two orders",
      d,
    );
    const url = "https://github.com/" + c.repo;
    node("a", c.repo + " #" + c.pr, d).href = url + "/pull/" + c.pr;
    d.append(" · ");
    node("a", "Test in " + c.fix.slice(0, 8), d).href =
      url + "/blob/" + c.fix + "/" + c.path + "#L" + c.line;
    const offset = ["shift", "repeat"].includes(el("mode").value) ? 3 : 2;
    const choices = c.choices.slice(offset).concat(c.choices.slice(0, offset));
    el("answers").replaceChildren();
    choices.forEach((t, i) => {
      const hit = t === c.test;
      node(
        "div",
        "ABCD"[i] + ". " + t + (hit ? " ✓ added in this fix" : ""),
        el("answers"),
      ).classList.toggle("hit", hit);
    });
    if (calls) {
      const responses = el("responses");
      responses.replaceChildren();
      node("p", "All ten models on evaluation order +" + offset, responses);
      for (const r of calls.filter(
        (x) => x.case_id === c.id && x.arm === "plus" + offset,
      )) {
        const line = node("div", "", responses);
        node("b", r.output || r.status, line).className = r.correct
          ? "good"
          : "miss";
        node("span", name(r.model), line);
      }
    }
  }
  function render(focus) {
    const mode = el("mode").value,
      metric = el("metric").value;
    const big = mode === "hundred",
      cloud = mode === "cloud_only";
    if (cloud && !["local", "random"].includes(policy)) policy = "local";
    if (big) size = 20;
    const subset = results.filter((r) => r.mode === mode);
    const rows = subset.filter((r) => r.size === size || big);
    const base = rows.find(
      (r) => r.policy === "random" && r.size === (big ? 100 : size),
    );
    let picked = rows.find((r) => r.policy === policy && r.size === size);
    if (!big) baselineSelected = false;
    if (big && baselineSelected) picked = base;
    el("sizes").replaceChildren();
    el("sizes").hidden = big;
    if (!big)
      for (const n of new Set(subset.map((r) => r.size))) {
        const b = button(el("sizes"), n, n === size, () => {
          size = n;
          render("sizes");
        });
        b.setAttribute("aria-label", n + " tests");
      }
    el("objective").textContent =
      "Select among " +
      (cloud ? 4 : 10) +
      " models. Evaluate on " +
      base.holdout +
      " separate questions. The last column shows the difference from " +
      base.size +
      " random tests.";
    el("bars").replaceChildren();
    for (const r of rows) {
      const b = button(el("bars"), "", r === picked, () => {
        policy = r.policy;
        baselineSelected = big && r.size === 100;
        render("bars");
      });
      node("b", policies[r.policy][0] + (big ? " · " + r.size : ""), b);
      node("em", "", node("i", "", b)).style.width = pct(r[metric]);
      node("span", pct(r[metric]), b);
      const delta = 100 * (r[metric] - base[metric]);
      node("span", r === base ? "Baseline" : points(delta), b).className =
        delta < 0 ? "negative" : delta > 0 ? "positive" : "";
    }
    el("definition").textContent = policies[policy][1];
    el("metrics").replaceChildren();
    for (const [value, label] of [
      [pct(picked.near), "within one answer"],
      [pct(picked.exact), "match best"],
      [picked.regret_pp.toFixed(2) + " pp", "mean gap"],
      [pct(picked.tied), "selection ties"],
    ]) {
      const d = node("div", "", el("metrics"));
      node("strong", value, d);
      node("span", label, d);
    }
    el("comparison").textContent =
      picked === base
        ? "This is the reference suite for this comparison."
        : "Against the reference, this strategy gives a smaller gap in " +
          pct(picked.better) +
          " of splits, a larger gap in " +
          pct(picked.worse) +
          " and the same gap in " +
          pct(Math.max(0, 1 - picked.worse - picked.better)) +
          ".";
    el("pick").textContent =
      "Selection on " +
      picked.size +
      " questions using " +
      policies[policy][0].toLowerCase() +
      " versus " +
      base.size +
      " random questions. Tied leaders share the pick equally.";
    el("scores").replaceChildren();
    scores
      .slice(0, cloud ? 4 : 10)
      .map((m, i) => ({ m, s: picked.pick_share[i], b: base.pick_share[i] }))
      .sort((a, b) => b.s - a.s)
      .forEach(({ m, s, b }) => {
        const tr = node("tr", "", el("scores"));
        node("th", name(m.model), tr);
        node("td", pct(s), tr).style.setProperty("--share", pct(s));
        node("td", pct(b), tr);
        for (const k of ["plus2", "plus3", "both", "invalid"])
          node("td", m[k], tr);
      });
    el("map")
      .querySelectorAll("button")
      .forEach((b, i) => {
        const rate = pct(freq[i][policy] / freq[i].eligible);
        b.style.setProperty("--chance", rate);
        b.title = bank[i].id + " · " + rate;
        b.setAttribute("aria-label", b.title);
      });
    inspect();
    if (focus)
      el(focus)
        .querySelector("[aria-pressed=true]")
        .focus({ preventScroll: true });
  }
  let group;
  bank.forEach((c, i) => {
    if (i % 32 === 0) {
      group = node("div", "", el("map"));
      node("b", c.repo.split("/")[1], group);
    }
    button(group, "", false, () => {
      index = i;
      inspect();
    });
    el("case").add(new Option(c.id + " · " + c.repo.split("/")[1], c.id));
  });
  el("case").onchange = () => {
    index = el("case").selectedIndex;
    inspect();
  };
  el("trace").onclick = async () => {
    const b = el("trace");
    b.disabled = true;
    b.textContent = "Loading…";
    try {
      calls = await load("", 2560);
      inspect();
      b.hidden = true;
    } catch {
      b.disabled = false;
      b.textContent = "Retry loading predictions";
    }
  };
  el("mode").onchange = el("metric").onchange = () => render();
  render();
}
start().catch(() => {
  el("error").textContent =
    "Unable to load the release. Retry or use the data links below.";
});
