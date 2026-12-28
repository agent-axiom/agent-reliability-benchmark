"use strict";
const el = (id) => document.getElementById(id);
const pct = new Intl.NumberFormat("en-US", {
  style: "percent",
  maximumFractionDigits: 2,
  minimumFractionDigits: 2,
  roundingMode: "halfEven",
}).format;
const points = (v) =>
  (v > 0 ? "+" : "") +
  v.toFixed(v !== 0 && Math.abs(v) < 0.005 ? 4 : 2) +
  " pp";
const policies = {
  prior: ["Prior", "Choose the historical leader from Experiment 027."],
  cheap: [
    "Cheapest",
    "Choose the candidate with the lowest historical API bill.",
  ],
  random: ["Random", "Use a uniform sample from each project."],
  weighted: [
    "Weighted",
    "Sample by pilot difficulty, then give each tier equal weight.",
  ],
  blend: [
    "Blend",
    "Add the historical scores to Weighted with the weight of 20 questions.",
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
  const response = await fetch("experiment028" + s + ".jsonl");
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
    load("-results", 140),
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
  const pairs = results.filter((r) => r.policy === "prior" && r.size === 20);
  pairs.forEach((r, i) =>
    el("pair").add(
      new Option(
        i === 0
          ? "All four hosted models"
          : r.candidates.map((x) => names[x]).join(" vs "),
        i,
      ),
    ),
  );
  const info = Object.fromEntries(scores.map((x) => [x.model, x]));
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
        Promise.all(bank.map((c) => hash("C" + c.id.slice(1)))),
        Promise.all(bank.map((c) => hash("C" + c.id.slice(1), "027"))),
      ]);
      if (version !== serial) return;
      calls = rows;
      el("trace").hidden = true;
      inspect();
      const ids = [],
        held = [];
      const weight = {};
      const sortBy = (keys) => (i, j) =>
        keys[i] < keys[j] ? -1 : keys[i] > keys[j] ? 1 : 0;
      for (let project = 0; project < 4; project++) {
        const all = Array.from({ length: 8 }, (_, b) => project * 8 + b)
          .sort(sortBy(blocks))
          .flatMap((b) => [4 * b, 4 * b + 1, 4 * b + 2, 4 * b + 3]);
        held.push(...all.slice(24));
        const base = all.slice(0, 24).sort(sortBy(shuffle));
        if (policy === "cheap" || policy === "prior") continue;
        const ranked = [...base].sort(
          (i, j) => profiles[j].errors - profiles[i].errors,
        );
        if (policy === "random") {
          ids.push(...base.slice(0, size / 4));
          for (const i of base) weight[i] = 1;
        } else {
          const q = quotas[size];
          for (let j = 0; j < 3; j++) {
            const picked = ranked
              .slice(j * 8, j * 8 + 8)
              .sort(sortBy(draw))
              .slice(0, q[j]);
            ids.push(...picked);
            for (const i of picked) weight[i] = q[(j + 1) % 3] * q[(j + 2) % 3];
          }
        }
      }
      const candidates = pair.candidates;
      const total = ids.reduce((a, i) => a + weight[i], 0);
      const report = candidates.map((m) => {
        const hits = bank.map(() => 0);
        for (const r of rows)
          if (r.model === m && r.correct)
            hits[Number(r.case_id.slice(1)) - 1]++;
        const right = ids.reduce((v, i) => v + weight[i] * hits[i], 0);
        const prior = info[m].prior_hits;
        const numerator = {
          prior,
          cheap: 0,
          random: right,
          weighted: right,
          blend: size * right * 512 + 20 * prior * 4 * total,
        }[policy];
        const denom = {
          prior: 512,
          cheap: 1,
          random: 4 * total,
          weighted: 4 * total,
          blend: (size + 20) * 512 * 4 * total,
        }[policy];
        return {
          m,
          numerator,
          rate: numerator / denom,
          cost: info[m].prior_api_units,
          actual: held.reduce((a, i) => a + hits[i], 0) / 128,
        };
      });
      const picked = [...report].sort(
        (a, b) => b.numerator - a.numerator || a.cost - b.cost,
      )[0];
      const table = node("div", "", out);
      table.className = "rounds";
      for (const t of report) {
        const card = node("div", "", table);
        node("b", names[t.m], card);
        node(
          "small",
          policy === "cheap"
            ? "027 cost $" + (t.cost / 1e8).toFixed(4)
            : "Estimate " + pct(t.rate),
          card,
        );
        node("strong", pct(t.actual), card);
        node("small", t === picked ? "Held out · selected" : "Held out", card);
        if (t === picked) card.className = "chosen";
      }
      const ref = report.find((t) => t.m === pair.prior_pick);
      const msg = node(
        "p",
        names[picked.m] +
          " selected · " +
          points(100 * (picked.actual - ref.actual)) +
          " vs Prior · " +
          (
            100 *
            (Math.max(...report.map((x) => x.actual)) - picked.actual)
          ).toFixed(2) +
          " pp regret",
        out,
      );
      msg.id = "reference";
      msg.dataset.pick = picked.m;
      msg.dataset.seed = seed;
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

  const quotas = { 16: [2, 1, 1], 20: [3, 1, 1], 32: [5, 2, 1], 48: [7, 3, 2] };
  function render(focus) {
    replay();
    const pair = pairs[el("pair").selectedIndex],
      metric = el("metric").value;
    const rows = results.filter(
      (r) => r.size === size && r.candidates.join() === pair.candidates.join(),
    );
    const selected = rows.find((r) => r.policy === policy);
    el("prior").textContent =
      "Based on 027, you would pick " +
      names[pair.prior_pick] +
      " (" +
      pct(info[pair.prior_pick].prior_hits / 512) +
      "). See how much accuracy you gain or lose on 32 held-out questions by choosing again.";
    el("sizes").replaceChildren();
    for (const n of [16, 20, 32, 48]) {
      const btn = button(el("sizes"), n, n === size, () => {
        size = n;
        render("sizes");
      });
      btn.setAttribute("aria-label", n + " tests");
    }
    const signed = metric === "gain_pp",
      rate = ["accuracy", "best_rate"].includes(metric);
    const formatValue = (x) =>
      rate
        ? show(x)
        : signed
          ? points(x)
          : metric === "cost_usd"
            ? "$" + x.toFixed(4)
            : x.toFixed(2) + " pp";
    const limit = rate
      ? 1
      : Math.max(0.0001, ...rows.map((t) => Math.abs(t[metric])));
    el("objective").textContent = {
      gain_pp:
        "Right of zero beats the historical pick. Left of zero loses accuracy. Values are percentage points.",
      regret_pp: "Lower is better. Zero means a best candidate on every split.",
      accuracy:
        "Average accuracy of the chosen model on the held-out questions.",
      best_rate:
        "How often the choice was best or tied for best on the holdout.",
      cost_usd:
        "Mean incremental hosted cost per short test, summed over the candidates.",
    }[metric];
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
      policies[policy][1] +
      " " +
      selected.hosted_calls +
      " hosted calls per decision.";
    el("metrics").replaceChildren();
    for (const [label, value] of [
      ["Gain vs Prior", points(selected.gain_pp)],
      ["Mean regret", selected.regret_pp.toFixed(2) + " pp"],
      ["Best pick", pct(selected.best_rate)],
      ["API cost", "$" + selected.cost_usd.toFixed(4)],
    ])
      node("strong", value, node("div", label, el("metrics")));
    const changed = selected.better + selected.worse + selected.flat;
    el("comparison").textContent =
      policies[policy][0] +
      " chose a different model on " +
      changed.toLocaleString("en-US") +
      " of 4,096 splits.";
    const strip = el("switches");
    strip.replaceChildren();
    for (const [n, label, color] of [
      [selected.better, "Better", "#176753"],
      [selected.flat, "Equal", "#53677e"],
      [selected.worse, "Worse", "#ac4b27"],
    ]) {
      const part = node("div", label + " · " + n, strip);
      part.style.borderTop = "5px solid " + color;
      const line = node("div", "", part);
      line.style.background = color;
      line.style.width = (changed ? (100 * n) / changed : 0) + "%";
    }
    el("projects").replaceChildren();
    pair.candidates.forEach((m, i) => {
      const card = node("div", names[m], el("projects"));
      node("strong", pct(selected.picks[i] / 4096) + " picked", card);
      node("small", "027 accuracy " + pct(info[m].prior_hits / 512), card);
      node("small", "028 accuracy " + pct(info[m].hits / 512), card);
    });
    el("explain").textContent =
      "Pick frequencies use the selected strategy. The 028 scores here describe the full new bank and are never used for selection.";
    const examples = el("examples");
    examples.replaceChildren();
    for (const [label, key] of [
      ["Improved", "first_better"],
      ["Hurt", "first_worse"],
    ]) {
      const seed = selected[key];
      if (seed != null)
        node("button", label + " · seed " + seed, examples).onclick = () => {
          el("seed").value = seed;
          visible = true;
          replay();
        };
    }
    el("mapnote").textContent = !selected.hosted_calls
      ? "Static choices use no new questions. Select any square to see the prompt and evidence."
      : "Darker squares appear more often in the 20-question " +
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
