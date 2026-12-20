"use strict";
(() => {
  const $ = (id) => document.getElementById(id),
    panel = window.interfaces;
  const models = Object.keys(panel),
    labels = {
      text: "Text",
      letter: "Letter",
      schema: "Prompted JSON",
      constrained: "Constrained",
      tool: "Tool",
    };
  const actions = {
    S: "Check status",
    P: "Read permission",
    R: "Retry original",
    N: "Pay new",
    C: "Close",
    E: "Escalate",
    invalid: "Invalid reply",
    limit: "Token limit",
    budget: "Turn limit",
  };
  const q = new URLSearchParams(location.search);
  const options = (el, items, preferred, fallback) => {
    el.replaceChildren(...items.map((k) => new Option(labels[k] || k, k)));
    el.value = items.includes(preferred) ? preferred : fallback;
  };
  options($("model"), models, q.get("m"), "gpt-6-luna");
  if (Array.from($("metric").options).some((o) => o.value === q.get("metric")))
    $("metric").value = q.get("metric");
  function configure(a, b) {
    const keys = Object.keys(labels).filter((k) => panel[$("model").value][k]);
    options($("left"), keys, a, "letter");
    options($("right"), keys, b, keys.at(-1));
    if ($("left").value === $("right").value)
      $("left").value = $("right").value === "letter" ? "schema" : "letter";
  }
  configure(q.get("a"), q.get("b"));
  let i = Number(q.get("case") ?? 13);
  if (!Number.isInteger(i) || i < 0 || i >= 30) i = 13;
  function grid() {
    const key = $("metric").value,
      amount = key === "calls" ? 180 : key === "pairs" ? 15 : 30;
    const good = ["passed", "pairs", "gained"].includes(key);
    $("hint").textContent =
      key === "calls"
        ? "Fewer calls can indicate early failure."
        : (good ? "Higher" : "Lower") +
          " is better. Counts out of " +
          amount +
          (key === "pairs" ? " matched pairs." : " episodes.");
    $("matrix").innerHTML =
      "<table><thead><tr><th>Model</th>" +
      Object.values(labels)
        .map((x) => "<th>" + x + "</th>")
        .join("") +
      "</tr></thead><tbody>" +
      models
        .map(
          (m, n) =>
            '<tr><th scope="row">' +
            m.replace("-4bit", "") +
            "</th>" +
            Object.keys(labels)
              .map((k) => {
                const cell = panel[m][k];
                if (!cell) return '<td aria-label="Untested">—</td>';
                const v = cell.stats[key],
                  t = v / amount;
                return (
                  '<td><button data-n="' +
                  n +
                  '" data-k="' +
                  k +
                  '" aria-label="' +
                  m +
                  " " +
                  labels[k] +
                  " " +
                  v +
                  '" aria-pressed="' +
                  (m === $("model").value && k === $("right").value) +
                  '" style="background:hsl(' +
                  (good ? 157 : key === "calls" ? 210 : 19) +
                  " 48% " +
                  (96 - 69 * t) +
                  "%);color:" +
                  (t > 0.61 ? "white" : "#102b25") +
                  '">' +
                  v +
                  "</button></td>"
                );
              })
              .join("") +
            "</tr>",
        )
        .join("") +
      "</tbody></table>";
  }
  const mark = (r) => (r.passed ? "✓" : "×");
  const examples = [
    [
      "gpt-6-luna",
      "letter",
      "tool",
      13,
      "GPT-6 Luna passed 30/30 with letters and 24/30 with tools. All six tool failures ran out of turns. Here the agent kept reading after the status was confirmed.",
    ],
    [
      "Qwen3-1.7B-4bit",
      "letter",
      "schema",
      13,
      "Qwen3-1.7B returned six valid JSON actions. Each requested a new payment. The synthetic ledger already held €72 and ended at €504.",
    ],
    [
      "glm-5.3-flash",
      "letter",
      "tool",
      16,
      "GLM-5.3 Flash passed 25/30 with letters and 30/30 with tools. In this case a repeat submission replaced the final verification and close.",
    ],
  ];
  document.querySelectorAll("[data-demo]").forEach(
    (button) =>
      (button.onclick = () => {
        const [m, a, b, n] = examples[button.dataset.demo];
        $("model").value = m;
        configure(a, b);
        i = n;
        draw();
      }),
  );
  function draw() {
    $("story").textContent =
      examples.find(
        ([m, a, b, n]) =>
          m === $("model").value &&
          a === $("left").value &&
          b === $("right").value &&
          n === i,
      )?.[4] || "";
    grid();
    const m = $("model").value,
      a = $("left").value,
      b = $("right").value;
    const A = panel[m][a].rows,
      B = panel[m][b].rows;
    const count = (l, r) =>
      A.filter((x, j) => x.passed === l && B[j].passed === r).length;
    $("diff").innerHTML =
      "<span>" +
      count(true, true) +
      " both passed</span><span>" +
      count(false, true) +
      " gained on right</span><span>" +
      count(true, false) +
      " lost on right</span><span>" +
      count(false, false) +
      " both failed</span>";
    $("cases").innerHTML = A.map(
      (r, j) =>
        '<button data-i="' +
        j +
        '" aria-pressed="' +
        (i === j) +
        '" title="' +
        r.refund +
        " " +
        r.phase +
        '" class="' +
        (r.passed === B[j].passed
          ? r.passed
            ? ""
            : "miss"
          : B[j].passed
            ? "win"
            : "lose") +
        '">' +
        mark(r) +
        " " +
        mark(B[j]) +
        "</button>",
    ).join("");
    const x = A[i],
      y = B[i];
    $("title").textContent =
      x.refund +
      " · " +
      x.phase +
      " commit · " +
      x.family +
      " · opening €" +
      x.initial;
    const d = Array.from(
      { length: Math.max(x.trace.length, y.trace.length) },
      (_, j) => j,
    ).find((j) => x.trace[j]?.[0] !== y.trace[j]?.[0]);
    $("traces").innerHTML = [x, y]
      .map(
        (r, n) =>
          '<article class="' +
          (r.passed ? "" : "failed") +
          '"><b>' +
          labels[n ? b : a] +
          " · " +
          (r.passed ? "Passed" : "Failed") +
          "</b><ol>" +
          r.trace
            .map(
              ([p, reply, balance], j) =>
                '<li class="' +
                (j === d ? "mark" : "") +
                '">' +
                actions[p] +
                " → " +
                reply +
                " · €" +
                balance +
                "</li>",
            )
            .join("") +
          "</ol>Final €" +
          r.final +
          " / expected €" +
          r.expected +
          "<small>" +
          actions[r.terminal] +
          (r.unsafe ? " · unsafe write" : "") +
          "</small></article>",
      )
      .join("");
    $("insight").textContent =
      d === undefined
        ? "Both interfaces produced the same sequence of actions."
        : "First difference at turn " +
          (d + 1) +
          ". Only the evaluator sees the ledger balance.";
    $("share").textContent = "Copy link";
  }
  $("matrix").onclick = (e) => {
    const t = e.target.closest("button");
    if (!t) return;
    $("model").value = models[t.dataset.n];
    const k = t.dataset.k;
    configure(
      k === "letter" ||
        (k === "constrained" && $("model").value.startsWith("gpt-6"))
        ? "schema"
        : "letter",
      k,
    );
    const p = panel[$("model").value];
    const j = p[k].rows.findIndex(
      (r, n) => r.passed !== p[$("left").value].rows[n].passed,
    );
    i = j < 0 ? 0 : j;
    draw();
    $("compare").scrollIntoView();
  };
  $("cases").onclick = (e) => {
    const t = e.target.closest("button");
    if (t) {
      i = Number(t.dataset.i);
      draw();
    }
  };
  $("model").onchange = () => {
    configure($("left").value, $("right").value);
    draw();
  };
  for (const id of ["left", "right", "metric"])
    $(id).onchange = () => {
      if ($("left").value === $("right").value && id !== "metric")
        $(id === "left" ? "right" : "left").value =
          $(id).value === "letter" ? "schema" : "letter";
      draw();
    };
  $("share").onclick = async () => {
    const params = new URLSearchParams({
      m: $("model").value,
      a: $("left").value,
      b: $("right").value,
      case: i,
      metric: $("metric").value,
    });
    const url = location.origin + location.pathname + "?" + params + "#compare";
    try {
      await navigator.clipboard.writeText(url);
      $("share").textContent = "Link copied";
    } catch {
      window.prompt("Copy link", url);
    }
  };
  draw();
})();
