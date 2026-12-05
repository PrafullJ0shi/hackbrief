(function () {
  "use strict";
  const $ = (id) => document.getElementById(id);
  const worker = new Worker("worker.js");
  const NAMES = { repo: "Code repository link", video: "Demo or walkthrough video", deck: "Slides / pitch deck",
    live_link: "Live deployed link", pdf_or_document: "PDF or written document" };
  const esc = (s) => String(s == null ? "" : s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));

  const zones = ["Asia/Kolkata", "Europe/London", "Europe/Paris", "America/New_York", "America/Chicago",
    "America/Los_Angeles", "Asia/Singapore", "Asia/Tokyo", "Australia/Sydney", "Etc/UTC"];
  const mine = Intl.DateTimeFormat().resolvedOptions().timeZone;
  if (mine && !zones.includes(mine)) zones.unshift(mine);
  zones.forEach((z) => { const o = document.createElement("option"); o.value = o.textContent = z; $("tz").appendChild(o); });
  $("tz").value = zones.includes(mine) ? mine : "Asia/Kolkata";

  function row(fact, value, f) {
    const st = f.value == null ? '<span class="muted">not stated</span>'
      : f.verified ? '<span class="ok">verified</span>' : '<span class="no">not verified</span>';
    const note = f.note ? `<br><span class="muted">${esc(f.note)}</span>` : "";
    return `<tr><td>${fact}</td><td>${value}</td><td class="q">${esc(f.quote)}</td><td>${st}${note}</td></tr>`;
  }

  function show(d) {
    const b = d.brief;
    const v = b.deadline.value;
    $("when").textContent = v ? (v.converted ? v.converted + " " : v.local + " ") : "not found";
    $("asWritten").textContent = v ? (v.converted ? `${v.zone}. Written on the page as ${v.local} ${v.tz || ""}.` : "Time zone not written on the page.") : "";
    let html = row("Deadline", v ? esc(v.converted || v.local) : "-", b.deadline);
    html += row("Team size", b.team.value ? `${b.team.value.min} to ${b.team.value.max}` : "-", b.team);
    html += row("Fee", b.fee.value ? esc(b.fee.value) : "-", b.fee);
    const del = Object.entries(b.deliverables);
    if (del.length) del.forEach(([k, f]) => { html += row("Hand in", NAMES[k] || k, f); });
    else html += row("Hand in", "-", { value: null, quote: "" });
    html += row("Who can enter", b.eligibility.value ? esc(b.eligibility.value) : "-", b.eligibility);
    $("rows").innerHTML = html;
    $("warnings").innerHTML = b.warnings.map((w) => `<li>${esc(w)}</li>`).join("");
    if (d.ics === undefined) { $("icsLink").hidden = true; }
    else if (d.ics) { $("icsLink").href = URL.createObjectURL(new Blob([d.ics], { type: "text/calendar" })); $("icsLink").hidden = false; }
    else $("icsLink").hidden = true;
    if (d.checklist) { $("mdLink").hidden = false; $("mdLink").href = URL.createObjectURL(new Blob([d.checklist], { type: "text/markdown" })); }
    else $("mdLink").hidden = true;
    $("trace").textContent = `mode: ${b.mode}${b.model ? ", model: " + b.model : ""}\n` +
      (b.steps.length ? b.steps.map((s, i) => `${i + 1}. ${s.tool}(${JSON.stringify(s.args).slice(0, 140)})`).join("\n") : "no tool calls");
    $("out").hidden = false;
  }

  worker.onmessage = (e) => {
    const m = e.data;
    if (m.type === "status") $("status").textContent = m.text;
    if (m.type === "error") { $("status").textContent = "Error: " + m.text; $("go").disabled = false; }
    if (m.type === "result") { $("status").textContent = "Done."; $("go").disabled = false; show(m.data); }
  };
  worker.postMessage({ type: "warm" });

  $("go").addEventListener("click", () => {
    const text = $("text").value;
    if (text.trim().length < 40) { $("status").textContent = "Paste the page text first."; return; }
    $("go").disabled = true;
    const [url] = $("ep").value.split("|");
    const cfg = { url, model: $("model").value.trim(), key: $("key").value.trim() };
    const useModel = $("useModel").checked;
    if (useModel && !cfg.key) { $("status").textContent = "Add your API key under Model settings, or untick the agent box."; $("keybox").open = true; $("go").disabled = false; return; }
    worker.postMessage({ type: "run", text, tz: $("tz").value, useModel, cfg });
  });
  const setModel = () => { $("model").value = $("ep").value.split("|")[1]; };
  $("ep").addEventListener("change", setModel); setModel();
  fetch("examples/index.json").then((r) => r.json()).then((idx) => {
    idx.forEach((x) => { const o = document.createElement("option"); o.value = x.id; o.textContent = x.title; $("example").appendChild(o); });
  }).catch(() => {});
  $("example").addEventListener("change", async () => {
    if (!$("example").value) return;
    const b = await (await fetch("examples/" + $("example").value + ".json")).json();
    show({ brief: b });
    $("status").textContent = `Stored agent run: ${b.title}`;
    $("out").scrollIntoView({ behavior: "smooth" });
  });
  $("sample").addEventListener("click", async () => {
    $("text").value = await (await fetch("sample.txt")).text();
  });
})();
