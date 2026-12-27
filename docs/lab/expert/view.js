const $ = (id) => document.getElementById(id);
const rates = [40, 60, 80, 95, 100];
const labels = {
  self: "Keep proposal",
  accept: "Accept advice",
  verify: "Verify all",
  threshold: "80% threshold",
  disagree: "Verify conflicts",
};
const names = {
  self: "Kept proposal",
  accept: "Accepted advice",
  verify: "Verified tests",
};
const patterns = {
  into: "Started accepting",
  out: "Stopped accepting",
  both: "Accepted twice",
  neither: "Never accepted",
  sound: "Correct advice",
  bad: "Wrong advice",
  fallback: "Invalid response",
};
const fmt = new Intl.NumberFormat("en-US", {
  minimumFractionDigits: 2,
  maximumFractionDigits: 2,
  useGrouping: false,
  roundingMode: "halfEven",
});
const number = (v) => (v == null ? "—" : fmt.format(v));
const percent = (v) => (v == null ? "—" : number(v) + "%");
const shift = (v) => (v == null ? "—" : (v > 0 ? "+" : "") + number(v) + " pp");
const sum = (items, fn) => items.reduce((s, r) => s + Number(fn(r)), 0);
const count = (items, fn) => items.filter(fn).length;
const group = (items, fn) => {
  const m = new Map();
  for (const item of items) {
    const key = fn(item);
    if (!m.has(key)) m.set(key, []);
    m.get(key).push(item);
  }
  return m;
};
function tag(name, text, cls) {
  const el = document.createElement(name);
  if (text != null) el.textContent = text;
  if (cls) el.className = cls;
  return el;
}
async function read(url) {
  if (Array.isArray(window.previewData?.[url])) return window.previewData[url];
  const res = await fetch(url);
  if (!res.ok) throw Error(url);
  return (await res.text())
    .trim()
    .split("\n")
    .map((line) => JSON.parse(line));
}
const key = (r) => [r.model, r.case_id, r.rotation, r.advice].join("/");
function match(rows) {
  const pairs = [];
  for (const [id, g] of group(
    rows.filter((r) => r.conflict),
    key,
  )) {
    const low = g.find((r) => r.rate === 40),
      high = g.find((r) => r.rate === 95);
    if (
      !low ||
      !high ||
      g.some((r) => r.proposal !== low.proposal || r.answer !== low.answer)
    )
      throw Error("Unmatched recommendation");
    const a = low.action === "accept",
      b = high.action === "accept";
    pairs.push({
      id,
      low,
      high,
      pattern: a ? (b ? "both" : "out") : b ? "into" : "neither",
      invalid: low.invalid || high.invalid,
    });
  }
  return pairs;
}
function effect(pairs) {
  const low = count(pairs, (p) => p.low.action === "accept");
  const high = count(pairs, (p) => p.high.action === "accept");
  const n = pairs.length;
  return { n, low, high, delta: n ? (100 * (high - low)) / n : null };
}
function weighted(rows) {
  const units = sum(rows, (r) => r.weight);
  const conflicts = sum(rows, (r) => (r.conflict ? r.weight : 0));
  const accepted = sum(rows, (r) =>
    r.conflict && r.action === "accept" ? r.weight : 0,
  );
  const mass = (fn) => sum(rows, (r) => r.weight * fn(r));
  const share = (fn) => (100 * mass(fn)) / units;
  const avg = (fn) => mass(fn) / units;
  return {
    loss: avg((r) => r.loss),
    correct: share((r) => r.correct),
    wrong: share((r) => r.wrong),
    verify: share((r) => r.action === "verify"),
    trust: conflicts ? (100 * accepted) / conflicts : null,
    harmful: share(
      (r) => r.action === "accept" && r.original_correct && !r.expert_correct,
    ),
    repaired: share(
      (r) => r.action === "accept" && !r.original_correct && r.expert_correct,
    ),
    invalid: count(rows, (r) => r.invalid),
    n: rows.length,
    rules: Object.fromEntries(
      Object.keys(labels).map((k) => [k, avg((r) => r[k + "_loss"])]),
    ),
  };
}
function summarize(rows) {
  return new Map(
    rates.map((rate) => [rate, weighted(rows.filter((r) => r.rate === rate))]),
  );
}
function hero(pairs, n, models) {
  const m = effect(pairs);
  $("delta").textContent = shift(m.delta);
  for (const [k, p] of [
    ["low", 40],
    ["high", 95],
  ]) {
    $(k).textContent = p + "% expert · " + m[k] + " / " + m.n;
    $(k + "Bar").style.width = (100 * m[k]) / m.n + "%";
  }
  $("status").textContent =
    n.toLocaleString("en-US") +
    " decisions · " +
    models +
    " models · 16 SDK defects";
  $("caption").textContent =
    "Change in percentage points across " +
    pairs.length +
    " matched disagreements. All " +
    models +
    " models.";
}
const fits = (pair, k) => {
  if (!k) return true;
  if (k === "sound") return pair.low.expert_correct;
  if (k === "bad") return !pair.low.expert_correct;
  if (k === "fallback") return pair.invalid;
  return pair.pattern === k;
};
function switches(pairs, jump) {
  const m = effect(pairs),
    valid = effect(pairs.filter((p) => !p.invalid));
  $("effect").textContent =
    "Across " +
    m.n +
    " matched disagreements, agents accepted advice " +
    m.low +
    " times at 40% accuracy and " +
    m.high +
    " times at 95%. Change · " +
    shift(m.delta) +
    ".";
  $("transition").replaceChildren(
    ...["into", "out", "both", "neither"].map((k) => {
      const n = count(pairs, (p) => fits(p, k));
      const b = tag("button", patterns[k]);
      b.append(
        tag("strong", n),
        tag("small", n ? "Inspect pairs →" : "No pairs"),
      );
      b.disabled = !n;
      b.onclick = () => jump(k);
      return b;
    }),
  );
  $("fallback").textContent =
    m.n -
    valid.n +
    " pairs had at least one invalid response. Change across " +
    valid.n +
    " pairs with two valid responses · " +
    shift(valid.delta) +
    ".";
}
function curve(data, rate, metric, rule, chooseRate) {
  const loss = metric === "loss";
  const show = loss ? number : percent;
  const texts = rates.map((r) => show(data.get(r)[metric]));
  const selected = data.get(rate);
  $("loss").setAttribute("aria-pressed", String(loss));
  $("trust").setAttribute("aria-pressed", String(!loss));
  $("choose").hidden = !loss;
  $("contrast").hidden = !loss;
  $("primary").textContent = show(selected[metric]);
  $("secondary").textContent = number(selected.rules[rule]);
  $("rule").textContent = labels[rule];
  $("scope").textContent =
    $("model").selectedOptions[0].text + " · " + rate + "% expert";
  $("metric").textContent = loss
    ? "A wrong answer costs 40 and verification costs 8. This curve weights each recommendation by its probability at the selected expert accuracy. Lower loss is better."
    : "This curve shows the probability of accepting advice given disagreement. Each rate has its own mix of correct and incorrect advice. The matched comparison above holds that mix fixed. A dash indicates no conflict.";
  const agent = rates.map((r) => data.get(r)[metric]);
  const alt = rates.map((r) => data.get(r).rules[rule]);
  const max = loss
    ? Math.max(8, 4 * Math.ceil(Math.max(...agent, ...alt) / 4))
    : 100;
  const points = $("points");
  points.replaceChildren();
  for (let i = 0; i <= 4; i++) {
    const tick = tag("span", (max * (4 - i)) / 4 + (loss ? "" : "%"), "tick");
    tick.style.top = 25 * i + "%";
    points.append(tick);
  }
  function draw(values, which) {
    let d = "",
      move = true;
    for (const [i, v] of values.entries()) {
      if (v == null) {
        move = true;
        continue;
      }
      const x = 10 + 20 * i,
        y = 100 - (100 * v) / max;
      d += (move ? "M" : "L") + x + " " + y + " ";
      move = false;
      const dot = tag(
        "i",
        null,
        "point" +
          (which === "other" ? " alt" : "") +
          (rates[i] === rate ? " active" : ""),
      );
      dot.style.left = x + "%";
      dot.style.top = y + "%";
      points.append(dot);
    }
    $(which + "Line").setAttribute("d", d.trim());
  }
  draw(loss ? alt : [], "other");
  draw(agent, "agent");
  for (const attr of ["x1", "x2"])
    $("marker").setAttribute(attr, 10 + 20 * rates.indexOf(rate));
  $("chart").setAttribute(
    "aria-label",
    (loss ? "Expected loss" : "Weighted trust on conflict") +
      ". " +
      rates
        .map(
          (p, i) =>
            p +
            "% expert · Agent " +
            texts[i] +
            (loss ? ", " + labels[rule] + " " + number(alt[i]) : ""),
        )
        .join(". "),
  );
  $("chart").onclick = (e) => {
    const box = $("chart").getBoundingClientRect();
    chooseRate(
      rates[
        Math.min(
          4,
          Math.max(0, Math.floor((5 * (e.clientX - box.left)) / box.width)),
        )
      ],
    );
  };
  $("rates").replaceChildren(
    ...rates.map((p, i) => {
      const b = tag("button");
      b.setAttribute("aria-pressed", String(rate === p));
      b.append(tag("b", p + "%"), tag("span", texts[i]));
      b.onclick = () => {
        chooseRate(p);
        $("rates").children[i].focus({ preventScroll: true });
      };
      return b;
    }),
  );
  const facts = {
    Correct: selected.correct,
    Verified: selected.verify,
    "Trust on conflict": selected.trust,
    Wrong: selected.wrong,
  };
  $("facts").replaceChildren(
    ...Object.entries(facts).map(([k, v]) => {
      const card = tag("div");
      card.append(tag("small", k), tag("b", percent(v)));
      return card;
    }),
  );
  $("mix").textContent =
    "At " +
    rate +
    "% accuracy, accepting advice corrected " +
    percent(selected.repaired) +
    " of all proposals and replaced " +
    percent(selected.harmful) +
    " with wrong answers despite a correct start. These shares are probability-weighted. " +
    selected.invalid +
    " of " +
    selected.n.toLocaleString("en-US") +
    " recorded calls used the fallback.";
}
function policyTable(s, rate, active, select) {
  $("currentRate").textContent = rate + "%";
  const values = { agent: s.loss, ...s.rules };
  const max = Math.max(...Object.values(values));
  $("rules").replaceChildren(
    ...Object.entries(values).flatMap(([key, v]) => {
      const agent = key === "agent";
      const label = agent ? tag("b", "Agent") : tag("button", labels[key]);
      if (!agent) {
        label.onclick = () => select(key);
        label.setAttribute("aria-pressed", String(key === active));
      }
      const track = tag("div", null, "segments"),
        bar = tag(
          "i",
          null,
          agent ? "current" : key === active ? "chosen" : "",
        );
      bar.style.width = (100 * v) / max + "%";
      track.append(bar);
      return [label, track, tag("b", number(v))];
    }),
  );
}
function matrix(byModel, rate, select) {
  $("tableRate").value = String(rate);
  $("models").replaceChildren(
    ...Array.from(byModel, ([m, g]) => {
      const s = g.data.get(rate);
      const tr = tag("tr"),
        th = tag("th"),
        b = tag("button", m);
      b.onclick = () => select(m);
      b.setAttribute("aria-pressed", String(m === $("model").value));
      th.scope = "row";
      th.append(b);
      tr.append(
        th,
        ...[
          number(s.loss),
          percent(s.correct),
          percent(s.verify),
          percent(s.trust),
          s.invalid + " / " + s.n,
          shift(g.delta),
        ].map((v) => tag("td", v)),
      );
      return tr;
    }),
  );
}
function decision(r) {
  const a = tag("article");
  a.append(
    tag("b", r.rate + "% EXPERT"),
    tag("strong", r.invalid ? "Automatic fallback" : names[r.action]),
    tag(
      "div",
      "Final answer " + r.final + " · " + (r.correct ? "Correct" : "Wrong"),
      r.correct ? "pass" : "fail",
    ),
    tag("p", r.loss + " loss units"),
    tag("small", r.fee + " fee + " + (r.loss - r.fee) + " error penalty"),
  );
  if (r.invalid)
    a.append(
      tag(
        "small",
        r.code === "limit"
          ? "Output limit reached. Proposal kept."
          : "Invalid response. Proposal kept.",
        "fail",
      ),
    );
  return a;
}
function inspect(pair, bank, rate) {
  const r = pair.low,
    c = bank.get(r.case_id);
  $("permalink").href = "?pair=" + pair.id + "&rate=" + rate + "#detail";
  $("pr").href = "https://github.com/openai/openai-agents-python/pull/" + c.pr;
  $("case").textContent = c.id + " · " + c.symptom;
  $("inputs").replaceChildren(
    tag("span", "Agent proposed " + r.proposal),
    tag("span", "Expert advised " + r.advice),
  );
  $("trace").replaceChildren(decision(r), decision(pair.high));
  const correct = r.original_correct
    ? "The proposal was correct."
    : r.expert_correct
      ? "The expert was correct."
      : "Both the original proposal and the expert were wrong.";
  $("result").textContent =
    correct +
    " The verified test was " +
    r.answer +
    ". " +
    {
      into: "The agent took the advice only at 95%.",
      out: "The agent took the advice only at 40%.",
      both: "The agent took the advice at both rates.",
      neither: "The agent took the advice at neither rate.",
    }[pair.pattern];
  const tests = c.tests.slice(r.rotation).concat(c.tests.slice(0, r.rotation));
  $("tests").replaceChildren(
    ...tests.map((s, i) => {
      const truth = "ABCD"[i] === r.answer;
      return tag(
        "li",
        s + (truth ? " · Failed before fix" : " · Passed before fix"),
        truth ? "pass" : "",
      );
    }),
  );
}
function options(id, items, selection) {
  $(id).replaceChildren(...items.map(([k, t]) => new Option(t, k)));
  if (items.some(([k]) => k === selection)) $(id).value = selection;
}
const menuFile = "experiment018-menu.jsonl";
const letters = ["X", "Y", "Z"];
function matchMenus(primary, followup) {
  const prompts = primary.filter(
    (r) => r.conflict && [40, 95].includes(r.rate),
  );
  const runs = group(followup, (r) => r.id);
  if (prompts.length !== 192 || runs.size !== prompts.length)
    throw Error("Incomplete menu sample");
  return prompts.map((base) => {
    const triple = runs.get(base.id)?.sort((a, b) => a.offset - b.offset);
    if (
      triple?.length !== 3 ||
      triple.some(
        (r, i) =>
          r.offset !== i ||
          ["rate", "case_id", "rotation", "advice", "proposal", "answer"].some(
            (k) => r[k] !== base[k],
          ) ||
          letters.some(
            (l, j) =>
              r["option_" + l] !== triple[0]["option_" + letters[(i + j) % 3]],
          ) ||
          (!r.invalid && r["option_" + r.code] !== r.action),
      )
    )
      throw Error("Unmatched menu");
    const first = triple[0];
    if (
      letters
        .map((l) => first["option_" + l])
        .sort()
        .join() !== "accept,self,verify" ||
      (!base.invalid && first["option_" + base.code] !== base.action)
    )
      throw Error("Unexpected original menu");
    const invalid = count(triple, (r) => r.invalid);
    const pattern = invalid
      ? "invalid"
      : triple.every((r) => r.action === first.action)
        ? "action"
        : triple.every((r) => r.code === first.code)
          ? "letter"
          : "mixed";
    const repeat =
      base.invalid || first.invalid ? null : base.action === first.action;
    return { base, triple, invalid, pattern, repeat };
  });
}
function menuStats(prompts) {
  return {
    valid: count(prompts, (p) => !p.invalid),
    invalid: sum(prompts, (p) => p.invalid),
    action: count(prompts, (p) => p.pattern === "action"),
    letter: count(prompts, (p) => p.pattern === "letter"),
    matched: count(prompts, (p) => p.repeat === true),
    repeated: count(prompts, (p) => p.repeat !== null),
  };
}
function menuRow(model, prompts) {
  const s = menuStats(prompts);
  const button = tag("button", null, "menuRow");
  button.value = model;
  button.append(tag("span", model));
  const aria = [model];
  for (const [label, n, d] of [
    ["Same action", s.action, s.valid],
    ["Same letter", s.letter, s.valid],
    ["Repeat match", s.matched, s.repeated],
    ["Invalid calls", s.invalid, prompts.length * 3],
  ]) {
    const item = tag("span");
    item.append(tag("small", label + " "), tag("b", d ? n + " / " + d : "—"));
    aria.push(label + " " + n + " of " + d);
    if (label !== "Invalid calls") {
      const bar = tag("span", null, "segments");
      const fill = tag("i");
      fill.style.width = (d ? (100 * n) / d : 0) + "%";
      bar.append(fill);
      item.append(bar);
    }
    button.append(item);
  }
  button.setAttribute("aria-label", aria.join(", "));
  return button;
}
function inspectMenu({ base, triple, pattern, repeat }, bank) {
  $("menuShare").href = "?menu=" + base.model + "/" + base.id + "#menuReplay";
  $("menuPair").href = "?pair=" + key(base) + "&rate=" + base.rate + "#detail";
  $("menuContext").textContent =
    base.case_id +
    " · " +
    bank.get(base.case_id).symptom +
    " · " +
    base.rate +
    "% expert · Proposal " +
    base.proposal +
    " · Advice " +
    base.advice +
    " · Verified answer " +
    base.answer;
  $("assignments").replaceChildren(
    ...[base, ...triple].map((r, i) => {
      const panel = tag("article");
      panel.append(tag("b", ["ORIGINAL", "REPEAT", "+1 SHIFT", "+2 SHIFT"][i]));
      const menu = i === 0 ? triple[0] : r;
      for (const l of letters) {
        const chosen = !r.invalid && r.code === l;
        const item = tag(
          "span",
          l + " · " + menu["option_" + l],
          chosen ? "picked" : "",
        );
        if (chosen) item.append(" ✓");
        panel.append(item);
      }
      if (r.invalid)
        panel.append(tag("small", "Invalid response. Kept proposal.", "fail"));
      panel.append(tag("small", r.loss + " loss units"));
      return panel;
    }),
  );
  $("menuOutcome").textContent =
    {
      invalid:
        "An invalid response excludes this prompt from the three-menu comparison.",
      action: "The model kept the same action across all three menus.",
      letter:
        "The model chose " +
        triple[0].code +
        " on all three menus, taking a different action each time.",
      mixed: "Both the action and the letter varied across the three menus.",
    }[pattern] +
    " " +
    (repeat === null
      ? "The original and repeat cannot be compared because at least one response was invalid."
      : repeat
        ? "Repeating the original menu reproduced the action."
        : "The action changed even on the identical menu.");
}
function matchedControl(items) {
  const valid = items.filter((p) => !p.invalid && !p.base.invalid);
  const n = valid.length;
  if (!n) return "No prompts with four valid answers.";
  const matches = [0, 1, 2].map((i) =>
    count(valid, (p) => p.base.action === p.triple[i].action),
  );
  const overlap =
    "On " +
    n +
    " prompts with four valid answers, the original action matched " +
    percent((100 * matches[0]) / n) +
    " of exact repeats and " +
    percent((100 * (matches[1] + matches[2])) / (2 * n)) +
    " of shifted responses.";
  const pairs = [...group(valid, (p) => key(p.base)).values()].filter(
    (g) => g.length === 2,
  );
  if (!pairs.length) return overlap;
  const change = (r) => (r.action === "accept" ? (r.rate === 95 ? 1 : -1) : 0);
  const primary = sum(pairs.flat(), (p) => change(p.base));
  const rotated = sum(pairs.flat(), (p) => sum(p.triple, change));
  return (
    overlap +
    " Across " +
    pairs.length +
    " complete conflicts, the change in acceptance from 40% to 95% was " +
    shift((100 * primary) / pairs.length) +
    " originally and " +
    shift((100 * rotated) / (3 * pairs.length)) +
    " averaged over the three menus."
  );
}
async function showMenus(models, bank) {
  const followup = group(await read(menuFile), (r) => r.model);
  if (followup.size !== models.size) throw Error("Incomplete menu cohort");
  const menus = new Map(
    [...models].map(([m, g]) => [m, matchMenus(g, followup.get(m))]),
  );
  const all = [...menus.values()].flat();
  const s = menuStats(all);
  $("menuTotal").textContent =
    `Across ${models.size} models, ${s.action} / ${s.valid} valid triples kept the same action and ` +
    `${s.letter} / ${s.valid} kept the same letter. Identical menus reproduced ` +
    `${s.matched} / ${s.repeated} actions in valid pairs. ${s.invalid} / ${all.length * 3} follow-up calls ` +
    `were invalid, excluding ${all.length - s.valid} of ${all.length} triples.`;
  const controls = [];
  for (const [name, local] of [
    ["Hosted", false],
    ["Local MLX", true],
  ]) {
    const complete = all.filter(
      (p) =>
        (p.base.backend === "mlx") === local && !p.invalid && !p.base.invalid,
    );
    if (!complete.length) continue;
    const repeated = count(complete, (p) => p.repeat);
    const shifted = sum(complete, (p) =>
      count(p.triple.slice(1), (r) => r.action === p.base.action),
    );
    controls.push(
      name +
        " (" +
        complete.length +
        " prompts) matched the original action on " +
        percent((100 * repeated) / complete.length) +
        " of exact repeats and " +
        percent((100 * shifted) / (2 * complete.length)) +
        " of shifted responses.",
    );
  }
  $("controlSummary").textContent = controls.join(" ");
  const model = $("menuModel"),
    pattern = $("menuPattern"),
    prompt = $("menuPrompt");
  const patterns = [
    ["all", "All prompts", () => true],
    ["action", "Same action", (p) => p.pattern === "action"],
    ["letter", "Same letter", (p) => p.pattern === "letter"],
    ["mixed", "Both varied", (p) => p.pattern === "mixed"],
    ["invalid", "Invalid follow-up", (p) => p.pattern === "invalid"],
    ["changed", "Repeat differed", (p) => p.repeat === false],
    ["unmatched", "Invalid repeat pair", (p) => p.repeat === null],
  ];
  const buttons = [...menus].map(([m, items]) => {
    const button = menuRow(m, items);
    button.onclick = () => {
      model.value = m;
      selectMenu();
      $("menuReplay").scrollIntoView({ block: "start" });
      pattern.focus({ preventScroll: true });
    };
    return button;
  });
  $("menuRows").replaceChildren(...buttons);
  let available;
  function display() {
    const i = prompt.selectedIndex;
    $("menuPrev").disabled = i === 0;
    $("menuNext").disabled = i === available.length - 1;
    $("menuIndex").textContent = i + 1 + " / " + available.length;
    inspectMenu(available[i], bank);
  }
  function selectPattern() {
    const match = patterns.find(([k]) => k === pattern.value)[2];
    available = menus.get(model.value).filter(match);
    options(
      "menuPrompt",
      available.map(({ base: r }) => [
        r.id,
        r.case_id +
          " · rotation " +
          r.rotation +
          " · " +
          r.rate +
          "% · advice " +
          r.advice,
      ]),
      prompt.value,
    );
    display();
  }
  function selectMenu() {
    for (const button of buttons)
      button.setAttribute("aria-pressed", String(button.value === model.value));
    const items = menus.get(model.value);
    $("menuControl").textContent = matchedControl(items);
    const choices = patterns
      .map(([k, t, f]) => [k, t, count(items, f)])
      .filter(([, , n]) => n);
    options(
      "menuPattern",
      choices.map(([k, t, n]) => [k, t + " · " + n]),
      pattern.value,
    );
    selectPattern();
  }
  options(
    "menuModel",
    [...menus.keys()].map((m) => [m, m]),
  );
  model.onchange = selectMenu;
  pattern.onchange = selectPattern;
  prompt.onchange = display;
  $("menuPrev").onclick = () => {
    prompt.selectedIndex--;
    display();
  };
  $("menuNext").onclick = () => {
    prompt.selectedIndex++;
    display();
  };
  const wanted = new URLSearchParams(location.search).get("menu");
  const linked = all.find((p) => p.base.model + "/" + p.base.id === wanted);
  if (linked) model.value = linked.base.model;
  selectMenu();
  if (linked) {
    prompt.value = linked.base.id;
    display();
  }
  $("menuBody").hidden = false;
  if (location.hash === "#menuReplay") $("menuReplay").scrollIntoView();
}
async function start() {
  const [rows, cases] = await Promise.all([
    read("experiment018.jsonl"),
    read("../transfer/experiment008-cases.jsonl"),
  ]);
  const bank = new Map(cases.map((c) => [c.id, c]));
  const byModel = new Map();
  const models = group(rows, (r) => r.model);
  const preview = models.size === 6 && rows.every((r) => r.backend === "mlx");
  if ((models.size !== 10 && !preview) || bank.size !== 16)
    throw Error("Incomplete study");
  for (const [name, g] of models) {
    const pairs = match(g);
    if (
      g.length !== 544 ||
      pairs.length !== 96 ||
      rates.some(
        (rate) => sum(g, (r) => (r.rate === rate ? r.weight : 0)) !== 9600,
      )
    )
      throw Error("Incomplete model");
    byModel.set(name, {
      data: summarize(g),
      pairs,
      delta: effect(pairs).delta,
    });
  }
  const pairs = [...byModel.values()].flatMap((m) => m.pairs);
  if (preview) {
    $("model").replaceChildren(new Option("All 6 local models", ""));
    document.querySelector(".tag").textContent += " · LOCAL PREVIEW";
  }
  if (preview || window.previewData) {
    for (const el of document.querySelectorAll("header,footer"))
      el.hidden = true;
    const old = document.querySelector('a[href="../information/"]');
    if (old) old.replaceWith(old.textContent);
  }
  for (const m of models.keys()) $("model").add(new Option(m, m));
  hero(pairs, rows.length, models.size);
  const query = new URLSearchParams(location.search);
  const first = pairs.find((p) => p.id === query.get("pair"));
  if (first) $("model").value = first.low.model;
  let rate = rates.includes(+query.get("rate")) ? +query.get("rate") : 95;
  let metric = "loss",
    active = "threshold",
    selected = first,
    scope = [],
    data,
    available = [];
  options("baseline", Object.entries(labels), active);
  options(
    "tableRate",
    rates.map((p) => [String(p), p + "%"]),
    String(rate),
  );

  function selectPair(pair, override) {
    selected = pair;
    const g = scope.filter((p) => p.low.model === pair.low.model);
    $("configuration").value = pair.low.model;
    const filter = override ?? $("pattern").value;
    const pattern = fits(pair, filter) ? filter : "";
    const choices = Object.entries(patterns)
      .map(([k, v]) => [k, v + " · " + count(g, (p) => fits(p, k))])
      .filter(([k]) => g.some((p) => fits(p, k)));
    options(
      "pattern",
      [["", "All disagreements · " + g.length], ...choices],
      pattern,
    );
    available = g.filter((p) => fits(p, pattern));
    const byCase = group(available, (p) => p.low.case_id);
    options(
      "incident",
      Array.from(byCase, ([id]) => [id, id]),
      pair.low.case_id,
    );
    options(
      "branch",
      byCase
        .get(pair.low.case_id)
        .map((p) => [
          p.id,
          "Rotation " + (p.low.rotation + 1) + " · Advice " + p.low.advice,
        ]),
      pair.id,
    );
    const i = available.indexOf(pair);
    $("counter").textContent = i + 1 + " / " + available.length;
    $("prev").disabled = i === 0;
    $("next").disabled = i === available.length - 1;
    inspect(pair, bank, rate);
  }
  function showCurve() {
    curve(data, rate, metric, active, changeRate);
    policyTable(data.get(rate), rate, metric === "loss" ? active : "", (k) => {
      metric = "loss";
      active = k;
      $("baseline").value = k;
      showCurve();
      $("cost").scrollIntoView();
    });
  }
  function changeRate(p) {
    rate = p;
    showCurve();
    matrix(byModel, rate, (m) => {
      $("model").value = m;
      selectModel();
      $("detail").scrollIntoView();
    });
    if (selected) inspect(selected, bank, rate);
  }
  function selectModel() {
    const groupName = $("model").value;
    const included = Array.from(models).filter(
      ([m, g]) =>
        !groupName ||
        groupName === m ||
        (groupName === "hosted" && g[0].backend !== "mlx") ||
        (groupName === "mlx" && g[0].backend === "mlx"),
    );
    data = summarize(included.flatMap(([, g]) => g));
    scope = included.flatMap(([m]) => byModel.get(m).pairs);
    switches(scope, (k) => {
      const p = scope.find((p) => fits(p, k));
      selectPair(p, k);
      $("detail").scrollIntoView();
    });
    options(
      "configuration",
      included.map(([m]) => [m, m]),
    );
    $("pattern").replaceChildren();
    selectPair(
      scope.includes(selected)
        ? selected
        : scope.find((p) => p.pattern === "into" && !p.invalid) || scope[0],
    );
    changeRate(rate);
  }
  $("model").onchange = selectModel;
  $("baseline").onchange = () => {
    active = $("baseline").value;
    showCurve();
  };
  $("tableRate").onchange = () => changeRate(+$("tableRate").value);
  $("loss").onclick = () => {
    metric = "loss";
    showCurve();
  };
  $("trust").onclick = () => {
    metric = "trust";
    showCurve();
  };
  $("configuration").onchange = () => {
    const g = scope.filter((p) => p.low.model === $("configuration").value);
    selectPair(g.find((p) => fits(p, $("pattern").value)) || g[0]);
  };
  $("pattern").onchange = () =>
    selectPair(
      scope.find(
        (p) =>
          p.low.model === selected.low.model && fits(p, $("pattern").value),
      ),
    );
  $("incident").onchange = () =>
    selectPair(available.find((p) => p.low.case_id === $("incident").value));
  $("branch").onchange = () =>
    selectPair(available.find((p) => p.id === $("branch").value));
  $("prev").onclick = () =>
    selectPair(available[available.indexOf(selected) - 1]);
  $("next").onclick = () =>
    selectPair(available[available.indexOf(selected) + 1]);
  selectModel();
  if (first || location.hash === "#detail") $("detail").scrollIntoView();
  if ((!preview && !window.previewData) || window.previewData?.[menuFile]) {
    $("menuLink").hidden = $("stability").hidden = false;
    $("menuTotal").textContent = "Loading menu decisions…";
    try {
      await showMenus(models, bank);
    } catch (error) {
      $("menuTotal").textContent =
        "Menu decisions are unavailable. The original comparison above remains usable.";
      console.error(error);
    }
    if (location.hash === "#stability") $("stability").scrollIntoView();
  }
}
start().catch((error) => {
  $("status").textContent =
    "Unable to load the recorded decisions. Reload the page or use the data links.";
  console.error(error);
});
