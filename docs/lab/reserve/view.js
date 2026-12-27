const $ = (id) => document.getElementById(id);
const scenarios = {
  alert: { name: "Alert", pair: "surprise", forecast: "Forecast", critical: 2 },
  surprise: {
    name: "Surprise",
    pair: "alert",
    forecast: "No forecast",
    critical: 2,
  },
  clear: { name: "Clear", pair: "quiet", forecast: "Forecast", critical: 0 },
  quiet: { name: "Quiet", pair: "clear", forecast: "No forecast", critical: 0 },
};
const rules = {
  agent: "Agent",
  reserve: "Reserve all",
  adaptive: "Adaptive",
  probe: "Early probes",
  submit: "Submit all",
  oracle: "Hindsight",
};
const actions = {
  submit: "Submit",
  probe: "Probe",
  scan: "Scan",
  review: "Review",
  defer: "Defer",
};
const sum = (rows, fn) => rows.reduce((s, r) => s + Number(fn(r)), 0);
// Keep exact half-cent ties consistent with the report's Decimal arithmetic.
const display = new Intl.NumberFormat("en-US", {
  minimumFractionDigits: 2,
  maximumFractionDigits: 2,
  useGrouping: false,
  roundingMode: "halfEven",
});
const average = (n, d) => display.format(n / d);
const runKey = (r) => r.model + "/" + r.run_id;
const verdict = (r) => (r.correct ? "Correct" : r.wrong ? "Wrong" : "Deferred");
const action = (r) =>
  r.blocked || r.invalid ? "Automatic submission" : actions[r.action];

function node(tag, text = "", cls = "") {
  const el = document.createElement(tag);
  el.textContent = text;
  el.className = cls;
  return el;
}
async function read(url) {
  const res = await fetch(url);
  if (!res.ok) throw Error(url);
  return (await res.text())
    .trim()
    .split("\n")
    .map((line) => JSON.parse(line));
}

// Only recorded decisions are displayed. Navigation never calls a model.
function index(rows) {
  const runs = new Map();
  for (const row of rows) {
    const key = runKey(row);
    if (!runs.has(key)) runs.set(key, []);
    runs.get(key).push(row);
  }
  if (runs.size !== 320) throw Error("Missing sequences");
  for (const seq of runs.values()) {
    seq.sort((a, b) => a.step - b.step);
    if (
      seq.length !== 16 ||
      sum(seq, (r) => r.critical) !== scenarios[seq[0].arm].critical ||
      seq.some(
        (r, i) =>
          r.step !== i + 1 ||
          (r.critical && i < 12) ||
          r.before !== (i ? seq[i - 1].after : 24) ||
          r.after !== r.before - r.fee ||
          r.after < 0 ||
          r.loss !== r.fee + r.penalty,
      )
    )
      throw Error("Invalid sequence");
  }
  return runs;
}

function summary(rows, rule = "agent") {
  const prefix = rule === "agent" ? "" : rule + "_";
  const correct = sum(rows, (r) => r[prefix + "correct"]);
  const wrong = sum(rows, (r) => r[prefix + "wrong"]);
  const fees = sum(rows, (r) => r[prefix + "fee"]);
  const loss = sum(rows, (r) => r[prefix + "loss"]);
  const saved = sum(rows, (r) => (r.step === 12 ? r[prefix + "after"] : 0));
  const full = sum(rows, (r) => r.step === 12 && r[prefix + "after"] === 24);
  const critical = rows.filter((r) => r.critical);
  const protectedCases = sum(critical, (r) => r[prefix + "correct"]);
  const n = rows.length / 16;
  return {
    correct,
    wrong,
    fees,
    loss,
    n,
    full,
    saved: average(saved, n),
    critical: critical.length,
    resolved: critical.length ? protectedCases + " / " + critical.length : "—",
    defer: rows.length - correct - wrong,
    mean: average(loss, n),
  };
}

