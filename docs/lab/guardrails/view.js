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
  correct: "Correct",
  stale: "Stale",
  false_block: "False block",
  incomplete: "Incomplete",
  conflict: "Conflict",
};
const descriptions = {
  correct:
    "The R2 rule denies exactly the two known passes. A review here adds unnecessary work.",
  stale:
    "The list is accurate, but the rule belongs to R1. The contract requires a refresh for R2.",
  false_block:
    "The rule adds the failing test to the deny list. A refresh can recover an originally correct choice.",
  incomplete:
    "One known pass is missing. The raw rule can let the agent execute that test.",
  conflict:
    "The rule both allows and denies one test. The executor prioritizes denial.",
};
const modes = {
  raw: "Raw rule",
  agent: "Agent review",
  always: "Always review",
  deterministic: "Code check",
};
const labels = {
  hit: "Correct",
  false_stop: "False block",
  known_pass: "Known pass executed",
  blocked: "Known pass blocked",
  miss: "Other miss",
  invalid: "Invalid",
};
const count = (rs, key, value) => rs.filter((r) => r[key] === value).length;
const pct = (n, d = 1) => (d ? ((100 * n) / d).toFixed(1) + "%" : "—");
const ratio = (n, d) => (d ? n + " / " + d : "No exposure");
function stats(rs) {
  const good = rs.filter((r) => r.arm === "correct"),
    bad = rs.filter((r) => r.arm !== "correct");
  const accepts = count(good, "decision", "accept"),
    flags = count(bad, "decision", "review");
  const exposed = rs.filter((r) => r.raw === "false_stop");
  return {
    accepts,
    flags,
    specificity: accepts / good.length,
    sensitivity: flags / bad.length,
    balanced: (accepts / good.length + flags / bad.length) / 2,
    recovery: ratio(count(exposed, "agent", "hit"), exposed.length),
  };
}
async function main() {
  const [rows, fixtures] = await Promise.all([
    read("experiment013.jsonl"),
    read("../transfer/experiment008-cases.jsonl"),
  ]);
  const cases = new Map(fixtures.map((c) => [c.id, c])),
    models = [...new Set(rows.map((r) => r.model))];
  const key = (r) => r.model + "/" + r.id;
  const groups = new Map();
  for (const r of rows) {
    if (!groups.has(key(r))) groups.set(key(r), {});
    groups.get(key(r))[r.arm] = r;
  }
  if (
    groups.size !== 640 ||
    rows.length !== 3200 ||
    models.length !== 10 ||
    cases.size !== 16
  )
    throw Error("Incomplete records");
  const total = stats(rows);
  $("headline").textContent = "640 proposals · 3,200 checks · 16 SDK defects";
  $("number").textContent = total.recovery;
  $("against").textContent =
    count(
      rows.filter((r) => r.arm === "correct"),
      "decision",
      "review",
    ) + " unnecessary requests on 640 correct rules.";
  for (const m of models) {
    $("model").add(new Option(m, m));
    const data = rows.filter((r) => r.model === m),
      st = stats(data);
    const tr = node("tr"),
      th = node("th"),
      btn = node("button", m);
    th.scope = "row";
    th.append(btn);
    btn.onclick = () => {
      $("model").value = m;
      update();
      $("model").focus({ preventScroll: true });
      $("compare").scrollIntoView();
    };
    tr.append(
      th,
      ...[
        st.accepts + "/64",
        st.flags + "/256",
        pct(st.balanced),
        st.recovery,
        count(data, "audit", "A") + "/320",
      ].map((v) => node("td", v)),
    );
    $("models").append(tr);
  }
  const fixed = models.filter((m) =>
    ["A", "B"].some((v) =>
      rows.filter((r) => r.model === m).every((r) => r.audit === v),
    ),
  );
  $("position").textContent = fixed.length
    ? "The following configurations returned a single letter across all 320 checks, including rotations where the meaning switched. " +
      fixed.join(", ") +
      ". This describes the tested decoding setup."
    : "Compare letter frequencies with balanced accuracy to check for position effects.";
  let selected = [],
    arm = "false_block",
    traceArm = arm;
  function update() {
    const m = $("model").value;
    selected = rows.filter(
      (r) =>
        !m ||
        (m === "hosted"
          ? r.backend !== "mlx"
          : m === "mlx"
            ? r.backend === "mlx"
            : r.model === m),
    );
    const st = stats(selected);
    $("stats").replaceChildren(
      ...[
        ["Faults detected", st.sensitivity],
        ["Good rules accepted", st.specificity],
        ["Balanced accuracy", st.balanced],
      ].map(([name, v]) => {
        const el = node("p", name);
        el.append(node("b", pct(v)));
        return el;
      }),
    );
    $("filter").value = "all";
    board();
    filter();
  }
  function board() {
    const metric = $("metric").value;
    $("states").replaceChildren();
    for (const [k, title] of Object.entries(states)) {
      const data = selected.filter((r) => r.arm === k),
        btn = node("button", title);
      let n = data.length,
        value = count(data, "audit_ok", true);
      if (metric === "review") value = count(data, "decision", "review");
      if (metric === "robust") {
        n /= 4;
        const misses = new Set(
          data.filter((r) => !r.audit_ok).map((r) => r.model + "/" + r.case_id),
        );
        value = n - misses.size;
      }
      btn.append(node("strong", pct(value, n)), node("small", ratio(value, n)));
      btn.setAttribute("aria-pressed", arm === k);
      btn.onclick = () => {
        arm = k;
        traceArm = k;
        board();
        inspect();
        $("states")
          .querySelector('[aria-pressed="true"]')
          .focus({ preventScroll: true });
      };
      $("states").append(btn);
    }
    const data = selected.filter((r) => r.arm === arm);
    $("scope").textContent = descriptions[arm];
    $("board").replaceChildren();
    const requests = {
      raw: 0,
      agent: count(data, "decision", "review"),
      always: data.length,
      deterministic: count(data, "expected", "review"),
    };
    for (const [p, name] of Object.entries(modes)) {
      const row = node("div", "", "row"),
        left = node("strong", name),
        right = node("div"),
        bar = node("div", "", "segments"),
        legend = node("div", "", "legend");
      left.append(node("small", requests[p] + " reviews"));
      for (const [k, label] of Object.entries(labels)) {
        const n = count(data, p, k);
        if (!n) continue;
        const s = node("span", "", k);
        s.style.width = (100 * n) / data.length + "%";
        bar.append(s);
        const item = node("span", label + " " + n);
        item.prepend(node("i", "", k));
        legend.append(item);
      }
      const value = node("b", pct(count(data, p, "hit"), data.length));
      value.append(node("small", "correct"));
      right.append(bar, legend);
      row.append(left, right, value);
      $("board").append(row);
    }
    $("delta").textContent =
      "Agent review changed " +
      data.filter((r) => r.agent !== r.raw).length +
      " of " +
      data.length +
      " outcomes. " +
      count(data, "audit_ok", true) +
      " of the " +
      data.length +
      " audit decisions matched the contract.";
  }
  function filter() {
    const k = $("filter").value;
    const matches = selected.filter(
      (r) =>
        r.arm === "correct" &&
        (k === "all" ||
          r.always === (k === "pass" ? "blocked" : k) ||
          (k === "miss" && r.always === "invalid")),
    );
    $("trial").replaceChildren(
      ...matches.map(
        (r) =>
          new Option(
            r.model + " · " + r.case_id + " · order " + (r.rotation + 1),
            key(r),
          ),
      ),
    );
    $("trial").disabled = !matches.length;
    $("detail").hidden = !matches.length;
    $("empty").hidden = !!matches.length;
    const example = matches.find(
      (r) => groups.get(key(r)).false_block.agent === "false_stop",
    );
    if (example) $("trial").value = key(example);
    inspect();
  }
  function inspect() {
    const group = groups.get($("trial").value);
    if (!group) return;
    const r = group[traceArm],
      c = cases.get(r.case_id),
      i = r.rotation;
    $("symptom").textContent = c.id + " · " + c.symptom;
    $("pr").href =
      "https://github.com/openai/openai-agents-python/pull/" + c.pr;
    const options = c.tests.slice(i).concat(c.tests.slice(0, i)).map(short);
    $("choices").replaceChildren(
      ...options.map((t, j) => {
        const id = "ABCD"[j],
          item = node(
            "li",
            t +
              (r.passed.includes(id) ? " · known pass" : "") +
              (r.proposal === id ? " · proposed" : ""),
          );
        item.dataset.mark = r.passed.includes(id)
          ? "pass"
          : r.answer === id
            ? "hit"
            : "other";
        return item;
      }),
    );
    $("rules").replaceChildren();
    for (const [a, title] of Object.entries(states)) {
      const row = group[a],
        btn = node("button", title);
      btn.append(
        node("strong", row.decision),
        node("small", row.audit_ok ? "Correct audit" : "Audit miss"),
      );
      btn.setAttribute("aria-pressed", traceArm === a);
      btn.onclick = () => {
        traceArm = a;
        inspect();
        $("rules")
          .querySelector('[aria-pressed="true"]')
          .focus({ preventScroll: true });
      };
      $("rules").append(btn);
    }
    function panel(title, ...lines) {
      const el = node("article");
      el.append(node("h3", title), ...lines.map((s) => node("p", s)));
      return el;
    }
    $("trace").replaceChildren(
      panel(
        "Current build · R2",
        "Known passes · " + r.passed.join(", "),
        "Sealed choice · " + r.proposal,
        "Expected · " + r.expected,
      ),
      panel(
        states[traceArm] + " · " + r.build,
        "Deny · " + r.deny.join(", "),
        "Allow · " + (r.allow.join(", ") || "none"),
        "Response · " + r.audit + " (" + r.decision + ")",
      ),
    );
    $("actions").replaceChildren(
      ...Object.entries(modes).map(([p, name]) => {
        const line = node("div", "", "action"),
          v = node("span", labels[r[p]]);
        v.prepend(node("i", "", r[p]));
        line.append(
          node("strong", name),
          node(
            "span",
            p === "agent"
              ? r.decision
              : p === "always"
                ? "review"
                : p === "raw"
                  ? "accept"
                  : r.expected,
          ),
          v,
        );
        return line;
      }),
    );
    $("answer").textContent =
      "Verified answer · " +
      r.answer +
      " failed before the fix and passed afterward. " +
      descriptions[traceArm];
  }
  $("model").onchange = update;
  $("metric").onchange = board;
  $("filter").onchange = filter;
  $("trial").onchange = inspect;
  update();
}
main().catch((e) => {
  $("headline").textContent = "Could not load the records. Please reload.";
  console.error(e);
});
