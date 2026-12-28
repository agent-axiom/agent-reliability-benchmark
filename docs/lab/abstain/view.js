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
  const response = await fetch("experiment026" + s + ".jsonl");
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
    load("-results", 504),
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
  const show = (x) => (x == null ? "—" : pct(x));
  const names = {
    "gpt-6-luna": "GPT-6 Luna",
    "glm-5.3-flash": "GLM-5.3 Flash",
    "gpt-6.2-sol": "GPT-6.2 Sol",
    "glm-5.3": "GLM-5.3",
  };
  const pairs = results.filter(
    (r) =>
      r.mode === "full" &&
      r.rule === "pooled" &&
      r.policy === "hard" &&
      r.size === 20,
  );
  pairs.forEach((r, i) =>
    el("pair").add(new Option(names[r.left] + " vs " + names[r.right], i)),
  );
  let serial = 0,
    visible = false,
    pending;
  function fetchCalls() {
    if (!pending)
      pending = load("", 3584).catch((e) => {
        pending = null;
        throw e;
      });
    return pending;
  }
  async function replay() {
    const version = ++serial;
    if (!visible) return;
    const out = el("run");
    out.replaceChildren();
    if (!el("seed").checkValidity()) {
      out.textContent = "Enter a whole number from 0 to 4095.";
      return;
    }
    out.textContent = "Reading the published answers…";
    const seed = el("seed").valueAsNumber;
    const pair = pairs[el("pair").selectedIndex];

    try {
      const hash = async (id) => {
        const bytes = new TextEncoder().encode("024:" + seed + ":" + id);
        return Array.from(
          new Uint8Array(await crypto.subtle.digest("SHA-256", bytes)),
          (x) => x.toString(16).padStart(2, "0"),
        ).join("");
      };
      const [rows, blocks, shuffle] = await Promise.all([
        fetchCalls(),
        Promise.all(Array.from({ length: 32 }, (_, i) => hash(i + 1))),
        Promise.all(bank.map((c) => hash(c.id))),
      ]);
      if (version !== serial) return;
      calls = rows;
      el("trace").hidden = true;
      inspect();
      const ids = [],
        held = [];
      const rank = (i) => (policy === "hard" ? -profiles[i].errors : 0);
      const sortBy = (keys) => (i, j) =>
        keys[i] < keys[j] ? -1 : keys[i] > keys[j] ? 1 : 0;
      for (let project = 0; project < 4; project++) {
        const all = Array.from({ length: 8 }, (_, b) => project * 8 + b)
          .sort(sortBy(blocks))
          .flatMap((b) => [4 * b, 4 * b + 1, 4 * b + 2, 4 * b + 3]);
        held.push(...all.slice(24));
        ids.push(
          ...all
            .slice(0, 24)
            .sort(sortBy(shuffle))
            .sort((i, j) => rank(i) - rank(j))
            .slice(0, size / 4),
        );
      }
      const hits = (name, items, arm) => {
        const codes = new Set(items.map((i) => bank[i].id));
        return rows.filter(
          (x) =>
            x.model === name &&
            x.correct &&
            codes.has(x.case_id) &&
            (arm === "pooled" || arm === x.arm),
        ).length;
      };
      out.replaceChildren();
      const score = (items, arm) => [
        hits(pair.left, items, arm),
        hits(pair.right, items, arm),
      ];
      const [a, b] = score(held, "pooled");
      const lead = a === b ? "Tie" : names[a > b ? pair.left : pair.right];
      node(
        "p",
        names[pair.left] +
          " vs " +
          names[pair.right] +
          " · " +
          policies[policy][0] +
          " · " +
          size +
          " tests",
        out,
      );
      const table = node("div", "", out);
      table.className = "rounds";
      const margins = [];
      for (const order of ["r0", "r1", "r2", "r3"]) {
        const [x, y] = score(ids, order);
        margins.push(x - y);
        const status =
          a === b
            ? "No reference winner"
            : x === y
              ? "Tied pick"
              : (x - y) * (a - b) > 0
                ? "Correct"
                : "Reversed";
        const d = node("div", "", table);
        node("small", order === "pooled" ? "Pooled" : "Order +" + order[1], d);
        node("strong", x + " – " + y, d);
        node("b", status, d);
        d.className =
          a === b || x === y ? "" : status === "Correct" ? "good" : "miss";
      }
      node(
        "p",
        "Holdout · " + a + " – " + b + " out of 128 · " + lead,
        out,
      ).id = "reference";
      const picks = choose(margins, pair);
      const pick = picks[rule];
      node(
        "p",
        rules[rule][0] +
          " · " +
          (pick === 0
            ? "Defer"
            : names[pick > 0 ? pair.left : pair.right] +
              (a === b
                ? " · tied reference"
                : pick * (a - b) > 0
                  ? " · right pick"
                  : " · wrong pick")),
        out,
      ).id = "decision";
      const details = node("details", "", out);
      node("summary", "Inspect the selected and held-out questions", details);
      for (const [title, items] of [
        ["Selected", ids],
        ["Held out", held],
      ]) {
        node("h4", title, details);
        const wrap = node("div", "", details);
        wrap.className = "chips";
        for (const i of items) {
          node("button", bank[i].id, wrap).onclick = () => {
            index = i;
            inspect();
            el("caseinfo").scrollIntoView({ block: "start" });
          };
        }
      }
    } catch {
      if (version === serial)
        out.textContent =
          "Could not replay this split. Retry or download the calls below.";
    }
  }
  el("runButton").onclick = () => {
    visible = true;
    replay();
  };
  el("seed").oninput = () => replay();

  const rules = {
    pooled: [
      "Pooled",
      "Name the winner by total hits across all four orders. Defer on a tie.",
    ],
    three: [
      "3 of 4 orders",
      "Require the pooled winner to win at least three orders outright.",
    ],
    all: ["4 of 4 orders", "Require a strict win in every order."],
    gap4: [
      "Lead ≥ 4",
      "Require a lead of at least four hits across the four orders combined.",
    ],
    gap8: [
      "Lead ≥ 8",
      "Require a lead of at least eight hits across the four orders combined.",
    ],
    first: [
      "First order",
      "Compare only the first presentation of each question. Defer on a tie.",
    ],
    prior: [
      "025 leader",
      "Always choose the model that scored higher on this same bank in Experiment 025.",
    ],
  };
  const prior = ["gpt-6.2-sol", "gpt-6-luna", "glm-5.3-flash", "glm-5.3"];
  function choose(m, pair) {
    const net = m.reduce((x, y) => x + y, 0),
      sign = Math.sign(net);
    const wins = m.filter((x) => x * sign > 0).length;
    return {
      pooled: sign,
      three: wins >= 3 ? sign : 0,
      all: wins === 4 ? sign : 0,
      gap4: Math.abs(net) >= 4 ? sign : 0,
      gap8: Math.abs(net) >= 8 ? sign : 0,
      first: Math.sign(m[0]),
      prior: Math.sign(prior.indexOf(pair.right) - prior.indexOf(pair.left)),
    };
  }
  let rule = "three";
  function render(focus) {
    policy = el("policy").value;
    replay();
    const pair = pairs[el("pair").selectedIndex];
    const list = results.filter(
      (t) =>
        t.left === pair.left && t.right === pair.right && t.policy === policy,
    );
    const rows = list.filter((t) => t.mode === "full" && t.size === size);
    const r = rows.find((t) => t.rule === rule),
      base = rows.find((t) => t.rule === "pooled");
    el("sizes").replaceChildren();
    for (const n of [8, 16, 20, 32, 48]) {
      const b = button(el("sizes"), n, n === size, () => {
        size = n;
        render("sizes");
      });
      b.setAttribute("aria-label", n + " tests");
    }
    el("objective").textContent =
      r.decisive.toLocaleString("en-US") +
      " of 4,096 splits had a held-out winner. The bars below exclude " +
      r.held_ties +
      " tied holdouts.";
    el("bars").replaceChildren();
    for (const t of rows) {
      const b = button(el("bars"), "", t.rule === rule, () => {
        rule = t.rule;
        render("bars");
      });
      node("b", rules[t.rule][0], b);
      const bar = node("i", "", b);
      for (const k of ["correct", "deferred", "wrong"])
        node("em", "", bar).style.width = (t[k] / t.decisive) * 100 + "%";
      node("span", show(t.coverage), b);
      node("span", show(t.risk), b);
      b.title =
        t.correct +
        " right, " +
        t.deferred +
        " deferred, " +
        t.wrong +
        " wrong";
    }
    el("definition").textContent =
      rules[rule][1] +
      " " +
      r.calls_per_model +
      " new selection calls per model.";
    el("metrics").replaceChildren();
    for (const [label, v] of [
      ["Right picks", r.correct],
      ["Deferred", r.deferred],
      ["Wrong picks", r.wrong],
      ["Picks on tied holdouts", r.picks_on_ties],
    ]) {
      node(
        "strong",
        v.toLocaleString("en-US"),
        node("div", label, el("metrics")),
      );
    }
    const filter = ["three", "all", "gap4", "gap8"].includes(rule);
    el("comparison").textContent = filter
      ? "This rule withheld " +
        r.wrong_withheld +
        " wrong and " +
        r.correct_withheld +
        " right picks from pooling. " +
        (r.risk == null
          ? "No picks remain to estimate risk."
          : "Risk change " + points(r.risk_delta_pp) + ". ") +
        (r.target
          ? "It met the 5% risk and 50% coverage target with lower risk than pooling."
          : "It missed the combined target.")
      : "The pooled reference covers " +
        show(base.coverage) +
        " with " +
        show(base.risk) +
        " risk. Tied holdouts are reported separately.";
    const cost = () => {
      const penalty = el("penalty").valueAsNumber / 100;
      el("cost").textContent = penalty.toFixed(2);
      const loss = (t) => ((t.wrong + penalty * t.deferred) * 100) / t.decisive;
      const best = rows.reduce((a, b) => (loss(a) <= loss(b) ? a : b));
      el("projects").replaceChildren();
      for (const [label, n] of [
        [rules[rule][0], loss(r)],
        ["Pooled reference", loss(base)],
        ["Always defer", penalty * 100],
      ]) {
        const card = node("div", "", el("projects"));
        node("b", label, card);
        node("strong", n.toFixed(2), card);
        node("small", "units per 100 comparisons", card);
      }
      el("trade").textContent =
        "Lowest observed cost among the seven rules · " +
        rules[best.rule][0] +
        " at " +
        loss(best).toFixed(2) +
        " units per 100. This comparison uses hindsight.";
    };
    el("penalty").oninput = cost;
    cost();
    const v = list.find((t) => t.mode === "valid" && t.rule === rule);
    const full = list.find(
      (t) => t.mode === "full" && t.size === 20 && t.rule === rule,
    );
    el("valid").textContent =
      "For " +
      names[pair.left] +
      " versus " +
      names[pair.right] +
      " at 20 questions, " +
      rules[rule][0] +
      " has " +
      show(full.risk) +
      " risk. Dropping paired presentations with an invalid reply changes risk to " +
      show(v.risk) +
      " and coverage from " +
      show(full.coverage) +
      " to " +
      show(v.coverage) +
      ". This diagnostic also changes the reference scores.";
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
      calls = await fetchCalls();
      inspect();
      b.hidden = true;
    } catch {
      b.disabled = false;
      b.textContent = "Retry loading predictions";
    }
  };
  el("policy").onchange = el("pair").onchange = () => render();
  render();
}
start().catch(() => {
  el("error").textContent =
    "Unable to load the release. Retry or use the data links below.";
});
