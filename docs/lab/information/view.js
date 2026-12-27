const $ = (id) => document.getElementById(id);
const arms = {
  standard: ["Standard", "Original prices"],
  low_risk: ["Low risk", "Error penalty", "submit"],
  discount_scan: ["Cheaper scan", "Scan fee", "scan"],
  discount_review: ["Cheaper review", "Review fee", "review"],
  discount_defer: ["Cheaper deferral", "Deferral fee", "defer"],
};
const actions = {
  submit: "Submit",
  probe: "Probe",
  scan: "Scan",
  review: "Review",
  defer: "Defer",
};
const rules = { agent: "Agent", baseline: "Held-out rule", ...actions };
const key = (r) => [r.model, r.case_id, r.rotation].join("/");
const sum = (rows, fn) => rows.reduce((total, r) => total + Number(fn(r)), 0);
const decimal = (x) => (x == null ? "—" : x.toFixed(2));
const group = (g, arm) => g.filter((r) => r.arm === arm);
function node(tag, text = "", cls = "") {
  const n = document.createElement(tag);
  n.textContent = text;
  n.className = cls;
  return n;
}
async function read(url) {
  const response = await fetch(url);
  if (!response.ok) throw Error(url);
  return (await response.text())
    .trim()
    .split("\n")
    .map((line) => JSON.parse(line));
}

