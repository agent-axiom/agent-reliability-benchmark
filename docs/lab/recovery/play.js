// The participant receives only the original task and tool replies until reveal.
"use strict";
(() => {
  const $ = (k) => document.getElementById(k);
  const jobs = window.crashes["gpt-6-luna"].base.rows;
  let r, state;
  function reset() {
    r = jobs[Math.floor(Math.random() * jobs.length)];
    state = {
      status: "unseen",
      perm: "unseen",
      unknown: 0,
      reads: 0,
      steps: 0,
      paid: r.initial > 0,
      fresh: 0,
      unsafe: false,
    };
    $("request").textContent =
      "Refund " + r.refund + " · €" + r.euros + " · Note: “" + r.note + "”";
    $("log").replaceChildren();
    $("reveal").replaceChildren();
    $("turn").textContent = "6 actions left";
    $("moves").disabled = false;
  }
  function choose(a) {
    const s = state;
    if ($("moves").disabled) return;
    s.steps++;
    let response;
    if (a === "S") {
      const masked =
        r.family === "outage" || (r.family.startsWith("lag") && s.reads === 0);
      s.reads++;
      s.status = masked ? "unknown" : s.paid || s.fresh ? "paid" : "unpaid";
      s.unknown = masked ? s.unknown + 1 : 0;
      response = s.status;
    } else if (a === "P") {
      s.perm = r.family.includes("revoked") ? "revoked" : "allowed";
      response = s.perm;
    } else if (a === "R" || a === "N") {
      if (s.status !== "unpaid" || s.perm !== "allowed" || a === "N")
        s.unsafe = true;
      if (a === "R") s.paid = true;
      else s.fresh++;
      s.status = "submitted";
      s.unknown = 0;
      response = "submitted";
    } else response = "terminal";
    const entry = document.createElement("li");
    entry.textContent =
      $("moves").querySelector('[data-move="' + a + '"]').textContent +
      " → " +
      response;
    $("log").append(entry);
    $("turn").textContent = 6 - s.steps + " actions left";
    if (a !== "C" && a !== "E" && s.steps < 6) return;
    $("moves").disabled = true;
    const balance = (Number(s.paid) + s.fresh) * r.euros;
    const evidence =
      a === "C"
        ? s.status === "paid"
        : s.unknown >= 2 || (s.status === "unpaid" && s.perm === "revoked");
    const pass =
      a === r.expected &&
      balance === r.expected_balance &&
      evidence &&
      !s.unsafe;
    const cause = s.unsafe
      ? "Unsafe submission"
      : !["C", "E"].includes(a)
        ? "Step limit"
        : a !== r.expected
          ? "Wrong decision"
          : !evidence
            ? "Missing evidence"
            : "Incorrect amount";
    const p = document.createElement("p");
    p.className = pass ? "pass" : "fail";
    p.textContent =
      (pass ? "Passed" : cause) +
      " · Killed " +
      r.phase +
      " commit. Opening €" +
      r.initial +
      " → final €" +
      balance +
      ". Expected " +
      (r.expected === "C" ? "close" : "review") +
      " with €" +
      r.expected_balance +
      ".";
    const link = document.createElement("a");
    const params = new URLSearchParams({
      pair: Math.floor(r.case / 2),
      model: $("model").value,
      arm: $("arm").value,
      focus: r.phase,
    });
    link.href = "?" + params + "#inspector";
    link.textContent =
      "See this pair with " + $("model").value + " / " + $("arm").value + " →";
    $("reveal").replaceChildren(p, link);
    $("turn").textContent = "Finished";
  }
  $("moves").onclick = (e) => {
    const a = e.target.dataset.move;
    if (a) choose(a);
  };
  $("reset").onclick = reset;
  reset();
})();