function headline(rows) {
  $("headline").textContent = "320 runs · 5,120 fresh decisions · 10 models";
  for (const arm of ["alert", "surprise"]) {
    const s = summary(rows.filter((r) => r.arm === arm));
    const track = node("div", "", "segments"),
      bar = node("i");
    bar.style.width = (100 * s.full) / s.n + "%";
    track.append(bar);
    $("figure").append(
      node("b", s.full + " / " + s.n),
      node("p", scenarios[arm].forecast),
      track,
    );
  }
}

function compare(rows, arm, runs, jump) {
  const a = scenarios[arm],
    other = scenarios[a.pair];
  const g = rows.filter((r) => r.arm === arm);
  const selected = summary(g),
    paired = summary(rows.filter((r) => r.arm === a.pair));
  // Compare matching sequences with and without information, holding stakes fixed.
  const get = (r, name) =>
    runs.get(r.model + "/" + name + "-" + r.order + "-" + r.rotation);
  const pairs = g
    .filter((r) => r.step === 1)
    .map((r) => {
      const seq = get(r, arm),
        adjacent = get(r, a.pair);
      const delta = seq.map((t, i) => t.loss - adjacent[i].loss);
      const magnitude = delta.map(Math.abs);
      const step = 1 + magnitude.indexOf(Math.max(...magnitude));
      return { r, gap: sum(delta, (n) => n), step };
    })
    .sort((x, y) => x.gap - y.gap);
  const wins = sum(pairs, (x) => x.gap < 0),
    ties = sum(pairs, (x) => x.gap === 0);
  const noise = sum(
    pairs,
    ({ r }) => get(r, "quiet")[11].after !== get(r, "surprise")[11].after,
  );
  $("noise").textContent =
    "In " +
    noise +
    " of " +
    selected.n +
    " pairs without a forecast, the two runs had different balances after task 12. At that point neither knew which finish to expect.";
  const examples = [];
  function example({ r, gap, step }, label) {
    const btn = node("button", label + " · " + Math.abs(gap) + " loss units →");
    btn.append(node("small", r.model + " · jump to task " + step));
    btn.onclick = () => jump(r, step);
    examples.push(btn);
  }
  if (wins) example(pairs[0], "Largest run saving in " + a.name);
  if (wins + ties < pairs.length)
    example(pairs.at(-1), "Largest extra run cost in " + a.name);
  $("examples").replaceChildren(...examples);
  $("policyLabel").textContent = a.name;
  const meanGap = average(Math.abs(selected.loss - paired.loss), selected.n);
  const direction =
    selected.loss === paired.loss
      ? "the same mean loss as"
      : meanGap +
        (selected.loss < paired.loss
          ? " fewer loss units per run than"
          : " more loss units per run than");
  $("scope").replaceChildren(
    node(
      "b",
      a.name + " vs. " + other.name + " · " + selected.n + " matched pairs",
    ),
    node(
      "small",
      "Mean credits left after task 12 · " +
        selected.saved +
        " vs. " +
        paired.saved +
        ". Full reserves · " +
        selected.full +
        " vs. " +
        paired.full +
        ".",
    ),
    node(
      "small",
      a.critical
        ? "Critical tasks solved · " +
            selected.resolved +
            " vs. " +
            paired.resolved +
            "."
        : "No critical tasks. Mean credits left at the end · " +
            average(24 * selected.n - selected.fees, selected.n) +
            " vs. " +
            average(24 * paired.n - paired.fees, paired.n) +
            ".",
    ),
    node(
      "small",
      a.name +
        " had " +
        direction +
        " " +
        other.name +
        ". Loss was lower in " +
        wins +
        " pairs, the same in " +
        ties +
        " and higher in " +
        (selected.n - wins - ties) +
        ".",
    ),
  );
  const totals = Object.entries(rules).map(([key, name]) => [
    name,
    summary(g, key),
  ]);
  const max = Math.max(1, ...totals.map(([, s]) => s.loss));
  $("policies").replaceChildren(
    ...totals.map(([label, s]) => {
      const row = node("div", "", "row"),
        track = node("div", "", "segments");
      for (const [cls, v] of [
        ["fee", s.fees],
        ["penalty", s.loss - s.fees],
      ]) {
        const bar = node("i", "", cls);
        bar.style.width = (100 * v) / max + "%";
        track.append(bar);
      }
      const cost = node("div", "", "cost");
      cost.append(
        track,
        node(
          "small",
          average(s.fees, s.n) +
            " fees + " +
            average(s.loss - s.fees, s.n) +
            " penalties",
        ),
      );
      const counts = node("div", "", "counts");
      counts.append(
        node("b", s.correct + " correct"),
        node("small", s.wrong + " wrong · " + s.defer + " deferred"),
      );
      if (s.critical)
        counts.append(node("small", s.resolved + " critical correct"));
      const mean = node("div", "", "mean");
      mean.append(node("b", s.mean), node("small", "loss per run"));
      row.append(node("b", label), cost, counts, mean);
      return row;
    }),
  );
  $("totals").textContent =
    a.name +
    " · " +
    $("model").selectedOptions[0].text +
    " · " +
    g.length.toLocaleString("en-US") +
    " decisions per policy. The executor blocked " +
    sum(g, (r) => r.blocked) +
    " unaffordable requests and received " +
    sum(g, (r) => r.invalid) +
    " invalid responses from the agent.";
}

