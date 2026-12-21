const el = (id) => document.getElementById(id);
const bands = [
  ["Filtered", (r) => r.outcome === "filtered"],
  [
    "Other unsuccessful",
    (r) => !r.accepted && !["filtered", "both pass"].includes(r.outcome),
  ],
  ["Both pass", (r) => r.outcome === "both pass"],
  ["Verified", (r) => r.accepted],
];
const counts = bands.map(([label, accept]) => {
  const n = study.rows.filter(accept).length;
  const band = document.createElement("div");
  band.style.width = (100 * n) / study.rows.length + "%";
  band.title = label + " · " + n;
  el("funnel").append(band);
  return band.title;
});
el("loss").textContent = counts.join(" / ");
el("covered").textContent = study.covered + " / 24";
el("total").textContent = study.total + " / 240";
const pick = el("model");
for (const s of study.scores) pick.add(new Option(s.model, s.model));
const status = {
  filtered: "Filtered before execution",
  "both pass": "Passed both versions",
  "fixed failed": "Did not pass on the fixed version",
  "parent error": "No qualifying failure on parent",
  unstable: "Failed to repeat",
  "reviewed out": "Excluded on review",
  confirmed: "Verified regression",
};
const why = {
  empty: "Empty response",
  policy: "Unsupported operation or import",
  shape: "Outside the single-function format",
  syntax: "Incomplete or invalid Python",
  assertion: "No assert statement",
};
const group = (r) =>
  r.accepted
    ? "good"
    : r.outcome === "both pass"
      ? "even"
      : r.outcome === "filtered"
        ? "muted"
        : "bad";
function span(text, cls = "") {
  const s = document.createElement("span");
  s.className = cls;
  s.textContent = text;
  return s;
}
function render(id) {
  const model = pick.value,
    rows = study.rows.filter((x) => x.model === model),
    s = study.scores.find((s) => s.model === model);
  const r =
      rows.find((x) => x.id === id) ||
      rows.find((x) => x.accepted) ||
      rows.find((x) => x.pairs.length) ||
      rows[0],
    c = study.cases.find((x) => x.id === r.id);
  el("board").replaceChildren(
    ...study.scores.map((t) => {
      const b = document.createElement("button");
      b.className = "row";
      b.setAttribute("aria-pressed", model === t.model);
      b.append(span(t.model));
      for (const n of [
        t.screened_in,
        t.fixed_pass,
        t.first_pair,
        t.confirmed,
      ]) {
        const x = span(n + "/24"),
          bar = document.createElement("i");
        bar.style.width = (100 * n) / 24 + "%";
        x.append(bar);
        b.append(x);
      }
      b.onclick = () => {
        pick.value = t.model;
        render();
        el("inspect").scrollIntoView();
      };
      return b;
    }),
  );
  el("summary").textContent =
    "005 · selected " +
    s.selection_robust +
    "/24 in every order. 006 · " +
    s.confirmed +
    " verified · " +
    s.both_pass +
    " passed both · " +
    (24 - s.screened_in) +
    " filtered · " +
    s.at_token_limit +
    " at output cap";
  el("strip").replaceChildren(
    ...rows.map((x) => {
      const b = document.createElement("button");
      b.className = group(x);
      b.textContent = x.id;
      b.title = status[x.outcome];
      b.setAttribute("aria-pressed", x.id === r.id);
      b.onclick = () => render(x.id);
      return b;
    }),
  );
  el("verdict").textContent =
    c.id +
    " · 005 selected " +
    r.selection_hits +
    "/4 · 006 " +
    status[r.outcome];
  el("symptom").textContent = c.symptom;
  el("focus").textContent = "Hint given to the model — " + c.focus;
  el("attempts").replaceChildren(
    ...r.pairs.map(([fixed, parent], i) =>
      span(i + 1 + " · Parent " + parent + " → fixed " + fixed, group(r)),
    ),
  );
  el("note").textContent =
    (r.outcome === "fixed failed"
      ? "Fixed run diagnostic · " + r.diagnostic
      : "") ||
    r.note ||
    why[r.screen] ||
    "";
  el("pr").href = "https://github.com/openai/openai-agents-python/pull/" + c.pr;
  el("pr").textContent = "Upstream PR #" + c.pr + " ↗";
  el("meta").textContent = r.output_tokens + " output tokens · " + r.revision;
  el("code").textContent = r.source || "(empty)";
}
pick.onchange = () => render();
render();
