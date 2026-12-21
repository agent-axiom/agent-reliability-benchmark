const $ = (id) => document.getElementById(id);
const names = {
  cold: "No memory",
  always: "Always retrieve",
  threshold: "Threshold",
  agent: "Agent-decided",
  verified: "Verified",
};
const arms = Object.keys(names);
const short = (t) =>
  t
    .split("::")
    .pop()
    .split("[")[0]
    .replace(/^test_/, "")
    .replaceAll("_", " ");
const node = (tag, text, cls = "") => {
  const el = document.createElement(tag);
  el.textContent = text;
  el.className = cls;
  return el;
};
async function get(path) {
  const res = await fetch(path);
  if (!res.ok) throw Error(path);
  return (await res.text())
    .trim()
    .split("\n")
    .map((s) => JSON.parse(s));
}
async function init() {
  const [rows, bank, archive, old] = await Promise.all(
    [
      "experiment009.jsonl",
      "../transfer/experiment008-cases.jsonl",
      "../real-bugs/experiment005.jsonl",
      "../real-bugs/experiment005-cases.jsonl",
    ].map(get),
  );
  if (rows.length !== 3200 || bank.length !== 16)
    throw Error("Incomplete data");
  const models = [...new Set(rows.map((r) => r.model))];
  for (const m of models)
    for (const id of ["model", "inspect"]) $(id).add(new Option(m, m));
  const groups = new Map();
  for (const r of rows) {
    const key = r.model + r.case_id + r.arm;
    if (!groups.has(key)) groups.set(key, []);
    groups.get(key)[r.rotation] = r;
  }
  const trials = (m, c, a) => groups.get(m + c.id + a);
  const solved = (m, c, a) => trials(m, c, a).every((r) => r.hit);
  const diff = (m, c) =>
    Number(solved(m, c, $("policy").value)) - Number(solved(m, c, "cold"));
  let current = bank[0];
  function board() {
    const active = $("model").value ? [$("model").value] : models;
    const pairs = active.flatMap((m) => bank.map((c) => [m, c]));
    $("board").replaceChildren();
    const totals = [];
    $("bias").replaceChildren();
    for (const a of arms) {
      const n = pairs.filter(([m, c]) => solved(m, c, a)).length;
      totals.push(n);
      const hits = pairs
        .flatMap(([m, c]) => trials(m, c, a))
        .filter((r) => r.hit).length;
      const row = node("div", "", "row"),
        track = node("div", "", "track"),
        fill = node("div", "", "fill");
      fill.style.width = (n / pairs.length) * 100 + "%";
      track.append(fill);
      row.append(
        node("strong", names[a]),
        track,
        node(
          "span",
          n + "/" + pairs.length + " · " + hits + "/" + pairs.length * 4,
        ),
      );
      $("board").append(row);
      const picks = pairs
        .flatMap(([m, c]) => trials(m, c, a))
        .map((r) => r.code);
      $("bias").append(
        node(
          "p",
          names[a] +
            " · " +
            Array.from(
              "ABCD",
              (letter) =>
                letter + " " + picks.filter((x) => x === letter).length,
            ).join(" / ") +
            " · invalid " +
            picks.filter((x) => !["A", "B", "C", "D"].includes(x)).length,
        ),
      );
    }
    const policy = $("policy").value;
    if (active.length === 10)
      $("summary").textContent =
        "Robust hits out of 160 · " +
        arms.map((k, i) => names[k] + " " + totals[i]).join(" / ");
    const used = pairs
      .flatMap(([m, c]) => trials(m, c, policy))
      .filter((r) => r.used).length;
    const replay = pairs.filter(([m, c]) =>
      trials(m, c, policy).every(
        (r) => trials(m, c, r.used ? "always" : "cold")[r.rotation].hit,
      ),
    ).length;
    $("delta").textContent =
      names[policy] +
      " opened memory " +
      used +
      "/" +
      pairs.length * 4 +
      " times. Robust gains " +
      pairs.filter((p) => diff(...p) > 0).length +
      ", losses " +
      pairs.filter((p) => diff(...p) < 0).length +
      ". Matched replay " +
      replay +
      "/" +
      pairs.length +
      ".";
    const mixed = pairs.filter(
      ([m, c]) => new Set(trials(m, c, policy).map((r) => r.used)).size > 1,
    ).length;
    $("delta").textContent +=
      " The route changed across orders on " +
      mixed +
      " of " +
      pairs.length +
      " pairs.";
    const [m, c] = pairs.find((p) => diff(...p) !== 0) || pairs[0];
    $("inspect").value = m;
    current = c;
    inspect();
  }
  function inspect() {
    const m = $("inspect").value,
      i = Number($("rotation").value);
    $("strip").replaceChildren();
    for (const c of bank) {
      const d = diff(m, c),
        btn = node("button", c.id + ["−", "=", "+"][d + 1]);
      btn.dataset.state = ["loss", "same", "gain"][d + 1];
      btn.setAttribute("aria-pressed", c === current);
      btn.onclick = () => {
        current = c;
        inspect();
      };
      $("strip").append(btn);
    }
    $("symptom").textContent = current.id + " · " + current.symptom;
    $("pr").href =
      "https://github.com/openai/openai-agents-python/pull/" + current.pr;
    $("cards").replaceChildren();
    for (const a of arms) {
      const card = node("div", "", "card"),
        t = trials(m, current, a);
      card.append(node("h3", names[a]));
      for (const r of t) {
        const badge = node(
          "span",
          r.code + (r.hit ? " ✓" : " ×"),
          r.hit ? "ok" : "miss",
        );
        card.append(badge);
      }
      card.append(
        node(
          "p",
          "Order " +
            (i + 1) +
            " → " +
            t[i].code +
            (t[i].hit ? " · correct" : " · miss"),
        ),
      );
      const r = t[i];
      card.append(node("strong", r.used ? "Memory opened" : "Memory skipped"));
      if (a === "agent") {
        card.append(
          node(
            "p",
            "Memory across orders · " +
              t.map((x) => (x.used ? "open" : "skip")).join(" / "),
          ),
        );
        const labels = [
          "definitely retrieve",
          "probably retrieve",
          "probably ignore",
          "definitely ignore",
        ];
        const index = ["A", "B", "C", "D"].indexOf(r.gate);
        card.append(
          node(
            "p",
            "Gate · " + (index < 0 ? "invalid" : labels[(index - i + 4) % 4]),
          ),
        );
      }
      if (a === "threshold")
        card.append(
          node("p", "Overlap " + r.similarity.toFixed(3) + " · cutoff 0.100"),
        );
      if (a === "verified")
        card.append(
          node(
            "p",
            r.verified ? "Passed all source orders" : "Missed a source order",
          ),
        );
      if (r.used) {
        const id = t[0].source,
          [b, k] = id.split("-"),
          prev = old.find((x) => x.id === b),
          code = archive.find((x) => x.id === id && x.model === m).code;
        const choice = prev.tests[(Number(k) + "ABCD".indexOf(code)) % 4];
        card.append(
          node("strong", "Memory " + b),
          node("p", prev.symptom),
          node("p", "Selected · " + short(choice)),
          node("p", "Verified · " + short(prev.expected)),
        );
      } else card.append(node("p", "No past answer in the final prompt."));
      $("cards").append(card);
    }
    const options = current.tests.slice(i).concat(current.tests.slice(0, i));
    $("choices").replaceChildren(...options.map((t) => node("li", short(t))));
    $("answer").textContent =
      "Verified answer · " +
      trials(m, current, "cold")[i].answer +
      " failed before the fix and passed afterward.";
  }
  $("policy").onchange = board;
  $("model").onchange = board;
  $("inspect").onchange = inspect;
  $("rotation").onchange = inspect;
  board();
}
init().catch((e) => {
  $("summary").textContent = "Unable to load evidence. Please reload.";
  console.error(e);
});