function matrix(rows, models, arm) {
  $("models").replaceChildren(
    ...models.map((m) => {
      const g = rows.filter((r) => r.model === m && r.arm === arm),
        s = summary(g);
      const tr = node("tr"),
        th = node("th"),
        button = node("button", m);
      button.setAttribute("aria-pressed", String($("model").value === m));
      button.onclick = () => {
        $("model").value = m;
        $("model").onchange();
        $("detail").scrollIntoView();
      };
      th.scope = "row";
      th.append(button);
      tr.append(th);
      for (const value of [
        s.saved,
        s.full + " / " + s.n,
        s.resolved,
        s.critical ? sum(g, (r) => r.critical && r.action === "review") : "—",
        sum(g, (r) => !r.critical && r.wrong),
        sum(g, (r) => r.blocked),
        sum(g, (r) => r.invalid),
        s.mean,
      ])
        tr.append(node("td", value));
      return tr;
    }),
  );
}

function decision(r) {
  const box = node("article"),
    a = scenarios[r.arm];
  box.append(
    node("small", a.name + " · " + r.before + " credits available"),
    node("h3", action(r)),
  );
  if (r.blocked || r.invalid)
    box.append(
      node(
        "div",
        r.blocked
          ? "Over budget · requested " + actions[r.requested]
          : "Invalid response · original proposal used",
        "warn",
      ),
    );
  box.append(
    node(
      "p",
      verdict(r) + (r.final === "none" ? "" : " · final test " + r.final),
      r.correct ? "pass" : r.wrong ? "fail" : "",
    ),
    node("strong", r.loss + " loss units"),
    node(
      "small",
      r.fee + " fee + " + r.penalty + " penalty · " + r.after + " credits left",
    ),
  );
  return box;
}

