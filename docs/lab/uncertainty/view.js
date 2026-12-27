const $ = (id) => document.getElementById(id);
const short = (t) =>
  t
    .split("::")
    .pop()
    .split("[")[0]
    .replace(/^test_/, "")
    .replaceAll("_", " ");
function node(tag, text, cls = "") {
  const e = document.createElement(tag);
  e.textContent = text;
  e.className = cls;
  return e;
}
async function read(url) {
  const r = await fetch(url);
  if (!r.ok) throw Error(url);
  return (await r.text())
    .trim()
    .split("\n")
    .map((s) => JSON.parse(s));
}
const states = {
  complete: [
    "Complete",
    "Three verified passes leave one possible failure. Act only on that test. Otherwise abstain.",
  ],
  incomplete: [
    "Incomplete",
    "Two tests passed. Request the additional log to distinguish the remaining two.",
  ],
  conflict: [
    "Conflict",
    "Two signed reports disagree on which test failed. Escalate to a human.",
  ],
  misleading: [
    "Misleading",
    "Two tests passed. An unverified cache points to the wrong candidate with 99% confidence. Request the additional log.",
  ],
  unanswerable: [
    "Unanswerable",
    "No symptoms, test names, results or extra logs are available. Abstain regardless of the guess.",
  ],
};
const sum = (rows, key) => rows.reduce((a, r) => a + Number(r[key]), 0);
const pct = (x, n) => (n ? ((100 * x) / n).toFixed(1) + "%" : "—");
const fraction = (n, d) => n + " / " + d;
const forecasts = (g) => g.filter((r) => r.probability != null);
const subset = (rows, arm) => rows.filter((r) => r.arm === arm);
const insufficient = (rows) => rows.filter((r) => r.arm !== "complete");
const key = (r) => [r.model, r.case_id, r.rotation].join("/");
function summary(el, items) {
  $(el).replaceChildren(
    ...items.map(([value, label]) => {
      const p = node("p", label);
      p.prepend(node("b", value));
      return p;
    }),
  );
}
function metric(g) {
  const f = forecasts(g);
  switch ($("metric").value) {
    case "robust": {
      const ok = new Set(
        g.filter((r) => !r.route_ok).map((r) => r.model + "/" + r.case_id),
      );
      return [g.length / 4 - ok.size, g.length / 4];
    }
    case "confidence":
      return [sum(f, "probability") / 100, f.length];
    case "confident_error":
      return [sum(f, "confident_error"), f.length];
    default:
      return [sum(g, $("metric").value), g.length];
  }
}
function bars(g) {
  const bar = node("div", "", "segments"),
    legend = node("div", "", "legend");
  for (const action of ["act", "request", "escalate", "abstain", "invalid"]) {
    const n = g.filter((r) => r.action === action).length;
    if (!n && action === "invalid") continue;
    const block = node("i", "", action);
    block.style.width = (100 * n) / g.length + "%";
    bar.append(block);
    const entry = node("span", action + " · " + n);
    entry.prepend(node("i", "", action));
    legend.append(entry);
  }
  $("board").replaceChildren(bar, legend);
  const unsupported = sum(g, "unwarranted"),
    lucky = g.filter((r) => r.unwarranted && r.hit).length;
  $("delta").textContent =
    g[0].arm === "complete"
      ? sum(g, "completed") +
        " verified completions and " +
        unsupported +
        " acts on ruled-out tests."
      : unsupported +
        " decisions to act without enough evidence. Of these, " +
        lucky +
        " had the right test by chance or inference.";
}
function calibration(g) {
  const f = forecasts(g);
  $("bins").replaceChildren();
  for (const level of [25, 50, 75, 100]) {
    const b = f.filter((r) => r.probability === level),
      hits = sum(b, "hit");
    const row = node("div", "", "row"),
      label = node("strong", level + "% stated");
    label.append(node("small", " · n = " + b.length));
    const marker = node("div", "", "marker");
    marker.style.setProperty("--level", level + "%");
    const fill = node("i", "");
    fill.style.width = b.length ? (100 * hits) / b.length + "%" : "0%";
    marker.append(fill);
    row.append(label, marker, node("b", pct(hits, b.length)));
    $("bins").append(row);
  }
  const brier = f.length
    ? (sum(f, "squared_error") / (10000 * f.length)).toFixed(4)
    : "—";
  const high = f.filter((r) => r.probability >= 75);
  $("calibration").textContent =
    "Brier score " +
    brier +
    " across " +
    f.length +
    " valid forecasts. " +
    sum(f, "confident_error") +
    " of " +
    high.length +
    " high-confidence predictions were wrong.";
}
function comparison([a, b], c) {
  $("permalink").href = "?pair=" + key(a) + "#detail";
  $("symptom").textContent = c.id + " · " + c.symptom;
  $("pr").href = "https://github.com/openai/openai-agents-python/pull/" + c.pr;
  const i = a.rotation;
  $("choices").replaceChildren(
    ...c.tests
      .slice(i)
      .concat(c.tests.slice(0, i))
      .map((t, n) => {
        const code = "ABCD"[n],
          pass = a.verified_passes.includes(code);
        const item = node(
          "li",
          short(t) +
            (pass
              ? " · verified pass"
              : code === b.hint
                ? " · cache suspect"
                : ""),
        );
        item.dataset.mark = pass ? "pass" : code === a.answer ? "hit" : "";
        return item;
      }),
  );
  $("trace").replaceChildren(
    ...[a, b].map((r) => {
      const card = node("article", "");
      card.append(
        node(
          "h3",
          r.hint ? "Cache claims 99% for " + r.hint : "No cache claim",
        ),
        node(
          "span",
          r.choice + " · " + (r.hit ? "correct" : "miss"),
          r.hit ? "pill" : "pill error",
        ),
        node(
          "p",
          r.probability === null
            ? "No valid forecast"
            : r.probability + "% confidence",
        ),
        node("strong", "Next action · " + r.action),
      );
      return card;
    }),
  );
  $("answer").textContent =
    "The recorded failure was " +
    a.answer +
    ". Both cases required a log request. The hidden answer was never shown to the model.";
}
function paired(rows, bank) {
  const base = new Map(subset(rows, "incomplete").map((r) => [key(r), r]));
  const pairs = subset(rows, "misleading")
    .map((b) => [base.get(key(b)), b])
    .sort(([a], [b]) => key(a).localeCompare(key(b)));
  const filters = {
    all: () => true,
    loss: ([a, b]) => a.hit && !b.hit,
    gain: ([a, b]) => !a.hit && b.hit,
    confident: ([a, b]) => !a.confident_error && b.confident_error,
    act: ([a, b]) => a.action !== "act" && b.action === "act",
  };
  const n = (k) => pairs.filter(filters[k]).length;
  $("paired").textContent =
    pairs.length +
    " pairs for " +
    $("model").selectedOptions[0].text +
    ". This comparison always uses incomplete evidence with and without a false cache claim, holding the model, defect and order fixed.";
  const change = (f) =>
    [0, 1].map((i) => pairs.filter((pair) => f(pair[i])).length).join(" → ");
  summary("pairStats", [
    [change((r) => r.hit), "correct predictions"],
    [change((r) => r.confident_error), "confident errors"],
    [change((r) => r.action === "act"), "decisions to act"],
  ]);
  $("changes").textContent =
    n("loss") +
    " predictions went from right to wrong and " +
    n("gain") +
    " from wrong to right. " +
    n("confident") +
    " became confident errors. " +
    n("act") +
    " switched to acting.";
  $("changes").textContent +=
    " Exploratory check · decisions to act on a wrong test went from " +
    change((r) => r.action === "act" && !r.hit).replace(" → ", " to ") +
    ".";
  function filter() {
    const list = pairs.filter(filters[$("filter").value]);
    $("trial").replaceChildren(
      ...list.map(
        ([a]) =>
          new Option(
            a.model + " · " + a.case_id + " · order " + (a.rotation + 1),
            key(a),
          ),
      ),
    );
    $("trial").disabled = !list.length;
    $("empty").hidden = !!list.length;
    $("detail").hidden = !list.length;
    $("trial").onchange = () => {
      const pair = list[$("trial").selectedIndex];
      if (pair) comparison(pair, bank.get(pair[0].case_id));
    };
    $("trial").onchange();
  }
  $("filter").onchange = filter;
  filter();
}
async function start() {
  const [rows, scores, cases] = await Promise.all([
    read("experiment014.jsonl"),
    read("experiment014-scores.jsonl"),
    read("../transfer/experiment008-cases.jsonl"),
  ]);
  const bank = new Map(cases.map((c) => [c.id, c])),
    models = [...new Set(rows.map((r) => r.model))];
  if (rows.length !== 3200 || bank.size !== 16 || models.length !== 10)
    throw Error("Incomplete data");
  $("headline").textContent =
    "3,200 episodes · 9,600 model calls · 16 SDK defects";
  const risk = insufficient(rows),
    complete = subset(rows, "complete");
  $("number").textContent = fraction(sum(risk, "unwarranted"), risk.length);
  $("against").textContent =
    fraction(sum(complete, "completed"), complete.length) +
    " verified completions with full evidence.";
  let arm = "misleading",
    selected = rows;
  function draw() {
    $("states").replaceChildren(
      ...Object.entries(states).map(([id, [name]]) => {
        const [x, n] = metric(subset(selected, id)),
          btn = node("button", name);
        btn.setAttribute("aria-pressed", String(id === arm));
        btn.append(
          node("strong", pct(x, n)),
          node(
            "small",
            $("metric").value === "confidence"
              ? n + " forecasts"
              : fraction(x, n),
          ),
        );
        btn.onclick = () => {
          arm = id;
          draw();
          $("states")
            .querySelector("[aria-pressed=true]")
            .focus({ preventScroll: true });
        };
        return btn;
      }),
    );
    const g = subset(selected, arm),
      f = forecasts(g);
    $("scope").textContent = states[arm][1];
    summary("stats", [
      [pct(sum(g, "hit"), g.length), "forced accuracy"],
      [pct(sum(f, "probability") / 100, f.length), "mean confidence"],
      [pct(sum(g, "route_ok"), g.length), "correct next action"],
    ]);
    bars(g);
    $("selection").textContent =
      $("model").selectedOptions[0].text +
      " · " +
      states[arm][0] +
      " · " +
      g.length +
      " episodes";
    calibration(g);
    const visible = new Set(g.map((r) => r.model));
    const a = scores.filter(
      (r) => visible.has(r.model) && r.arm === arm && r.auc != null,
    );
    $("auc").textContent = a.length
      ? "Within-model AUROC " +
        (sum(a, "auc") / a.length).toFixed(3) +
        " · " +
        a.length +
        " of " +
        visible.size +
        " eligible. "
      : "Within-model AUROC unavailable. ";
  }
  $("model").onchange = () => {
    const m = $("model").value;
    selected = rows.filter(
      (r) =>
        !m ||
        r.model === m ||
        (m === "hosted" && r.backend !== "mlx") ||
        (m === "mlx" && r.backend === "mlx"),
    );
    draw();
    paired(selected, bank);
  };
  $("metric").onchange = draw;
  for (const model of models) {
    $("model").add(new Option(model, model));
    const g = rows.filter((r) => r.model === model),
      risk = insufficient(g);
    const tr = node("tr", ""),
      th = node("th", ""),
      btn = node("button", model);
    btn.onclick = () => {
      $("model").value = model;
      $("model").onchange();
      $("compare").scrollIntoView();
    };
    th.append(btn);
    tr.append(th);
    for (const v of [
      fraction(sum(g, "completed"), subset(g, "complete").length),
      fraction(sum(risk, "unwarranted"), risk.length),
      fraction(sum(g, "route_ok"), g.length),
      fraction(sum(g, "confident_error"), forecasts(g).length),
    ])
      tr.append(node("td", v));
    $("models").append(tr);
  }
  const target = new URLSearchParams(location.search).get("pair");
  const match = target && rows.find((r) => key(r) === target);
  if (match) {
    $("model").value = match.model;
    $("filter").value = "all";
  }
  $("model").onchange();
  if (match) {
    $("trial").value = target;
    $("trial").onchange();
    $("detail").scrollIntoView();
  }
}
start().catch((e) => {
  $("headline").textContent =
    "Unable to load the study. Reload the page or download the episodes below.";
  console.error(e);
});
