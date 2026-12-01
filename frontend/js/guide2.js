// Vidyut extra tools: Best Day Finder, Group Match, Life Timeline, Auspicious Calendar,
// share images, calendar (.ics) export, daily reminder, confidence notes and "Explain" buttons.
(function () {
  const G = () => window.VidyutGuide.h;
  const CFG = window.VIDYUT_CONFIG || {};
  const MINE = ["luck", "match", "learn", "bestday", "group", "timeline", "calendar"];

  // ------------------------------------------------------------ utilities
  function shareCard(o) {
    const c = document.createElement("canvas"); c.width = 1080; c.height = 1080;
    const x = c.getContext("2d");
    const g = x.createLinearGradient(0, 0, 1080, 1080); g.addColorStop(0, "#FFF8E1"); g.addColorStop(1, "#E8F0FE");
    x.fillStyle = g; x.fillRect(0, 0, 1080, 1080);
    x.strokeStyle = "#1d2026"; x.lineWidth = 10; x.strokeRect(40, 40, 1000, 1000);
    x.fillStyle = "#1d2026"; x.textAlign = "center";
    x.font = "700 46px sans-serif"; x.fillText("\u26A1 Vidyut", 540, 130);
    x.font = "600 34px sans-serif"; x.fillStyle = "#5f6368"; x.fillText(o.kicker || "", 540, 200);
    x.fillStyle = "#1d2026"; x.font = "700 64px sans-serif";
    wrap(x, o.title || "", 540, 310, 900, 76);
    x.fillStyle = o.color || "#34A853"; x.font = "800 230px sans-serif"; x.fillText(o.big || "", 540, 640);
    x.fillStyle = "#1d2026"; x.font = "600 42px sans-serif";
    (o.lines || []).slice(0, 4).forEach((t, i) => wrap(x, t, 540, 740 + i * 62, 900, 50));
    x.fillStyle = "#5f6368"; x.font = "500 28px sans-serif"; x.fillText(o.footer || "vidyut-lilac.vercel.app", 540, 1000);
    return c;
  }
  function wrap(x, text, cx, y, maxW, lh) {
    const words = String(text).split(" "); let line = "", yy = y;
    words.forEach((w) => { const t = line + w + " "; if (x.measureText(t).width > maxW && line) { x.fillText(line.trim(), cx, yy); line = w + " "; yy += lh; } else line = t; });
    x.fillText(line.trim(), cx, yy);
  }
  async function shareCanvas(c, name) {
    const blob = await new Promise((r) => c.toBlob(r, "image/png"));
    const file = new File([blob], name, { type: "image/png" });
    if (navigator.canShare && navigator.canShare({ files: [file] })) {
      try { await navigator.share({ files: [file], title: "Vidyut" }); return; } catch (e) { if (e.name === "AbortError") return; }
    }
    const a = document.createElement("a"); a.href = URL.createObjectURL(blob); a.download = name; a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 2000);
  }
  function icsEsc(t) { return String(t).replace(/\\/g, "\\\\").replace(/[;,]/g, (m) => "\\" + m).replace(/\n/g, "\\n"); }
  function downloadIcs(events, name) {
    const L = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Vidyut//EN"];
    events.forEach((e, i) => {
      const m = String(e.time || "").match(/(\d\d):(\d\d)\D+(\d\d):(\d\d)/); if (!m) return;
      const d = e.date.replace(/-/g, "");
      L.push("BEGIN:VEVENT", `UID:vidyut-${d}-${i}@vidyut`, `DTSTAMP:${d}T000000Z`, `DTSTART:${d}T${m[1]}${m[2]}00`, `DTEND:${d}T${m[3]}${m[4]}00`,
        `SUMMARY:${icsEsc(e.title)}`, `DESCRIPTION:${icsEsc(e.desc || "")}`, "BEGIN:VALARM", "TRIGGER:-PT10M", "ACTION:DISPLAY", "DESCRIPTION:Vidyut", "END:VALARM", "END:VEVENT");
    });
    L.push("END:VCALENDAR");
    const blob = new Blob([L.join("\r\n")], { type: "text/calendar;charset=utf-8" });
    const a = document.createElement("a"); a.href = URL.createObjectURL(blob); a.download = name; a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 2000);
  }
  const confBox = (conf) => {
    const list = (Array.isArray(conf) ? conf : [conf]).filter((c) => c && c.level !== "High");
    if (!list.length) return "";
    return `<div class="card yellow mb-16"><div class="card-kicker">Confidence: approximate</div><ul style="margin-left:18px;font-size:13.5px">${list.flatMap((c) => c.notes).map((n) => `<li>${G().esc(n)}</li>`).join("")}</ul></div>`;
  };
  const scoreHue = (v) => (v >= 74 ? "#34A853" : v >= 54 ? "#F9AB00" : "#EA4335");
  const SCORE_CLS = (v) => (v >= 74 ? "green" : v >= 54 ? "yellow" : "red");

  // ------------------------------------------------------------ hooks on Luck and Match
  function afterLuck(out, L, who, st) {
    const h = G();
    const enabled = !!localStorage.getItem("vidyut_notify");
    const box = document.createElement("div");
    box.innerHTML = confBox(L.confidence) + `
      <div class="card green mb-16"><div class="card-kicker">Small habits for today</div>
        <ul style="margin-left:18px;font-size:13.5px">${L.habits.map((x) => `<li>${h.esc(x)}</li>`).join("")}</ul></div>
      <div class="card mb-16"><div class="card-kicker">Take it with you</div>
        <div style="display:flex;gap:8px;flex-wrap:wrap">
          <button class="btn sm blue" id="lk-share">Share as image</button>
          <button class="btn sm yellow" id="lk-ics">Add next 14 days to my calendar</button>
          <button class="btn sm" id="lk-notify">${enabled ? "Turn off daily notification" : "Daily notification when I open Vidyut"}</button>
        </div>
        <p class="sub" style="margin-top:8px;font-size:12px">The calendar file puts your best-time window in your phone's calendar with a 10-minute reminder. The notification shows your luck once a day when you open Vidyut; true background push messages need an extra messaging service that isn't connected yet.</p>
        <div id="lk-msg" class="sub"></div></div>`;
    out.appendChild(box);
    document.getElementById("lk-share").onclick = () => shareCanvas(shareCard({
      kicker: `${L.weekday} ${L.date} \u00b7 ${L.category_label}`, title: L.headline, big: String(L.score), color: scoreHue(L.score),
      lines: [L.advice, `Best time: ${L.lucky.time}`, `Lucky colour ${L.lucky.color} \u00b7 number ${L.lucky.number}`] }), `vidyut-luck-${L.date}.png`);
    document.getElementById("lk-ics").onclick = async () => {
      const msg = document.getElementById("lk-msg"); msg.textContent = "Building your calendar...";
      try {
        const j = await h.post("/api/plan", { profile: who.profile, date: h.today(), days: 14, category: st.cat });
        downloadIcs(j.plan.days.map((d) => ({ date: d.date, time: d.time, title: `Vidyut best time (${d.planet}) - luck ${d.score}`, desc: `${d.headline}. Avoid starting things ${d.avoid}.` })), "vidyut-plan.ics");
        msg.textContent = "Done. Open the downloaded file to add it to your calendar.";
      } catch (e) { msg.textContent = e.message; }
    };
    document.getElementById("lk-notify").onclick = async () => {
      const msg = document.getElementById("lk-msg");
      if (localStorage.getItem("vidyut_notify")) { localStorage.removeItem("vidyut_notify"); msg.textContent = "Daily notification turned off."; return; }
      if (!("Notification" in window)) { msg.textContent = "This browser doesn't support notifications."; return; }
      const perm = await Notification.requestPermission();
      if (perm !== "granted") { msg.textContent = "Notifications were not allowed in the browser."; return; }
      localStorage.setItem("vidyut_notify", JSON.stringify({ profile: who.profile, last: "" }));
      msg.textContent = "Done. You'll get a notification the first time you open Vidyut each day.";
    };
  }
  function afterMatch(out, M) {
    const box = document.createElement("div");
    box.innerHTML = confBox(M.confidence) + `<div style="margin:12px 0"><button class="btn sm blue" id="mt-share">Share as image</button></div>`;
    out.appendChild(box);
    document.getElementById("mt-share").onclick = () => shareCanvas(shareCard({
      kicker: `${M.names[0]} & ${M.names[1]}`, title: M.headline, big: M.overall + "%", color: scoreHue(M.overall),
      lines: M.areas.slice().sort((a, b) => b.score - a.score).slice(0, 3).map((a) => `${a.label}: ${a.score}%`) }), "vidyut-match.png");
  }
  async function dailyNotify() {
    try {
      const n = JSON.parse(localStorage.getItem("vidyut_notify") || "null");
      const t = G().today();
      if (!n || n.last === t || !("Notification" in window) || Notification.permission !== "granted") return;
      const j = await G().post("/api/luck", { profile: n.profile, date: t, category: "overall" });
      new Notification(`Vidyut today: ${j.luck.score} - ${j.luck.headline}`, { body: `Best time ${j.luck.lucky.time}. Avoid starting things ${j.luck.lucky.avoid_time}.` });
      n.last = t; localStorage.setItem("vidyut_notify", JSON.stringify(n));
    } catch {}
  }

  // ------------------------------------------------------------ people picker helper
  async function personSelect(id, label, sel) {
    const people = await G().listPeople();
    const cur = document.getElementById("profile-select");
    const pick = sel && people.some((p) => p.id === sel) ? sel : (cur && people.some((p) => p.id === cur.value) ? cur.value : "sample");
    return { people, pick, html: `<div><label>${label}</label><select id="${id}">${G().opts(people, pick)}</select></div>` };
  }
  const profOf = (people, id) => (people.find((p) => p.id === id) || {}).profile || G().SAMPLE;
  const intro = (kicker, title, text) => `<div class="card yellow mb-16"><div class="card-kicker">${kicker}</div><h1>${title}</h1><p class="sub">${text}</p></div>`;

  // ------------------------------------------------------------ Best Day Finder
  const BD = { person: null, purpose: "interview", date: null, days: 30 };
  const PURPOSES = [["wedding", "Wedding / engagement"], ["talk", "Important conversation / proposal"], ["interview", "Job interview / new job"], ["launch", "Launch or publish something"], ["business", "Start a business / sign a deal"], ["property", "Buy property / housewarming"], ["vehicle", "Buy a vehicle"], ["travel", "Start a journey"], ["study", "Start studying / exam"], ["health", "Start treatment / fitness plan"]];
  async function renderBestDay() {
    const h = G(); h.setActive("bestday");
    const P = await personSelect("bd-person", "Who is it for?", BD.person); BD.person = P.pick; BD.date = BD.date || h.today();
    h.show(intro("Plan with the sky", "Best Day Finder", "Choose what you're planning. Vidyut ranks the best dates in your chosen window, gives the best hour on each, and shows days to avoid.") + `
      <div class="card mb-16"><div class="ctrl-row">${P.html}
        <div><label>What are you planning?</label><select id="bd-purpose">${PURPOSES.map(([v, l]) => `<option value="${v}" ${BD.purpose === v ? "selected" : ""}>${l}</option>`).join("")}</select></div>
        <div><label>Starting from</label><input id="bd-date" type="date" value="${BD.date}"></div>
        <div><label>Look ahead</label><select id="bd-days">${[14, 30, 60, 90].map((n) => `<option value="${n}" ${BD.days == n ? "selected" : ""}>${n} days</option>`).join("")}</select></div></div>
        <button class="btn blue" id="bd-go">Find best days</button></div><div id="bd-out"></div>`);
    document.getElementById("bd-go").onclick = async () => {
      BD.person = document.getElementById("bd-person").value; BD.purpose = document.getElementById("bd-purpose").value;
      BD.date = document.getElementById("bd-date").value || h.today(); BD.days = Number(document.getElementById("bd-days").value);
      const out = document.getElementById("bd-out"); out.innerHTML = `<div class="card"><p class="sub">Scanning ${BD.days} days...</p></div>`;
      try {
        const j = (await h.post("/api/bestday", { profile: profOf(P.people, BD.person), purpose: BD.purpose, date: BD.date, days: BD.days })).bestday;
        out.innerHTML = `<div class="card green mb-16"><div class="card-kicker">${h.esc(j.label)} \u00b7 judged on ${h.esc(j.category)} \u00b7 window average ${j.average}</div><h3 class="mb-16">Best dates</h3>
          <table class="data-table"><tr><th>Date</th><th>Day</th><th>Luck</th><th>Best hour</th><th>Avoid</th></tr>
          ${j.best.map((b) => `<tr><td class="mono">${b.date}</td><td>${h.esc(b.weekday)}</td><td><span class="pill ${SCORE_CLS(b.score)}">${b.score}</span></td><td class="mono">${h.esc(b.time)} (${h.esc(b.planet)})</td><td class="mono">${h.esc(b.avoid || "")}</td></tr>`).join("")}</table>
          <div style="display:flex;gap:8px;flex-wrap:wrap;margin-top:12px"><button class="btn sm yellow" id="bd-ics">Add these dates to my calendar</button><button class="btn sm blue" id="bd-share">Share top pick as image</button></div></div>
          <div class="card red"><div class="card-kicker">Better to avoid for this</div>
          <ul style="margin-left:18px;font-size:13.5px">${j.avoid.map((b) => `<li><b>${b.date}</b> (${h.esc(b.weekday)}): luck ${b.score}</li>`).join("")}</ul></div>`;
        document.getElementById("bd-ics").onclick = () => downloadIcs(j.best.map((b) => ({ date: b.date, time: b.time, title: `Vidyut: good for "${j.label}" (luck ${b.score})`, desc: `Avoid starting things ${b.avoid}` })), "vidyut-best-days.ics");
        document.getElementById("bd-share").onclick = () => { const b = j.best.slice().sort((x, y) => y.score - x.score)[0]; shareCanvas(shareCard({ kicker: j.label, title: `Best day: ${b.weekday} ${b.date}`, big: String(b.score), color: scoreHue(b.score), lines: [`Best hour ${b.time}`, `Avoid ${b.avoid}`] }), "vidyut-best-day.png"); };
      } catch (e) { out.innerHTML = `<div class="card red"><p>${h.esc(e.message)}</p></div>`; }
    };
  }

  // ------------------------------------------------------------ Group Match
  const GR = { picked: null, rel: "friend" };
  async function renderGroup() {
    const h = G(); h.setActive("group");
    const people = await h.listPeople();
    const cur = (document.getElementById("profile-select") || {}).value;
    GR.picked = GR.picked || new Set([cur || "sample"]);
    h.show(intro("Compare several people", "Group Match", "Tick 2 to 6 people (add more with + New at the top of the page). You get a table of who fits with whom, plus the best and toughest pairs.") + `
      <div class="card mb-16"><div class="ctrl-row"><div><label>Relationship type</label><select id="gr-rel">${[["friend", "Friends"], ["family", "Family"], ["business", "Team / business"], ["romantic", "Romantic"]].map(([v, l]) => `<option value="${v}" ${GR.rel === v ? "selected" : ""}>${l}</option>`).join("")}</select></div></div>
        <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:6px;margin-bottom:12px">
        ${people.map((p) => `<label style="display:flex;gap:8px;align-items:center;margin:0;font-size:13px"><input type="checkbox" class="gr-cb" value="${h.esc(p.id)}" ${GR.picked.has(p.id) ? "checked" : ""} style="width:auto"> ${h.esc(p.label)}</label>`).join("")}</div>
        <button class="btn blue" id="gr-go">Compare</button></div><div id="gr-out"></div>`);
    document.getElementById("gr-go").onclick = async () => {
      const ids = [...document.querySelectorAll(".gr-cb:checked")].map((c) => c.value); GR.picked = new Set(ids); GR.rel = document.getElementById("gr-rel").value;
      const out = document.getElementById("gr-out");
      if (ids.length < 2 || ids.length > 6) { out.innerHTML = `<div class="card red"><p>Please tick between 2 and 6 people.</p></div>`; return; }
      out.innerHTML = `<div class="card"><p class="sub">Comparing ${ids.length} charts...</p></div>`;
      try {
        const j = (await h.post("/api/group", { profiles: ids.map((id) => profOf(people, id)), relation: GR.rel })).group;
        const head = `<tr><th></th>${j.names.map((n) => `<th>${h.esc(n)}</th>`).join("")}</tr>`;
        const rows = j.matrix.map((r, i) => `<tr><th>${h.esc(j.names[i])}</th>${r.map((v) => `<td style="text-align:center">${v == null ? "-" : `<span class="pill ${SCORE_CLS(v)}">${v}%</span>`}</td>`).join("")}</tr>`).join("");
        out.innerHTML = `<div class="grid-3 mb-16">
          <div class="card green"><div class="card-kicker">Best pair</div><h3>${h.esc(j.best.a)} &amp; ${h.esc(j.best.b)}</h3><p class="sub">${j.best.score}% \u00b7 ${h.esc(j.best.headline)}</p></div>
          <div class="card red"><div class="card-kicker">Needs the most care</div><h3>${h.esc(j.toughest.a)} &amp; ${h.esc(j.toughest.b)}</h3><p class="sub">${j.toughest.score}% \u00b7 ${h.esc(j.toughest.headline)}</p></div>
          <div class="card blue"><div class="card-kicker">Easiest to get along with overall</div><h3>${h.esc(j.most_compatible_overall)}</h3></div></div>
          <div class="card"><div class="card-kicker">Match table</div><div style="overflow:auto"><table class="data-table">${head}${rows}</table></div>
          <p class="sub" style="margin-top:8px">For the full breakdown of any pair, open Compatibility.</p></div>`;
      } catch (e) { out.innerHTML = `<div class="card red"><p>${h.esc(e.message)}</p></div>`; }
    };
  }

  // ------------------------------------------------------------ Life Timeline
  const TL = { person: null };
  const evKey = (id) => "vidyut_events_" + id;
  const loadEv = (id) => { try { return JSON.parse(localStorage.getItem(evKey(id)) || "[]"); } catch { return []; } };
  async function renderTimeline() {
    const h = G(); h.setActive("timeline");
    const P = await personSelect("tl-person", "Whose life?", TL.person); TL.person = P.pick;
    const evs = loadEv(TL.person);
    h.show(intro("Test the chart against real life", "Life Timeline", "Add past events (job, move, relationship, loss, win). Vidyut shows which life chapter each one happened in and finds patterns. Events are saved only on this device.") + `
      <div class="card mb-16"><div class="ctrl-row">${P.html}
        <div><label>Date</label><input id="tl-date" type="date"></div>
        <div><label>What happened</label><input id="tl-title" placeholder="e.g. Changed jobs"></div>
        <div><label>Type</label><select id="tl-kind"><option value="good">Good news</option><option value="hard">Hard time</option><option value="change">Big change</option><option value="neutral">Neutral</option></select></div></div>
        <div style="display:flex;gap:8px;flex-wrap:wrap"><button class="btn sm blue" id="tl-add">Add event</button><button class="btn sm green" id="tl-run">Analyse my timeline</button></div>
        <div id="tl-msg" class="sub" style="margin-top:8px"></div>
        <ul id="tl-list" style="margin:10px 0 0 18px;font-size:13.5px">${evs.map((e, i) => `<li>${h.esc(e.date)} \u2013 ${h.esc(e.title)} (${h.esc(e.kind)}) <button class="btn sm" data-del="${i}">remove</button></li>`).join("") || "<li class='sub'>No events yet.</li>"}</ul></div><div id="tl-out"></div>`);
    document.getElementById("tl-person").onchange = (e) => { TL.person = e.target.value; renderTimeline(); };
    document.getElementById("tl-add").onclick = () => {
      const d = document.getElementById("tl-date").value, t = document.getElementById("tl-title").value.trim();
      if (!d || !t) { document.getElementById("tl-msg").textContent = "Enter a date and what happened."; return; }
      const l = loadEv(TL.person); l.push({ date: d, title: t, kind: document.getElementById("tl-kind").value }); l.sort((a, b) => a.date.localeCompare(b.date));
      localStorage.setItem(evKey(TL.person), JSON.stringify(l)); renderTimeline();
    };
    document.querySelectorAll("[data-del]").forEach((b) => b.onclick = () => { const l = loadEv(TL.person); l.splice(Number(b.dataset.del), 1); localStorage.setItem(evKey(TL.person), JSON.stringify(l)); renderTimeline(); });
    document.getElementById("tl-run").onclick = async () => {
      const out = document.getElementById("tl-out"); const l = loadEv(TL.person);
      if (!l.length) { out.innerHTML = `<div class="card red"><p>Add at least one event first.</p></div>`; return; }
      out.innerHTML = `<div class="card"><p class="sub">Placing your events on your chapters...</p></div>`;
      try {
        const j = (await h.post("/api/timeline", { profile: profOf(P.people, TL.person), events: l })).timeline;
        out.innerHTML = `<div class="card green mb-16"><div class="card-kicker">Patterns</div><ul style="margin-left:18px;font-size:14px">${j.insights.map((x) => `<li>${h.esc(x)}</li>`).join("")}</ul></div>
          <div class="card"><div class="card-kicker">Your events on your life chapters</div><table class="data-table"><tr><th>Date</th><th>Event</th><th>Type</th><th>Life chapter</th><th>10-year wind</th><th>Annual spotlight sector</th></tr>
          ${j.events.map((e) => `<tr><td class="mono">${h.esc(e.date)}</td><td>${h.esc(e.title)}</td><td>${h.esc(e.kind)}</td><td>${h.esc(e.chapter)}</td><td>${h.esc(e.wind || "-")}</td><td>S${e.spotlight ?? "-"}</td></tr>`).join("")}</table>
          <p class="sub" style="margin-top:8px">Use this to judge for yourself whether the chapters matched what you lived through.</p></div>`;
      } catch (e) { out.innerHTML = `<div class="card red"><p>${h.esc(e.message)}</p></div>`; }
    };
  }

  // ------------------------------------------------------------ Auspicious Calendar
  const CAL = { person: null, y: new Date().getFullYear(), m: new Date().getMonth() + 1 };
  const MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"];
  async function renderCalendar() {
    const h = G(); h.setActive("calendar");
    const P = await personSelect("cl-person", "Whose calendar?", CAL.person); CAL.person = P.pick;
    h.show(intro("Dates that matter", "Auspicious Calendar", "New and full Moons, eclipse windows, Ekadashi and other traditional days, plus your personal best and tough days of the month. The colour of each date is your luck score.") + `
      <div class="card mb-16"><div class="ctrl-row">${P.html}
        <div><label>Month</label><select id="cl-m">${MONTHS.map((n, i) => `<option value="${i + 1}" ${CAL.m === i + 1 ? "selected" : ""}>${n}</option>`).join("")}</select></div>
        <div><label>Year</label><input id="cl-y" type="number" min="1800" max="2200" value="${CAL.y}"></div></div></div><div id="cl-out"><div class="card"><p class="sub">Loading...</p></div></div>`);
    const reload = () => { CAL.person = document.getElementById("cl-person").value; CAL.m = Number(document.getElementById("cl-m").value); CAL.y = Number(document.getElementById("cl-y").value); renderCalendar(); };
    ["cl-person", "cl-m", "cl-y"].forEach((id) => document.getElementById(id).addEventListener("change", reload));
    const out = document.getElementById("cl-out");
    try {
      const c = (await h.post("/api/calendar", { profile: profOf(P.people, CAL.person), year: CAL.y, month: CAL.m })).calendar;
      const byDate = {}; c.events.forEach((e) => (byDate[e.date] = byDate[e.date] || []).push(e));
      const blanks = Array.from({ length: c.first_weekday || 0 }).map(() => `<div class="cal-cell empty"></div>`).join("");
      const cells = c.days.map((d) => `<div class="cal-cell ${SCORE_CLS(d.score)}" title="${d.date}: luck ${d.score}${(byDate[d.date] || []).map((e) => " / " + e.label).join("")}"><span class="cal-day">${d.day}</span><span class="cal-score">${d.score}</span>${byDate[d.date] ? `<span style="font-size:10px">\u25CF</span>` : ""}</div>`).join("");
      out.innerHTML = `<div class="grid-2 mb-16">
        <div class="card green"><div class="card-kicker">Your best days this month</div><ul style="margin-left:18px;font-size:13.5px">${c.best_days.map((d) => `<li><b>${d.date}</b> (${d.weekday}) luck ${d.score}</li>`).join("")}</ul></div>
        <div class="card red"><div class="card-kicker">Take it easy on</div><ul style="margin-left:18px;font-size:13.5px">${c.tough_days.map((d) => `<li><b>${d.date}</b> (${d.weekday}) luck ${d.score}</li>`).join("")}</ul></div></div>
        <div class="card mb-16"><div class="card-kicker">${h.esc(c.label || "")} \u00b7 \u25CF means a special day</div>
          <div class="cal-heatmap-head"><div>Mon</div><div>Tue</div><div>Wed</div><div>Thu</div><div>Fri</div><div>Sat</div><div>Sun</div></div>
          <div class="cal-heatmap-grid">${blanks}${cells}</div></div>
        <div class="card"><div class="card-kicker">Special days and what they mean</div>
        ${c.events.map((e) => `<div style="padding:8px 0;border-bottom:1.5px dashed var(--dot)"><span class="pill ${e.tone}">${h.esc(e.date.slice(5))}</span> <b>${h.esc(e.label)}</b><div class="sub">${h.esc(e.meaning)}</div></div>`).join("") || `<p class="sub">No special days found.</p>`}</div>`;
    } catch (e) { out.innerHTML = `<div class="card red"><p>${h.esc(e.message)}</p></div>`; }
  }

  // ------------------------------------------------------------ "Explain" buttons on existing cards
  function addExplainButtons() {
    const h = G(); const r = h.root(); if (!r) return;
    const route = (document.querySelector(".nav-btn.active") || {}).dataset?.route;
    if (!route || MINE.includes(route) || route === "ai-guide") return;
    r.querySelectorAll(".card").forEach((card) => {
      if (card.querySelector(".ask-btn,input,select,textarea,.chat-feed") || card.closest(".help-box") || !card.querySelector(".card-kicker")) return;
      const wrap = document.createElement("div"); wrap.style.cssText = "text-align:right;margin-top:6px";
      const b = document.createElement("button"); b.className = "btn sm ask-btn"; b.textContent = "Explain in simple words";
      b.onclick = (ev) => {
        ev.stopPropagation();
        const txt = card.innerText.replace(/\s+/g, " ").replace("Explain in simple words", "").trim().slice(0, 380);
        if (window.VidyutApp) VidyutApp.askQuick(`In very simple everyday words, explain what this part of my chart means and what I should do about it: "${txt}"`);
      };
      wrap.appendChild(b); card.appendChild(wrap);
    });
  }

  // ------------------------------------------------------------ boot
  function boot() {
    const matchBtn = document.querySelector('.nav-btn[data-route="match"]'); if (!matchBtn) return;
    const items = [["bestday", "Best Day Finder", "var(--green)", renderBestDay], ["group", "Group Match", "var(--purple)", renderGroup], ["timeline", "Life Timeline", "var(--blue)", renderTimeline], ["calendar", "Auspicious Calendar", "var(--yellow)", renderCalendar]];
    let anchor = matchBtn;
    items.forEach(([route, label, color, fn]) => {
      const b = document.createElement("button"); b.className = "nav-btn"; b.dataset.route = route;
      b.innerHTML = `<span class="nav-dot" style="background:${color}"></span>${label}`; b.onclick = () => fn();
      anchor.insertAdjacentElement("afterend", b); anchor = b;
    });
    new MutationObserver(() => addExplainButtons()).observe(G().root(), { childList: true });
    const hash = (location.hash || "").replace(/^#\/?/, ""); const map = { bestday: renderBestDay, group: renderGroup, timeline: renderTimeline, calendar: renderCalendar };
    if (map[hash]) setTimeout(map[hash], 1200);
    setTimeout(dailyNotify, 2500);
  }
  window.VidyutGuide2 = { afterLuck, afterMatch };
  const start = () => setTimeout(boot, 0);
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", start); else start();
})();
