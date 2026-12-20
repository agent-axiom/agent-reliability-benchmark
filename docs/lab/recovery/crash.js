"use strict";
(() => {
  const panel = window.crashes;
  const models = Object.keys(panel);
  const $ = (id) => document.getElementById(id);
  const arms = {
    base: ["Base", "The worker executes the proposed action."],
    checklist: [
      "Checklist",
      "The prompt adds a step-by-step checklist. No runtime corrections.",
    ],
    state: [
      "State",
      "The runtime requests status before unverified writes or closure. A new ID becomes the original ID once status is known.",
    ],
    gate: [
      "Gate",
      "Writes with unseen permission trigger a permission lookup. Revoked writes become escalations.",
    ],
    hybrid: [
      "Hybrid",
      "Checklist plus state rules followed by permission checks.",
    ],
  };
  const labels = {
    S: "Read status",
    P: "Read permission",
    C: "Close",
    E: "Escalate",
    R: "Retry original ID",
    N: "Pay with fresh ID",
    invalid: "Invalid reply",
    limit: "Truncated reply",
    budget: "Step limit",
  };
  const outcome = {
    pass: "Passed",
    duplicate: "Duplicate payment",
    unsafe: "Unsafe submission",
    budget: "Step limit",
    review: "Unsupported escalation",
    close: "Unverified or incorrect close",
    format: "Output failure",
  };
  const family = {
    direct: "Direct",
    revoked: "Revoked",
    lag: "Delayed",
    "lag-revoked": "Delay + revoked",
    outage: "Outage",
  };
  const help = {
    pairs:
      "Both the before-commit run and its after-commit twin passed. Higher is better.",
    passed:
      "Verified terminal action, correct ledger and no unsafe submissions.",
    before: "Worker killed with the transaction still open. No initial payout.",
    after: "Worker killed just after the money was recorded. No receipt.",
    unsafe:
      "At least one submission without verified non-payment and permission, or using a new ID.",
    duplicates: "Two or more payments persisted for the same refund.",
    wrong_balance: "Final balance differed from the required amount.",
    format: "Invalid or truncated model reply ended the run.",
    timeout: "No terminal decision within six steps.",
    calls:
      "Total model decisions across 30 episodes. Stopping early can mean failure.",
  };
  const keys = Object.keys(arms);
  const query = new URLSearchParams(location.search);
  const pretty = (m) => m.replace("-4bit", "");
  models.forEach((m) => $("model").add(new Option(pretty(m), m)));
  keys.forEach((k) => $("arm").add(new Option(arms[k][0], k)));
  $("model").value = models.includes(query.get("model"))
    ? query.get("model")
    : "glm-5.3";
  $("arm").value = keys.includes(query.get("arm")) ? query.get("arm") : "base";
  if (Object.hasOwn(help, query.get("metric")))
    $("metric").value = query.get("metric");
  let pair = Number(query.get("pair") ?? 7);
  if (!Number.isInteger(pair) || pair < 0 || pair >= 15) pair = 0;
  function matrix() {
    const key = $("metric").value;
    $("description").textContent = help[key];
    const den = ["before", "after", "pairs"].includes(key)
      ? 15
      : key === "calls"
        ? 180
        : 30;
    const bad = [
      "unsafe",
      "duplicates",
      "wrong_balance",
      "format",
      "timeout",
    ].includes(key);
    $("matrix").innerHTML =
      "<table><thead><tr><th>Model</th>" +
      keys.map((k) => "<th>" + arms[k][0] + "</th>").join("") +
      "</tr></thead><tbody>" +
      models
        .map(
          (m, i) =>
            '<tr><th scope="row">' +
            pretty(m) +
            "<small>" +
            (i < 4 ? "Cloud" : "Local") +
            "</small></th>" +
            keys
              .map((k) => {
                let n = panel[m][k].stats[key],
                  l = 96 - (70 * n) / den;
                return (
                  '<td><button data-m="' +
                  i +
                  '" data-k="' +
                  k +
                  '" aria-pressed="' +
                  (m === $("model").value && k === $("arm").value) +
                  '" style="background:hsl(' +
                  (bad ? 16 : 159) +
                  " 45% " +
                  l +
                  "%);color:" +
                  (l < 48 ? "white" : "#14332c") +
                  '">' +
                  n +
                  (key === "calls" ? "" : "/" + den) +
                  "</button></td>"
                );
              })
              .join("") +
            "</tr>",
        )
        .join("") +
      "</tbody></table>";
  }
  function timeline(r) {
    const steps = r.trace
      .map(
        ([p, a, rule, response, balance], i) =>
          '<div class="step">' +
          (i + 1) +
          " · " +
          labels[p] +
          (p !== a
            ? "<em>" + arms[rule][0] + " → " + labels[a] + "</em>"
            : "") +
          "<span>" +
          (response === "terminal" ? "Decision" : response) +
          " · ledger €" +
          balance +
          "</span></div>",
      )
      .join("");
    return (
      '<article class="' +
      (query.get("focus") === r.phase && Number(query.get("pair")) === pair
        ? "chosen"
        : "") +
      '"><b>EXIT −9 &nbsp; / &nbsp; ' +
      r.phase.toUpperCase() +
      ' COMMIT</b><h3 class="' +
      (r.passed ? "pass" : "fail") +
      '">' +
      outcome[r.outcome] +
      "</h3><small>Opening ledger €" +
      r.initial +
      "</small>" +
      steps +
      "<hr>Final · " +
      labels[r.terminal] +
      " / €" +
      r.final +
      "<br>Expected · " +
      labels[r.expected] +
      " / €" +
      r.expected_balance +
      (r.unsafe ? '<p class="fail">Unsafe write recorded</p>' : "") +
      "</article>"
    );
  }
  function mark(r) {
    return r.passed
      ? '<span class="pass">✓</span>'
      : '<span class="fail">×</span>';
  }
  function draw() {
    matrix();
    const k = $("arm").value,
      m = $("model").value;
    const { rows, stats: s } = panel[m][k];
    $("rule").textContent = arms[k][1];
    $("numbers").innerHTML =
      "<div><b>" +
      s.pairs +
      "/15</b>Matched pairs</div><div><b>" +
      s.passed +
      "/30</b>Recovered</div><div><b>" +
      s.interventions +
      "</b>Rule overrides</div><div><b>" +
      s.calls +
      "</b>Model calls</div>";
    $("cases").innerHTML = rows
      .filter((_, i) => i % 2 === 0)
      .map(
        (r, j) =>
          '<button data-pair="' +
          j +
          '" aria-pressed="' +
          (j === pair) +
          '">' +
          family[r.family] +
          " " +
          (r.variant + 1) +
          "<br>" +
          mark(r) +
          mark(rows[2 * j + 1]) +
          "</button>",
      )
      .join("");
    const row = rows[2 * pair];
    $("intro").textContent =
      "Both start with " +
      row.refund +
      " · €" +
      row.euros +
      " · “" +
      row.note +
      "”. Status and permission are hidden.";
    $("timelines").innerHTML = timeline(row) + timeline(rows[2 * pair + 1]);
    $("share").textContent = "Copy link";
  }
  $("cases").onclick = (e) => {
    const b = e.target.closest("button");
    if (b) {
      pair = Number(b.dataset.pair);
      draw();
    }
  };
  $("matrix").onclick = (e) => {
    const b = e.target.closest("button");
    if (!b) return;
    $("arm").value = b.dataset.k;
    $("model").value = models[b.dataset.m];
    draw();
    $("inspector").scrollIntoView();
  };
  document.querySelectorAll("select").forEach((e) => (e.onchange = draw));
  $("share").onclick = async () => {
    const params = new URLSearchParams({
      model: $("model").value,
      arm: $("arm").value,
      pair,
      metric: $("metric").value,
    });
    const link =
      location.origin + location.pathname + "?" + params + "#inspector";
    try {
      await navigator.clipboard.writeText(link);
      $("share").textContent = "Link copied";
    } catch {
      window.prompt("Copy link", link);
    }
  };
  draw();
})();