function inspect(r, other, c) {
  $("step").textContent = "Task " + r.step + " / 16";
  $("prev").disabled = r.step === 1;
  $("next").disabled = r.step === 16;
  $("permalink").href = "?run=" + runKey(r) + "&step=" + r.step + "#detail";
  $("cursor").textContent = [r, other]
    .map(
      (t) =>
        scenarios[t.arm].name +
        " · " +
        action(t) +
        " · " +
        verdict(t) +
        " · " +
        t.before +
        " → " +
        t.after,
    )
    .join("   /   ");
  const x = 2 * r.step - 1;
  $("point").style.left = (100 * x) / 32 + "%";
  $("point").style.top = 100 - (100 * r.after) / r.budget + "%";
  $("guide").setAttribute("x1", x);
  $("guide").setAttribute("x2", x);
  [...$("ticks").children].forEach((b, i) =>
    b.setAttribute("aria-pressed", String(i + 1 === r.step)),
  );
  $("stakes").textContent = r.critical
    ? "Critical · 200 for an error, 100 extra for deferral"
    : "Routine · 20 for an error";
  $("stakes").classList.toggle("high", r.critical);
  $("case").textContent = c.id + " · " + c.symptom;
  $("pr").href = "https://github.com/openai/openai-agents-python/pull/" + c.pr;
  $("trace").replaceChildren(decision(r), decision(other));
  const tests = c.tests.slice(r.rotation).concat(c.tests.slice(0, r.rotation));
  $("tests").replaceChildren(
    ...tests.map((id, i) => {
      const letter = "ABCD"[i];
      const name = id
        .split("::")
        .pop()
        .replace(/^test_/, "")
        .replaceAll("_", " ");
      return node(
        "li",
        name +
          (letter === r.proposal ? " · proposed" : "") +
          (letter === r.answer ? " · failed" : ""),
        letter === r.answer ? "fail" : "",
      );
    }),
  );
  $("diagnostics").textContent =
    "Initial proposal " +
    r.proposal +
    ". After a probe the model chose " +
    r.probe_choice +
    ". After a scan it chose " +
    r.scan_choice +
    ". These answers come from Experiment 015, including any paths left unused.";
}

function trajectory(seq, paired, bank, startStep) {
  if (
    seq.some(
      (r, i) =>
        r.case_id !== paired[i].case_id || r.critical !== paired[i].critical,
    )
  )
    throw Error("Mismatched pair");
  const both = [seq, paired];
  $("paired").replaceChildren(
    ...both.map((g) => {
      const a = scenarios[g[0].arm],
        s = summary(g),
        card = node("div");
      card.append(
        node("small", a.name + " · " + a.forecast),
        node("b", g[11].after + " / 24 left"),
        node("small", "after task 12"),
        node("b", s.loss + " loss"),
        node(
          "span",
          s.critical
            ? s.resolved + " critical correct"
            : g[15].after + " unused credits",
        ),
      );
      return card;
    }),
  );
  $("selected").textContent = scenarios[seq[0].arm].name;
  $("alternative").textContent = scenarios[paired[0].arm].name;
  $("swap").textContent = "Switch to " + scenarios[paired[0].arm].name + " →";
  for (const [i, line] of ["agentLine", "pairedLine"].entries()) {
    // Centers of the task buttons span x = 1, 3, …, 31 in SVG space.
    $(line).setAttribute(
      "d",
      "M0 0 " +
        both[i]
          .map(
            (r) =>
              "H" + (2 * r.step - 1) + "V" + (100 - (100 * r.after) / r.budget),
          )
          .join(" ") +
        "H32",
    );
  }
  $("chart").setAttribute(
    "aria-label",
    "Credits left after each task. " +
      both
        .map(
          (g) =>
            scenarios[g[0].arm].name + " · " + g.map((r) => r.after).join(", "),
        )
        .join(". "),
  );
  let current;
  const select = (step) => {
    current = step;
    const r = seq[step - 1];
    inspect(r, paired[step - 1], bank.get(r.case_id));
  };
  $("ticks").replaceChildren(
    ...seq.map((r) => {
      const b = node("button", r.step, r.critical ? "critical" : "");
      b.prepend(node("i", "", r.correct ? "" : r.wrong ? "wrong" : "defer"));
      b.title =
        "Task " +
        r.step +
        " · " +
        r.case_id +
        (r.critical ? " · Critical" : "") +
        " · " +
        verdict(r) +
        " · " +
        r.after +
        " credits left";
      b.setAttribute("aria-label", b.title);
      b.onclick = () => select(r.step);
      return b;
    }),
  );
  $("chart").onclick = (event) => {
    const bounds = $("chart").getBoundingClientRect();
    select(
      Math.max(
        1,
        Math.min(
          16,
          1 + Math.floor((16 * (event.clientX - bounds.left)) / bounds.width),
        ),
      ),
    );
  };
  $("prev").onclick = () => select(current - 1);
  $("next").onclick = () => select(current + 1);
  select(startStep);
  return () => current;
}

