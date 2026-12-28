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
    "Start with questions that produced the most mistakes across all 12 local pilot responses.",
  ],
  split: [
    "Pilot split",
    "Start where pairs of local models most often disagreed on correctness in the pilot.",
  ],
  stable: [
    "Repeat misses",
    "Prioritize cases where more pilots failed in both orders.",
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
  const response = await fetch("experiment024" + s + ".jsonl");
  if (!response.ok) throw Error(s);
  const rows = (await response.text())
    .trim()
    .split("\n")
    .map((x) => JSON.parse(x));
  if (rows.length !== n) throw Error(s);
  return rows;
}
async function start() {
  const [bank, results, scores, profiles] = await Promise.all([
    load("-cases", 128),
    load("-results", 230),
    load("-scores", 10),
    load("-profiles", 128),
  ]);
  let size = 20,
    policy = "hard",
    calls,
    index = profiles.findIndex(
      (p) => p.errors === Math.max(...profiles.map((x) => x.errors)),
    );
  const format = (m) => m.replace(/-4bit$/, "");
  function inspect() {
    const c = bank[index],
      f = profiles[index];
    el("case").selectedIndex = index;
    el("map")
      .querySelectorAll("button")
      .forEach((b, i) => b.setAttribute("aria-pressed", i === index));
    const d = el("caseinfo");
    d.replaceChildren();
    node(
      "b",
      c.id +
        " · " +
        policies[policy][0] +
        " selected this question " +
        pct(f[policy] / f.eligible) +
        " of the times it was eligible at size 20.",
      d,
    );
    node("p", c.symptom, d);
    node(
      "p",
      f.errors +
        "/12 local errors · " +
        f.double_misses +
        "/6 pilots missed twice · " +
        f.disagreement +
        " pair disagreements across two menus",
      d,
    );
    const url = "https://github.com/" + c.repo;
    node("a", c.repo + " #" + c.pr, d).href = url + "/pull/" + c.pr;
    d.append(" · ");
    node("a", "Test in " + c.fix.slice(0, 8), d).href =
      url + "/blob/" + c.fix + "/" + c.path + "#L" + c.line;
    el("answers").replaceChildren();
    c.choices.forEach((t, i) => {
      const hit = t === c.test;
      node(
        "div",
        "ABCD"[i] + ". " + t + (hit ? " ✓ added in this fix" : ""),
        el("answers"),
      ).classList.toggle("hit", hit);
    });
    if (calls) {
      const out = el("responses");
      out.replaceChildren();
      node(
        "p",
        "The columns show each left rotation. Letters refer to the original menu above. A dash means the pilot did not run that order.",
        out,
      );
      const head = node("div", "", out);
      node("span", "Model", head);
      for (let i = 0; i < 4; i++) node("b", "+" + i, head);
      for (const score of scores) {
        const line = node("div", "", out);
        node("span", format(score.model), line);
        for (let i = 0; i < 4; i++) {
          const r = calls.find(
            (x) =>
              x.case_id === c.id &&
              x.model === score.model &&
              x.arm === "r" + i,
          );
          if (!r) {
            node("b", "—", line);
            continue;
          }
          node(
            "b",
            r.prediction ? "ABCD"[c.choices.indexOf(r.prediction)] : r.status,
            line,
          ).className = r.correct ? "good" : "miss";
        }
      }
    }
  }
  function render(focus) {
    const mode = el("mode").value,
      metric = el("metric").value;
    const subset = results.filter((r) => r.mode === mode);
    const rows = subset.filter((r) => r.size === size);
    const base = rows.find((r) => r.policy === "random");
    const picked = rows.find((r) => r.policy === policy);
    el("sizes").replaceChildren();
    for (const n of new Set(subset.map((r) => r.size))) {
      const b = button(el("sizes"), n, n === size, () => {
        size = n;
        render("sizes");
      });
      b.setAttribute("aria-label", n + " tests");
    }
    el("objective").textContent =
      size +
      " questions · " +
      picked.calls_per_candidate +
      " selection calls per candidate. The last column compares success with random sampling in percentage points.";
    el("bars").replaceChildren();
    for (const r of rows) {
      const b = button(el("bars"), "", r === picked, () => {
        policy = r.policy;
        render("bars");
      });
      node("b", policies[r.policy][0], b);
      node("em", "", node("i", "", b)).style.width = pct(r[metric]);
      node("span", pct(r[metric]), b);
      const delta = 100 * (r[metric] - base[metric]);
      node("span", r === base ? "Baseline" : points(delta), b).className =
        delta < 0 ? "negative" : delta > 0 ? "positive" : "";
    }
    el("definition").textContent = policies[policy][1];
    el("metrics").replaceChildren();
    for (const [value, label] of [
      [pct(picked.near), "within four hits"],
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
        : "The gap is smaller than random in " +
          pct(picked.better) +
          " of paired selections, larger in " +
          pct(picked.worse) +
          " and equal in " +
          pct(Math.max(0, 1 - picked.worse - picked.better)) +
          ".";
    el("pick").textContent =
      "Pick shares for " +
      size +
      " questions using " +
      policies[policy][0].toLowerCase() +
      " versus random sampling. Hit counts use all 128 defects in four orders.";
    el("scores").replaceChildren();
    scores
      .filter((m) => m.role === "candidate")
      .map((m, i) => ({ m, s: picked.pick_share[i], b: base.pick_share[i] }))
      .sort((a, b) => b.s - a.s)
      .forEach(({ m, s, b }) => {
        const tr = node("tr", "", el("scores"));
        node("th", format(m.model), tr);
        node("td", pct(s), tr).style.setProperty("--share", pct(s));
        node("td", pct(b), tr);
        for (const k of ["hits", "always_right", "invalid"])
          node("td", m[k], tr);
      });
    el("projects").replaceChildren();
    for (const [id, title] of Object.entries({
      sdk: "OpenAI Agents",
      pydantic: "Pydantic AI",
      langgraph: "LangGraph",
      agno: "Agno",
    })) {
      const item = results.find(
        (r) => r.mode === "omit_" + id && r.policy === policy,
      );
      const ref = results.find(
        (r) => r.mode === item.mode && r.policy === "random",
      );
      const card = node("div", "", el("projects"));
      node("b", title, card);
      node("strong", pct(item[metric]), card);
      node(
        "span",
        policies[policy][0] +
          " · " +
          (metric === "near" ? "within four" : "exact"),
        card,
      );
      node("small", "Random " + pct(ref[metric]), card);
    }
    el("mapnote").textContent =
      "Darker squares appear more often in the 20-question " +
      policies[policy][0].toLowerCase() +
      " suite. This map uses only splits where the question was available. Select any square to inspect the evidence.";
    el("map")
      .querySelectorAll("button")
      .forEach((b, i) => {
        const rate = pct(profiles[i][policy] / profiles[i].eligible);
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
      calls = await load("", 3584);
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
