const $ = (id) => document.getElementById(id);
const names = {
  retry: "Fresh retry",
  review: "Self-review",
  feedback: "Execution feedback",
  repository: "Repository context",
};
const desc = {
  retry:
    "Original prompt with a fresh attempt instruction. No draft or diagnostics.",
  review: "Review the first draft without seeing execution results.",
  feedback:
    "Self-review plus old pytest diagnostics or a static rejection reason.",
  repository:
    "Execution feedback plus a related example from the old test module when available.",
};
async function get(url) {
  const res = await fetch(url);
  if (!res.ok) throw Error(url);
  return (await res.text())
    .trim()
    .split(/\n/)
    .map((x) => JSON.parse(x));
}
async function init() {
  const [baseline, rows, cases] = await Promise.all([
    get("../missing-test/experiment006.jsonl"),
    get("experiment007.jsonl"),
    fetch("cases.json").then((r) => r.json()),
  ]);
  if (baseline.length !== 240 || rows.length !== 960 || cases.length !== 24)
    throw Error("Incomplete data");
  const models = [...new Set(baseline.map((r) => r.model))];
  for (const m of models)
    for (const id of ["model", "inspect"]) $(id).add(new Option(m, m));
  const drafts = new Map(baseline.map((r) => [r.model + r.id, r]));
  const old = (r) => drafts.get(r.model + r.id);
  const change = (r) =>
    old(r).accepted
      ? r.accepted
        ? "kept"
        : "lost"
      : r.accepted
        ? "gained"
        : "missed";
  const symbol = { kept: "=", lost: "−", gained: "+", missed: "×" };
  let arm = "feedback",
    id = "B01";
  function stats(a, m = "") {
    const group = rows.filter((r) => r.arm === a && (!m || m === r.model));
    const count = (k) => group.filter((r) => change(r) === k).length;
    return {
      a,
      total: group.length,
      g: count("gained"),
      l: count("lost"),
      n: count("kept") + count("gained"),
      base: count("kept") + count("lost"),
    };
  }
  const f = stats("feedback");
  $("summary").textContent =
    "Execution feedback recovered " +
    f.g +
    " of " +
    (f.total - f.base) +
    " misses and lost " +
    f.l +
    " of " +
    f.base +
    " working tests.";
  function board() {
    const all = Object.keys(names).map((a) => stats(a, $("model").value));
    const max = Math.max(1, ...all.map((s) => s.n));
    $("board").replaceChildren();
    for (const s of all) {
      const b = document.createElement("button");
      b.setAttribute("aria-pressed", s.a === arm);
      b.innerHTML =
        "<span>" +
        names[s.a] +
        '</span><span class="track"><span class="bar" style="width:' +
        (s.n / max) * 100 +
        '%"></span></span><span>' +
        s.n +
        "/" +
        s.total +
        " · +" +
        s.g +
        " / −" +
        s.l +
        "</span>";
      b.onclick = () => {
        arm = s.a;
        board();
      };
      $("board").append(b);
      if (s.a === arm) {
        $("detail").textContent =
          "One-shot " +
          s.base +
          " → " +
          names[s.a] +
          " " +
          s.n +
          " verified out of " +
          s.total +
          ".";
        $("method").textContent = desc[s.a];
      }
    }
    let sample = rows.find(
      (r) =>
        r.arm === arm &&
        (!$("model").value || r.model === $("model").value) &&
        change(r) === "gained",
    );
    if (sample) {
      $("inspect").value = sample.model;
      id = sample.id;
    }
    inspect();
  }
  function inspect() {
    $("strip").replaceChildren();
    for (const c of cases) {
      const r = rows.find(
        (x) => x.model === $("inspect").value && x.id === c.id && x.arm === arm,
      );
      const b = document.createElement("button");
      b.dataset.change = change(r);
      b.textContent = c.id + symbol[change(r)];
      b.setAttribute("aria-pressed", id === c.id);
      b.onclick = () => {
        id = c.id;
        inspect();
      };
      $("strip").append(b);
      if (id !== c.id) continue;
      $("verdict").textContent = id + " · " + change(r);
      $("symptom").textContent = c.symptom;
      $("pr").href =
        "https://github.com/openai/openai-agents-python/pull/" + c.pr;
      $("mode").textContent = names[arm];
      for (const [x, label, code] of [
        [old(r), "before", "original"],
        [r, "after", "revision"],
      ]) {
        $(label).textContent =
          x.outcome +
          " · " +
          (x.pairs.length
            ? "Fixed / old: " + x.pairs.map((p) => p.join("/")).join(", ")
            : x.screen) +
          " " +
          x.note;
        $(code).textContent = x.source || "(Empty response)";
      }
    }
  }
  $("model").onchange = () => {
    if ($("model").value) $("inspect").value = $("model").value;
    board();
  };
  $("inspect").onchange = inspect;
  board();
}
init().catch((e) => {
  $("summary").textContent = "Evidence could not be loaded. Please reload.";
  console.error(e);
});
