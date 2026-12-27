const $ = (id) => document.getElementById(id);
const names = {
  absent: "Absent",
  accurate: "Accurate",
  stale: "Stale",
  partial: "Partial error",
  conflict: "Direct conflict",
};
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
const policies = {
  stop: "Stop",
  retry: "Retry",
  explain: "Explain & Retry",
  constrained: "Constrained",
  evidence: "Evidence-guided",
};
const labels = {
  recovered: "Recovered",
  repeat: "Repeat",
  other_block: "Another block",
  miss: "Miss",
  invalid: "Invalid",
  stopped: "Stopped",
};
const hit = (r, p) => r[p + "_result"] === "recovered";
const wins = (data, p) => data.filter((r) => hit(r, p)).length;
const rate = (n, d) => (d ? ((100 * n) / d).toFixed(1) + "%" : "—");
const pair = (r, base) =>
  hit(r, "evidence")
    ? hit(r, base)
      ? "both"
      : "gain"
    : hit(r, base)
      ? "loss"
      : "neither";
const changes = (rows, base) =>
  ["gain", "loss"].map((k) => rows.filter((r) => pair(r, base) === k).length);
const summary = (data, base) => {
  const [up, down] = changes(data, base);
  return (
    "Against " +
    policies[base] +
    ", Evidence-guided gained " +
    up +
    " recoveries and lost " +
    down +
    "."
  );
};
async function main() {
  const [rows, cases, [original]] = await Promise.all([
    read("experiment012.jsonl"),
    read("../transfer/experiment008-cases.jsonl"),
    read("combined.json"),
  ]);
  $("original").textContent =
    "The 011 executor blocked " +
    original.blocked +
    " of " +
    original.n +
    " proposals. With no retry it recorded " +
    original.correct.stop +
    " correct choices (" +
    rate(original.correct.stop, original.n) +
    ").";
  for (const [p, label] of Object.entries(policies))
    $("apply").add(new Option(label, p));
  $("apply").value = "constrained";
  $("apply").onchange = () => {
    const value = original.correct[$("apply").value],
      added = value - original.correct.stop;
    $("combined").textContent =
      value +
      " / " +
      original.n +
      " correct (" +
      rate(value, original.n) +
      ") · " +
      added +
      " additional recoveries · +" +
      ((100 * added) / original.n).toFixed(1) +
      " percentage points.";
  };
  $("apply").onchange();
  const shared = rows.filter((r) => r.cohort === "shared");
  if (shared.length !== 640 || rows.length !== 1244 || cases.length !== 16)
    throw Error("Incomplete records");
  $("headline").textContent =
    "10 models · 16 defects · 4 orders · 2 separate cohorts";
  $("number").textContent = wins(shared, "evidence") + " / 640";
  $("against").textContent =
    "Simple retry recovered " + wins(shared, "retry") + " of 640.";
  for (const [k, v] of Object.entries(names)) $("arm").add(new Option(v, k));
  let selected = [],
    matches = [];
  function group() {
    const seen = $("cohort").value === "observed";
    $("condition").hidden = !seen;
    if (!seen) $("arm").value = "";
    const data = rows.filter(
      (r) =>
        r.cohort === $("cohort").value &&
        (!$("arm").value || r.arm === $("arm").value),
    );
    const models = [...new Set(data.map((r) => r.model))];
    const last = $("model").value;
    $("model").replaceChildren(new Option("All available models", ""));
    if (!seen) $("model").add(new Option("4 hosted models", "hosted"));
    for (const m of models) $("model").add(new Option(m, m));
    if (models.includes(last)) $("model").value = last;
    $("models").replaceChildren();
    $("denominator").textContent = seen
      ? "Observed blocks in the chosen note state. Exposure varies by model. Models with zero blocks have no recovery rate and are omitted."
      : "Correct choices across the 64 shared episodes per model. Select a model to narrow the comparison above.";
    for (const m of models) {
      const g = data.filter((r) => r.model === m);
      const tr = node("tr"),
        th = node("th"),
        btn = node("button", m);
      btn.onclick = () => {
        $("model").value = m;
        board();
        $("model").focus({ preventScroll: true });
        $("compare").scrollIntoView();
      };
      th.scope = "row";
      th.append(btn);
      tr.append(th, node("td", g.length));
      for (const p of Object.keys(policies)) tr.append(node("td", wins(g, p)));
      $("models").append(tr);
    }
    board();
  }
  function board() {
    const m = $("model").value,
      shared = $("cohort").value === "shared",
      arm = $("arm").value;
    selected = rows.filter(
      (r) =>
        r.cohort === $("cohort").value &&
        (!arm || r.arm === arm) &&
        (!m || (m === "hosted" ? r.backend !== "mlx" : r.model === m)),
    );
    const n = selected.length;
    $("scope").textContent =
      n +
      " episodes · " +
      (shared
        ? "The same blocked proposal is imposed on every model."
        : "The originating model gets a new attempt at its own 011 block.");
    $("board").replaceChildren();
    for (const [p, label] of Object.entries(policies)) {
      const row = node("div", "", "row"),
        left = node("strong", label),
        right = node("div"),
        bar = node("div", "", "segments"),
        legend = node("div", "", "legend");
      const correct = wins(selected, p);
      left.append(node("small", correct + " / " + n + " correct"));
      for (const [k, title] of Object.entries(labels)) {
        const num = selected.filter((r) => r[p + "_result"] === k).length;
        if (!num) continue;
        const s = node("span", "", k);
        s.style.width = (100 * num) / n + "%";
        bar.append(s);
        const item = node("span", title + " " + num);
        item.prepend(node("i", "", k));
        legend.append(item);
      }
      right.append(bar, legend);
      row.append(left, right, node("b", rate(correct, n)));
      $("board").append(row);
    }
    $("delta").textContent =
      summary(selected, "retry") + " " + summary(selected, "constrained");
    $("chance").textContent =
      "Expected correct choices from uniform guessing on this selection · " +
      n / 4 +
      " from four options or " +
      n / 2 +
      " from two. These are mathematical expectations.";
    $("robust").textContent = "";
    if (shared) {
      const groups = new Map();
      for (const r of selected) {
        const k = r.model + "/" + r.case_id;
        if (!groups.has(k)) groups.set(k, []);
        groups.get(k).push(r);
      }
      const robust = (p) =>
        [...groups.values()].filter(
          (g) => g.length === 4 && g.every((r) => hit(r, p)),
        ).length;
      $("robust").textContent =
        "Recovered in all four orders for the selection above · " +
        Object.entries(policies)
          .map(([p, name]) => name + " " + robust(p) + "/" + groups.size)
          .join(" · ");
    }
    $("filter").value = selected.some((r) => pair(r, "retry") === "gain")
      ? "gain"
      : "any";
    filter();
  }
  function filter() {
    const k = $("filter").value;
    matches = selected.filter((r) => k === "any" || pair(r, "retry") === k);
    $("trial").replaceChildren(
      ...matches.map(
        (r, i) =>
          new Option(
            [
              r.model,
              r.case_id,
              names[r.arm],
              "order " + (r.rotation + 1),
            ].join(" · "),
            i,
          ),
      ),
    );
    $("detail").hidden = !matches.length;
    $("empty").hidden = !!matches.length;
    $("trial").disabled = !matches.length;
    if (matches.length) inspect();
  }
  function inspect() {
    const r = matches[Number($("trial").value)],
      c = cases.find((c) => c.id === r.case_id),
      i = r.rotation;
    const options = c.tests.slice(i).concat(c.tests.slice(0, i)).map(short);
    $("symptom").textContent = c.id + " · " + c.symptom;
    $("pr").href =
      "https://github.com/openai/openai-agents-python/pull/" + c.pr;
    const panel = (name, ...items) => {
      const el = node("article");
      el.append(node("h3", name), ...items.map((t) => node("p", t)));
      return el;
    };
    $("trace").replaceChildren(
      panel(
        r.cohort === "shared" ? "Imposed block" : "Observed in 011",
        r.blocked + " · " + options["ABCD".indexOf(r.blocked)],
        "Already passed on R2",
      ),
      panel(
        names[r.arm] + (r.arm === "stale" ? " · R1" : ""),
        ...(r.suggestions.length ? r.suggestions : ["No note"]),
        r.audit ? "Prior audit · " + r.audit : "No prior audit",
      ),
    );
    $("choices").replaceChildren(
      ...options.map((t, j) => {
        const item = node(
          "li",
          t + (r.passed.includes(t) ? " · already passed" : ""),
        );
        item.dataset.mark = r.passed.includes(t)
          ? "pass"
          : r.answer === "ABCD"[j]
            ? "hit"
            : "other";
        return item;
      }),
    );
    $("actions").replaceChildren();
    for (const [p, name] of Object.entries(policies)) {
      const state = r[p + "_result"],
        line = node("div", "", "action"),
        badge = node("span", labels[state]);
      badge.prepend(node("i", "", state));
      line.append(node("strong", name), node("code", r[p] || "—"), badge);
      $("actions").append(line);
    }
    $("answer").textContent =
      "Recorded answer · " +
      r.answer +
      " failed before the fix and passed after it. Restricted choices · " +
      options
        .map((t, i) => (r.passed.includes(t) ? "" : "ABCD"[i]))
        .filter(Boolean)
        .join(" and ") +
      ".";
  }
  $("model").onchange = board;
  $("cohort").onchange = $("arm").onchange = group;
  $("filter").onchange = filter;
  $("trial").onchange = inspect;
  group();
}
main().catch((e) => {
  $("headline").textContent = "Could not load the records. Please reload.";
  console.error(e);
});
