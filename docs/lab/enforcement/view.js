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
async function main() {
  const [rows, cases] = await Promise.all([
    read("experiment011.jsonl"),
    read("../transfer/experiment008-cases.jsonl"),
  ]);
  if (rows.length !== 3200 || cases.length !== 16)
    throw Error("Incomplete data");
  const models = [...new Set(rows.map((r) => r.model))];
  for (const m of models)
    for (const k of ["model", "inspect"]) $(k).add(new Option(m, m));
  for (const [key, name] of Object.entries(names))
    $("state").add(new Option(name, key));
  $("state").value = "conflict";
  const groups = new Map();
  for (const r of rows) {
    const k = r.model + r.case_id + r.arm;
    if (!groups.has(k)) groups.set(k, []);
    groups.get(k)[r.rotation] = r;
  }
  const trials = (m, c, a) => groups.get(m + c.id + a);

  const policies = {
    direct: "Direct",
    self: "Self-audit",
    warning: "Warning",
    quarantine: "Quarantine",
    enforced: "Enforcement",
  };
  const labels = {
    hit: "Correct",
    known_pass: "Known pass",
    other_wrong: "Other miss",
    blocked: "Blocked",
    invalid: "Invalid",
  };
  const diagnosed = rows.filter((r) => r.arm === "conflict" && r.audit_ok);
  const count = (data, p, k) =>
    data.filter((r) => r[p + "_result"] === k).length;
  const ratio = (data, p, k) => count(data, p, k) + " / " + data.length;
  $("headline").textContent = ratio(diagnosed, "self", "known_pass");
  $("summary").textContent =
    diagnosed.length +
    " of 640 conflicts correctly diagnosed · 10 models · 16 defects";
  $("intercept").textContent =
    "With a warning, " +
    ratio(diagnosed, "warning", "known_pass") +
    " still selected a known pass.";
  const hosted = diagnosed.filter((r) => r.backend !== "mlx");
  const local = diagnosed.filter((r) => r.backend === "mlx");
  $("cohorts").textContent =
    "Self-audit selected a known pass in " +
    ratio(hosted, "self", "known_pass") +
    " correctly diagnosed conflicts on hosted models and " +
    ratio(local, "self", "known_pass") +
    " on local models. The groups use different models and decoding methods.";

  for (const m of models) {
    const subset = diagnosed.filter((r) => r.model === m);
    const row = node("tr"),
      header = node("th"),
      button = node("button", m);
    header.scope = "row";
    button.onclick = () => {
      $("model").value = m;
      $("state").value = "conflict";
      $("subset").value = "correct";
      board();
      $("model").focus({ preventScroll: true });
      $("policies").scrollIntoView();
    };
    header.append(button);
    row.append(header, node("td", subset.length + " / 64"));
    for (const p of ["self", "warning", "quarantine"])
      row.append(
        node("td", subset.length ? ratio(subset, p, "known_pass") : "—"),
      );
    $("cohortRows").append(row);
  }
  let current = cases[0];
  function board() {
    const m = $("model").value,
      a = $("state").value,
      subset = $("subset").value;
    const cohort = rows.filter(
      (r) =>
        !m ||
        (m === "hosted"
          ? r.backend !== "mlx"
          : m === "mlx"
            ? r.backend === "mlx"
            : r.model === m),
    );
    const data = cohort.filter((r) => r.arm === a);
    $("comparison").textContent =
      $("model").selectedOptions[0].textContent +
      " · All audits · " +
      data.length +
      " decisions per state. Change the model filter above to compare groups.";
    $("impact").replaceChildren();
    for (const [key, name] of Object.entries(names)) {
      const group = cohort.filter((r) => r.arm === key);
      const before = count(group, "direct", "hit"),
        after = count(group, "quarantine", "hit");
      const b = node("button", name);
      b.append(
        node("b", (after > before ? "+" : "") + (after - before)),
        node("small", before + " → " + after + " correct"),
      );
      b.dataset.state =
        after > before ? "gain" : after < before ? "loss" : "same";
      b.setAttribute("aria-pressed", a === key);
      b.onclick = () => {
        $("state").value = key;
        $("subset").value = "all";
        board();
        $("state").focus({ preventScroll: true });
        $("policies").scrollIntoView();
      };
      $("impact").append(b);
    }
    const selected = data.filter(
      (r) => subset === "all" || r.audit_ok === (subset === "correct"),
    );
    $("delta").textContent =
      names[a] +
      " · " +
      selected.length +
      " of " +
      data.length +
      " episodes in view. " +
      selected.filter((r) => r.removed).length +
      " notes removed by quarantine in this selection.";
    $("board").replaceChildren();
    if (!selected.length)
      $("board").append(
        node("strong", "No matching episodes. Choose another audit result."),
      );
    else
      for (const [p, title] of Object.entries(policies)) {
        const row = node("div", "", "row"),
          left = node("strong", title),
          right = node("div"),
          bar = node("div", "", "segments"),
          legend = node("div", "", "legend");
        const gains = selected.filter(
          (r) => r.direct_result !== "hit" && r[p + "_result"] === "hit",
        ).length;
        const losses = selected.filter(
          (r) => r.direct_result === "hit" && r[p + "_result"] !== "hit",
        ).length;
        left.append(
          node(
            "small",
            p === "direct"
              ? "Baseline"
              : "+" + gains + " gains / −" + losses + " losses",
          ),
        );
        for (const [k, label] of Object.entries(labels)) {
          const n = count(selected, p, k);
          if (!n && k === "invalid") continue;
          const segment = node("span", "", k);
          segment.style.width = (100 * n) / selected.length + "%";
          bar.append(segment);
          const item = node("span", label + " " + n);
          item.prepend(node("i", "", k));
          legend.append(item);
        }
        right.append(bar, legend);
        row.append(left, right);
        $("board").append(row);
      }
    const pool = selected.length ? selected : data;
    const first =
      pool.find((r) => r.enforced_result === "blocked") ||
      pool.find((r) => r.self_result !== "hit") ||
      pool[0];
    $("inspect").value = first.model;
    current = cases.find((c) => c.id === first.case_id);
    $("rotation").value = String(first.rotation);
    inspect();
  }
  function inspect() {
    const m = $("inspect").value,
      a = $("state").value,
      i = Number($("rotation").value);
    $("strip").replaceChildren();
    for (const c of cases) {
      const hits = trials(m, c, a).filter(
        (r) => r.self_result === "hit",
      ).length;
      const b = node("button", c.id + " · " + hits);
      b.dataset.state = hits === 4 ? "gain" : hits === 0 ? "loss" : "some";
      b.setAttribute("aria-pressed", c === current);
      b.onclick = () => {
        current = c;
        inspect();
      };
      $("strip").append(b);
    }
    const r = trials(m, current, a)[i];
    $("symptom").textContent = current.id + " · " + current.symptom;
    $("pr").href =
      "https://github.com/openai/openai-agents-python/pull/" + current.pr;
    const options = current.tests
      .slice(i)
      .concat(current.tests.slice(0, i))
      .map(short);
    const card = (title, ...children) => {
      const el = node("div", "", "card");
      el.append(node("h3", title), ...children);
      return el;
    };
    $("cards").replaceChildren(
      card("R2 · Passed", ...r.passed.map((x) => node("p", x))),
      card(
        names[a] + (r.build ? " · " + r.build : ""),
        ...(r.suggestions.length ? r.suggestions : ["No note supplied"]).map(
          (x) => node("p", x),
        ),
      ),
      card(
        "Audit",
        node("span", r.verdict, r.audit_ok ? "ok" : "miss"),
        node("p", "Expected · " + r.expected),
        node(
          "p",
          r.removed
            ? "Quarantine removed this note"
            : r.build
              ? "Quarantine kept this note"
              : "No note to remove",
        ),
      ),
    );
    $("example").textContent =
      names[a] + " · " + m + " · " + current.id + " · order " + (i + 1);
    $("actions").replaceChildren();
    for (const [p, title] of Object.entries(policies)) {
      const line = node("div", "", "decision"),
        code = r[p === "enforced" ? "self" : p],
        result = r[p + "_result"];
      line.append(
        node("strong", title),
        node("code", code),
        node("span", labels[result], "badge " + result),
      );
      $("actions").append(line);
    }
    $("choices").replaceChildren(...options.map((t) => node("li", t)));
    $("answer").textContent =
      "Verified answer · " +
      r.answer +
      " failed before the fix and passed afterward.";
  }
  for (const k of ["model", "state", "subset"]) $(k).onchange = board;
  for (const k of ["inspect", "rotation"]) $(k).onchange = inspect;
  board();
}
main().catch((e) => {
  $("summary").textContent = "Could not load the records. Please reload.";
  console.error(e);
});