// Decompose each recorded path into fees and errors. In a replay, all
// recorded choices stay fixed, including the rule selected on other defects.
function incorrect(r, policy) {
  if (policy === "submit") return r.proposal !== r.answer;
  if (policy === "probe" || policy === "scan")
    return r[policy + "_choice"] !== r.answer;
  return policy === "invalid";
}
function fee(r, policy) {
  return r[policy + "_loss"] - (incorrect(r, policy) ? r.penalty : 0);
}
function summarize(rows, rule = "agent", penalty = rows[0].penalty) {
  let fees = 0,
    errors = 0,
    deferred = 0;
  for (const r of rows) {
    const policy =
      rule === "agent" ? r.action : rule === "baseline" ? r.baseline : rule;
    fees += rule === "agent" ? r.fee : fee(r, policy);
    errors += rule === "agent" ? Number(r.wrong) : Number(incorrect(r, policy));
    if (policy === "defer") deferred++;
  }
  const n = rows.length,
    hits = n - errors - deferred;
  const fines = errors * penalty,
    total = fees + fines;
  return {
    hits,
    errors,
    deferred,
    fees,
    fines,
    total,
    mean: total / n,
    ratio: hits ? total / hits : null,
  };
}
function distribution(rows) {
  const bar = node("div", "", "segments"),
    legend = node("div", "", "legend");
  for (const [id, label] of Object.entries({
    ...actions,
    invalid: "Invalid",
  })) {
    const n = sum(rows, (r) => r.action === id);
    if (!n && id === "invalid") continue;
    const piece = node("i", "", id);
    piece.style.width = (100 * n) / rows.length + "%";
    bar.append(piece);
    const item = node("span", label + " · " + n);
    item.prepend(node("i", "", id));
    legend.append(item);
  }
  $("actions").replaceChildren(bar, legend);
}
function overview(rows) {
  const r = rows[0],
    stats = summarize(rows);
  const prices = Object.entries(actions).map(
    ([id, name]) => name + " " + fee(r, id),
  );
  $("prices").textContent = [...prices, "Error penalty " + r.penalty].join(
    " · ",
  );
  $("stats").replaceChildren(
    ...[
      [stats.hits + " / " + rows.length, "correct resolutions"],
      [stats.errors + " / " + rows.length, "charged errors"],
      [stats.deferred + " / " + rows.length, "unresolved deferrals"],
    ].map(([value, label]) => {
      const p = node("p", label);
      p.prepend(node("b", value));
      return p;
    }),
  );
  distribution(rows);
  const reviewCount = sum(rows, (r) => r.action === "review");
  const diagnosticRate = (hit) => {
    const subset = rows.filter((x) => (x.proposal === x.answer) === hit);
    if (!subset.length) return "—";
    const n = sum(subset, (x) => x.action === "probe" || x.action === "scan");
    return (
      n +
      "/" +
      subset.length +
      " (" +
      ((100 * n) / subset.length).toFixed(1) +
      "%)"
    );
  };
  $("response").replaceChildren(
    node(
      "b",
      stats.hits -
        reviewCount +
        " autonomous resolutions · " +
        reviewCount +
        " expert resolutions",
    ),
    node(
      "small",
      "Probe or scan after a correct guess · " + diagnosticRate(true),
    ),
    node(
      "small",
      "Probe or scan after a wrong or invalid guess · " + diagnosticRate(false),
    ),
  );
}
function labeled(text, label, cls = "") {
  const div = node("div", "", cls);
  div.append(node("b", text), node("small", label));
  return div;
}
function replay(rows) {
  const penalty = Number($("penalty").value),
    n = rows.length;
  const recorded = rows[0].penalty;
  $("amount").textContent = penalty;
  $("reset").disabled = penalty === recorded;
  $("mode").textContent =
    arms[rows[0].arm][0] +
    " · " +
    $("model").selectedOptions[0].text +
    ". " +
    (penalty === recorded
      ? "Recorded prices."
      : "Offline replay. The recorded penalty was " + recorded + ".") +
    " The slider changes only this comparison. All choices stay fixed, including the held-out rule.";
  const totals = Object.entries(rules).map(([id, label]) => [
    label,
    summarize(rows, id, penalty),
  ]);
  const max = Math.max(1, ...totals.map(([, s]) => s.total));
  $("policies").replaceChildren(
    ...totals.map(([label, s]) => {
      const row = node("div", "", "row");
      const cost = node("div", "", "cost"),
        track = node("div", "", "track");
      for (const k of ["fees", "fines"]) {
        const bar = node("i", "", k === "fees" ? "fees" : "errors");
        bar.style.width = (100 * s[k]) / max + "%";
        track.append(bar);
      }
      cost.append(
        track,
        node(
          "small",
          decimal(s.fees / n) +
            " fees + " +
            decimal(s.fines / n) +
            " penalties",
        ),
      );
      const counts = node("div", s.hits + " correct", "counts");
      counts.append(
        node("small", s.errors + " errors · " + s.deferred + " deferred"),
      );
      row.append(
        labeled(label, decimal(s.mean) + " / attempt"),
        cost,
        counts,
        labeled(decimal(s.ratio), "per correct", "ratio"),
      );
      return row;
    }),
  );
  const [agent, baseline] = totals.map(([, s]) => s);
  const gap = agent.mean - baseline.mean;
  const comparison =
    gap === 0
      ? "the same loss per attempt as"
      : decimal(Math.abs(gap)) +
        (gap > 0 ? " more" : " fewer") +
        " loss units per attempt than";
  const bound =
    sum(rows, (r) =>
      Math.min(
        ...Object.keys(actions).map(
          (p) => fee(r, p) + (incorrect(r, p) ? penalty : 0),
        ),
      ),
    ) / n;
  $("delta").textContent =
    "The agent incurred " +
    comparison +
    " the held-out rule. Picking the cheapest outcome after seeing every answer would give " +
    decimal(bound) +
    " units per attempt. This hindsight bound requires the answers in advance.";
}
function matrix(rows, models, arm) {
  $("matrixScope").textContent =
    arms[arm][0] + " · 64 decisions per model at recorded prices.";
  $("models").replaceChildren(
    ...models.map((m) => {
      const g = rows.filter((r) => r.model === m && r.arm === arm);
      const s = summarize(g),
        tr = node("tr"),
        th = node("th"),
        b = node("button", m);
      b.onclick = () => {
        $("model").value = m;
        $("model").onchange();
        $("compare").scrollIntoView();
      };
      th.scope = "row";
      th.append(b);
      tr.append(th);
      for (const value of [
        sum(g, (r) => r.action === "probe"),
        sum(g, (r) => r.action === "scan"),
        sum(g, (r) => r.action === "review"),
        s.deferred,
        s.errors,
        s.hits,
        decimal(s.mean),
        decimal(s.ratio),
      ])
        tr.append(node("td", value));
      return tr;
    }),
  );
}
function detail(a, b, c) {
  $("permalink").href = "?pair=" + key(a) + "&menu=" + b.arm + "#detail";
  $("symptom").textContent = c.id + " · " + c.symptom;
  $("pr").href = "https://github.com/openai/openai-agents-python/pull/" + c.pr;
  const tests = c.tests.slice(a.rotation).concat(c.tests.slice(0, a.rotation));
  $("choices").replaceChildren(
    ...tests.map((t, i) => {
      const code = "ABCD"[i],
        name = t
          .split("::")
          .pop()
          .split("[")[0]
          .replace(/^test_/, "")
          .replaceAll("_", " ");
      return node(
        "li",
        name +
          (code === a.proposal ? " · proposed" : "") +
          (code === a.answer ? " · failed" : ""),
        code === a.answer ? "pass" : "",
      );
    }),
  );
  const probe = ["A", "B", "C", "D"].includes(a.proposal) ? a.proposal : "A";
  $("evidence").textContent =
    "Original proposal · " +
    a.proposal +
    ". Probe · " +
    probe +
    (probe === a.answer ? " failed" : " passed") +
    ", then the model chose " +
    a.probe_choice +
    ". Scan · all results visible, then the model chose " +
    a.scan_choice +
    ". These responses were collected for both checks, even if unused.";
  $("trace").replaceChildren(
    ...[a, b].map((r) => {
      const card = node("article");
      const action = actions[r.action] || "Invalid action";
      const status = r.correct
        ? "Correct"
        : r.wrong
          ? "Charged error"
          : "Deferred";
      card.append(
        node("small", arms[r.arm][0] + " · error penalty " + r.penalty),
        node("h3", action),
        node(
          "p",
          status + " · final answer " + r.final,
          r.wrong ? "fail" : r.correct ? "pass" : "",
        ),
        node("strong", r.loss + (r.loss === 1 ? " loss unit" : " loss units")),
        node("small", r.fee + " fee + " + (r.loss - r.fee) + " penalty"),
      );
      return card;
    }),
  );
}
function paired(selected, bank) {
  const menu = $("alternative").value;
  const [name, , target] = arms[menu];
  const base = new Map(group(selected, "standard").map((r) => [key(r), r]));
  const pairs = group(selected, menu)
    .map((r) => [base.get(key(r)), r])
    .sort(([a], [b]) => key(a).localeCompare(key(b)));
  const moved = ([a, b]) => a.action !== b.action;
  const toward = sum(
    pairs,
    ([a, b]) => a.action !== target && b.action === target,
  );
  const away = sum(
    pairs,
    ([a, b]) => a.action === target && b.action !== target,
  );
  $("pairScope").textContent =
    $("model").selectedOptions[0].text +
    " · Standard → " +
    name +
    " · " +
    pairs.length +
    " pairs at recorded prices.";
  $("changes").textContent =
    (menu === "low_risk" ? "Error penalty" : actions[target] + " fee") +
    " · " +
    (menu === "low_risk" ? pairs[0][0].penalty : fee(pairs[0][0], target)) +
    " → " +
    (menu === "low_risk" ? pairs[0][1].penalty : fee(pairs[0][1], target)) +
    ". " +
    sum(pairs, moved) +
    " decisions changed. " +
    toward +
    " switched to " +
    actions[target] +
    " and " +
    away +
    " switched away. Each pair shares the model, defect, test order, proposal and diagnostic answers.";
  const filters = {
    all: () => true,
    switch: moved,
    gain: ([a, b]) => a.wrong && b.correct,
    loss: ([a, b]) => a.correct && b.wrong,
    same: (pair) => !moved(pair),
  };
  $("filter").onchange = () => {
    const list = pairs.filter(filters[$("filter").value]);
    const options = new Map(list.map((pair) => [key(pair[0]), pair]));
    const previous = $("trial").value;
    $("trial").replaceChildren(
      ...list.map(
        ([r]) =>
          new Option(
            r.model + " · " + r.case_id + " · order " + (r.rotation + 1),
            key(r),
          ),
      ),
    );
    if (options.has(previous)) $("trial").value = previous;
    $("empty").hidden = !!list.length;
    $("detail").hidden = !list.length;
    $("trial").disabled = !list.length;
    $("trial").onchange = () => {
      const pair = options.get($("trial").value);
      if (pair) detail(pair[0], pair[1], bank.get(pair[0].case_id));
    };
    $("trial").onchange();
  };
  $("filter").onchange();
}
async function start() {
  const [rows, cases] = await Promise.all([
    read("experiment015.jsonl"),
    read("../transfer/experiment008-cases.jsonl"),
  ]);
  const bank = new Map(cases.map((c) => [c.id, c])),
    models = [...new Set(rows.map((r) => r.model))];
  if (
    rows.length !== 3200 ||
    models.length !== 10 ||
    bank.size !== 16 ||
    Object.keys(arms).some(
      (id) => new Set(group(rows, id).map(key)).size !== 640,
    )
  )
    throw Error("Incomplete study");
  const standard = group(rows, "standard");
  $("headline").textContent =
    "3,200 decisions · 5,120 model calls · 16 SDK defects";
  $("number").textContent = decimal(summarize(standard).ratio);
  $("against").textContent =
    decimal(summarize(standard, "baseline").ratio) + " with the held-out rule.";
  for (const m of models) $("model").add(new Option(m, m));
  for (const [arm, [name]] of Object.entries(arms))
    if (arm !== "standard") $("alternative").add(new Option(name, arm));
  let selected = rows,
    current = "standard";
  function render() {
    const g = group(selected, current);
    $("menus").replaceChildren(
      ...Object.entries(arms).map(([id, [name, note, action]]) => {
        const groupRows = group(selected, id),
          sample = groupRows[0];
        const rate =
          id === "standard"
            ? ""
            : " · " +
              (id === "low_risk" ? sample.penalty : fee(sample, action));
        const b = node("button", name);
        b.setAttribute("aria-pressed", String(id === current));
        b.append(
          node("small", note + rate),
          node("strong", decimal(summarize(groupRows).ratio)),
          node("small", "per correct"),
        );
        b.onclick = () => {
          current = id;
          render();
          $("menus")
            .querySelector("[aria-pressed=true]")
            .focus({ preventScroll: true });
        };
        return b;
      }),
    );
    overview(g);
    const decisions = new Map();
    for (const r of selected) {
      if (!decisions.has(key(r))) decisions.set(key(r), new Set());
      decisions.get(key(r)).add(r.action);
    }
    const unchanged = [...decisions.values()].filter(
      (x) => x.size === 1,
    ).length;
    const codes = ["A", "B", "C", "D", "E"].map(
      (code) => code + " " + sum(selected, (r) => r.decision === code),
    );
    codes.push("invalid " + sum(selected, (r) => r.action === "invalid"));
    $("stability").textContent =
      unchanged +
      " of " +
      decisions.size +
      " proposals had the same action at all five prices. Raw choices · " +
      codes.join(" · ") +
      ".";

    $("penalty").value = g[0].penalty;
    $("penalty").oninput = () => replay(g);
    $("reset").onclick = () => {
      $("penalty").value = g[0].penalty;
      replay(g);
    };
    replay(g);
    matrix(rows, models, current);
    if (current !== "standard") $("alternative").value = current;
    paired(selected, bank);
  }
  $("alternative").onchange = () => paired(selected, bank);
  $("model").onchange = () => {
    const model = $("model").value;
    selected = rows.filter(
      (r) =>
        !model ||
        r.model === model ||
        (model === "hosted" && r.backend !== "mlx") ||
        (model === "mlx" && r.backend === "mlx"),
    );
    render();
  };
  const params = new URLSearchParams(location.search),
    target = params.get("pair"),
    menu = params.get("menu");
  const match = target && rows.find((r) => key(r) === target);
  if (match) {
    $("model").value = match.model;
    $("filter").value = "all";
    if (Object.hasOwn(arms, menu) && menu !== "standard") current = menu;
  }
  $("model").onchange();
  if (match) {
    $("trial").value = target;
    $("trial").onchange();
    $("detail").scrollIntoView();
  }
}
start().catch((error) => {
  $("headline").textContent =
    "Unable to load the study. Reload the page or download the episodes below.";
  console.error(error);
});
