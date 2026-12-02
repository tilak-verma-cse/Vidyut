// Vidyut extra tools: Life Deep Dive, Best Day Finder, Group Match, Life Timeline (with Cloud Sync),
// Auspicious Calendar, Share Card Studio (1:1 & 9:16), .ics export, daily notification, & Explain buttons.
(function () {
  const G = () => window.VidyutGuide.h;
  const SCORE_CLS = (v) => (v >= 74 ? "green" : v >= 54 ? "yellow" : "red");
  const scoreHue = (v) => (v >= 74 ? "#34A853" : v >= 54 ? "#F9AB00" : "#EA4335");
  const profOf = (people, id) => (people.find((p) => p.id === id) || {}).profile || null;
  const intro = (kicker, title, text) => `<div class="card yellow mb-16"><div class="card-kicker">${kicker}</div><h1>${title}</h1><p class="sub">${text}</p></div>`;

  // ------------------------------------------------------------ Share Card Studio (1:1 & 9:16 + Copy Text)
  const SHARE = { opts: null, fmt: "square", theme: "light", blobUrl: null, canvas: null, filename: "vidyut.png" };

  function wrapText(ctx, text, cx, y, maxW, lh) {
    const words = String(text).split(" ");
    let line = "", yy = y;
    words.forEach((w) => {
      const t = line + w + " ";
      if (ctx.measureText(t).width > maxW && line) { ctx.fillText(line.trim(), cx, yy); line = w + " "; yy += lh; }
      else line = t;
    });
    ctx.fillText(line.trim(), cx, yy);
  }

  function renderShareCanvas() {
    const o = SHARE.opts;
    if (!o) return;
    const isStory = SHARE.fmt === "story";
    const isDark = SHARE.theme === "dark";
    const W = 1080, H = isStory ? 1920 : 1080;
    const c = document.createElement("canvas");
    c.width = W; c.height = H;
    const x = c.getContext("2d");
    const g = x.createLinearGradient(0, 0, W, H);
    if (isDark) { g.addColorStop(0, "#0e131f"); g.addColorStop(1, "#192944"); }
    else { g.addColorStop(0, "#FFF8E1"); g.addColorStop(1, "#E8F0FE"); }
    x.fillStyle = g; x.fillRect(0, 0, W, H);

    const ink = isDark ? "#edf2f7" : "#1d2026";
    const muted = isDark ? "#98a3b8" : "#5f6368";
    x.strokeStyle = isDark ? "#33415c" : "#1d2026";
    x.lineWidth = 10;
    x.strokeRect(40, 40, W - 80, H - 80);

    const yBase = isStory ? 260 : 130;
    x.textAlign = "center";
    x.fillStyle = ink; x.font = "700 46px sans-serif"; x.fillText("\u26A1 Vidyut", 540, yBase);
    x.fillStyle = muted; x.font = "600 34px sans-serif"; x.fillText(o.kicker || "", 540, yBase + 75);
    x.fillStyle = ink; x.font = "700 62px sans-serif";
    wrapText(x, o.title || "", 540, yBase + 180, 900, 74);
    x.fillStyle = o.color || "#34A853"; x.font = "800 220px sans-serif";
    x.fillText(o.big || "", 540, yBase + (isStory ? 620 : 500));
    x.fillStyle = ink; x.font = "600 40px sans-serif";
    const ly = yBase + (isStory ? 760 : 600);
    (o.lines || []).slice(0, 4).forEach((t, i) => wrapText(x, t, 540, ly + i * 68, 900, 50));
    x.fillStyle = muted; x.font = "500 28px sans-serif";
    x.fillText(o.footer || "vidyut-lilac.vercel.app", 540, H - 80);

    SHARE.canvas = c;
    c.toBlob((blob) => {
      if (SHARE.blobUrl) URL.revokeObjectURL(SHARE.blobUrl);
      SHARE.blobUrl = URL.createObjectURL(blob);
      const img = document.getElementById("share-preview-img");
      if (img) img.src = SHARE.blobUrl;
    }, "image/png");
  }

  function openShareStudio(opts, filename) {
    SHARE.opts = opts;
    SHARE.filename = filename || "vidyut-card.png";
    const modal = document.getElementById("share-modal");
    const msg = document.getElementById("share-msg");
    if (msg) msg.textContent = "";
    if (!modal) return;
    modal.classList.add("open");
    renderShareCanvas();
  }

  function bindShareModal() {
    const modal = document.getElementById("share-modal");
    if (!modal) return;
    document.querySelectorAll("#share-fmt-tabs .seg-tab").forEach((b) => {
      b.onclick = () => {
        SHARE.fmt = b.dataset.fmt;
        document.querySelectorAll("#share-fmt-tabs .seg-tab").forEach((x) => x.classList.toggle("active", x === b));
        renderShareCanvas();
      };
    });
    document.querySelectorAll("#share-theme-tabs .seg-tab").forEach((b) => {
      b.onclick = () => {
        SHARE.theme = b.dataset.theme;
        document.querySelectorAll("#share-theme-tabs .seg-tab").forEach((x) => x.classList.toggle("active", x === b));
        renderShareCanvas();
      };
    });
    document.getElementById("share-dl-btn").onclick = () => {
      if (!SHARE.blobUrl) return;
      const a = document.createElement("a"); a.href = SHARE.blobUrl; a.download = SHARE.filename; a.click();
    };
    document.getElementById("share-native-btn").onclick = async () => {
      if (!SHARE.canvas) return;
      const blob = await new Promise((r) => SHARE.canvas.toBlob(r, "image/png"));
      const file = new File([blob], SHARE.filename, { type: "image/png" });
      if (navigator.canShare && navigator.canShare({ files: [file] })) {
        try { await navigator.share({ files: [file], title: "Vidyut" }); return; } catch {}
      }
      document.getElementById("share-dl-btn").click();
    };
    document.getElementById("share-copy-btn").onclick = async () => {
      const o = SHARE.opts;
      if (!o) return;
      const txt = `\u26A1 Vidyut — ${o.kicker}\n${o.title}: ${o.big}\n${(o.lines || []).join("\n")}\nhttps://vidyut-lilac.vercel.app`;
      try {
        await navigator.clipboard.writeText(txt);
        document.getElementById("share-msg").textContent = "Copied summary text to clipboard!";
      } catch {
        document.getElementById("share-msg").textContent = "Could not access clipboard — use Download PNG.";
      }
    };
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

  // ------------------------------------------------------------ Hooks on Luck & Match
  function afterLuck(out, L, who, st) {
    if (window.VidyutTrust && VidyutTrust.enhanceLuck) VidyutTrust.enhanceLuck(out, L, who);
    const h = G();
    const box = document.createElement("div");
    const isOn = () => !!localStorage.getItem("vidyut_notify");
    box.innerHTML = confBox(L.confidence) + `
      <div class="card green mb-16"><div class="card-kicker">Small habits for today</div>
        <ul style="margin-left:18px;font-size:13.5px">${L.habits.map((x) => `<li>${h.esc(x)}</li>`).join("")}</ul></div>
      <div class="card mb-16"><div class="card-kicker">Take it with you</div>
        <div style="display:flex;gap:8px;flex-wrap:wrap">
          <button class="btn sm blue" id="lk-share">Share card</button>
          <button class="btn sm yellow" id="lk-ics">Add next 14 days to my calendar</button>
          <button class="btn sm" id="lk-notify">${isOn() ? "Turn off daily notification" : "Daily notification when I open Vidyut"}</button>
        </div>
        <p class="sub" style="margin-top:8px;font-size:12px">The calendar file adds your best-time window with a 10-minute reminder. The notification appears once a day when you open Vidyut.</p>
        <div id="lk-msg" class="sub"></div></div>`;
    out.appendChild(box);
    document.getElementById("lk-share").onclick = () => openShareStudio({
      kicker: `${L.weekday} ${L.date} \u00b7 ${L.category_label}`,
      title: L.headline, big: String(L.score), color: scoreHue(L.score),
      lines: [L.advice, `Best time: ${L.lucky.time}`, `Colour ${L.lucky.color} \u00b7 Number ${L.lucky.number}`],
    }, `vidyut-luck-${L.date}.png`);
    document.getElementById("lk-ics").onclick = async () => {
      const msg = document.getElementById("lk-msg"); msg.textContent = "Building your calendar...";
      try {
        const j = await h.post("/api/plan", { profile: who.profile, date: h.today(), days: 14, category: st.cat });
        downloadIcs(j.plan.days.map((d) => ({ date: d.date, time: d.time, title: `Vidyut best time (${d.planet}) - luck ${d.score}`, desc: `${d.headline}. Avoid starting things ${d.avoid}.` })), "vidyut-plan.ics");
        msg.textContent = "Done. Open the downloaded file to add it to your calendar.";
      } catch (e) { msg.textContent = e.message; }
    };
    document.getElementById("lk-notify").onclick = async () => {
      const btn = document.getElementById("lk-notify");
      const msg = document.getElementById("lk-msg");
      if (isOn()) {
        localStorage.removeItem("vidyut_notify");
        btn.textContent = "Daily notification when I open Vidyut";
        msg.textContent = "Daily notification turned off.";
        return;
      }
      if (!("Notification" in window)) { msg.textContent = "This browser doesn't support notifications."; return; }
      const perm = await Notification.requestPermission();
      if (perm !== "granted") { msg.textContent = "Notifications were not allowed in the browser."; return; }
      localStorage.setItem("vidyut_notify", JSON.stringify({ profile: who.profile, last: "" }));
      btn.textContent = "Turn off daily notification";
      msg.textContent = "Done. You'll get a notification the first time you open Vidyut each day.";
    };
  }

  function afterMatch(out, M) {
    const box = document.createElement("div");
    box.innerHTML = confBox(M.confidence) + `<div style="margin:12px 0"><button class="btn sm blue" id="mt-share">Share card</button></div>`;
    out.appendChild(box);
    document.getElementById("mt-share").onclick = () => openShareStudio({
      kicker: `${M.names[0]} & ${M.names[1]}`,
      title: M.headline, big: M.overall + "%", color: scoreHue(M.overall),
      lines: M.areas.slice().sort((a, b) => b.score - a.score).slice(0, 3).map((a) => `${a.label}: ${a.score}%`),
    }, "vidyut-match.png");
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

  // ------------------------------------------------------------ Life Deep Dive (One-Topic View)
  const TOPICS = { cur: "career" };
  const TOPIC_OPTS = [
    ["career", "Career & Work"], ["love", "Love & Marriage"], ["money", "Money & Wealth"],
    ["health", "Health & Energy"], ["study", "Study & Skill Growth"], ["relocation", "Home, Travel & Relocation"],
  ];

  async function renderTopics() {
    const h = G();
    const st = VidyutApp.getState();
    const people = h.listPeople();
    const who = people.find((p) => p.id === (st.activeId || "sample")) || people[0];

    h.show(intro("One-topic clarity", "Life Deep Dive", "Pick one area of life to see your natural wiring, current timing chapter, strongest upcoming months, and practical steps—without reading 8 separate tabs.") + `
      <div class="card mb-16"><div class="ctrl-row">
        <div><label>Whose sky?</label><select id="tp-person">${h.opts(people, who.id)}</select></div>
        <div><label>Focus topic</label><select id="tp-topic">${TOPIC_OPTS.map(([v, l]) => `<option value="${v}" ${TOPICS.cur === v ? "selected" : ""}>${l}</option>`).join("")}</select></div>
      </div></div>
      <div id="tp-out"><div class="card"><p class="sub">Synthesizing ${h.esc(who.label)}...</p></div></div>`);

    document.getElementById("tp-person").onchange = (e) => {
      document.getElementById("profile-select").value = e.target.value;
      VidyutApp.selectProfile(e.target.value);
    };
    document.getElementById("tp-topic").onchange = (e) => { TOPICS.cur = e.target.value; renderTopics(); };

    const out = document.getElementById("tp-out");
    try {
      const D = (await h.post("/api/topic", { profile: who.profile, date: st.refDate || h.today(), topic: TOPICS.cur })).deep_dive;
      out.innerHTML = confBox(D.confidence) + `
        <div class="hero-banner mb-16">
          <div>
            <div class="card-kicker">${h.esc(D.label)} &middot; ${h.esc(D.status)}</div>
            <h1 style="font-size:28px;">${h.esc(D.summary)}</h1>
            <div style="display:flex;gap:8px;flex-wrap:wrap;margin-top:10px;">
              <button class="btn sm blue" id="tp-ask">Ask AI more about ${h.esc(D.label)}</button>
              <button class="btn sm" id="tp-share">Share card</button>
            </div>
          </div>
          <div style="text-align:center;"><div class="big-num" style="color:${h.barColor(D.strength_score)}">${D.strength_score}</div><div class="sub">foundation score</div></div>
        </div>
        <div class="grid-2 mb-16">
          <div class="card"><div class="card-kicker">Your natural wiring</div>
            <ul style="margin-left:18px;font-size:13.5px;">${D.wiring.map((x) => `<li>${h.esc(x)}</li>`).join("")}</ul></div>
          <div class="card purple"><div class="card-kicker">Current timing chapter</div>
            <p style="font-size:14px;margin-bottom:10px;">${h.esc(D.right_now)}</p>
            <div class="card-kicker">Strongest upcoming months</div>
            <div style="display:flex;gap:6px;flex-wrap:wrap;">${D.top_months.map((m) => `<span class="pill green">${h.esc(m)}</span>`).join("")}</div></div>
        </div>
        <div class="card green"><div class="card-kicker">3 practical actions right now</div>
          <ul style="margin-left:18px;font-size:13.5px;">${D.actions.map((a) => `<li>${h.esc(a)}</li>`).join("")}</ul></div>`;
      document.getElementById("tp-ask").onclick = () => VidyutApp.askQuick(`Give me practical advice on my ${D.label} based on my current chapter and strengths.`);
      document.getElementById("tp-share").onclick = () => openShareStudio({
        kicker: `${who.label.split(" (")[0]} \u00b7 ${D.label}`,
        title: D.status, big: String(D.strength_score), color: scoreHue(D.strength_score),
        lines: [D.summary, `Top months: ${D.top_months.join(", ")}`],
      }, `vidyut-${D.topic}.png`);
    } catch (e) {
      out.innerHTML = `<div class="card red"><p>${h.esc(e.message)}</p></div>`;
    }
  }

  // ------------------------------------------------------------ Best Day Finder
  const BD = { person: null, purpose: "interview", date: null, days: 30 };
  const PURPOSES = [["wedding", "Wedding / engagement"], ["talk", "Important conversation / proposal"], ["interview", "Job interview / new job"], ["launch", "Launch or publish something"], ["business", "Start a business / sign a deal"], ["property", "Buy property / housewarming"], ["vehicle", "Buy a vehicle"], ["travel", "Start a journey"], ["study", "Start studying / exam"], ["health", "Start treatment / fitness plan"]];
  async function renderBestDay() {
    const h = G();
    const st = VidyutApp.getState();
    const people = h.listPeople();
    const pick = (BD.person && people.some((p) => p.id === BD.person)) ? BD.person : (st.activeId || "sample");
    BD.person = pick;
    BD.date = BD.date || st.refDate || h.today();

    h.show(intro("Plan with the sky", "Best Day Finder", "Choose what you're planning. Vidyut filters out eclipse windows and harsh days for auspicious starts, then ranks your best dates and hours.") + `
      <div class="card mb-16"><div class="ctrl-row">
        <div><label>Who is it for?</label><select id="bd-person">${h.opts(people, pick)}</select></div>
        <div><label>What are you planning?</label><select id="bd-purpose">${PURPOSES.map(([v, l]) => `<option value="${v}" ${BD.purpose === v ? "selected" : ""}>${l}</option>`).join("")}</select></div>
        <div><label>Starting from</label><input id="bd-date" type="date" value="${BD.date}"></div>
        <div><label>Look ahead</label><select id="bd-days">${[14, 30, 60, 90].map((n) => `<option value="${n}" ${BD.days == n ? "selected" : ""}>${n} days</option>`).join("")}</select></div></div>
        <button class="btn blue" id="bd-go">Find best days</button></div><div id="bd-out"></div>`);

    document.getElementById("bd-go").onclick = async () => {
      BD.person = document.getElementById("bd-person").value; BD.purpose = document.getElementById("bd-purpose").value;
      BD.date = document.getElementById("bd-date").value || h.today(); BD.days = Number(document.getElementById("bd-days").value);
      const out = document.getElementById("bd-out"); out.innerHTML = `<div class="card"><p class="sub">Scanning ${BD.days} days...</p></div>`;
      try {
        const j = (await h.post("/api/bestday", { profile: profOf(people, BD.person), purpose: BD.purpose, date: BD.date, days: BD.days })).bestday;
        out.innerHTML = `<div class="card green mb-16"><div class="card-kicker">${h.esc(j.label)} \u00b7 judged on ${h.esc(j.category)} \u00b7 window average ${j.average}</div><h3 class="mb-16">Best dates</h3>
          <div class="table-wrap"><table class="data-table"><tr><th>Date</th><th>Day</th><th>Luck</th><th>Best hour</th><th>Avoid</th><th>Why</th></tr>
          ${j.best.map((b) => `<tr><td class="mono">${b.date}</td><td>${h.esc(b.weekday)}</td><td><span class="pill ${SCORE_CLS(b.score)}">${b.score}</span></td><td class="mono">${h.esc(b.time)} (${h.esc(b.planet)})</td><td class="mono">${h.esc(b.avoid || "")}</td><td class="sub">${h.esc(b.why || "")}</td></tr>`).join("")}</table></div>
          <div style="display:flex;gap:8px;flex-wrap:wrap;margin-top:12px"><button class="btn sm yellow" id="bd-ics">Add these dates to my calendar</button><button class="btn sm blue" id="bd-share">Share top pick</button></div></div>
          <div class="card red"><div class="card-kicker">Better to avoid for this</div>
          <ul style="margin-left:18px;font-size:13.5px">${j.avoid.map((b) => `<li><b>${b.date}</b> (${h.esc(b.weekday)}): luck ${b.score}${b.caution ? ` — ${h.esc(b.caution)}` : ""}</li>`).join("")}</ul></div>`;
        document.getElementById("bd-ics").onclick = () => downloadIcs(j.best.map((b) => ({ date: b.date, time: b.time, title: `Vidyut: good for "${j.label}" (luck ${b.score})`, desc: `Avoid starting things ${b.avoid}` })), "vidyut-best-days.ics");
        document.getElementById("bd-share").onclick = () => {
          const b = j.best.slice().sort((x, y) => y.score - x.score)[0];
          openShareStudio({ kicker: j.label, title: `Best day: ${b.weekday} ${b.date}`, big: String(b.score), color: scoreHue(b.score), lines: [`Best hour ${b.time}`, `Avoid ${b.avoid}`, b.why || ""] }, "vidyut-best-day.png");
        };
      } catch (e) { out.innerHTML = `<div class="card red"><p>${h.esc(e.message)}</p></div>`; }
    };
  }

  // ------------------------------------------------------------ Group Match
  const GR = { picked: null, rel: "friend" };
  async function renderGroup() {
    const h = G();
    const st = VidyutApp.getState();
    const people = h.listPeople();
    GR.picked = GR.picked || new Set([st.activeId || "sample"]);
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
        const j = (await h.post("/api/group", { profiles: ids.map((id) => profOf(people, id) || { name: "Sample Person", year: 2000, month: 1, day: 1, hour: 12, minute: 0, second: 0, tz: 5.5, lat: 28.6139, lon: 77.209, gender: "male", place: "New Delhi, India" }), relation: GR.rel })).group;
        const head = `<tr><th></th>${j.names.map((n) => `<th>${h.esc(n)}</th>`).join("")}</tr>`;
        const rows = j.matrix.map((r, i) => `<tr><th>${h.esc(j.names[i])}</th>${r.map((v) => `<td style="text-align:center">${v == null ? "-" : `<span class="pill ${SCORE_CLS(v)}">${v}%</span>`}</td>`).join("")}</tr>`).join("");
        out.innerHTML = `<div class="grid-3 mb-16">
          <div class="card green"><div class="card-kicker">Best pair</div><h3>${h.esc(j.best.a)} &amp; ${h.esc(j.best.b)}</h3><p class="sub">${j.best.score}% \u00b7 ${h.esc(j.best.headline)}</p></div>
          <div class="card red"><div class="card-kicker">Needs the most care</div><h3>${h.esc(j.toughest.a)} &amp; ${h.esc(j.toughest.b)}</h3><p class="sub">${j.toughest.score}% \u00b7 ${h.esc(j.toughest.headline)}</p></div>
          <div class="card blue"><div class="card-kicker">Easiest to get along with overall</div><h3>${h.esc(j.most_compatible_overall)}</h3></div></div>
          <div class="card"><div class="card-kicker">Match table</div><div class="table-wrap"><table class="data-table">${head}${rows}</table></div>
          <p class="sub" style="margin-top:8px">For the full breakdown of any pair, open Compatibility.</p></div>`;
      } catch (e) { out.innerHTML = `<div class="card red"><p>${h.esc(e.message)}</p></div>`; }
    };
  }

  // ------------------------------------------------------------ Life Timeline (Cloud Sync + Export/Import)
  const TL = { person: null };
  const evKey = (id) => "vidyut_events_" + id;
  const loadLocalEv = (id) => { try { return JSON.parse(localStorage.getItem(evKey(id)) || "[]"); } catch { return []; } };
  const saveLocalEv = (id, l) => localStorage.setItem(evKey(id), JSON.stringify(l));

  async function loadEventsFor(pid) {
    const st = VidyutApp.getState();
    if (st.session && st.session.access_token && pid !== "sample") {
      try {
        const res = await VidyutApp.authedJson(`/api/me/profiles/${encodeURIComponent(pid)}/timeline`);
        if (Array.isArray(res.events)) {
          return res.events.map((e) => ({ id: e.id, date: e.event_date, title: e.title, kind: e.kind }));
        }
      } catch {}
    }
    return loadLocalEv(pid);
  }

  async function renderTimeline() {
    const h = G();
    const st = VidyutApp.getState();
    const people = h.listPeople();
    const pick = (TL.person && people.some((p) => p.id === TL.person)) ? TL.person : (st.activeId || "sample");
    TL.person = pick;
    const isCloud = !!(st.session && st.session.access_token && pick !== "sample");
    const evs = await loadEventsFor(pick);

    h.show(intro("Test the chart against real life", "Life Timeline", `Add past events (job, move, relationship, loss, win). Vidyut places them on your life chapters and finds patterns. ${isCloud ? "Synced to your Cloud account." : "Saved on this device (exportable anytime)."}`) + `
      <div class="card mb-16"><div class="ctrl-row">
        <div><label>Whose life?</label><select id="tl-person">${h.opts(people, pick)}</select></div>
        <div><label>Date</label><input id="tl-date" type="date"></div>
        <div><label>What happened</label><input id="tl-title" placeholder="e.g. Changed jobs"></div>
        <div><label>Type</label><select id="tl-kind"><option value="good">Good news</option><option value="hard">Hard time</option><option value="change">Big change</option><option value="neutral">Neutral</option></select></div></div>
        <div style="display:flex;gap:8px;flex-wrap:wrap">
          <button class="btn sm blue" id="tl-add">Add event</button>
          <button class="btn sm green" id="tl-run">Analyse my timeline</button>
          <button class="btn sm" id="tl-exp">Export JSON</button>
          <button class="btn sm" id="tl-imp">Import JSON</button>
          <input type="file" id="tl-file" accept=".json" style="display:none;">
        </div>
        <div id="tl-msg" class="sub" style="margin-top:8px"></div>
        <ul id="tl-list" style="margin:10px 0 0 18px;font-size:13.5px">${evs.map((e, i) => `<li>${h.esc(e.date)} \u2013 ${h.esc(e.title)} (${h.esc(e.kind)}) <button class="btn sm" data-del="${i}">remove</button></li>`).join("") || "<li class='sub'>No events yet.</li>"}</ul></div><div id="tl-out"></div>`);

    document.getElementById("tl-person").onchange = (e) => { TL.person = e.target.value; renderTimeline(); };
    document.getElementById("tl-add").onclick = async () => {
      const d = document.getElementById("tl-date").value, t = document.getElementById("tl-title").value.trim(), kind = document.getElementById("tl-kind").value;
      if (!d || !t) { document.getElementById("tl-msg").textContent = "Enter a date and what happened."; return; }
      if (isCloud) {
        try {
          const res = await VidyutApp.authedJson(`/api/me/profiles/${encodeURIComponent(pick)}/timeline`, {
            method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ event_date: d, title: t, kind }),
          });
          if (res.event) { renderTimeline(); return; }
        } catch {}
      }
      const l = loadLocalEv(pick); l.push({ date: d, title: t, kind }); l.sort((a, b) => a.date.localeCompare(b.date));
      saveLocalEv(pick, l); renderTimeline();
    };
    document.querySelectorAll("[data-del]").forEach((b) => b.onclick = async () => {
      const idx = Number(b.dataset.del);
      const item = evs[idx];
      if (isCloud && item && item.id) {
        try { await VidyutApp.authedJson(`/api/me/timeline/${encodeURIComponent(item.id)}`, { method: "DELETE" }); renderTimeline(); return; } catch {}
      }
      const l = loadLocalEv(pick); l.splice(idx, 1); saveLocalEv(pick, l); renderTimeline();
    });
    document.getElementById("tl-exp").onclick = () => {
      const blob = new Blob([JSON.stringify(evs, null, 2)], { type: "application/json" });
      const a = document.createElement("a"); a.href = URL.createObjectURL(blob); a.download = `vidyut-timeline-${pick}.json`; a.click();
    };
    document.getElementById("tl-imp").onclick = () => document.getElementById("tl-file").click();
    document.getElementById("tl-file").onchange = async (ev) => {
      const f = ev.target.files?.[0];
      if (!f) return;
      try {
        const arr = JSON.parse(await f.text());
        if (!Array.isArray(arr)) throw new Error("Invalid file");
        const l = loadLocalEv(pick);
        arr.forEach((x) => { if (x.date && x.title) l.push({ date: x.date, title: String(x.title).slice(0, 80), kind: x.kind || "neutral" }); });
        l.sort((a, b) => a.date.localeCompare(b.date));
        saveLocalEv(pick, l);
        renderTimeline();
      } catch { document.getElementById("tl-msg").textContent = "Could not read JSON file."; }
    };
    document.getElementById("tl-run").onclick = async () => {
      const out = document.getElementById("tl-out");
      if (!evs.length) { out.innerHTML = `<div class="card red"><p>Add at least one event first.</p></div>`; return; }
      out.innerHTML = `<div class="card"><p class="sub">Placing your events on your chapters...</p></div>`;
      try {
        const j = (await h.post("/api/timeline", { profile: profOf(people, pick), events: evs })).timeline;
        out.innerHTML = `<div class="card green mb-16"><div class="card-kicker">Patterns</div><ul style="margin-left:18px;font-size:14px">${j.insights.map((x) => `<li>${h.esc(x)}</li>`).join("")}</ul></div>
          <div class="card"><div class="card-kicker">Your events on your life chapters</div><div class="table-wrap"><table class="data-table"><tr><th>Date</th><th>Event</th><th>Type</th><th>Life chapter</th><th>10-year wind</th><th>Annual spotlight sector</th></tr>
          ${j.events.map((e) => `<tr><td class="mono">${h.esc(e.date)}</td><td>${h.esc(e.title)}</td><td>${h.esc(e.kind)}</td><td>${h.esc(e.chapter)}</td><td>${h.esc(e.wind || "-")}</td><td>S${e.spotlight ?? "-"}</td></tr>`).join("")}</table></div></div>`;
      } catch (e) { out.innerHTML = `<div class="card red"><p>${h.esc(e.message)}</p></div>`; }
    };
  }

  // ------------------------------------------------------------ Auspicious Calendar
  const CAL = { person: null, y: new Date().getFullYear(), m: new Date().getMonth() + 1 };
  const MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"];
  async function renderCalendar() {
    const h = G();
    const st = VidyutApp.getState();
    const people = h.listPeople();
    const pick = (CAL.person && people.some((p) => p.id === CAL.person)) ? CAL.person : (st.activeId || "sample");
    CAL.person = pick;
    h.show(intro("Dates that matter", "Auspicious Calendar", "New and full Moons, eclipse windows, Ekadashi and other traditional days, plus your personal best and tough days of the month.") + `
      <div class="card mb-16"><div class="ctrl-row">
        <div><label>Whose calendar?</label><select id="cl-person">${h.opts(people, pick)}</select></div>
        <div><label>Month</label><select id="cl-m">${MONTHS.map((n, i) => `<option value="${i + 1}" ${CAL.m === i + 1 ? "selected" : ""}>${n}</option>`).join("")}</select></div>
        <div><label>Year</label><input id="cl-y" type="number" min="1800" max="2200" value="${CAL.y}"></div></div></div><div id="cl-out"><div class="card"><p class="sub">Loading...</p></div></div>`);
    const reload = () => { CAL.person = document.getElementById("cl-person").value; CAL.m = Number(document.getElementById("cl-m").value); CAL.y = Number(document.getElementById("cl-y").value); renderCalendar(); };
    ["cl-person", "cl-m", "cl-y"].forEach((id) => document.getElementById(id).addEventListener("change", reload));
    const out = document.getElementById("cl-out");
    try {
      const c = (await h.post("/api/calendar", { profile: profOf(people, pick), year: CAL.y, month: CAL.m })).calendar;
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

  // ------------------------------------------------------------ "Explain in simple words" Buttons
  function decorateCards(container, route) {
    if (!container || route === "ai-guide") return;
    container.querySelectorAll(".card").forEach((card) => {
      if (card.querySelector(".ask-btn,input,select,textarea,.chat-feed") || card.closest(".help-box") || !card.querySelector(".card-kicker")) return;
      const wrap = document.createElement("div"); wrap.style.cssText = "text-align:right;margin-top:6px";
      const b = document.createElement("button"); b.className = "btn sm ask-btn"; b.textContent = "Explain in simple words";
      b.onclick = (ev) => {
        ev.stopPropagation();
        const txt = card.innerText.replace(/\s+/g, " ").replace("Explain in simple words", "").trim().slice(0, 380);
        VidyutApp.askQuick(`In very simple everyday words, explain what this part of my chart means and what I should do about it: "${txt}"`);
      };
      wrap.appendChild(b); card.appendChild(wrap);
    });
  }

  VidyutApp.registerRoute("topics", renderTopics);
  VidyutApp.registerRoute("bestday", renderBestDay);
  VidyutApp.registerRoute("group", renderGroup);
  VidyutApp.registerRoute("timeline", renderTimeline);
  VidyutApp.registerRoute("calendar", renderCalendar);

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", bindShareModal);
  else bindShareModal();
  setTimeout(dailyNotify, 2500);

  window.VidyutGuide2 = { afterLuck, afterMatch, decorateCards, openShareStudio };
})();
