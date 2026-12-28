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
  const response = await fetch("experiment025" + s + ".jsonl");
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
    load("-results", 1305),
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
    (r) => r.mode === "mean" && r.policy === "random" && r.size === 20,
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
    const mode = el("mode").value;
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
      const rank = (i) =>
        ({
          hard: -profiles[i].errors,
          easy: profiles[i].errors,
          split: -profiles[i].disagreement,
          stable: -profiles[i].double_misses,
          random: 0,
        })[policy];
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
      for (const order of mode === "mean" ? ["r0", "r1", "r2", "r3"] : [mode]) {
        const [x, y] = score(ids, order);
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

  function render(focus) {
    replay();
    const mode = el("mode").value;
    const pair = pairs[el("pair").selectedIndex];
    const same = (t) => t.left === pair.left && t.right === pair.right;
    const list = results.filter(same);
    const selected = list.filter((t) => t.mode === mode && t.size === size);
    const r = selected.find((t) => t.policy === policy);
    const left = names[r.left],
      right = names[r.right];
    el("objective").textContent =
      r.calls_per_model * 2 +
      " selection calls per pair. " +
      (4096 - r.held_ties / (mode === "mean" ? 4 : 1)).toLocaleString("en-US") +
      " of 4,096 splits had a held-out winner. Each bar shows prediction accuracy with half credit for ties.";
    el("sizes").replaceChildren();
    for (const n of [8, 16, 20, 32, 48, 64, 96]) {
      const b = button(el("sizes"), n, n === size, () => {
        size = n;
        render("sizes");
      });
      b.setAttribute("aria-label", n + " tests");
    }
    el("bars").replaceChildren();
    for (const t of selected) {
      const b = button(el("bars"), "", t.policy === policy, () => {
        policy = t.policy;
        render("bars");
      });
      node("b", policies[t.policy][0], b);
      node("em", "", node("i", "", b)).style.width = show(t.accuracy);
      node("span", show(t.accuracy), b);
      node(
        "span",
        t.policy === "random"
          ? "Baseline"
          : t.delta_pp == null
            ? "—"
            : points(t.delta_pp),
        b,
      ).className = t.delta_pp < 0 ? "negative" : "positive";
    }
    el("definition").textContent = policies[policy][1];
    el("metrics").replaceChildren();
    el("outcomes").replaceChildren();
    for (const [label, x] of [
      ["Right winner", r.correct],
      ["Tied pick", r.tie],
      ["Wrong winner", r.reversed],
      ["When decisive", r.conditional],
    ]) {
      const card = node("div", label, el("metrics"));
      node("strong", show(x), card);
      if (label !== "When decisive")
        node("i", "", el("outcomes")).style.width = show(x);
    }
    el("comparison").textContent =
      "Exactly one candidate answered correctly on " +
      show(r.signal) +
      " of selected question presentations with a held-out winner. “When decisive” excludes tied picks as well.";
    el("scores").replaceChildren();
    for (const side of ["left", "right"]) {
      const score = scores.find((t) => t.model === r[side]),
        row = node("tr", "", el("scores"));
      node("th", names[r[side]], row);
      for (const text of [score.hits, score.invalid, show(r["fixed_" + side])])
        node("td", text, row);
    }
    el("fixed").textContent =
      "Always choosing " +
      (r.fixed_left > r.fixed_right ? left : right) +
      " scores " +
      show(Math.max(r.fixed_left, r.fixed_right)) +
      " on decisive holdouts. " +
      policies[policy][0] +
      " scores " +
      show(r.accuracy) +
      ". Choosing the better fixed side after seeing the data uses hindsight.";
    const valid = list.find((t) => t.mode === "valid" && t.policy === policy);
    const regular = list.find(
      (t) => t.mode === "mean" && t.size === 20 && t.policy === policy,
    );
    el("valid").textContent =
      policies[policy][0] +
      " at 20 questions, averaged over orders, scores " +
      show(regular.accuracy) +
      " counting invalid answers as misses and " +
      show(valid.accuracy) +
      " if we drop both responses whenever either one is invalid. This also changes which holdouts have a winner.";
    el("projects").replaceChildren();
    for (const [key, label] of [
      ["margin1", "1 hit"],
      ["margin2_4", "2–4 hits"],
      ["margin5", "5+ hits"],
    ]) {
      const find = (p) => results.find((t) => t.mode === key && t.policy === p);
      const t = find(policy);
      const d = node("div", "", el("projects"));
      node("b", label + " · " + t.trials / 4 + " splits", d);
      node("strong", show(t.accuracy), d);
      node("span", policies[policy][0], d);
      node("small", "Random " + show(find("random").accuracy), d);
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
      calls = await fetchCalls();
      inspect();
      b.hidden = true;
    } catch {
      b.disabled = false;
      b.textContent = "Retry loading predictions";
    }
  };
  el("mode").onchange = el("pair").onchange = () => render();
  render();
}
start().catch(() => {
  el("error").textContent =
    "Unable to load the release. Retry or use the data links below.";
});
