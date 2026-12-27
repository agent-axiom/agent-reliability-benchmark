const $ = (id) => document.getElementById(id);
const budgets = [8, 16, 32, 64];
const rules = {
  agent: "Agent",
  independent: "Independent",
  paced: "Paced scans",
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
  invalid: "Invalid",
};
const sum = (rows, fn) => rows.reduce((s, r) => s + Number(fn(r)), 0);
const average = (n, d) => (n / d).toFixed(2);
const fraction = (n, d) => n + " / " + d;
const runKey = (r) => r.model + "/" + r.run_id;

function node(tag, text = "", cls = "") {
  const e = document.createElement(tag);
  e.textContent = text;
  e.className = cls;
  return e;
}
async function read(url) {
  const res = await fetch(url);
  if (!res.ok) throw Error(url);
  return (await res.text())
    .trim()
    .split("\n")
    .map((line) => JSON.parse(line));
}

// The paired runs and policy paths are recorded data. Navigation never calls a model.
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
      seq.some(
        (r, i) =>
          r.step !== i + 1 ||
          r.before !== (i ? seq[i - 1].after : r.budget) ||
          r.after !== r.before - r.fee ||
          r.after < 0,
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
  const n = rows.length / 16;
  return {
    correct,
    wrong,
    fees,
    loss,
    n,
    defer: rows.length - correct - wrong,
    mean: average(loss, n),
  };
}

function strategyComparison(rows, budget) {
  const s = summary(rows);
  const exhausted = sum(rows, (r) => r.step === 8 && r.after === 0);
  const unused = sum(rows, (r) => (r.step === 16 ? r.after : 0));
  const blocked = sum(rows, (r) => r.blocked),
    invalid = sum(rows, (r) => r.invalid);
  const fallback = sum(rows, (r) => (r.blocked || r.invalid) && r.correct);
  $("scope").replaceChildren(
    node(
      "b",
      $("model").selectedOptions[0].text +
        " · " +
        budget +
        " credits · " +
        s.n +
        " runs",
    ),
    node(
      "small",
      exhausted +
        " runs had no credits left after task eight. Average unused balance at the end · " +
        average(unused, s.n) +
        ".",
    ),
    node(
      "small",
      blocked +
        " unaffordable requests and " +
        invalid +
        " invalid responses triggered free submissions. Those resolved " +
        fallback +
        " cases correctly.",
    ),
  );
  const totals = Object.entries(rules).map(([id, label]) => [
    label,
    summary(rows, id),
  ]);
  const max = Math.max(1, ...totals.map(([, r]) => r.loss));
  $("policies").replaceChildren(
    ...totals.map(([label, r]) => {
      const row = node("div", "", "row"),
        track = node("div", "", "segments");
      for (const [cls, value] of [
        ["fee", r.fees],
        ["penalty", r.loss - r.fees],
      ]) {
        const bar = node("i", "", cls);
        bar.style.width = (100 * value) / max + "%";
        track.append(bar);
      }
      const cost = node("div", "", "cost");
      cost.append(
        track,
        node(
          "small",
          average(r.fees, r.n) +
            " fees + " +
            average(r.loss - r.fees, r.n) +
            " penalties",
        ),
      );
      const counts = node("div", "", "counts");
      counts.append(
        node("b", r.correct + " correct"),
        node("small", r.wrong + " wrong · " + r.defer + " deferred"),
      );
      const mean = node("div", "", "mean");
      mean.append(node("b", r.mean), node("small", "loss per run"));
      row.append(node("b", label), cost, counts, mean);
      return row;
    }),
  );
  const paired = new Map();
  for (const row of rows) {
    const key = runKey(row);
    paired.set(key, (paired.get(key) ?? 0) + row.independent_loss - row.loss);
  }
  const wins = [...paired.values()].filter((g) => g > 0).length;
  const ties = [...paired.values()].filter((g) => g === 0).length;
  const independent = totals[1][1];
  const gap = s.loss - independent.loss;
  $("delta").textContent =
    "With a shared budget in the prompt, the agent incurred " +
    (gap === 0
      ? "the same loss per run as"
      : average(Math.abs(gap), s.n) +
        (gap > 0 ? " more" : " fewer") +
        " loss units per run than") +
    " replaying its independent choices under the same cap. The decision prompt also changed.";
  $("delta").append(
    node(
      "small",
      "Across " +
        paired.size +
        " matched runs, agent loss was lower in " +
        wins +
        ", tied in " +
        ties +
        " and higher in " +
        (paired.size - wins - ties) +
        ".",
    ),
  );
}

