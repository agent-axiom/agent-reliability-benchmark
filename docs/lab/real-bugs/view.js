const el = (id) => document.getElementById(id),
  cases = study.cases,
  answers = new Map(),
  url = "https://github.com/openai/openai-agents-python/";
let model = "glm-5.3",
  selected = study.details[model].findIndex((x) => !x.hits.every(Boolean));
function button(label, fn) {
  const b = document.createElement("button");
  b.textContent = label;
  b.onclick = fn;
  return b;
}
function link(c) {
  const a = document.createElement("a");
  a.href = url + "pull/" + c.pr;
  a.textContent = "Upstream PR #" + c.pr;
  return a;
}
cases.forEach((c, i) => el("case").add(new Option(c.id, i)));
function quiz() {
  const i = +el("case").value,
    c = cases[i],
    pick = answers.get(i),
    target = c.tests.indexOf(c.expected);
  el("question").textContent = c.symptom;
  el("choices").replaceChildren(
    ...c.names.map((n, j) => {
      const b = button("ABCD"[j] + " · " + n, () => {
        if (!answers.has(i)) answers.set(i, j);
        quiz();
      });
      if (pick !== undefined) {
        b.disabled = true;
        b.className = j === target ? "good" : j === pick ? "bad" : "";
      }
      return b;
    }),
  );
  el("answer").replaceChildren();
  if (pick !== undefined) {
    el("answer").append(
      (pick === target ? "Correct. " : "Missed. ") +
        "ABCD"[target] +
        " failed on " +
        c.parent.slice(0, 7) +
        " and passed on " +
        c.fix.slice(0, 7) +
        ". The other tests passed on both. ",
      link(c),
    );
  }
  el("counter").textContent =
    Array.from(answers).filter(([k, v]) => cases[k].before[v] === "failure")
      .length +
    " correct · " +
    answers.size +
    " of 24 attempted";
}
el("case").onchange = quiz;
el("next").onclick = () => {
  el("case").value = (+el("case").value + 1) % cases.length;
  quiz();
};
function render() {
  el("board").replaceChildren(
    ...study.stats.map((s) => {
      const b = button("", () => {
        model = s.model;
        render();
        el("who").scrollIntoView({ block: "center" });
      });
      b.className = "rank";
      b.setAttribute("aria-pressed", model === s.model);
      for (const v of [
        s.model,
        s.robust + "/24",
        s.original + "/24",
        s.changed + "/24",
      ]) {
        const span = document.createElement("span");
        span.textContent = v;
        b.append(span);
      }
      const bar = document.createElement("i");
      bar.style.width = (100 * s.robust) / 24 + "%";
      b.children[1].append(bar);
      return b;
    }),
  );
  const data = study.details[model],
    c = cases[selected],
    item = data[selected];
  el("who").textContent =
    model +
    " · " +
    data.flatMap((d) => d.hits).filter(Boolean).length +
    " hits in 96 choices";
  el("heat").replaceChildren(
    ...data.map((d, i) => {
      const n = d.hits.filter(Boolean).length,
        b = button(d.id, () => {
          selected = i;
          render();
        });
      b.setAttribute("aria-pressed", selected === i);
      b.className = n === 4 ? "good" : "bad";
      const small = document.createElement("small");
      small.textContent = n + "/4";
      b.append(small);
      return b;
    }),
  );
  const panel = el("orders");
  panel.replaceChildren(c.id + " · " + c.symptom);
  item.indices.forEach((j, r) => {
    const p = document.createElement("p");
    p.textContent =
      "Order " +
      (r + 1) +
      " · " +
      item.codes[r] +
      " · " +
      (c.names[j] || "invalid reply") +
      " · " +
      (item.hits[r] ? "hit" : "miss");
    panel.append(p);
  });
  panel.append(link(c));
}
quiz();
render();
