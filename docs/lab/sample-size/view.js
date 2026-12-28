"use strict";
const el = (id) => document.getElementById(id);
const pct = (x) => (100 * x).toFixed(1) + "%";
function node(tag, text, parent) {
  const n = document.createElement(tag);
  n.textContent = text;
  parent.append(n);
  return n;
}
function link(text, url, parent) {
  const a = node("a", text, parent);
  a.href = url;
}
async function load(kind, n) {
  const res = await fetch(
    "experiment022" + (kind ? "-" + kind : "") + ".jsonl",
  );
  if (!res.ok) throw Error(kind);
  const rows = (await res.text())
    .trim()
    .split("\n")
    .map((x) => JSON.parse(x));
  if (rows.length !== n) throw Error(kind);
  return rows;
}
async function start() {
  const [bank, models, curves, transfers] = await Promise.all([
    load("cases", 128),
    load("scores", 10),
    load("curves", 24),
    load("transfer", 12),
  ]);
  let size = 32,
    calls;
  el("trace").onclick = async () => {
    const button = el("trace");
    button.disabled = true;
    button.textContent = "Loading responses…";
    try {
      calls = await load("", 2560);
      inspect();
      button.hidden = true;
    } catch {
      button.disabled = false;
      button.textContent = "Retry loading responses";
    }
  };
  const fmt = (name) => name.replace(/-4bit$/, "");
  function render() {
    const measure = el("measure").value;
    const mode = el("mode").value,
      rows = curves.filter((x) => x.mode === mode),
      r = rows.find((x) => x.size === size);
    const target = rows.find((x, i) =>
      rows.slice(i).every((y) => y[measure] >= 0.9),
    );
    el("target").textContent = target
      ? "First sustained 90% at " + target.size + " tests"
      : "90% target not sustained";
    el("bars").replaceChildren();
    for (const x of rows) {
      const button = node("button", "", el("bars"));
      button.setAttribute(
        "aria-label",
        x.size + " tests, " + pct(x[measure]) + " success",
      );
      button.setAttribute("aria-pressed", x.size === size);
      node("strong", Math.round(x[measure] * 100) + "%", button).style.bottom =
        34 + 200 * x[measure] + "px";
      node("i", "", button).style.height = 200 * x[measure] + "px";
      node("b", x.size, button);
      button.onclick = () => {
        size = x.size;
        render();
        el("bars")
          .querySelector("[aria-pressed=true]")
          .focus({ preventScroll: true });
      };
    }
    el("metrics").replaceChildren();
    for (const [value, label] of [
      [pct(r.near), "within one answer"],
      [pct(r.exact), "match best score"],
      [r.regret_pp.toFixed(2) + " pp", "mean gap"],
      [pct(r.tied), "ties in selection"],
    ]) {
      const d = node("div", "", el("metrics"));
      node("strong", value, d);
      node("span", label, d);
    }
    el("detail").textContent =
      "With " +
      size +
      " selection tests, the pick misses the target in " +
      pct(1 - r[measure]) +
      " of splits after sharing ties. A uniformly random model comes within one answer " +
      pct(r.uniform) +
      " of the time.";
    el("explain").textContent =
      "The first column of numbers shows how often each model wins on " +
      size +
      " selection tests. A two-way tie awards half a pick to each leader.";
    el("scores").replaceChildren();
    for (const { m, s } of models
      .map((m, i) => ({ m, s: r.pick_share[i] }))
      .sort((a, b) => b.s - a.s)) {
      const tr = node("tr", "", el("scores"));
      node("th", fmt(m.model), tr);
      node("td", pct(s), tr).style.setProperty("--share", s * 100 + "%");
      for (const k of ["original", "rotated", "both", "changed", "invalid"])
        node("td", m[k], tr);
    }
    el("transfer").replaceChildren();
    for (const t of transfers.filter((x) => x.mode === mode)) {
      const d = node("div", "", el("transfer"));
      node("b", t.repo.split("/")[1], d);
      node("small", "Picked " + t.selected.map(fmt).join(" / "), d);
      node("strong", t.regret_pp.toFixed(2) + " pp", d);
      node("span", "mean gap", d);
      node("small", "Best " + t.best.map(fmt).join(" / "), d);
    }
    inspect();
  }
  function inspect() {
    const c = bank[el("case").selectedIndex];
    el("symptom").textContent = c.symptom;
    el("choices").replaceChildren();
    const menu =
      el("mode").value === "original"
        ? c.choices
        : [...c.choices.slice(1), c.choices[0]];
    menu.forEach((test, i) => {
      const hit = test === c.test;
      node(
        "div",
        "ABCD"[i] + ". " + test + (hit ? " ✓ added in this fix" : ""),
        el("choices"),
      ).classList.toggle("hit", hit);
    });
    if (calls) {
      const output = el("answers");
      output.replaceChildren();
      const arm = el("mode").value === "original" ? "original" : "rotated";
      const items = calls.filter((x) => x.case_id === c.id && x.arm === arm);
      node(
        "p",
        items.filter((x) => x.correct).length +
          " / 10 correct on the " +
          arm +
          " menu",
        output,
      );
      for (const item of items) {
        const line = node("div", "", output);
        node("b", item.output || item.status, line).className = item.correct
          ? "good"
          : "miss";
        node("span", fmt(item.model), line);
      }
    }
    const d = el("source");
    d.replaceChildren();
    const url = "https://github.com/" + c.repo;
    link(c.repo + " #" + c.pr, url + "/pull/" + c.pr, d);
    d.append(" · ");
    link(
      "Test at " + c.fix.slice(0, 8),
      url + "/blob/" + c.fix + "/" + c.path + "#L" + c.line,
      d,
    );
  }
  for (const c of bank)
    el("case").add(new Option(c.id + " · " + c.repo.split("/")[1], c.id));
  el("case").value = "D051";
  el("case").onchange = inspect;
  el("measure").onchange = el("mode").onchange = render;
  render();
}
start().catch(() => {
  el("error").textContent =
    "Unable to load the release. Retry or download the data below.";
});