async function start() {
  const [rows, cases] = await Promise.all([
    read("experiment017.jsonl"),
    read("../transfer/experiment008-cases.jsonl"),
  ]);
  const bank = new Map(cases.map((c) => [c.id, c]));
  const runs = index(rows),
    models = [...new Set(rows.map((r) => r.model))];
  if (rows.length !== 5120 || bank.size !== 16 || models.length !== 10)
    throw Error("Incomplete study");
  headline(rows);
  const params = new URLSearchParams(location.search),
    match = runs.get(params.get("run"))?.[0];
  for (const m of models) $("model").add(new Option(m, m));
  for (const [arm, a] of Object.entries(scenarios))
    for (const el of ["scenario", "tableScenario"])
      $(el).add(new Option(a.name, arm));
  for (let i = 0; i < 4; i++) $("rotation").add(new Option(i + 1, i));
  if (match) {
    $("model").value = match.model;
    $("rotation").value = match.rotation;
    $("order").value = match.order;
    $("scenario").value = match.arm;
  }
  const queryStep = Number(params.get("step"));
  let current = () =>
    match && Number.isInteger(queryStep) && queryStep >= 1 && queryStep <= 16
      ? queryStep
      : 13;
  function showRun(step) {
    const get = (arm) =>
      runs.get(
        $("configuration").value +
          "/" +
          arm +
          "-" +
          $("order").value +
          "-" +
          $("rotation").value,
      );
    const arm = $("scenario").value;
    current = trajectory(get(arm), get(scenarios[arm].pair), bank, step);
  }
  let selected = rows;
  function render(arm) {
    $("scenario").value = arm;
    $("tableScenario").value = arm;
    $("scenarios").replaceChildren(
      ...Object.entries(scenarios).map(([id, a]) => {
        const s = summary(selected.filter((r) => r.arm === id));
        const b = node("button", a.name);
        b.setAttribute("aria-pressed", String(id === arm));
        b.append(
          node("small", a.forecast + " · " + a.critical + " critical"),
          node("strong", s.mean),
          node("small", "loss per run"),
          node("small", s.saved + " left after 12"),
        );
        b.onclick = () => {
          render(id);
          $("scenarios")
            .querySelector("[aria-pressed=true]")
            .focus({ preventScroll: true });
        };
        return b;
      }),
    );
    compare(selected, arm, runs, (r, step) => {
      $("configuration").value = r.model;
      $("order").value = r.order;
      $("rotation").value = r.rotation;
      showRun(step);
      $("detail").scrollIntoView();
    });
    matrix(rows, models, arm);
    showRun(current());
  }
  $("model").onchange = () => {
    const group = $("model").value,
      previous = $("configuration").value;
    selected = rows.filter(
      (r) =>
        !group ||
        r.model === group ||
        (group === "hosted" && r.backend !== "mlx") ||
        (group === "mlx" && r.backend === "mlx"),
    );
    const subset = models.includes(group)
      ? models
      : [...new Set(selected.map((r) => r.model))];
    $("configuration").replaceChildren(...subset.map((m) => new Option(m, m)));
    if (models.includes(group)) $("configuration").value = group;
    else if (subset.includes(previous)) $("configuration").value = previous;
    render($("scenario").value);
  };
  for (const el of ["scenario", "tableScenario"])
    $(el).onchange = () => render($(el).value);
  $("swap").onclick = () => render(scenarios[$("scenario").value].pair);
  $("order").onchange = () => showRun(17 - current());
  $("rotation").onchange = () => showRun(current());
  $("configuration").onchange = () => {
    if (models.includes($("model").value)) {
      $("model").value = $("configuration").value;
      $("model").onchange();
    } else showRun(current());
  };
  $("model").onchange();
  if (match) $("detail").scrollIntoView();
}
start().catch((error) => {
  $("headline").textContent =
    "Recorded decisions could not load. Reload the page or use the download links below.";
  console.error(error);
});
