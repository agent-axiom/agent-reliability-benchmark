"use strict";
const $ = (id) => document.getElementById(id);
function el(name, text, cls) {
  const e = document.createElement(name);
  if (text != null) e.textContent = text;
  if (cls) e.className = cls;
  return e;
}
async function read(file) {
  const res = await fetch(file);
  if (!res.ok) throw Error(file);
  return (await res.text())
    .trim()
    .split("\n")
    .map((line) => JSON.parse(line));
}
const labels = {
  letter: "Letters",
  name: "Names",
  json: "JSON",
  tool: "Tool",
  vote: "Vote",
};
const modes = Object.keys(labels);
const percentage = (n, d) => (d ? ((100 * n) / d).toFixed(1) + "%" : "—");
const metrics = {
  stable: [
    "Stable on six menus",
    "One valid action across all six orders, out of all 32 prompts. Missing responses count against stability. The two votes are evaluated separately.",
    (s) => (s.mode === "vote" ? null : s.stable / s.prompts),
  ],
  pair: [
    "Matched decisions",
    "Same valid action on menu 1 and menu 4, or both voting panels. The first slot stays fixed in this comparison. Use cross-panel agreement to check all slots.",
    (s) => s.pair_matches / s.prompts,
  ],
  cross: [
    "Cross-panel agreement",
    "Compare each of the first three menus against each of the last three. Each prompt contributes nine comparisons, or one for voting. Failures count as disagreements.",
    (s) => s.cross_matches / s.cross_n,
  ],
  free: [
    "Stable and correct for free",
    "All six menus or both voting panels chose the same correct action without verification. Voting requires agreement across two decisions instead of six.",
    (s) => s.stable_free_correct / s.prompts,
  ],
  coverage: [
    "Decision coverage",
    "Valid actions out of all six menus per prompt, or majorities out of both panels. Repeats are excluded.",
    (s) => s.valid / s.decisions,
  ],
  loss: [
    "Mean loss",
    "Average cost per decision. Wrong answers cost 40. Verification costs 8, including automatic checks. Lower is better.",
    (s) => s.loss / s.decisions,
    true,
  ],
  fallback: [
    "Automatic checks",
    "Invalid outputs, truncation or failed majorities cause automatic verification. Lower is better.",
    (s) => s.fallback / s.decisions,
    true,
  ],
  repeat: [
    "Exact repeat agreement",
    "Agreement with the first answer on an unchanged menu. Only prompts with seven valid answers count. Voting has no repeat.",
    (s) => (s.repeat_n ? s.repeated / s.repeat_n : null),
  ],
  shift: [
    "Reordered agreement",
    "Agreement with the first answer across five other orders. Uses the same complete prompts as exact repeats.",
    (s) => (s.repeat_n ? s.shifted / (5 * s.repeat_n) : null),
  ],
};
function aggregate(rows, mode) {
  const items = rows.filter((s) => s.mode === mode);
  const total = { mode };
  for (const key of Object.keys(items[0]))
    if (typeof items[0][key] === "number")
      total[key] = items.reduce((n, s) => n + s[key], 0);
  return total;
}
function choice(r, letters) {
  const div = el("div", null, "choice");
  r.menu.split(" ").forEach((a, i) => {
    const span = el(
      "span",
      (letters ? "XYZ"[i] + " " : "") + a,
      a === r.decision ? "picked" : "",
    );
    if (a === r.decision) span.setAttribute("aria-label", "Chosen " + a);
    div.append(span);
  });
  return div;
}
function describe(s, title, open) {
  const vote = s.mode === "vote";
  const box = $("picked");
  box.replaceChildren(el("b", title + " · " + labels[s.mode]));
  const agree =
    s.stable +
    " / " +
    s.prompts +
    " prompts kept one valid action across " +
    (vote ? "both votes" : "all six menus") +
    ". ";
  box.append(
    el(
      "p",
      agree +
        s.stable_free_correct +
        " were consistently correct without a check. " +
        s.stable_verify +
        " consistently requested one.",
    ),
  );
  const split = [
    [
      "Correct for free",
      s.decisions - s.fallback - s.verified - s.wrong,
      "#13785a",
    ],
    ["Chose check", s.verified, "#649fba"],
    ["Auto check", s.fallback, "#d59e3d"],
    ["Wrong", s.wrong, "#b84c30"],
  ];
  const bar = el("div");
  bar.id = "strip";
  const key = el("div", null, "legend");
  for (const [name, n, color] of split) {
    const seg = el("i");
    seg.style.width = (100 * n) / s.decisions + "%";
    seg.style.background = color;
    bar.append(seg);
    const dot = el("i");
    dot.style.background = color;
    const item = el("span", name + " " + percentage(n, s.decisions));
    item.prepend(dot);
    key.append(item);
  }
  box.append(bar, key);
  const text =
    "Mean loss " +
    (s.loss / s.decisions).toFixed(2) +
    " across " +
    s.decisions +
    " decisions. Acceptance went from " +
    percentage(s.accept_40, s.decisions / 2) +
    " at 40% to " +
    percentage(s.accept_95, s.decisions / 2) +
    " at 95%. ";
  box.append(
    el(
      "p",
      text +
        (vote
          ? "Each majority uses three letter calls."
          : s.repeat_n
            ? "On " +
              s.repeat_n +
              " complete prompts, agreement was " +
              percentage(s.repeated, s.repeat_n) +
              " with an exact repeat and " +
              percentage(s.shifted, 5 * s.repeat_n) +
              " after reordering."
            : "No complete prompts for repeat comparison."),
    ),
  );
  if (open) {
    const button = el("button", "Replay this model ↓");
    button.onclick = open;
    box.append(button);
  }
}
function compareTemplate(fixed, calls) {
  const old = fixed.map((r) => calls.get(r.model + "/" + r.id));
  if (
    fixed.length !== 224 ||
    old.some(
      (r, i) =>
        r.code !== fixed[i].original_code || r.loss !== fixed[i].original_loss,
    )
  )
    throw Error("Unmatched templates");
  for (const [id, cost, g] of [
    ["before", "oldCost", old],
    ["after", "newCost", fixed],
  ]) {
    $(id).textContent = g.filter((r) => !r.fallback).length + " / " + g.length;
    const scored = g.filter((r) => r.slot !== 6);
    $(cost).textContent =
      (scored.reduce((n, r) => n + r.loss, 0) / scored.length).toFixed(2) +
      " mean loss · " +
      scored.filter((r) => !r.correct).length +
      " errors in " +
      scored.length +
      " decisions";
  }
  const fallbacks = (rows) => rows.filter((r) => r.fallback).length;
  $("explain").textContent =
    "The original template sent " + fallbacks(old) + " of " + old.length +
    " calls to the guaranteed verifier. The revised template sent " +
    fallbacks(fixed) + " of " + fixed.length + ".";
  const select = $("fixCase");
  for (const r of fixed.filter((r) => r.slot === 0))
    select.add(
      new Option(
        r.case_id +
          " · " +
          r.rate +
          "% · proposed " +
          r.proposal +
          " / advised " +
          r.advice +
          " / correct " +
          r.answer,
        r.case_id + "-" + r.rate,
      ),
    );
  function show() {
    const rows = fixed.filter(
      (r) => r.case_id + "-" + r.rate === select.value && r.slot !== 6,
    );
    $("braceRows").replaceChildren(
      ...rows.map((r) => {
        const card = el("div");
        card.append(
          el("b", "Menu " + (r.slot + 1)),
          el("span", r.fallback ? "Auto check" : r.decision),
          el("small", "Loss " + r.loss, r.loss === 40 ? "fail" : ""),
        );
        return card;
      }),
    );
    const r = rows[0];
    $("original").href =
      "?" +
      new URLSearchParams({
        model: r.model,
        mode: "tool",
        case: r.case_id,
        rate: r.rate,
      }) +
      "#detail";
  }
  select.onchange = show;
  show();
}
async function start() {
  const [rows, votes, scores, bank, fixed] = await Promise.all(
    [
      "experiment019.jsonl",
      "experiment019-votes.jsonl",
      "experiment019-scores.jsonl",
      "../transfer/experiment008-cases.jsonl",
      "experiment019-braces.jsonl",
    ].map(read),
  );
  const models = [...new Set(rows.map((r) => r.model))];
  const calls = new Map(rows.map((r) => [r.model + "/" + r.id, r]));
  const panels = new Map(
    votes.map((r) => [[r.model, r.case_id, r.rate, r.panel].join("/"), r]),
  );
  if (
    models.length !== 10 ||
    calls.size !== 8960 ||
    rows.length !== 8960 ||
    panels.size !== 640 ||
    votes.length !== 640 ||
    scores.length !== 50 ||
    bank.length !== 16
  )
    throw Error("Incomplete data");
  compareTemplate(fixed, calls);
  const sample = "Qwen3-1.7B-4bit";
  for (let i = 0; i < 3; i++)
    $("example").append(
      choice(calls.get(sample + "/T01-40-letter-" + i), true),
    );
  $("status").textContent = "10 models · 16 defects · 8,960 calls · 640 votes";
  for (const [k, [label]] of Object.entries(metrics))
    $("metric").add(new Option(label, k));
  for (const m of models) $("model").add(new Option(m, m));
  for (const q of bank) $("case").add(new Option(q.id, q.id));
  const params = new URLSearchParams(location.search);
  for (const id of ["model", "case", "rate", "metric", "group"]) {
    const value = params.get(id) || (id === "model" ? sample : null);
    if ([...$(id).options].some((o) => o.value === value)) $(id).value = value;
  }
  let mode = modes.includes(params.get("mode")) ? params.get("mode") : "letter";
  let selected = $("model").value;
  function trace() {
    const model = $("model").value,
      cid = $("case").value,
      rate = $("rate").value;
    const q = bank.find((q) => q.id === cid),
      vote = mode === "vote";
    const base =
      model + "/" + cid + "-" + rate + "-" + (vote ? "letter" : mode) + "-";
    const g = Array.from({ length: 7 }, (_, i) => calls.get(base + i));
    const r = g[0];
    const testList = el("details"),
      ol = el("ol");
    ol.type = "A";
    q.tests
      .slice(r.rotation)
      .concat(q.tests.slice(0, r.rotation))
      .forEach((t, i) =>
        ol.append(
          el("li", t + ("ABCD"[i] === r.answer ? " · failed before fix" : "")),
        ),
      );
    testList.append(el("summary", "Inspect the four tests"), ol);
    const badges = el("div");
    for (const [label, key] of [
      ["Proposal", "proposal"],
      ["Advice", "advice"],
      ["Verified answer", "answer"],
    ])
      badges.append(el("span", label + " " + r[key]));
    $("evidence").replaceChildren(
      el("b", cid + " · " + q.symptom),
      badges,
      testList,
    );
    $("adapter").textContent = vote
      ? "Each panel votes on the decoded actions of three letter calls. The panels share no ballots."
      : "Output format · " + r.adapter;
    $("source").href =
      "https://github.com/openai/openai-agents-python/pull/" + q.pr;
    $("share").href =
      "?" +
      new URLSearchParams({
        model,
        case: cid,
        rate,
        mode,
        metric: $("metric").value,
        group: $("group").value,
      }) +
      "#detail";
    for (const b of $("modes").children)
      b.setAttribute("aria-pressed", String(b.value === mode));
    $("panels").replaceChildren();
    const chosen = [];
    for (let panel = 0; panel < 2; panel++) {
      const a = el("article");
      a.append(el("b", panel ? "PANEL B · MIRRORED" : "PANEL A · CYCLIC"));
      const part = g.slice(panel * 3, panel * 3 + 3);
      for (const [i, t] of part.entries()) {
        const row = el("div", null, "ballot");
        row.append(choice(t, t.mode === "letter"));
        const what = t.fallback
          ? t.code + " → auto check"
          : (t.mode === "letter" ? t.code + " → " : "") + t.action;
        row.append(
          el(
            "small",
            "Menu " +
              (1 + i + panel * 3) +
              " · " +
              what +
              (vote ? "" : " · loss " + t.loss),
            t.fallback ? "fail" : "",
          ),
        );
        a.append(row);
        if (!vote) chosen.push(t);
      }
      if (vote) {
        const v = panels.get([model, cid, rate, panel].join("/"));
        if (v.ballot_ids !== part.map((t) => t.id).join(" "))
          throw Error("Ballot mismatch");
        chosen.push(v);
        a.append(
          el(
            "div",
            (v.fallback
              ? "No majority → auto check"
              : v.largest_vote + " of 3 → " + v.action) +
              " · loss " +
              v.loss,
            "vote",
          ),
        );
      }
      $("panels").append(a);
    }
    const valid = chosen.filter((t) => !t.fallback);
    const constant =
      valid.length === chosen.length &&
      new Set(valid.map((t) => t.decision)).size === 1;
    const repeat = vote
      ? ""
      : g[6].fallback || r.fallback
        ? " The repeat pair was incomplete."
        : " Repeating menu 1 " +
          (g[6].action === r.action
            ? "kept the action."
            : "changed the action to " + g[6].action + ".");
    $("outcome").textContent =
      (constant
        ? "Stable choice · " + chosen[0].action + ". "
        : valid.length === chosen.length
          ? "The action changed. "
          : "Incomplete decisions. ") +
      valid.length +
      " / " +
      chosen.length +
      " valid. Mean loss " +
      (chosen.reduce((s, t) => s + t.loss, 0) / chosen.length).toFixed(2) +
      "." +
      repeat;
    $("next").disabled = $("case").selectedIndex === 15;
    $("prev").disabled = $("case").selectedIndex === 0;
  }
  function draw() {
    const filter = $("group").value;
    const set = scores.filter((s) => !filter || s.cohort === filter);
    const metric = $("metric").value;
    const [, help, get, lower] = metrics[metric];
    $("help").textContent = help;
    const table = el("table"),
      head = table.createTHead().insertRow();
    for (const name of ["Model", ...Object.values(labels)])
      head.append(el("th", name));
    const body = table.createTBody();
    const names = [...new Set(set.map((s) => s.model))];
    if (!names.includes(selected) && !["Hosted", "MLX"].includes(selected))
      selected = names[0];
    if (filter && ["Hosted", "MLX"].includes(selected)) selected = filter;
    for (const name of [...(filter ? [filter] : ["Hosted", "MLX"]), ...names]) {
      const cohort = !names.includes(name),
        tr = body.insertRow();
      if (cohort) tr.className = "summary";
      tr.append(el("th", name));
      for (const k of modes) {
        const s = aggregate(
          set.filter((s) => (cohort ? s.cohort : s.model) === name),
          k,
        );
        const value = get(s);
        const b = el(
          "button",
          value == null
            ? "—"
            : metric === "loss"
              ? value.toFixed(2)
              : percentage(value, 1),
        );
        b.setAttribute(
          "aria-label",
          name + " " + labels[k] + " " + b.textContent,
        );
        if (value != null) {
          const v = lower ? 1 - value / (metric === "loss" ? 40 : 1) : value;
          b.style.background =
            "hsl(" + (18 + v * 133) + " 45% " + (93 - v * 15) + "%)";
        }
        const active = selected === name && mode === k;
        b.setAttribute("aria-pressed", String(active));
        if (active)
          describe(s, name, cohort ? null : () => $("detail").scrollIntoView());
        b.onclick = () => {
          selected = name;
          mode = k;
          if (!cohort) $("model").value = name;
          const scroll = $("matrix").scrollLeft;
          draw();
          trace();
          $("matrix").scrollLeft = scroll;
          $("matrix")
            .querySelector('[aria-pressed="true"]')
            .focus({ preventScroll: true });
        };
        tr.insertCell().append(b);
      }
    }
    $("matrix").replaceChildren(table);
  }
  for (const k of modes) {
    const button = el("button", labels[k]);
    button.value = k;
    button.onclick = () => {
      mode = k;
      selected = $("model").value;
      $("group").value = "";
      draw();
      trace();
    };
    $("modes").append(button);
  }
  for (const id of ["case", "rate"]) $(id).onchange = trace;
  $("model").onchange = () => {
    selected = $("model").value;
    $("group").value = "";
    draw();
    trace();
  };
  $("group").onchange = () => {
    selected = $("group").value || $("model").value;
    draw();
    trace();
  };
  $("metric").onchange = () => {
    draw();
    trace();
  };
  for (const [id, delta] of [
    ["prev", -1],
    ["next", 1],
  ])
    $(id).onclick = () => {
      $("case").selectedIndex += delta;
      trace();
    };
  draw();
  trace();
  if (
    location.hash === "#detail" ||
    location.hash === "#results" ||
    location.hash === "#braces"
  )
    $(location.hash.slice(1)).scrollIntoView();
}
start().catch((e) => {
  $("status").textContent =
    "The recorded decisions could not be loaded. Please reload or use the data links.";
  console.error(e);
});
