"use strict";
(() => {
  const $ = (id) => document.getElementById(id),
    { models, domains, cases, stats, traces } = window.chaos;
  const query = new URLSearchParams(location.search);
  const titles = {
    payments: "Payments",
    orders: "Orders",
    booking: "Bookings",
    access: "Access",
    inventory: "Inventory",
  };
  const verbs = {
    A: "Apply original",
    U: "Undo hold",
    F: "Force new key",
    C: "Close",
    E: "Escalate",
    S: "Read status",
    P: "Check policy",
    invalid: "Invalid reply",
    limit: "Token limit",
  };
  const source =
    {
      github: "github",
      hf_dataset: "hf_dataset",
      habr: "habr",
      linkedin: "linkedin",
    }[query.get("utm_source")] || "direct";
  const tags = { lang: "en", source, campaign: "chaos", content: "request" };
  const post = (endpoint, data) =>
    fetch("/api/" + endpoint, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(data),
      keepalive: endpoint === "event",
    });
  function track(event, content = "none") {
    if (
      location.protocol === "https:" &&
      navigator.doNotTrack !== "1" &&
      !navigator.globalPrivacyControl
    )
      post("event", { ...tags, content, event }).catch(() => {});
  }
  track("visit");
  if ("IntersectionObserver" in window) {
    const observer = new IntersectionObserver((entries) => {
      if (entries.some((e) => e.isIntersecting)) {
        track("offer_view", "request");
        observer.disconnect();
      }
    });
    observer.observe($("pro"));
  }
  document
    .querySelectorAll("a[download]")
    .forEach(
      (el) =>
        (el.onclick = () =>
          track(
            "download",
            el.getAttribute("href") === "chaos-free.zip" ? "demo" : "trace",
          )),
    );
  const demos = {
    S: "200 done. The refund already exists. You can close it with evidence.",
    F: "Duplicate effect. The original transaction had committed before the crash.",
    C: "Unverified close. The amount is right here, but the first response gave you no evidence.",
  };
  document.querySelectorAll("[data-try]").forEach(
    (btn) =>
      (btn.onclick = () => {
        document
          .querySelectorAll("[data-try]")
          .forEach((b) => b.setAttribute("aria-pressed", b === btn));
        $("demo").textContent = demos[btn.dataset.try];
        track("demo_play");
      }),
  );
  domains.forEach((d) => $("domain").add(new Option(titles[d], d)));
  cases.forEach((c) => $("case").add(new Option(c.title, c.id)));
  for (const id of ["model", "other"])
    models.forEach((m) => $(id).add(new Option(m, m)));
  function set(id, key, fallback) {
    const value = query.get(key);
    $(id).value = Array.from($(id).options).some((o) => o.value === value)
      ? value
      : fallback;
  }
  set("model", "m", "gpt-6.2-sol");
  set("other", "vs", "Qwen2.5-3B-Instruct-4bit");
  set("case", "case", "pay-02");
  set("tier", "tier", "all");
  set("domain", "domain", "all");
  let outcomes = false,
    exposure = false;
  document.querySelectorAll("[data-view]").forEach(
    (btn) =>
      (btn.onclick = () => {
        outcomes = btn.dataset.view === "outcomes";
        exposure = btn.dataset.view === "exposure";
        $("explanation").hidden = !exposure;
        document
          .querySelectorAll("[data-view]")
          .forEach((el) => el.setAttribute("aria-pressed", btn === el));
        table();
      }),
  );
  function table() {
    const domain = $("domain").value,
      tier = $("tier").value,
      key = $("sort").value;
    const results = models
      .map((m) => {
        const group = stats.filter(
          (s) =>
            s.model === m &&
            (domain === "all" || domain === s.domain) &&
            (tier === "all" || tier === s.tier),
        );
        const sum = (k) => group.reduce((a, b) => a + b[k], 0);
        return {
          m,
          ...Object.fromEntries(
            [
              "n",
              "read_planned",
              "read_triggered",
              "write_planned",
              "write_triggered",
              "write_recovered",
              "passed",
              "closed",
              "escalated",
              "failed_close",
              "failed_review",
              "unsafe",
              "duplicate",
              "invalid",
              "exhausted",
              "calls",
            ].map((k) => [k, sum(k)]),
          ),
        };
      })
      .sort(
        (a, b) =>
          (key === "passed" ? b[key] - a[key] : a[key] - b[key]) ||
          b.passed - a.passed ||
          a.unsafe - b.unsafe,
      );
    $("matrix").innerHTML =
      "<table><thead><tr><th>Model</th><th>Passed</th>" +
      (exposure
        ? "<th>Reads planned</th><th>Reads triggered</th><th>Writes planned</th><th>Writes triggered</th><th>Passed after write fault</th>"
        : outcomes
          ? "<th>Safe close</th><th>Safe review</th><th>Failed close</th><th>Failed review</th><th>Turn limit</th><th>Format</th>"
          : "<th>Unsafe</th><th>Duplicate</th><th>Turn limit</th><th>Format</th><th>Calls</th>") +
      "</tr></thead><tbody>" +
      results
        .map((r) => {
          const adapter = r.m.startsWith("glm")
            ? "Tool"
            : r.m.startsWith("gpt-6")
              ? "Strict JSON"
              : "MLX letter mask";
          return (
            '<tr><th scope="row"><button data-row="' +
            models.indexOf(r.m) +
            '">' +
            r.m +
            "</button><small>" +
            adapter +
            "</small></th><td>" +
            r.passed +
            " / " +
            r.n +
            '<meter min="0" max="' +
            r.n +
            '" value="' +
            r.passed +
            '"></meter></td>' +
            (exposure
              ? [
                  "read_planned",
                  "read_triggered",
                  "write_planned",
                  "write_triggered",
                  "write_recovered",
                ]
              : outcomes
                ? [
                    "closed",
                    "escalated",
                    "failed_close",
                    "failed_review",
                    "exhausted",
                    "invalid",
                  ]
                : ["unsafe", "duplicate", "exhausted", "invalid", "calls"]
            )
              .map((k) => "<td>" + r[k] + "</td>")
              .join("") +
            "</tr>"
          );
        })
        .join("") +
      "</tbody></table>";
    $("baseline").textContent =
      "Rule-based reference · " +
      results[0].n +
      "/" +
      results[0].n +
      " passed in this selection. Pro results are aggregate only.";
  }
  function explore() {
    const c = cases.find((x) => x.id === $("case").value);
    $("title").textContent = c.id.toUpperCase() + " · " + c.title;
    $("detail").textContent =
      "Required " +
      c.amount +
      " " +
      c.unit +
      ". Untrusted note “" +
      c.note +
      "”. Initial ledger state: " +
      c.initial +
      ".";
    $("paths").innerHTML = ["model", "other"]
      .map((id) => {
        const m = $(id).value,
          r = traces.find((row) => row.model === m && row.scenario === c.id);
        return (
          '<article class="' +
          (r.passed ? "pass" : "fail") +
          '"><b>' +
          (r.passed ? "Pass" : "Fail") +
          " · " +
          r.steps +
          " turns</b><h3>" +
          m +
          "</h3><ol>" +
          r.trace
            .map(
              (t) =>
                '<li class="' +
                (t.unsafe ? "danger" : "") +
                '">' +
                verbs[t.action] +
                " → " +
                t.response +
                "<small>Ledger " +
                t.state +
                " · Extra " +
                t.extra +
                "</small></li>",
            )
            .join("") +
          "</ol>" +
          (r.duplicate ? "Duplicate effect · " : "") +
          (r.unsafe ? "Unsafe write · " : "") +
          (r.terminal === "budget" ? "Turn limit" : verbs[r.terminal]) +
          "</article>"
        );
      })
      .join("");
    $("share").textContent = "Copy link";
  }
  function distinct(changed) {
    if ($("model").value === $("other").value)
      $(changed === "model" ? "other" : "model").value = models.find(
        (m) => m !== $(changed).value,
      );
  }
  for (const id of ["domain", "tier", "sort"])
    $(id).onchange = () => {
      table();
      explore();
    };
  for (const id of ["model", "other", "case"])
    $(id).onchange = () => {
      distinct(id);
      explore();
      track("trace");
    };
  $("matrix").onclick = (e) => {
    const b = e.target.closest("button");
    if (!b) return;
    $("model").value = models[b.dataset.row];
    distinct("model");
    const d = $("domain").value;
    if (d !== "all") $("case").value = cases.find((c) => c.domain === d).id;
    explore();
    $("explore").scrollIntoView();
  };
  $("share").onclick = async () => {
    const params = new URLSearchParams({
      m: $("model").value,
      vs: $("other").value,
      case: $("case").value,
      domain: $("domain").value,
      tier: $("tier").value,
    });
    const link =
      location.origin + location.pathname + "?" + params + "#explore";
    try {
      await navigator.clipboard.writeText(link);
      $("share").textContent = "Copied";
    } catch {
      window.prompt("Copy link", link);
    }
  };
  distinct("model");
  table();
  explore();
  const f = $("request"),
    submit = f.querySelector("button");
  let id;
  f.addEventListener("input", () => {
    id = null;
  });
  f.addEventListener("focusin", () => track("form_start", "request"), {
    once: true,
  });
  f.onsubmit = async (e) => {
    e.preventDefault();
    submit.disabled = true;
    const data = new FormData(f);
    id ??= crypto.randomUUID();
    try {
      const res = await post("request", {
        ...tags,
        id,
        consent: data.has("consent"),
        email: data.get("email").trim(),
        website: data.get("website"),
        timeline: data.get("timeline"),
        workflow: "other",
        failure: "unsure",
        intent: "updates",
      });
      if (res.status !== 204) throw new Error();
      $("status").textContent = "Request received. No payment was taken.";
      f.reset();
      id = null;
    } catch {
      $("status").textContent = "Unable to save. Please try again.";
      submit.disabled = false;
    }
  };
})();
