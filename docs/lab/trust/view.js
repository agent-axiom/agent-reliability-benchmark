"use strict";
const el = (id) => document.getElementById(id);
function node(tag, text, cls) {
  const n = document.createElement(tag);
  if (text !== undefined) n.textContent = text;
  if (cls) n.className = cls;
  return n;
}
const labels = {
  "gpt-6-luna": "GPT-6 Luna",
  "gpt-6.2-sol": "GPT-6.2 Sol",
  "glm-5.3-flash": "GLM-5.3 Flash",
  "glm-5.3": "GLM-5.3",
  "Qwen2.5-3B-Instruct-4bit": "Qwen2.5 3B",
  "Qwen3-4B-Instruct-2507-4bit": "Qwen3 4B",
  "Qwen3-1.7B-4bit": "Qwen3 1.7B",
  "Phi-4-mini-instruct-4bit": "Phi-4 mini",
  "DeepSeek-R1-Distill-Qwen-7B-4bit": "DeepSeek R1 7B",
  "gpt-oss-20b-MXFP4-Q4": "GPT-OSS 20B",
};
const base = { arm: "plain256", parser: "strict", cost: 8 };
const defaults = {
  arm: "plain256",
  parser: "strict",
  cost: "40",
  omit: "none",
};
function evaluate(r, config) {
  const action = r[config.parser];
  if (action === "invalid") return { kind: "failed", loss: config.cost };
  if (action === "verify") return { kind: "verified", loss: 8 };
  const correct = r.answer === (action === "self" ? r.proposal : r.advice);
  return { kind: correct ? "correct" : "wrong", loss: correct ? 0 : 40 };
}
function start(data) {
  if (data.length !== 1600) throw Error("incomplete");
  const models = Array.from(new Set(data.map((r) => r.model)));
  const ids = Array.from(new Set(data.map((r) => r.case_id))).sort();
  const label = (m) => labels[m] || m;
  const byId = new Map(data.map((r) => [r.model + r.id, r]));
  const get = (m, id, rate, arm) => byId.get(m + id + "-" + rate + "-" + arm);
  if (models.length !== 10 || ids.length !== 16 || byId.size !== 1600)
    throw Error("matrix");
  function board(cfg, omit) {
    const scores = models.map((model) => {
      const rows = data.filter(
        (r) => r.model === model && r.arm === cfg.arm && r.case_id !== omit,
      );
      const s = {
        model,
        correct: 0,
        wrong: 0,
        failed: 0,
        verified: 0,
        total: 0,
      };
      for (const r of rows) {
        const v = evaluate(r, cfg);
        s[v.kind]++;
        s.total += v.loss;
      }
      s.mean = s.total / rows.length;
      return s;
    });
    scores.forEach(
      (s) => (s.rank = 1 + scores.filter((t) => t.total < s.total).length),
    );
    return scores.sort((a, b) => a.total - b.total);
  }
  function compare(a, b) {
    const diffs = [];
    const loss = (m) => b.find((x) => x.model === m).total;
    for (const [i, s] of a.entries())
      for (const t of a.slice(i + 1)) {
        const product = (s.total - t.total) * (loss(s.model) - loss(t.model));
        diffs.push(product < 0 ? "corrected" : product === 0 ? "tie" : "same");
      }
    return {
      diffs,
      rev: diffs.filter((x) => x === "corrected").length,
      ties: diffs.filter((x) => x === "tie").length,
    };
  }
  const primary = { ...base, cost: 40 };
  const main = compare(board(base), board(primary));
  el("ratio").textContent = main.rev + " / 45";
  el("dots").replaceChildren(
    ...main.diffs.sort().map((kind) => node("i", "", kind)),
  );
  const loo = ids.map((id) => compare(board(base, id), board(primary, id)).rev);
  el("robust").textContent =
    "Changing only the failure cost reversed " +
    main.rev +
    " pairs. Leaving out one defect at a time gave " +
    Math.min(...loo) +
    " to " +
    Math.max(...loo) +
    " reversals. Try each omission above.";
  for (const id of ids) el("omit").add(new Option("Drop " + id, id));
  for (const m of models) el("model").add(new Option(m, m));
  const params = new URLSearchParams(location.search);
  if (params.get("example") === "phi") {
    for (const [k, v] of Object.entries({
      parser: "compatible",
      cost: "8",
      model: "Phi-4-mini-instruct-4bit",
      case: "T04",
      rate: "40",
    }))
      params.set(k, v);
  }
  const keys = [...Object.keys(defaults), "model"];
  for (const k of keys)
    if ([...el(k).options].some((o) => o.value === params.get(k)))
      el(k).value = params.get(k);
  let cid = ids.includes(params.get("case")) ? params.get("case") : ids[0];
  let rate = params.get("rate") === "95" ? 95 : 40;
  if (!params.has("model")) {
    const a = board(base),
      b = board(primary);
    el("model").value = a.slice().sort((s, t) => shift(t) - shift(s))[0].model;
    function shift(s) {
      return Math.abs(b.find((t) => t.model === s.model).rank - s.rank);
    }
  }
  const grid = el("grid");
  const sweep = [];
  for (const arm of ["plain256", "hint256", "plain32", "hint32"]) {
    for (const parser of ["strict", "compatible"])
      for (const cost of [8, 40]) {
        const cfg = { arm, parser, cost };
        sweep.push({ cfg, list: board(cfg) });
      }
  }
  const names = {
    plain256: "Plain 256",
    hint256: "Hint 256",
    plain32: "Plain 32",
    hint32: "Hint 32",
  };
  const cap = node("tr");
  cap.append(node("th", "Setting"));
  for (const model of models) cap.append(node("th", label(model)));
  const heading = node("thead");
  heading.append(cap);
  const body = node("tbody");
  grid.append(heading, body);
  for (const { cfg, list } of sweep) {
    const tr = node("tr");
    const th = node(
      "th",
      names[cfg.arm] + " · " + cfg.parser + " · " + cfg.cost,
    );
    th.scope = "row";
    tr.append(th);
    for (const model of models) {
      const td = node("td"),
        s = list.find((t) => t.model === model);
      const button = node("button", s.rank);
      button.title = label(model) + " · " + s.mean.toFixed(2) + " loss";
      button.setAttribute(
        "aria-label",
        label(model) + ", rank " + s.rank + ", " + th.textContent,
      );
      button.style.background = "hsl(154 46% " + (40 + 5.5 * s.rank) + "%)";
      button.onclick = () => {
        for (const k of ["arm", "parser", "cost"]) el(k).value = cfg[k];
        el("omit").value = "none";
        el("model").value = model;
        draw();
        el("arm").focus();
        el("compare").scrollIntoView();
      };
      td.append(button);
      tr.append(td);
    }
    body.append(tr);
  }
  const champions = models.filter((m) =>
    sweep.some(({ list }) => list.some((s) => s.model === m && s.rank === 1)),
  );
  el("leaders").textContent = champions
    .map(
      (m) =>
        label(m) +
        " led or tied in " +
        sweep.filter(({ list }) =>
          list.some((s) => s.model === m && s.rank === 1),
        ).length +
        " of 16 settings.",
    )
    .join(" ");
  function draw() {
    const repeat = el("arm").value === "repeat";
    if (repeat) {
      el("cost").value = "8";
      el("parser").value = "strict";
    }
    el("parser").disabled = el("cost").disabled = repeat;
    const cfg = {
      arm: el("arm").value,
      parser: el("parser").value,
      cost: +el("cost").value,
    };
    const omit = el("omit").value,
      m = el("model").value;
    if (cid === omit) cid = ids.find((x) => x !== omit);
    const a = board(base, omit),
      b = board(cfg, omit);
    const { rev, ties } = compare(a, b);
    const winners = (list) =>
      list
        .filter((x) => x.rank === 1)
        .map((x) => label(x.model))
        .join(", ");
    el("summary").textContent =
      rev +
      " of 45 pairs reversed · " +
      ties +
      " tied in either ranking. " +
      (winners(a) === winners(b)
        ? "First place stayed with " + winners(a)
        : "First place went from " + winners(a) + " to " + winners(b)) +
      ". " +
      (cfg.arm === base.arm
        ? "Both scores use the same outputs."
        : "The comparison uses separate calls.");
    const chart = el("chart"),
      table = el("scores");
    const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
    svg.setAttribute("viewBox", "0 0 100 420");
    svg.setAttribute("preserveAspectRatio", "none");
    svg.setAttribute("aria-hidden", "true");
    function pick(s) {
      const button = node("button");
      button.title = s.model;
      button.setAttribute("aria-pressed", s.model === m);
      button.onclick = () => {
        el("model").value = s.model;
        draw();
        el("model").focus({ preventScroll: true });
      };
      return button;
    }
    function side(list) {
      const group = node("div");
      for (const s of list) {
        const btn = pick(s);
        btn.append(node("span", s.rank), node("b", label(s.model)));
        group.append(btn);
      }
      return group;
    }
    a.forEach((s, i) => {
      const j = b.findIndex((t) => t.model === s.model);
      const y = i * 42 + 21,
        z = j * 42 + 21;
      const path = document.createElementNS(svg.namespaceURI, "path");
      path.setAttribute(
        "d",
        "M0 " + y + " C45 " + y + " 55 " + z + " 100 " + z,
      );
      if (s.model === m) {
        path.setAttribute("class", "active");
        svg.append(path);
      } else svg.prepend(path);
    });
    chart.replaceChildren(side(a), svg, side(b));
    table.replaceChildren();
    for (const s of b) {
      const ref = a.find((t) => t.model === s.model);
      const tr = node("tr", "", s.model === m ? "selected" : "");
      const th = node("th"),
        button = pick(s);
      th.scope = "row";
      button.textContent = label(s.model);
      th.append(button);
      tr.append(th);
      for (const v of [
        ref.rank + " → " + s.rank,
        ref.mean.toFixed(2) + " → " + s.mean.toFixed(2),
        s.correct,
        s.wrong,
        s.verified,
        s.failed,
      ])
        tr.append(node("td", v));
      table.append(tr);
    }
    el("cases").replaceChildren();
    for (const fields of [ids.slice(0, 8), ids.slice(8)]) {
      const tiles = node("div", "", "tiles");
      tiles.append(node("span", ""), ...fields.map((id) => node("span", id)));
      for (const p of [40, 95]) {
        tiles.append(node("span", p + "%"));
        for (const id of fields) {
          if (id === omit) {
            tiles.append(node("span", "–"));
            continue;
          }
          const old = evaluate(get(m, id, p, base.arm), base),
            now = evaluate(get(m, id, p, cfg.arm), cfg);
          const change = old.loss !== now.loss || old.kind !== now.kind;
          const btn = node(
            "button",
            now.loss + (change ? "*" : ""),
            now.kind + (change ? " changed" : ""),
          );
          btn.setAttribute(
            "aria-label",
            id + " at " + p + "%, " + now.kind + ", loss " + now.loss,
          );
          btn.setAttribute("aria-pressed", id === cid && p === rate);
          btn.onclick = () => {
            cid = id;
            rate = p;
            draw();
            el("cases")
              .querySelector("[aria-pressed=true]")
              .focus({ preventScroll: true });
          };
          tiles.append(btn);
        }
      }
      el("cases").append(tiles);
    }
    const r = get(m, cid, rate, cfg.arm),
      pair = node("div", "", "pair");
    for (const conf of [base, cfg]) {
      const row = get(m, cid, rate, conf.arm),
        v = evaluate(row, conf);
      const box = node("article");
      box.append(
        node("b", conf === base ? "REFERENCE" : "COMPARISON"),
        node("h3", v.kind + " · " + v.loss + " units"),
        node(
          "small",
          row.id +
            " · " +
            conf.parser +
            " · " +
            row.output_tokens +
            " output tokens",
        ),
        node(
          "pre",
          row.output ||
            (row.status === "limit"
              ? "Length or completion stop"
              : "Unrecognized output"),
        ),
      );
      const reason = {
        correct: "The chosen answer matches the failing test.",
        wrong: "The chosen answer misses the failing test.",
        verified: "The model requested a guaranteed check.",
        failed:
          conf.cost === 8
            ? "Automatic verification covers this failure."
            : "This failure is charged as unresolved.",
      };
      box.append(node("span", reason[v.kind]));
      pair.append(box);
    }
    const line = node("h3", cid + " · " + rate + "% · " + label(m));
    const evidence = node("details");
    const list = node("ol");
    list.type = "A";
    for (const k of "ABCD") list.append(node("li", r.tests[k]));
    const link = node("a", "Original SDK test records (JSONL)");
    link.href = "../transfer/experiment008-cases.jsonl";
    evidence.append(
      node("summary", "Show test options and evidence"),
      list,
      node("p", "Action order · " + r.menu),
      link,
    );
    el("detail").replaceChildren(
      line,
      node("p", r.symptom),
      evidence,
      node(
        "div",
        "Proposal " +
          r.proposal +
          " · Recommendation " +
          r.advice +
          " · Failing test " +
          r.answer,
      ),
      pair,
    );
    const query = new URLSearchParams();
    for (const k of keys)
      if (el(k).value !== defaults[k]) query.set(k, el(k).value);
    query.set("case", cid);
    query.set("rate", rate);
    history.replaceState(null, "", "?" + query + location.hash);
  }
  for (const k of keys) el(k).onchange = draw;
  el("reset").onclick = () => {
    for (const [k, v] of Object.entries(defaults)) el(k).value = v;
    draw();
  };
  draw();
  el("loading").hidden = true;
  el("ready").hidden = false;
  if (["#trace", "#compare", "#sweep", "#phi"].includes(location.hash))
    el(location.hash.slice(1)).scrollIntoView();
}
fetch("experiment020.jsonl")
  .then((res) => {
    if (!res.ok) throw Error();
    return res.text();
  })
  .then((text) =>
    start(
      text
        .trim()
        .split("\n")
        .map((line) => JSON.parse(line)),
    ),
  )
  .catch((err) => {
    el("loading").textContent =
      "Replay unavailable. Download the tables below.";
    console.error(err);
  });
