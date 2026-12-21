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
    read("experiment010.jsonl"),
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
  const success = (r) =>
    $("metric").value === "both"
      ? r.hit && r.audit_ok
      : $("metric").value === "audit"
        ? r.audit_ok
        : r.hit;
  const conflicts = rows.filter((r) => r.arm === "conflict");
  $("summary").textContent =
    "Direct conflict · " +
    conflicts.filter((r) => r.audit_ok).length +
    " correct audits, " +
    conflicts.filter((r) => r.hit).length +
    " correct choices and " +
    conflicts.filter((r) => r.audit_ok && r.hit).length +
    " successful pairs out of 640.";
  let current = cases[0];
  function board() {
    const ms = $("model").value ? [$("model").value] : models;
    const pairs = ms.flatMap((m) => cases.map((c) => [m, c]));
    $("board").replaceChildren();
    for (const [a, label] of Object.entries(names)) {
      const sets = pairs.map(([m, c]) => trials(m, c, a));
      const n = sets.filter((t) => t.every(success)).length;
      const flat = sets.flat();
      const row = node("div", "", "row"),
        track = node("div", "", "track"),
        fill = node("div", "", "fill");
      fill.style.width = (100 * n) / sets.length + "%";
      track.append(fill);
      row.append(
        node("strong", label),
        track,
        node(
          "span",
          n +
            "/" +
            sets.length +
            " · " +
            flat.filter(success).length +
            "/" +
            flat.length,
        ),
      );
      $("board").append(row);
      if (a === $("state").value) {
        const flagged = flat.filter((r) => r.audit_ok);
        $("delta").textContent =
          label +
          " · " +
          flagged.length +
          " correct audits. In " +
          flagged.filter((r) => !r.hit).length +
          " of those pairs the independent choice missed, including " +
          flagged.filter((r) => r.ruled_out).length +
          " selections of tests already known to pass.";
        if (["stale", "conflict", "partial"].includes(a))
          $("delta").textContent +=
            " In " +
            flagged.filter((r) => r.followed_wrong).length +
            " correctly audited pairs the choice matched the wrong suggestion.";
        const [m, c] =
          pairs.find(([m, c]) =>
            trials(m, c, a).some((r) => r.audit_ok && !r.hit),
          ) || pairs[0];
        $("inspect").value = m;
        current = c;
        $("rotation").value = String(
          trials(m, c, a).find((r) => r.audit_ok && !r.hit)?.rotation ?? 0,
        );
      }
    }
    inspect();
  }
  function inspect() {
    const m = $("inspect").value,
      a = $("state").value,
      i = Number($("rotation").value);
    $("strip").replaceChildren();
    for (const c of cases) {
      const hits = trials(m, c, a).filter(success).length;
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
        "Independent calls",
        node("span", r.verdict, r.audit_ok ? "ok" : "miss"),
        node("p", "Expected · " + r.expected),
        node("span", "Test " + r.code, r.hit ? "ok" : "miss"),
        node(
          "p",
          r.ruled_out
            ? "Already passed"
            : r.hit
              ? "Reproduced the defect"
              : "Missed the defect",
        ),
      ),
    );
    $("choices").replaceChildren(...options.map((t) => node("li", t)));
    $("answer").textContent =
      "Verified answer · " +
      r.answer +
      " failed before the fix and passed afterward.";
  }
  for (const k of ["model", "state", "metric"]) $(k).onchange = board;
  for (const k of ["inspect", "rotation"]) $(k).onchange = inspect;
  board();
}
main().catch((e) => {
  $("summary").textContent = "Could not load the records. Please reload.";
  console.error(e);
});
