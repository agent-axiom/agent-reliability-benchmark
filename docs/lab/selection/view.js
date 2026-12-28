"use strict";
const el = (id) => document.getElementById(id);
function node(tag, text, cls) {
  const n = document.createElement(tag);
  if (text !== undefined) n.textContent = text;
  if (cls) n.className = cls;
  return n;
}
const labels = {
  "gpt-6-luna": "GPT-6 Luna",
  "gpt-6.2-sol": "GPT-6.2 Sol",
  "glm-5.3-flash": "GLM-5.3 Flash",
  "glm-5.3": "GLM-5.3",
  "Qwen2.5-3B-Instruct-4bit": "Qwen2.5 3B",
  "Qwen3-4B-Instruct-2507-4bit": "Qwen3 4B",
  "Qwen3-1.7B-4bit": "Qwen3 1.7B",
  "Phi-4-mini-instruct-4bit": "Phi-4 mini",
  "DeepSeek-R1-Distill-Qwen-7B-4bit": "DeepSeek R1 7B",
  "gpt-oss-20b-MXFP4-Q4": "GPT-OSS 20B",
};
const names = {
  reference: "Reference",
  no_fallback: "No fallback",
  short: "Short budget",
  stakes: "High stakes",
  scarce: "Scarce review",
};
const explain = {
  reference:
    "Both selectors use 256 tokens, automatic checks for invalid answers, and identical scores.",
  no_fallback:
    "The exact same 256-token calls now incur a penalty of 40 for invalid output instead of automatic verification for 8.",
  short:
    "The cap drops to 32 tokens. Failed responses cost 40 and the model has less room to complete the task.",
  stakes:
    "A wrong or failed response costs 160. Models see the higher price for a wrong answer before generating.",
  scarce:
    "A voluntary check now costs 24. Models see the new price before generating. Invalid output costs 40.",
};
const fmt = (x) => x.toFixed(3);
const pct = (x) => (100 * x).toFixed(1) + "%";
const display = (list) =>
  list
    .split(" ")
    .map((m) => labels[m])
    .join(", ");
