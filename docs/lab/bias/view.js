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
  tilted: [
    "Tilted",
    "Oversample hard questions, then count every answer equally.",
  ],
  weighted: [
    "Weighted",
    "Use exactly the tilted sample. Give each difficulty tier a third of the total weight within each project.",
  ],
  balanced: [
    "Balanced",
    "Take similar numbers from each tier and give each tier equal total weight.",
  ],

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
  const response = await fetch("experiment027" + s + ".jsonl");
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
    load("-results", 150),
    load("-scores", 10),
    load("-profiles", 128),
  ]);
  let size = 20,
    policy = "weighted",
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
    (r) => r.mode === "full" && r.policy === "hard" && r.size === 20,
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
      const hash = async (id, tag = "024") => {
        const bytes = new TextEncoder().encode(tag + ":" + seed + ":" + id);
        return Array.from(
          new Uint8Array(await crypto.subtle.digest("SHA-256", bytes)),
          (x) => x.toString(16).padStart(2, "0"),
        ).join("");
      };
      const [rows, blocks, shuffle, draw] = await Promise.all([
        fetchCalls(),
        Promise.all(Array.from({ length: 32 }, (_, i) => hash(i + 1))),
        Promise.all(bank.map((c) => hash(c.id))),
        Promise.all(bank.map((c) => hash(c.id, "027"))),
      ]);
      if (version !== serial) return;
      calls = rows;
      el("trace").hidden = true;
      inspect();
      const ids = [],
        held = [];
      const eligible = [],
        tier = {},
        weight = {};
      const sortBy = (keys) => (i, j) =>
        keys[i] < keys[j] ? -1 : keys[i] > keys[j] ? 1 : 0;
      for (let project = 0; project < 4; project++) {
        const all = Array.from({ length: 8 }, (_, b) => project * 8 + b)
          .sort(sortBy(blocks))
          .flatMap((b) => [4 * b, 4 * b + 1, 4 * b + 2, 4 * b + 3]);
        held.push(...all.slice(24));
        const base = all.slice(0, 24).sort(sortBy(shuffle));
        eligible.push(...base);
        const ranked = [...base].sort(
          (i, j) => profiles[j].errors - profiles[i].errors,
        );
        ranked.forEach((i, k) => {
          tier[i] = Math.floor(k / 8);
          weight[i] = 1;
        });
        if (policy === "hard" || policy === "random") {
          ids.push(...(policy === "hard" ? ranked : base).slice(0, size / 4));
        } else {
          const q = quotas[size][policy === "balanced" ? 1 : 0];
          for (let j = 0; j < 3; j++) {
            const picked = ranked
              .slice(j * 8, j * 8 + 8)
              .sort(sortBy(draw))
              .slice(0, q[j]);
            ids.push(...picked);
            for (const i of picked)
              weight[i] =
                policy === "tilted" ? 1 : q[(j + 1) % 3] * q[(j + 2) % 3];
          }
        }
      }
      const hits = bank.map(() => 0);
      for (const x of rows)
        if (x.correct)
          hits[Number(x.case_id.slice(1)) - 1] +=
            x.model === pair.left ? 1 : x.model === pair.right ? -1 : 0;
      function margin(group, weighted = false) {
        let v = 0,
          total = 0;
        for (const i of group) {
          const w = weighted ? weight[i] : 1;
          v += hits[i] * w;
          total += w * 4;
        }
        return (100 * v) / total;
      }
      out.replaceChildren();
      node(
        "p",
        names[pair.left] +
          " minus " +
          names[pair.right] +
          " · " +
          policies[policy][0] +
          " · " +
          size +
          " questions",
        out,
      );
      const table = node("div", "", out);
      table.className = "rounds";
      for (const [label, value] of [
        ["Raw sample", margin(ids)],
        ["Selected plan", margin(ids, true)],
        ["Pool of 96", margin(eligible)],
        ["Holdout of 32", margin(held)],
      ]) {
        const d = node("div", "", table);
        node("small", label, d);
        node("strong", points(value), d);
        node(
          "b",
          value === 0 ? "Tie" : names[value > 0 ? pair.left : pair.right],
          d,
        );
      }
      const pick = margin(ids, true),
        ref = margin(held);
      node(
        "p",
        !ref
          ? "The holdout was tied."
          : !pick
            ? "The short test was tied."
            : pick * ref > 0
              ? "The short test picked the held-out winner."
              : "The winner changed on the held-out questions.",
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

  const quotas = {
    16: [
      [2, 1, 1],
      [2, 1, 1],
    ],
    20: [
      [3, 1, 1],
      [2, 2, 1],
    ],
    32: [
      [5, 2, 1],
      [3, 3, 2],
    ],
    48: [
      [7, 3, 2],
      [4, 4, 4],
    ],
  };
  function render(focus) {
    replay();
    const pair = pairs[el("pair").selectedIndex],
      metric = el("metric").value;
    const list = results.filter(
      (r) => r.left === pair.left && r.right === pair.right,
    );
    const rows = list.filter((r) => r.mode === "full" && r.size === size);
    const selected = rows.find((t) => t.policy === policy);
    const a = rows.find((t) => t.policy === "tilted"),
      b = rows.find((t) => t.policy === "weighted");
    el("sizes").replaceChildren();
    for (const n of [16, 20, 32, 48]) {
      const btn = button(el("sizes"), n, n === size, () => {
        size = n;
        render("sizes");
      });
      btn.setAttribute("aria-label", n + " tests");
    }
    const signed = metric === "bias_pp",
      rate = metric === "accuracy";
    const formatValue = (x) =>
      rate ? show(x) : signed ? points(x) : x.toFixed(2) + " pp";
    const limit = rate
      ? 1
      : Math.max(0.01, ...rows.map((t) => Math.abs(t[metric])));
    el("objective").textContent = signed
      ? "Zero is unbiased. Negative values favor " +
        names[pair.right] +
        " and positive values favor " +
        names[pair.left] +
        " relative to the pool."
      : rate
        ? "Higher is better. A tied pick earns half credit. Held-out ties are excluded."
        : "Smaller is better. Values are in percentage points.";
    el("bars").replaceChildren();
    for (const t of rows) {
      const btn = button(el("bars"), "", t.policy === policy, () => {
        policy = t.policy;
        render("bars");
      });
      node("b", policies[t.policy][0], btn);
      const track = node("i", "", btn);
      track.classList.toggle("signed", signed);
      const bar = node("em", "", track);
      const w = ((signed ? 50 : 100) * Math.abs(t[metric])) / limit;
      bar.style.width = w + "%";
      bar.style.left = (signed ? 50 - (t[metric] < 0 ? w : 0) : 0) + "%";
      if (t[metric] < 0) bar.style.background = "#c15c31";
      node("span", formatValue(t[metric]), btn);
    }
    el("definition").textContent =
      policies[policy][1] + " " + size * 4 + " calls per candidate.";
    el("metrics").replaceChildren();
    for (const [label, value] of [
      ["Estimated gap", points(selected.estimate_pp)],
      ["Pool gap", points(selected.pool_pp)],
      ["Absolute error", selected.mae_pp.toFixed(2) + " pp"],
      ["Winner score", show(selected.accuracy)],
    ]) {
      node("strong", value, node("div", label, el("metrics")));
    }
    el("comparison").textContent =
      "Across " +
      selected.decisive.toLocaleString("en-US") +
      " splits with a held-out winner, this plan made " +
      selected.correct.toLocaleString("en-US") +
      " correct picks, " +
      selected.wrong.toLocaleString("en-US") +
      " wrong picks and " +
      selected.tied.toLocaleString("en-US") +
      " tied picks. The other " +
      selected.held_ties +
      " holdouts were tied.";
    const q = quotas[size][0],
      alt = quotas[size][1];
    el("tiers").textContent =
      "Six local models rank each project’s 24 eligible tasks by mistakes. Each difficulty tier contains eight tasks. Per project, Tilted and Weighted draw " +
      q.join(" / ") +
      " from the three tiers. Balanced draws " +
      alt.join(" / ") +
      ".";
    el("allocation").replaceChildren();
    for (const [label, values] of [
      ["Tilted", q],
      ["Weighted", [1, 1, 1]],
    ]) {
      const line = node("div", "", el("allocation"));
      node("b", label, line);
      const track = node("div", "", line);
      values.forEach((x) => {
        const part = node(
          "span",
          Math.round((x * 1000) / values.reduce((a, b) => a + b)) / 10 + "%",
          track,
        );
        part.style.flexGrow = x;
      });
    }
    el("paired").textContent =
      "Weighting the same answers changed bias from " +
      points(a.bias_pp) +
      " to " +
      points(b.bias_pp) +
      ". It moved closer to the pool on " +
      b.closer.toLocaleString("en-US") +
      " splits and farther away on " +
      b.farther.toLocaleString("en-US") +
      ". " +
      (4096 - b.closer - b.farther).toLocaleString("en-US") +
      " were unchanged in absolute error.";
    const valid = (p) =>
      list.find((t) => t.policy === policy && t.mode === p && t.size === 20);
    el("valid").textContent =
      "At 20 questions, " +
      policies[policy][0] +
      " has a winner score of " +
      show(valid("full").accuracy) +
      ". Dropping both answers whenever either is invalid gives " +
      show(valid("valid").accuracy) +
      ". This diagnostic can change the reference winner.";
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
  el("metric").onchange = el("pair").onchange = () => render();
  render();
}
start().catch(() => {
  el("error").textContent =
    "Unable to load the release. Retry or use the data links below.";
});