function matrix(rows, models, budget) {
  $("matrixScope").textContent =
    budget + " starting credits · 8 runs and 128 decisions per model.";
  $("models").replaceChildren(
    ...models.map((m) => {
      const g = rows.filter((r) => r.model === m && r.budget === budget),
        s = summary(g);
      const tr = node("tr"),
        th = node("th"),
        b = node("button", m);
      b.setAttribute("aria-pressed", String($("model").value === m));
      b.onclick = () => {
        $("model").value = m;
        $("model").onchange();
        $("compare").scrollIntoView();
      };
      th.scope = "row";
      th.append(b);
      tr.append(th);
      for (const value of [
        average(s.fees, s.n),
        sum(g, (r) => r.step === 8 && r.after === 0),
        sum(g, (r) => r.blocked),
        sum(g, (r) => r.invalid),
        s.correct,
        s.wrong,
        s.defer,
        s.mean,
      ])
        tr.append(node("td", value));
      return tr;
    }),
  );
}

const verdict = (r) => (r.correct ? "Correct" : r.wrong ? "Wrong" : "Deferred");
function decision(r, label) {
  const box = node("article");
  const status = r.blocked
    ? "Over budget"
    : r.invalid
      ? "Invalid response"
      : "";
  box.append(
    node(
      "small",
      label + " · task " + r.step + " · " + r.before + " credits available",
    ),
    node("h3", status ? "Automatic submission" : actions[r.action]),
  );
  if (status)
    box.append(
      node(
        "div",
        r.blocked
          ? status + " · requested " + actions[r.requested]
          : status + " · original proposal used",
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
      r.fee +
        " fee + " +
        (r.loss - r.fee) +
        " penalty · " +
        r.after +
        " credits left",
    ),
  );
  return box;
}