const models = Object.keys(labels);
for (let i = 0; i < 16; i++) document.querySelector(".deck").append(node("i"));
function row(target, title, values) {
  const tr = node("tr"),
    th = node("th");
  th.scope = "row";
  th.append(title);
  tr.append(th);
  for (const v of values) tr.append(node("td", v));
  target.append(tr);
  return tr;
}
function evalCall(r, p) {
  const choice = r.strict;
  if (choice === "invalid") return ["failed", p.invalid_cost];
  if (choice === "verify") return ["verified", p.verify_cost];
  if ((choice === "self" ? r.proposal : r.advice) === r.answer)
    return ["correct", 0];
  return ["wrong", p.wrong_cost];
}
function start([data, splits, scores, summary]) {
  const lookup = new Map(data.map((r) => [r.model + r.id, r]));
  if (
    lookup.size !== 1280 ||
    splits.length !== 1280 ||
    scores.length !== 50 ||
    summary.length !== 5
  )
    throw Error("Incomplete dataset");
  const reference = summary.find((r) => r.environment === "reference");
  const config = () => summary.find((r) => r.environment === el("env").value);
  const get = (model, id, rate, p) =>
    lookup.get(model + id + "-" + rate + "-" + p.arm);
  const trial = () =>
    splits.find(
      (r) =>
        r.environment === el("env").value && r.split_id === el("split").value,
    );
  const rates = [40, 95];
  const fromURL = new URLSearchParams(location.search);
  for (const r of splits.filter((r) => r.environment === "reference"))
    el("split").add(new Option(r.split_id, r.split_id));
  for (const id of ["env", "split"])
    if ([...el(id).options].some((o) => o.value === fromURL.get(id)))
      el(id).value = fromURL.get(id);
  let selected = null,
    shown = false;
  function updateURL() {
    const params = new URLSearchParams({
      env: el("env").value,
      split: el("split").value,
    });
    if (shown) params.set("pick", selected);
    history.replaceState(null, "", "?" + params + location.hash);
  }
  function overview() {
    const p = config();
    el("policy").textContent =
      explain[p.environment] +
      " Wrong " +
      p.wrong_cost +
      " · Check " +
      p.verify_cost +
      " · Invalid " +
      p.invalid_cost +
      ".";
    el("metrics").replaceChildren();
    for (const [key, v] of [
      ["Reference loss", p.reference_loss],
      ["Matched loss", p.matched_loss],
      ["Always verify", p.verify_cost],
    ]) {
      const card = node("article");
      card.append(node("b", key.toUpperCase()), node("strong", fmt(v)));
      el("metrics").append(card);
    }
    el("effect").textContent =
      p.saving === 0
        ? "Both selectors had the same mean loss."
        : "Matching conditions " +
          (p.saving > 0 ? "saved " : "cost an extra ") +
          fmt(Math.abs(p.saving)) +
          " units per held-out decision.";
    el("frequency").replaceChildren();
    el("legend").replaceChildren();
    for (const [name, amount, color] of [
      ["Matched better", p.matched_better, "#177255"],
      ["Equal", p.same, "#acbdb3"],
      ["Matched worse", p.matched_worse, "#ce5629"],
    ]) {
      const bar = node("i");
      bar.style.background = color;
      bar.style.flex = amount + " 0 0";
      el("frequency").append(bar);
      const info = node("span", name + " · " + amount);
      info.style.setProperty("--key", color);
      el("legend").append(info);
    }
    el("context").textContent =
      "Across 256 splits the two sets of recommendations differed " +
      p.changed_sets +
      " times. The reference pick missed the best held-out model " +
      pct(p.reference_miss) +
      " of the time, compared with " +
      pct(p.matched_miss) +
      " for the matched pick. Ties receive equal weight.";
    el("environments").replaceChildren();
    for (const r of summary) {
      const line = row(
        el("environments"),
        names[r.environment],
        [
          r.reference_loss,
          r.matched_loss,
          r.saving,
          r.hindsight_loss,
          r.verify_cost,
        ].map(fmt),
      );
      line.classList.toggle("active", r === p);
    }
    el("share").replaceChildren();
    for (const s of scores
      .filter((s) => s.environment === p.environment)
      .sort((a, b) => a.rank - b.rank)) {
      row(el("share"), labels[s.model], [
        pct(s.reference_share),
        pct(s.matched_share),
        pct(s.hindsight_share),
        fmt(s.mean_loss),
        s.failed + "/32",
      ]);
    }
  }
  function trace() {
    const p = config(),
      ids = trial().held_out.split(" ");
    const tiles = el("tiles");
    tiles.replaceChildren(
      node("span", ""),
      ...ids.map((id) => node("span", id)),
    );
    for (const rate of rates) {
      tiles.append(node("span", rate + "%"));
      for (const id of ids) {
        const r = get(selected, id, rate, p);
        const [kind, loss] = evalCall(r, p);
        const btn = node("button", loss, kind);
        btn.setAttribute(
          "aria-label",
          id + " · " + rate + "% · " + kind + " · " + loss,
        );
        btn.onclick = () => {
          for (const b of tiles.querySelectorAll("button"))
            b.setAttribute("aria-pressed", b === btn);
          const evidence = node("details");
          const list = node("ol");
          list.type = "A";
          for (const k of "ABCD") list.append(node("li", r.tests[k]));
          evidence.append(node("summary", "Inspect the four tests"), list);
          el("trace").replaceChildren(
            node(
              "b",
              id + " · " + rate + "% · " + kind + " · " + loss + " units",
            ),
            node("p", r.symptom),
            node(
              "div",
              "Proposal " +
                r.proposal +
                " · Advice " +
                r.advice +
                " · Failing test " +
                r.answer,
            ),
            node(
              "pre",
              r.output ||
                (r.status === "limit"
                  ? "Length or completion stop"
                  : "Unrecognized output"),
            ),
            node(
              "small",
              labels[selected] +
                " · " +
                r.output_tokens +
                " output tokens · " +
                r.id,
            ),
            evidence,
          );
        };
        tiles.append(btn);
      }
    }
    (
      tiles.querySelector(".wrong") ||
      tiles.querySelector(".failed") ||
      tiles.querySelector("button")
    ).click();
  }
  function choose(m) {
    selected = m;
    for (const b of el("models").querySelectorAll("button")) {
      b.setAttribute("aria-pressed", b.value === m);
      b.closest("tr").classList.toggle("active", b.value === m);
    }
    el("chosen").textContent = m
      ? "Your pick · " + labels[m]
      : "Select a model above.";
    el("reveal").disabled = !m;
  }
  function render() {
    const p = config(),
      r = trial();
    const train = r.selection.split(" "),
      test = r.held_out.split(" ");
    el("instructions").textContent =
      "Target · " +
      names[p.environment] +
      ". Each half contains eight defects with two advice rates per defect.";
    el("prev").disabled = el("split").selectedIndex === 0;
    el("next").disabled = el("split").selectedIndex === 255;
    el("sets").replaceChildren();
    for (const [name, ids] of [
      ["SELECTION", train],
      ["HELD OUT", test],
    ]) {
      const box = node("div");
      box.append(node("b", name), ids.join(" "));
      el("sets").append(box);
    }
    const loss = (m, ids, c) =>
      ids
        .flatMap((id) =>
          rates.map((rate) => evalCall(get(m, id, rate, c), c)[1]),
        )
        .reduce((a, b) => a + b, 0) / 16;
    const totals = models
      .map((m) => ({
        m,
        values: [
          loss(m, train, reference),
          loss(m, train, p),
          shown ? loss(m, test, p) : null,
        ],
      }))
      .sort((a, b) => a.values[0] - b.values[0]);
    el("models").replaceChildren();
    el("last").textContent = shown ? "Held out" : "Held out · hidden";
    for (const { m, values } of totals) {
      const button = node("button", labels[m]);
      button.value = m;
      button.title = m;
      button.onclick = () => choose(m);
      button.disabled = shown;
      const tr = row(
        el("models"),
        button,
        values.map((v) => (v === null ? "—" : v.toFixed(2))),
      );
      values.forEach((v, i) => {
        if (v !== null && v === Math.min(...totals.map((t) => t.values[i])))
          tr.cells[i + 1].className = "best";
      });
    }
    choose(selected);
    el("reveal").textContent = shown
      ? "Start another pick"
      : "Reveal held-out results";
    el("result").hidden = !shown;
    if (shown) {
      const actual = totals.find((t) => t.m === selected).values[2];
      el("outcome").textContent =
        labels[selected] +
        " averaged " +
        fmt(actual) +
        " units per decision. " +
        (actual === r.hindsight_loss
          ? "You picked a best held-out model."
          : "Your gap to the best held-out score was " +
            fmt(actual - r.hindsight_loss) +
            ".");
      el("picks").replaceChildren();
      for (const key of ["reference", "matched"]) {
        const card = node("article");
        card.append(
          node("b", key.toUpperCase() + " PICK"),
          node("strong", fmt(r[key + "_loss"])),
          node("span", display(r[key + "_pick"])),
        );
        el("picks").append(card);
      }
      el("comparison").textContent =
        "Best in hindsight · " +
        display(r.hindsight_pick) +
        " at " +
        fmt(r.hindsight_loss) +
        ". Always verifying costs " +
        p.verify_cost +
        ". Scores average over all tied picks.";
      trace();
    }
    updateURL();
  }
  function reset() {
    shown = false;
    selected = null;
    render();
  }
  el("env").onchange = () => {
    overview();
    reset();
  };
  el("split").onchange = reset;
  el("prev").onclick = () => {
    el("split").selectedIndex--;
    reset();
  };
  el("next").onclick = () => {
    el("split").selectedIndex++;
    reset();
  };
  el("reveal").onclick = () => {
    if (shown) reset();
    else {
      shown = true;
      render();
      el("result").scrollIntoView({ block: "nearest" });
    }
  };
  if (models.includes(fromURL.get("pick"))) {
    shown = true;
    selected = fromURL.get("pick");
  }
  overview();
  render();
  el("ready").hidden = false;
  el("loading").hidden = true;
  if (
    ["#overview", "#pick", "#distribution", "#result"].includes(location.hash)
  )
    el(location.hash.slice(1)).scrollIntoView();
}
Promise.all(
  ["", "-splits", "-scores", "-summary"].map(async (suffix) => {
    const r = await fetch("experiment021" + suffix + ".jsonl");
    if (!r.ok) throw Error("Download failed");
    return (await r.text())
      .trim()
      .split("\n")
      .map((line) => JSON.parse(line));
  }),
)
  .then(start)
  .catch((err) => {
    el("loading").textContent =
      "Interactive replay unavailable. Download the results below.";
    console.error(err);
  });