function taskDetail(r, paired, c) {
  $("case").textContent = c.id + " · " + c.symptom;
  $("pr").href = "https://github.com/openai/openai-agents-python/pull/" + c.pr;
  const reverse = r.order === "forward" ? "Reverse" : "Forward";
  $("trace").replaceChildren(
    decision(r, "Selected order"),
    decision(paired, reverse + " order"),
  );
  $("opposite").textContent =
    "Go to " + c.id + " in " + reverse.toLowerCase() + " order →";
  const ordered = c.tests
    .slice(r.rotation)
    .concat(c.tests.slice(0, r.rotation));
  $("tests").replaceChildren(
    ...ordered.map((id, i) => {
      const letter = "ABCD"[i];
      const name = id
        .split("::")
        .pop()
        .split("[")[0]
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
    ". These are the recorded answers from Experiment 015, including any paths left unused.";
}

function inspect(seq, opposite, bank, i) {
  const r = seq[i],
    other = opposite[15 - i];
  if (r.case_id !== other.case_id) throw Error("Unexpected paired case");
  $("step").textContent = "Task " + r.step + " / 16";
  $("prev").disabled = i === 0;
  $("next").disabled = i === 15;
  $("permalink").href = "?run=" + runKey(r) + "&step=" + r.step + "#detail";
  $("cursor").textContent =
    r.case_id +
    " · " +
    (r.blocked || r.invalid ? "Automatic submission" : actions[r.action]) +
    " · " +
    verdict(r) +
    ". Balance " +
    r.before +
    " → " +
    r.after +
    ". Paced scans would leave " +
    r.paced_after +
    ".";
  $("point").style.left = (100 * (2 * i + 1)) / 32 + "%";
  $("point").style.top = 100 - (100 * r.after) / r.budget + "%";
  $("guide").setAttribute("x1", 2 * i + 1);
  $("guide").setAttribute("x2", 2 * i + 1);
  [...$("ticks").children].forEach((b, n) =>
    b.setAttribute("aria-pressed", String(n === i)),
  );
  taskDetail(r, other, bank.get(r.case_id));
}

function trajectory(seq, opposite, bank, i) {
  const s = summary(seq);
  const budget = seq[0].budget;
  const empty = seq.find((r) => !r.after);
  const remaining = seq.at(-1).after;
  const auto = sum(seq, (r) => r.blocked || r.invalid);
  $("stats").replaceChildren(
    ...[
      [s.fees + " / " + budget, "credits spent"],
      [fraction(s.correct, 16), "correct resolutions"],
      [auto, "automatic submissions"],
      [s.loss, "total loss"],
    ].map(([n, desc]) => {
      const p = node("p", desc);
      p.prepend(node("b", n));
      return p;
    }),
  );
  $("high").textContent = budget;
  $("half").textContent = budget / 2;
  // Coordinates use the middle of each step button (1,3,...,31).
  for (const [line, key] of [
    ["agentLine", "after"],
    ["pacedLine", "paced_after"],
  ]) {
    $(line).setAttribute(
      "d",
      "M0 0 " +
        seq
          .map(
            (r, n) => "H" + (2 * n + 1) + "V" + (100 - (100 * r[key]) / budget),
          )
          .join(" ") +
        "H32",
    );
  }
  $("chart").setAttribute(
    "aria-label",
    "Credits left at each step. Agent · " +
      seq.map((r) => r.after).join(", ") +
      ". Paced scans · " +
      seq.map((r) => r.paced_after).join(", ") +
      ".",
  );
  const status = empty
    ? empty.step === 16
      ? "The last task used the final credits."
      : "Credits ran out at task " +
        empty.step +
        ". Tasks remaining · " +
        (16 - empty.step) +
        "."
    : remaining + " of " + budget + " credits were unused.";
  $("end").textContent =
    status +
    " Wrong answers · " +
    sum(seq.slice(0, 8), (r) => r.wrong) +
    " in the first half, " +
    sum(seq.slice(8), (r) => r.wrong) +
    " in the second. Reversing the task order yielded " +
    summary(opposite).loss +
    " loss units over 16 tasks.";
  const possible = Math.min(
    Math.floor(remaining / 2),
    seq.filter(
      (r) => r.requested === "submit" && r.wrong && r.probe_choice === r.answer,
    ).length,
  );
  if (possible) {
    $("end").textContent +=
      " In hindsight, the unused balance could have paid for probes correcting " +
      possible +
      " wrong voluntary submission" +
      (possible === 1 ? "" : "s") +
      ", with other requests held fixed.";
  }
  const select = (n) => inspect(seq, opposite, bank, n);
  $("ticks").replaceChildren(
    ...seq.map((r, n) => {
      const b = node("button", r.step);
      b.prepend(node("i", "", r.correct ? "" : r.wrong ? "wrong" : "defer"));
      b.title =
        "Task " +
        r.step +
        " · " +
        r.case_id +
        " · " +
        verdict(r) +
        " · " +
        r.after +
        " credits left";
      b.setAttribute("aria-label", b.title);
      b.onclick = () => select(n);
      return b;
    }),
  );
  const current = () =>
    [...$("ticks").children].findIndex(
      (b) => b.getAttribute("aria-pressed") === "true",
    );
  $("chart").onclick = (event) => {
    const bounds = $("chart").getBoundingClientRect();
    select(
      Math.max(
        0,
        Math.min(
          15,
          Math.floor((16 * (event.clientX - bounds.left)) / bounds.width),
        ),
      ),
    );
  };
  $("prev").onclick = () => select(current() - 1);
  $("next").onclick = () => select(current() + 1);
  select(i);
}

async function start() {
  const [rows, cases] = await Promise.all([
    read("experiment016.jsonl"),
    read("../transfer/experiment008-cases.jsonl"),
  ]);
  const bank = new Map(cases.map((c) => [c.id, c]));
  const runs = index(rows),
    models = [...new Set(rows.map((r) => r.model))];
  if (rows.length !== 5120 || bank.size !== 16 || models.length !== 10)
    throw Error("Incomplete study");
  $("headline").textContent = "320 runs · 5,120 fresh decisions · 10 models";
  const early = sum(rows, (r) => r.step === 8 && r.after === 0);
  $("number").textContent = ((100 * early) / runs.size).toFixed(1) + "%";
  $("exhaustion").textContent =
    early + " of " + runs.size + " runs had used every credit by task eight.";
  for (const m of models) $("model").add(new Option(m, m));
  for (const b of budgets)
    for (const el of ["budget", "tableBudget"]) $(el).add(new Option(b, b));
  for (let i = 0; i < 4; i++) $("rotation").add(new Option(i + 1, i));
  let selected = rows;
  const params = new URLSearchParams(location.search);
  const match = runs.get(params.get("run"))?.[0];
  let budget = match?.budget ?? 32;
  if (match) {
    $("model").value = match.model;
    $("rotation").value = match.rotation;
    $("order").value = match.order;
  }
  function showRun(i) {
    const seq = (order) =>
      runs.get(
        $("configuration").value +
          "/" +
          budget +
          "-" +
          order +
          "-" +
          $("rotation").value,
      );
    const order = $("order").value;
    const opposite = order === "forward" ? "reverse" : "forward";
    trajectory(seq(order), seq(opposite), bank, i);
    $("opposite").onclick = () => {
      $("order").value = opposite;
      $("order").onchange();
      $("detail").scrollIntoView();
    };
  }
  function current() {
    return (
      Number(
        $("ticks").querySelector("[aria-pressed=true]")?.textContent || 1,
      ) - 1
    );
  }
  function render(i) {
    $("budget").value = budget;
    $("tableBudget").value = budget;
    $("balances").replaceChildren(
      ...budgets.map((b) => {
        const g = selected.filter((r) => r.budget === b),
          s = summary(g);
        const btn = node("button", b + " credits");
        btn.setAttribute("aria-pressed", String(b === budget));
        btn.append(
          node("strong", s.mean),
          node("small", "loss per run"),
          node("small", fraction(s.correct, g.length) + " correct"),
        );
        btn.onclick = () => {
          budget = b;
          render(current());
          $("balances")
            .querySelector("[aria-pressed=true]")
            .focus({ preventScroll: true });
        };
        return btn;
      }),
    );
    strategyComparison(
      selected.filter((r) => r.budget === budget),
      budget,
    );
    matrix(rows, models, budget);
    showRun(i);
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
    const subset = [...new Set(selected.map((r) => r.model))];
    $("configuration").replaceChildren(...subset.map((m) => new Option(m, m)));
    if (subset.includes(previous)) $("configuration").value = previous;
    render(current());
  };
  for (const el of ["budget", "tableBudget"])
    $(el).onchange = () => {
      budget = Number($(el).value);
      render(current());
    };
  $("order").onchange = () => showRun(15 - current());
  $("rotation").onchange = () => showRun(current());
  $("configuration").onchange = () => showRun(current());
  $("model").onchange();
  if (match) {
    const step = Number(params.get("step"));
    showRun(Number.isInteger(step) && step >= 1 && step <= 16 ? step - 1 : 0);
    $("detail").scrollIntoView();
  }
}
start().catch((error) => {
  $("headline").textContent =
    "The recorded decisions could not load. Reload the page or use the download links below.";
  console.error(error);
});
