// Vidyut 6-Page Suite: Today & Timing, My Deep Reading, Prove It, Love & Family, AI Guide, Pro Charts
(function () {
  const A = () => window.VidyutApp;
  const esc = (s) => A().esc(s);
  const post = (p, b) => A().apiJson(p, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(b) });
  const barColor = (v) => (v >= 74 ? "var(--green)" : v >= 54 ? "var(--yellow)" : "var(--red)");
  const scoreHue = (v) => (v >= 74 ? "#34A853" : v >= 54 ? "#F9AB00" : "#EA4335");
  const bar = (label, v, note) => `<div style="margin-bottom:10px"><div class="bar-row"><span style="width:170px;font-weight:700">${esc(label)}</span><div class="bar-track"><div class="bar-fill" style="width:${v}%;background:${barColor(v)}"></div></div><span class="mono" style="width:44px;text-align:right">${v}%</span></div>${note ? `<div class="sub" style="font-size:12.5px">${esc(note)}</div>` : ""}</div>`;
  const SAMPLE = { name: "Sample Person", year: 2000, month: 1, day: 1, hour: 12, minute: 0, second: 0, tz: 5.5, lat: 28.6139, lon: 77.209, gender: "male", place: "New Delhi, India" };

  function loadJson(k, fb) { try { return JSON.parse(localStorage.getItem(k) || "null") || fb; } catch { return fb; } }
  function saveJson(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch {} }
  function listPeople() {
    const st = A().getState();
    return [{ id: "sample", label: "Sample Person (2000-01-01, New Delhi)", profile: SAMPLE },
      ...(st.profiles || []).map((p) => ({ id: p.id, label: `${p.name} (${p.year}-${A().pad(p.month)}-${A().pad(p.day)})`, profile: p }))];
  }
  const opts = (people, sel) => people.map((p) => `<option value="${esc(p.id)}" ${p.id === sel ? "selected" : ""}>${esc(p.label)}</option>`).join("");

  // ------------------------------------------------------------ 1. TODAY & TIMING
  const TODAY_S = { tab: "compass", cat: "overall", qtype: "launch", purpose: "interview", days: 30 };
  async function renderToday(root) {
    const st = A().getState(), prof = st.activeProfileObj || SAMPLE, pid = st.activeId || "sample", ref = st.refDate;
    root.innerHTML = `<div class="card yellow mb-16"><div class="card-kicker">Daily Compass &amp; Action Timing</div><h1>Today &amp; Timing</h1>
      <p class="sub">Your personal score for ${esc(ref)}, what's shifting next, whether to act today, and your best upcoming dates.</p></div>
      <div class="seg-tabs mb-16" id="td-tabs">
        <button class="seg-tab ${TODAY_S.tab === "compass" ? "active" : ""}" data-t="compass">Today's Compass</button>
        <button class="seg-tab ${TODAY_S.tab === "decide" ? "active" : ""}" data-t="decide">Decision &amp; Compare</button>
        <button class="seg-tab ${TODAY_S.tab === "best" ? "active" : ""}" data-t="best">Best Days Ahead</button>
      </div><div id="td-body"><div class="card"><p class="sub">Calculating...</p></div></div>`;
    root.querySelectorAll("#td-tabs .seg-tab").forEach((b) => b.onclick = () => { TODAY_S.tab = b.dataset.t; renderToday(root); });
    const body = document.getElementById("td-body");

    if (TODAY_S.tab === "compass") {
      try {
        const [lkRes, radRes] = await Promise.all([
          post("/api/luck", { profile: prof, date: ref, category: TODAY_S.cat }),
          post("/api/radar", { profile: prof, date: ref }),
        ]);
        const L = lkRes.luck, sh = (radRes.radar && radRes.radar.shifts) || [];
        const checkins = loadJson("vidyut_checkins_v1", {})[pid] || [];
        body.innerHTML = `
          <div class="hero-banner mb-16"><div>
            <div class="card-kicker">${esc(L.weekday)} ${esc(L.date)} · ${esc(L.category_label)} ${L.confidence && L.confidence.level && L.confidence.level.startsWith("Moon-First") ? `<span class="pill yellow">Moon-First Safe Mode</span>` : ""}</div>
            <h1 style="font-size:28px">${esc(L.headline)}</h1>
            <p class="sub" style="font-size:15px">${esc(L.advice)}</p></div>
            <div style="text-align:center"><div class="big-num" style="color:${barColor(L.score)}">${L.score}</div><div class="sub">out of 100</div></div></div>
          <div class="card mb-16"><div style="display:flex;justify-content:space-between;align-items:center;gap:10px;flex-wrap:wrap;">
            <div><div class="card-kicker">1-Tap Accuracy Check-In</div><b>How did ${esc(L.date)} actually feel?</b></div>
            <div style="display:flex;gap:6px;flex-wrap:wrap;">
              <button class="btn sm green" data-felt="great">Felt Great</button>
              <button class="btn sm yellow" data-felt="normal">Normal</button>
              <button class="btn sm red" data-felt="rough">Rough</button>
              <button class="btn sm" onclick="VidyutApp.go('proof')">Prove It</button>
            </div></div><div id="ck-inline" class="sub" style="margin-top:6px;">${checkins.length ? `${checkins.length} day(s) logged.` : ""}</div></div>
          <div class="grid-2 mb-16">
            <div class="card green"><div class="card-kicker">Best Time to Act</div><h2>${esc(L.lucky.time)}</h2><p class="sub">Use this window for important talks or decisions.</p></div>
            <div class="card red"><div class="card-kicker">Rahu Kalam (Avoid Big Starts)</div><h2>${esc(L.lucky.avoid_time || "-")}</h2><p class="sub">Fine for routine work; avoid signing deals or launches.</p></div>
          </div>
          <div class="card mb-16"><div class="card-kicker">What's Shifting Next?</div>
            <div class="radar-grid">${sh.map((s) => `<div class="radar-item"><span class="pill ${esc(s.tone)}">in ${s.days_away}d</span><b style="display:block;margin-top:4px">${esc(s.title)}</b><span class="sub" style="font-size:12px">${esc(s.detail)}</span></div>`).join("")}</div></div>
          <div class="grid-2 mb-16">
            <div class="card"><div class="card-kicker">Luck by Area</div>${L.areas.map((a) => bar(a.label, a.score)).join("")}</div>
            <div class="card"><div class="card-kicker">Why This Score</div><ul style="margin-left:18px;font-size:13.5px">${L.drivers.map((d) => `<li><b>${esc(d.label)}:</b> ${esc(d.text)} <span class="pill ${d.effect > 0 ? "green" : "red"}">${d.effect > 0 ? "+" : ""}${d.effect}</span></li>`).join("") || "<li>Balanced day.</li>"}</ul></div>
          </div>`;
        body.querySelectorAll("[data-felt]").forEach((b) => b.onclick = async () => {
          const all = loadJson("vidyut_checkins_v1", {});
          const arr = (all[pid] || []).filter((x) => x.date !== L.date);
          arr.push({ date: L.date, felt: b.dataset.felt, note: "" });
          all[pid] = arr.slice(-90);
          saveJson("vidyut_checkins_v1", all);
          try {
            const stRes = (await post("/api/checkins/stats", { profile: prof, checkins: all[pid] })).stats;
            document.getElementById("ck-inline").textContent = `Saved! Personal hit rate: ${stRes.overall_hit_rate}% across ${stRes.total} day(s) (Best: ${stRes.best_system}).`;
          } catch { document.getElementById("ck-inline").textContent = "Saved!"; }
        });
      } catch (e) { body.innerHTML = `<div class="card red"><p>${esc(e.message)}</p></div>`; }
    } else if (TODAY_S.tab === "decide") {
      const d2 = new Date(); d2.setDate(d2.getDate() + 4);
      const d2s = A().localIso(d2);
      body.innerHTML = `<div class="card mb-16"><div class="card-kicker">Should I Do This Now?</div><div class="ctrl-row">
        <div><label>Decision</label><select id="dc-type">${[["launch", "Launch Project"], ["job_switch", "Switch Job"], ["big_purchase", "Big Purchase"], ["difficult_talk", "Difficult Talk"], ["travel", "Start Travel"], ["invest", "Invest"], ["study_exam", "Exam / Application"]].map(([v, l]) => `<option value="${v}" ${TODAY_S.qtype === v ? "selected" : ""}>${l}</option>`).join("")}</select></div>
        <div style="display:flex;align-items:flex-end;"><button class="btn blue" id="dc-go">Check Verdict</button></div></div><div id="dc-out"></div></div>
        <div class="card"><div class="card-kicker">Compare Two Dates</div><div class="ctrl-row">
          <div><label>Date A</label><input id="cm-a" type="date" value="${esc(ref)}"></div>
          <div><label>Date B</label><input id="cm-b" type="date" value="${esc(d2s)}"></div>
          <div><label>Purpose</label><select id="cm-p"><option value="overall">Overall</option><option value="career">Career</option><option value="money">Money</option><option value="love">Love</option></select></div>
          <div style="display:flex;align-items:flex-end;"><button class="btn blue" id="cm-go">Compare</button></div></div><div id="cm-out"></div></div>`;
      const runDec = async () => {
        TODAY_S.qtype = document.getElementById("dc-type").value;
        const D = (await post("/api/decision", { profile: prof, question_type: TODAY_S.qtype, date: ref })).decision;
        const cls = D.verdict === "GREEN" ? "green" : D.verdict === "YELLOW" ? "yellow" : "red";
        document.getElementById("dc-out").innerHTML = `<div class="verdict-banner ${cls} mb-16"><div><div class="card-kicker">${esc(D.date)}</div><h2>${esc(D.verdict)}: ${esc(D.verdict_title)}</h2><p class="sub">${esc(D.summary)}</p></div><div class="big-num">${D.score}</div></div>
          <p class="sub"><b>Next Green Windows:</b> ${D.next_green_windows.map((g) => `${g.date} (${g.score}/100)`).join(" · ") || "Use best daily hour"}</p>`;
      };
      document.getElementById("dc-go").onclick = runDec;
      runDec();
      document.getElementById("cm-go").onclick = async () => {
        const C = (await post("/api/compare-dates", { profile: prof, date_a: document.getElementById("cm-a").value, date_b: document.getElementById("cm-b").value, purpose: document.getElementById("cm-p").value })).compare;
        document.getElementById("cm-out").innerHTML = `<div class="card green"><h3>${esc(C.headline)}</h3><ul style="margin:6px 0 0 18px;font-size:13.5px">${C.reasons.map((r) => `<li>${esc(r)}</li>`).join("")}</ul></div>`;
      };
    } else {
      body.innerHTML = `<div class="card mb-16"><div class="ctrl-row">
        <div><label>Planning</label><select id="bd-p">${[["interview", "Job / Interview"], ["launch", "Launch"], ["business", "Business / Deal"], ["wedding", "Wedding"], ["travel", "Travel"], ["study", "Study / Exam"]].map(([v, l]) => `<option value="${v}" ${TODAY_S.purpose === v ? "selected" : ""}>${l}</option>`).join("")}</select></div>
        <div><label>Days ahead</label><select id="bd-d"><option value="14">14 days</option><option value="30" selected>30 days</option><option value="60">60 days</option></select></div>
        <div style="display:flex;align-items:flex-end;"><button class="btn blue" id="bd-go">Find Best Days</button></div></div></div><div id="bd-out"></div>`;
      const runBd = async () => {
        const j = (await post("/api/bestday", { profile: prof, purpose: document.getElementById("bd-p").value, date: ref, days: Number(document.getElementById("bd-d").value) })).bestday;
        document.getElementById("bd-out").innerHTML = `<div class="card green mb-16"><div class="card-kicker">${esc(j.label)}</div>
          <div class="table-wrap"><table class="data-table"><tr><th>Date</th><th>Day</th><th>Score</th><th>Best Hour</th><th>Why</th></tr>
          ${j.best.map((b) => `<tr><td class="mono">${b.date}</td><td>${esc(b.weekday)}</td><td><span class="pill green">${b.score}</span></td><td class="mono">${esc(b.time)}</td><td class="sub">${esc(b.why || "")}</td></tr>`).join("")}</table></div></div>`;
      };
      document.getElementById("bd-go").onclick = runBd;
      runBd();
    }
  }

  // ------------------------------------------------------------ 2. MY DEEP READING
  async function renderReading(root) {
    const st = A().getState(), prof = st.activeProfileObj || SAMPLE;
    root.innerHTML = `<div class="card"><p class="sub">Synthesizing your deep Vedic + KP + BaZi reading...</p></div>`;
    try {
      const R = (await post("/api/reading", { profile: prof, date: st.refDate })).reading;
      const H = R.hero;
      root.innerHTML = `
        <div class="hero-banner mb-16"><div>
          <div class="card-kicker">Deep Core Reading · ${esc(H.place)} ${H.precision_mode === "moon_first" ? `<span class="pill yellow">Moon-First Safe Mode</span>` : H.precision_mode === "blended" ? `<span class="pill blue">Blended (±15m)</span>` : `<span class="pill green">Exact Mode</span>`}</div>
          <h1 style="font-size:28px">${esc(H.name)}</h1>
          <p class="sub"><b>Rising:</b> ${esc(H.rising)} · <b>Moon:</b> ${esc(H.moon)} · <b>Chapter:</b> ${esc(H.active_chapter)}</p>
          <p class="sub" style="margin-top:4px">${esc(H.chapter_dates)} · <b>BaZi:</b> ${esc(H.bazi_core)}</p></div>
          <button class="btn blue" id="rd-share">Share Summary</button></div>
        ${H.yogas.length ? `<div class="card yellow mb-16"><div class="card-kicker">Standout Chart Patterns (Yogas)</div>
          <div class="yoga-grid">${H.yogas.map((y) => `<div style="padding:8px 0;"><b>${esc(y.name)}</b> <span class="pill">${esc(y.planets)}</span><p class="sub" style="margin-top:4px;font-size:13px">${esc(y.plain)}</p></div>`).join("")}</div></div>` : ""}
        <div class="grid-2">${R.sections.map((s) => `<div class="card reading-prose mb-16">
          <div class="card-kicker">${esc(s.title)}</div>
          <h2 style="margin-bottom:8px;">${esc(s.headline)}</h2>
          ${s.paragraphs.map((p) => `<p>${esc(p)}</p>`).join("")}
          <ul style="margin:8px 0 10px 18px;font-size:13.5px;">${s.takeaways.map((t) => `<li>${esc(t)}</li>`).join("")}</ul>
          <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;border-top:1.5px dashed var(--dot);padding-top:8px;">
            <span class="sub" style="font-size:11.5px">${esc(s.astro_basis)}</span>
            <button class="btn sm" data-ask-sec="${esc(s.title)}">Ask AI deeper</button>
          </div></div>`).join("")}</div>`;
      document.getElementById("rd-share").onclick = () => A().openShareStudio({
        kicker: `${H.name} · Vidyut Deep Reading`, title: H.rising.split(" (")[0], big: H.active_chapter, color: "#4285F4",
        lines: [H.moon, H.yogas[0] ? H.yogas[0].name : "Vedic + KP + BaZi"],
      }, "vidyut-reading.png");
      root.querySelectorAll("[data-ask-sec]").forEach((b) => b.onclick = () => A().askQuick(`Tell me more in plain English about my ${b.dataset.askSec}`));
    } catch (e) { root.innerHTML = `<div class="card red"><p>${esc(e.message)}</p></div>`; }
  }

  // ------------------------------------------------------------ 3. PROVE IT
  const PROOF = { tab: "past", cats: ["twist", "stress", "win"], years: 12, pastData: null, rectEvents: [{ date: "2022-06-15", category: "twist" }, { date: "2024-03-15", category: "win" }] };
  const CATS = [["twist", "Plot Twists"], ["stress", "Heavy Stress"], ["win", "Big Wins"], ["love", "Love & Bonds"], ["move", "Moves / Home"], ["career", "Career & Money"], ["health", "Energy Dips"]];
  function getRatings(pid) { return loadJson("vidyut_proof_ratings_v1", {})[pid] || {}; }
  function setRating(pid, id, v) { const a = loadJson("vidyut_proof_ratings_v1", {}); a[pid] = a[pid] || {}; a[pid][id] = v; saveJson("vidyut_proof_ratings_v1", a); }

  async function renderProof(root) {
    const st = A().getState(), prof = st.activeProfileObj || SAMPLE, pid = st.activeId || "sample";
    const isChal = (window.location.hash || "").includes("challenge=1");
    root.innerHTML = `
      ${isChal ? `<div class="card blue mb-16"><div class="card-kicker">Challenge Mode</div><h2>Test Vidyut on Your Real Past</h2><p class="sub mb-16">Add your birth details (+ New) and see if Vidyut spots your real turning points without age-guessing.</p><button class="btn sm blue" onclick="VidyutApp.openProfileModal(false)">+ Enter My Birth Details</button></div>` : ""}
      <div class="card yellow mb-16"><div class="card-kicker">Zero Age-Guessing · Swiss Ephemeris</div><h1>Prove It</h1>
        <p class="sub">Every past window is computed from your exact Lagna house lordships, Vimshottari Dasha, KP sub-lords, slow transits, and BaZi clashes.</p></div>
      <div class="seg-tabs mb-16" id="pf-tabs">
        <button class="seg-tab ${PROOF.tab === "past" ? "active" : ""}" data-t="past">1. Past-Event Proof</button>
        <button class="seg-tab ${PROOF.tab === "reverse" ? "active" : ""}" data-t="reverse">2. Blind Reverse Date</button>
        <button class="seg-tab ${PROOF.tab === "rectify" ? "active" : ""}" data-t="rectify">3. Birth-Time Check</button>
        <button class="seg-tab ${PROOF.tab === "forensic" ? "active" : ""}" data-t="forensic">4. Deep Forensic Proof</button>
      </div><div id="pf-body"></div>`;
    root.querySelectorAll("#pf-tabs .seg-tab").forEach((b) => b.onclick = () => { PROOF.tab = b.dataset.t; renderProof(root); });
    const body = document.getElementById("pf-body");

    if (PROOF.tab === "past") {
      body.innerHTML = `<div class="card mb-16"><div class="chip-group mb-16" id="pf-cats">${CATS.map(([k, l]) => `<button type="button" class="chip-btn ${PROOF.cats.includes(k) ? "active" : ""}" data-c="${k}">${l}</button>`).join("")}</div>
        <div class="ctrl-row"><div><label>Lookback</label><select id="pf-y"><option value="6" ${PROOF.years === 6 ? "selected" : ""}>6 years</option><option value="12" ${PROOF.years === 12 ? "selected" : ""}>12 years</option><option value="18" ${PROOF.years === 18 ? "selected" : ""}>18 years</option></select></div>
        <div style="display:flex;gap:8px;align-items:flex-end;"><button class="btn blue" id="pf-go">Scan My Past</button><button class="btn" id="pf-chal">Copy Challenge Link</button></div></div><div id="pf-msg" class="sub"></div></div><div id="pf-out"></div>`;
      body.querySelectorAll("#pf-cats .chip-btn").forEach((b) => b.onclick = () => {
        const c = b.dataset.c;
        if (PROOF.cats.includes(c) && PROOF.cats.length > 1) PROOF.cats = PROOF.cats.filter((x) => x !== c);
        else if (!PROOF.cats.includes(c)) PROOF.cats.push(c);
        b.classList.toggle("active", PROOF.cats.includes(c));
      });
      document.getElementById("pf-y").onchange = (e) => { PROOF.years = Number(e.target.value); };
      document.getElementById("pf-chal").onclick = async () => { try { await navigator.clipboard.writeText("https://vidyut-lilac.vercel.app/#/proof?challenge=1"); document.getElementById("pf-msg").textContent = "Challenge link copied!"; } catch {} };
      const run = async () => {
        document.getElementById("pf-out").innerHTML = `<div class="card"><p class="sub">Scanning ${PROOF.years} years...</p></div>`;
        PROOF.pastData = (await post("/api/proof/past", { profile: prof, categories: PROOF.cats, years_back: PROOF.years, date: st.refDate })).proof;
        const r = getRatings(pid), vals = Object.values(r);
        const acc = vals.length ? Math.round((vals.reduce((s, v) => s + (v === "spot" ? 1 : v === "close" ? 0.5 : 0), 0) / vals.length) * 100) : null;
        const pfOut = document.getElementById("pf-out");
        if (!pfOut) return;
        pfOut.innerHTML = `${acc !== null ? `<div class="card green mb-16"><div class="card-kicker">Accuracy Score</div><h2>${acc}% across ${vals.length} rated windows</h2></div>` : ""}
          <div class="grid-2">${PROOF.pastData.predictions.map((w) => {
            const cur = r[w.id] || "";
            return `<div class="card mb-16"><div style="display:flex;justify-content:space-between;gap:6px;flex-wrap:wrap;"><span class="card-kicker">${esc(w.window)}</span><div style="display:flex;gap:4px;">${w.active_chapter ? `<span class="pill">${esc(w.active_chapter)}</span>` : ""}<span class="pill blue">${w.systems_agreed} systems</span></div></div>
              <h3 style="margin:4px 0">${esc(w.headline)}</h3><p class="sub" style="font-size:13.5px;margin-bottom:8px">${esc(w.what_it_felt_like)}</p>
              <details class="fold" style="margin-bottom:10px;"><summary style="font-size:12.5px;font-weight:700;cursor:pointer;">Why the sky says this</summary><ul style="margin:6px 0 0 18px;font-size:12.5px">${w.proof_signals.map((s) => `<li>${esc(s)}</li>`).join("")}</ul></details>
              <div style="display:flex;gap:6px;flex-wrap:wrap;"><button class="btn sm ${cur === "spot" ? "green" : ""}" data-r="spot" data-id="${esc(w.id)}">Spot On</button><button class="btn sm ${cur === "close" ? "yellow" : ""}" data-r="close" data-id="${esc(w.id)}">Close</button><button class="btn sm ${cur === "miss" ? "red" : ""}" data-r="miss" data-id="${esc(w.id)}">Missed</button><button class="btn sm blue" data-ask-win="${esc(w.window + " (" + w.headline + ")")}">Ask AI why</button></div></div>`;
          }).join("")}</div>`;
        pfOut.querySelectorAll("[data-r]").forEach((b) => b.onclick = () => { setRating(pid, b.dataset.id, b.dataset.r); renderProof(root); });
        pfOut.querySelectorAll("[data-ask-win]").forEach((b) => b.onclick = () => A().askQuick(`Give me a deep astrological breakdown of what happened around ${b.dataset.askWin} in my chart.`));
      };
      document.getElementById("pf-go").onclick = run;
      run();
    } else if (PROOF.tab === "reverse") {
      body.innerHTML = `<div class="card mb-16"><div class="card-kicker">Blind Reverse Date Check</div><div class="ctrl-row">
        <div><label>Past date</label><input id="rv-dt" type="date" value="2023-05-15"></div>
        <div style="display:flex;align-items:flex-end;"><button class="btn blue" id="rv-go">Guess What Happened</button></div></div></div><div id="rv-out"></div>`;
      document.getElementById("rv-go").onclick = async () => {
        const R = (await post("/api/proof/reverse", { profile: prof, date: document.getElementById("rv-dt").value })).reverse;
        const p = R.primary;
        document.getElementById("rv-out").innerHTML = `<div class="hero-banner mb-16"><div><div class="card-kicker">${esc(R.date)} · ${esc(p.domain_hit || "")}</div>
          <h2>${esc(p.label)}</h2><p class="sub">${esc(p.plain_guess)}</p><p class="sub" style="margin-top:6px"><b>${esc(p.probably_not || "")}</b></p></div>
          <div class="big-num" style="color:var(--blue)">${p.match_pct}%</div></div>
          <div class="card"><div class="card-kicker">Likely Scenarios</div><ul style="margin-left:18px;font-size:13.5px">${(p.likely_scenarios || p.signals).map((s) => `<li>${esc(s)}</li>`).join("")}</ul></div>`;
      };
    } else if (PROOF.tab === "forensic") {
      body.innerHTML = `<div class="card"><p class="sub">Scanning childhood-to-present Mars, Saturn, Rahu/Ketu, Khara &amp; BNN degree locks...</p></div>`;
      const F = (await post("/api/proof/forensic", { profile: prof, date: st.refDate })).forensic;
      const pp = F.primary_physical;
      const rMap = getRatings(pid);
      const renderWinCards = (arr, emptyMsg) => arr.length ? `<div class="grid-2">${arr.map((w) => {
        const cur = rMap[w.id] || "";
        return `<div class="card mb-16"><div style="display:flex;justify-content:space-between;gap:6px;flex-wrap:wrap;"><span class="card-kicker">${esc(w.month_year)} &middot; Age ${w.age}</span><span class="pill blue">${esc(w.chapter)}</span></div>
          <h3 style="margin:4px 0">${esc(w.body_area)}</h3>
          <p class="sub" style="font-size:13.5px;margin-bottom:6px"><b>Likely Cause:</b> ${esc(w.likely_cause)}</p>
          <p class="sub" style="font-size:13px;margin-bottom:8px">${esc(w.why_exact_month)}</p>
          <details class="fold" style="margin-bottom:10px;"><summary style="font-size:12.5px;font-weight:700;cursor:pointer;">Why this exact month?</summary><ul style="margin:6px 0 0 18px;font-size:12.5px">${w.signals.map((s) => `<li>${esc(s)}</li>`).join("")}</ul></details>
          <div style="display:flex;gap:6px;"><button class="btn sm ${cur === "spot" ? "green" : ""}" data-fr="spot" data-fid="${esc(w.id)}">Spot On</button><button class="btn sm ${cur === "close" ? "yellow" : ""}" data-fr="close" data-fid="${esc(w.id)}">Close</button><button class="btn sm ${cur === "miss" ? "red" : ""}" data-fr="miss" data-fid="${esc(w.id)}">Missed</button></div></div>`;
      }).join("")}</div>` : `<div class="card mb-16"><p class="sub">${esc(emptyMsg)}</p></div>`;

      body.innerHTML = `
        <div class="hero-banner mb-16"><div>
          <div class="card-kicker">Primary Physical &amp; Mark Fingerprint &middot; ${esc(F.precision_mode)}</div>
          <h2>${esc(pp.body_area)}</h2>
          <p class="sub"><b>Likely Cause / Material:</b> ${esc(pp.likely_cause)} &mdash; ${esc(pp.cause_detail)}</p>
          <ul style="margin:8px 0 0 18px;font-size:13px;">${pp.evidence.map((e) => `<li>${esc(e)}</li>`).join("")}</ul></div>
          <div style="text-align:right"><span class="pill yellow">Khara: ${esc(F.technical_markers.khara_sign)}</span><div class="sub" style="margin-top:6px;font-size:12px">64th D9: ${esc(F.technical_markers.nav64_lagna)}</div></div></div>
        <h3 class="mb-8">Childhood Trigger Windows (Ages 1&ndash;12)</h3>
        ${renderWinCards(F.childhood_windows, "No sharp childhood convergence windows flagged.")}
        <h3 class="mb-8">Youth &amp; Adult Trigger Windows (Age 13+)</h3>
        ${renderWinCards(F.youth_adult_windows, "No sharp youth/adult convergence windows flagged.")}
        <div class="grid-2 mb-16">${F.extra_marks.map((m) => `<div class="card"><div class="card-kicker">${esc(m.title)}</div><p class="sub">${esc(m.detail)}</p></div>`).join("")}</div>
        <p class="sub" style="font-size:12.5px">${esc(F.honest_note)}</p>`;
      body.querySelectorAll("[data-fr]").forEach((b) => b.onclick = () => { setRating(pid, b.dataset.fid, b.dataset.fr); renderProof(root); });
    } else {
      body.innerHTML = `<div class="card mb-16"><div class="card-kicker">Birth-Time Check &amp; Calibrator</div>
        <div class="ctrl-row" style="margin-bottom:10px;">
          <div><label>Quick Rising-Sign Vibe</label><select id="rc-vibe"><option value="">Skip / Not sure</option><option value="action">Direct &amp; Action-first (Aries/Leo/Sag)</option><option value="steady">Calm &amp; Grounded (Taurus/Virgo/Cap)</option><option value="curious">Quick &amp; Curious (Gemini/Libra/Aqua)</option><option value="deep">Perceptive &amp; Intense (Cancer/Scorpio/Pisces)</option></select></div>
          <div><label>Search Range</label><select id="rc-win"><option value="45">&plusmn;45 min</option><option value="120">&plusmn;2 hours</option></select></div>
        </div>
        ${PROOF.rectEvents.map((ev, i) => `<div class="ctrl-row" style="margin-bottom:8px;"><div><label>Event ${i + 1}</label><input type="date" class="rc-d" data-i="${i}" value="${esc(ev.date)}"></div>
          <div><label>Type</label><select class="rc-c" data-i="${i}">${CATS.map(([k, l]) => `<option value="${k}" ${ev.category === k ? "selected" : ""}>${l}</option>`).join("")}</select></div></div>`).join("")}
        <div style="display:flex;gap:8px;flex-wrap:wrap;"><button class="btn blue" id="rc-go">Check Birth Time</button>${PROOF.rectEvents.length < 4 ? `<button class="btn sm" id="rc-add">+ Add Event</button>` : ""}</div></div><div id="rc-out"></div>`;
      body.querySelectorAll(".rc-d").forEach((el) => el.onchange = () => { PROOF.rectEvents[el.dataset.i].date = el.value; });
      body.querySelectorAll(".rc-c").forEach((el) => el.onchange = () => { PROOF.rectEvents[el.dataset.i].category = el.value; });
      const addBtn = document.getElementById("rc-add");
      if (addBtn) addBtn.onclick = () => { PROOF.rectEvents.push({ date: "2023-06-15", category: "career" }); renderProof(root); };
      document.getElementById("rc-go").onclick = async () => {
        const r = (await post("/api/proof/rectify", { profile: prof, events: PROOF.rectEvents, rising_vibe: document.getElementById("rc-vibe").value, window_min: Number(document.getElementById("rc-win").value) })).rectify;
        const maxS = Math.max(1, ...r.candidates.map((c) => c.score));
        const canApply = pid !== "sample" && r.best_offset_min !== 0;
        document.getElementById("rc-out").innerHTML = `<div class="card ${r.best_offset_min === 0 ? "green" : "yellow"} mb-16"><div class="card-kicker">${esc(r.verdict)}</div><h2>${esc(r.summary)}</h2>${canApply ? `<button class="btn sm blue" id="rc-apply" style="margin-top:8px;">Apply ${esc(r.best_time)} to Profile</button>` : ""}</div>
          <div class="card"><div class="rectify-chart">${r.candidates.map((c) => `<div class="rc-bar-col ${c.offset_min === r.best_offset_min ? "best" : ""}"><div class="rc-bar" style="height:${Math.max(10, Math.round((c.score / maxS) * 90))}px"></div><span>${c.offset_min === 0 ? "0m" : c.offset_min}</span></div>`).join("")}</div></div>`;
        const ap = document.getElementById("rc-apply");
        if (ap) ap.onclick = async () => { await A().applyRectifiedTime(r.best_hour, r.best_minute); renderProof(root); };
      };
    }
  }

  // ------------------------------------------------------------ 4. LOVE & FAMILY
  const PEOPLE_S = { tab: "match", a: null, b: null, rel: "romantic" };
  async function renderPeople(root) {
    const st = A().getState(), people = listPeople(), activeProf = st.activeProfileObj || SAMPLE;
    root.innerHTML = `<div class="card yellow mb-16"><div class="card-kicker">Relationships &amp; Household</div><h1>Love &amp; Family</h1>
      <p class="sub">Check romantic or friendship compatibility (Guna Milan, Manglik, Western Synastry) or view today's weather for your whole family.</p></div>
      <div class="seg-tabs mb-16" id="pp-tabs">
        <button class="seg-tab ${PEOPLE_S.tab === "match" ? "active" : ""}" data-t="match">Compatibility</button>
        <button class="seg-tab ${PEOPLE_S.tab === "family" ? "active" : ""}" data-t="family">Family Circle</button>
      </div><div id="pp-body"></div>`;
    root.querySelectorAll("#pp-tabs .seg-tab").forEach((b) => b.onclick = () => { PEOPLE_S.tab = b.dataset.t; renderPeople(root); });
    const body = document.getElementById("pp-body");

    if (PEOPLE_S.tab === "match") {
      if (!PEOPLE_S.a) PEOPLE_S.a = st.activeId || "sample";
      if (!PEOPLE_S.b) PEOPLE_S.b = (people.find((p) => p.id !== PEOPLE_S.a) || people[0]).id;
      body.innerHTML = `<div class="card mb-16"><div class="ctrl-row">
        <div><label>Person 1</label><select id="mt-a">${opts(people, PEOPLE_S.a)}</select></div>
        <div><label>Person 2</label><select id="mt-b">${opts(people, PEOPLE_S.b)}</select></div>
        <div><label>Relationship</label><select id="mt-r"><option value="romantic">Romantic</option><option value="friend">Friend</option><option value="family">Family</option></select></div>
        <div style="display:flex;align-items:flex-end;"><button class="btn blue" id="mt-go">Check Match</button></div></div></div><div id="mt-out"></div>`;
      document.getElementById("mt-go").onclick = async () => {
        const pa = people.find((p) => p.id === document.getElementById("mt-a").value);
        const pb = people.find((p) => p.id === document.getElementById("mt-b").value);
        const M = (await post("/api/match", { profile_a: pa.profile, profile_b: pb.profile, relation: document.getElementById("mt-r").value, date: st.refDate })).match;
        document.getElementById("mt-out").innerHTML = `<div class="hero-banner mb-16"><div><div class="card-kicker">${esc(M.names[0])} &amp; ${esc(M.names[1])}</div>
          <h1>${esc(M.headline)}</h1><p class="sub">${esc(M.summary)}</p></div><div class="big-num" style="color:${barColor(M.overall)}">${M.overall}%</div></div>
          <div class="card mb-16"><div class="card-kicker">Fit by Area</div>${M.areas.map((a) => bar(a.label, a.score, a.note)).join("")}</div>
          ${M.manglik ? `<div class="card ${M.manglik.verdict === "Note" ? "yellow" : "green"} mb-16"><div class="card-kicker">Manglik Check · ${esc(M.manglik.verdict)}</div><p class="sub">${esc(M.manglik.note)}</p></div>` : ""}`;
      };
    } else {
      let roster = loadJson("vidyut_family_v1", []);
      if (!roster.length) roster = [{ id: "self", role: "Self", profile: activeProf }];
      else roster[0] = { ...roster[0], role: "Self", profile: activeProf }; // Always sync Self to active profile!
      saveJson("vidyut_family_v1", roster);
      body.innerHTML = `<div class="card mb-16"><div class="card-kicker">Family Roster (${roster.length}/8)</div>
        <div style="display:flex;gap:8px;flex-wrap:wrap;margin:8px 0 12px 0;">${roster.map((m, i) => `<span class="pill blue">${esc(m.role)}: ${esc(m.profile.name)} ${i > 0 ? `<button type="button" data-fdel="${i}" style="border:none;background:none;cursor:pointer;font-weight:800;">&times;</button>` : ""}</span>`).join("")}</div>
        <div class="ctrl-row"><div><label>Role</label><select id="fm-role"><option>Mom</option><option>Dad</option><option>Sibling</option><option>Partner</option><option>Child</option></select></div>
          <div><label>Saved Profile</label><select id="fm-sav">${opts(people, people[0].id)}</select></div>
          <div style="display:flex;align-items:flex-end;"><button class="btn sm blue" id="fm-add">+ Add Member</button></div></div></div><div id="fm-out"><div class="card"><p class="sub">Loading family weather...</p></div></div>`;
      body.querySelectorAll("[data-fdel]").forEach((b) => b.onclick = () => { roster.splice(Number(b.dataset.fdel), 1); saveJson("vidyut_family_v1", roster); renderPeople(root); });
      document.getElementById("fm-add").onclick = () => {
        const p = (people.find((x) => x.id === document.getElementById("fm-sav").value) || people[0]).profile;
        roster.push({ id: `f-${Date.now()}`, role: document.getElementById("fm-role").value, profile: p });
        saveJson("vidyut_family_v1", roster); renderPeople(root);
      };
      const F = (await post("/api/family", { members: roster, date: st.refDate })).family;
      document.getElementById("fm-out").innerHTML = `<div class="hero-banner mb-16"><div><div class="card-kicker">Household Weather · ${esc(F.date)}</div><h2>${esc(F.household.vibe)}</h2><p class="sub">${esc(F.household.tip)}</p></div><div class="big-num" style="color:${barColor(F.household.score)}">${F.household.score}</div></div>
        <div class="family-grid mb-16">${F.members.map((m) => `<div class="card"><div class="card-kicker">${esc(m.role)} · ${m.score}/100</div><h3>${esc(m.name)}</h3><p class="sub">${esc(m.headline)} · Best: ${esc(m.best_area)}</p></div>`).join("")}</div>`;
    }
  }

  // ------------------------------------------------------------ 5. AI GUIDE
  function renderAi(root) {
    root.innerHTML = `<div class="card-head mb-16"><div><div class="card-kicker">Master Vedic + KP + BaZi Astrologer <span id="ai-engine-pill" class="pill">Connecting...</span></div><h1>AI Guide</h1></div>
      <button class="btn sm" onclick="VidyutApp.clearChat()">New Chat</button></div>
      <details id="ai-cloud-tip" class="fold mb-16"><summary style="font-size:12.5px;font-weight:700;cursor:pointer;">Want full Cloud LLM synthesis? (Optional free Gemini / Groq key)</summary><p class="sub" style="margin-top:6px;font-size:12.5px;">Add <code>GEMINI_API_KEY</code> or <code>GROQ_API_KEY</code> in your Render environment variables to upgrade from the built-in deterministic engine to live natural-language synthesis.</p></details>
      <div class="card" style="padding:0;overflow:hidden;display:flex;flex-direction:column;height:600px;">
        <div style="padding:10px 14px;border-bottom:1.5px dashed var(--dot);display:flex;gap:6px;flex-wrap:wrap;">
          <button class="btn sm yellow" onclick="VidyutApp.askQuick('Give me a deep, specific reading of my chart: hidden patterns, strongest planetary locks, and biggest turning points.')">Deep Chart Secrets</button>
          <button class="btn sm" onclick="VidyutApp.askQuick('What exact career fields and roles fit my chart best, and which specific years/months bring my biggest breakthroughs?')">Exact Career &amp; Rise Years</button>
          <button class="btn sm" onclick="VidyutApp.askQuick('Describe my relationship patterns, likely partner traits, and the exact Dasha windows for love or marriage.')">Partner &amp; Love Timing</button>
          <button class="btn sm" onclick="VidyutApp.askQuick('Point out 3 specific past turning-point periods (with months/years and likely themes) from my Dasha and transits.')">Past Events Check</button>
        </div>
        <div id="studio-feed" class="chat-feed"></div>
        <form class="chat-compose" onsubmit="VidyutApp.submitChat(event, 'studio')">
          <input id="studio-input" type="text" placeholder="Ask anything about your chart, love, career, or a specific date..." autocomplete="off">
          <button class="btn blue" type="submit">Send</button>
        </form></div>`;
    A().renderChatFeeds();
    A().apiJson("/health").then((h) => {
      const p = document.getElementById("ai-engine-pill");
      const tip = document.getElementById("ai-cloud-tip");
      if (p && h) {
        const cloud = (h.ai_providers || []).includes("vidyut-llm");
        p.textContent = cloud ? `Cloud LLM Active (${h.llm})` : "Built-in Deep Engine";
        p.className = cloud ? "pill green" : "pill blue";
        if (tip && cloud) tip.style.display = "none";
      }
    }).catch(() => {});
  }

  // ------------------------------------------------------------ 6. PRO CHARTS
  const PRO_S = { tab: "kundali", style: "north", varga: "D1" };
  function renderPro(root) {
    const st = A().getState(), c = st.chart, pa = c.parashari, kp = c.kp, bz = c.bazi, y = st.horizons.yearly;
    root.innerHTML = `<div class="card-head mb-16"><div><div class="card-kicker">Technical Charts</div><h1>Pro Charts</h1></div>
      <div class="seg-tabs" id="pr-tabs">
        <button class="seg-tab ${PRO_S.tab === "kundali" ? "active" : ""}" data-t="kundali">Kundali (D1/D9/D10)</button>
        <button class="seg-tab ${PRO_S.tab === "dasha" ? "active" : ""}" data-t="dasha">Dashas &amp; KP</button>
        <button class="seg-tab ${PRO_S.tab === "bazi" ? "active" : ""}" data-t="bazi">BaZi &amp; Western</button>
        <button class="seg-tab ${PRO_S.tab === "annual" ? "active" : ""}" data-t="annual">Annual Wave</button>
      </div></div><div id="pr-body"></div>`;
    root.querySelectorAll("#pr-tabs .seg-tab").forEach((b) => b.onclick = () => { PRO_S.tab = b.dataset.t; renderPro(root); });
    const body = document.getElementById("pr-body");

    if (PRO_S.tab === "kundali") {
      body.innerHTML = `<div style="display:flex;gap:8px;flex-wrap:wrap;margin-bottom:12px;">
          <div class="seg-tabs" id="pr-varga">${["D1", "D9", "D10"].map((v) => `<button class="seg-tab ${PRO_S.varga === v ? "active" : ""}" data-v="${v}">${v === "D1" ? "D1 Birth" : v === "D9" ? "D9 Navamsha" : "D10 Career"}</button>`).join("")}</div>
          <div class="seg-tabs" id="pr-style"><button class="seg-tab ${PRO_S.style === "north" ? "active" : ""}" data-s="north">North</button><button class="seg-tab ${PRO_S.style === "south" ? "active" : ""}" data-s="south">South</button></div>
        </div>
        <div class="grid-2"><div class="svg-stage">${PRO_S.style === "north" ? VidyutSVG.renderNorthIndianKundali(pa, PRO_S.varga, 1) : VidyutSVG.renderSouthIndianKundali(pa, PRO_S.varga, 1)}</div>
        <div class="card"><div class="card-kicker">Planetary Positions (${PRO_S.varga})</div><div class="table-wrap"><table class="data-table"><tr><th>Planet</th><th>Pos</th><th>H</th><th>Dignity</th><th>Strength</th><th>BAV</th><th>Tags</th></tr>
          ${Object.entries(pa.grahas).map(([k, v]) => {
            const tags = [v.vargottama ? "Vargottama" : "", v.combust ? "Combust" : "", v.neecha_bhanga ? "Neecha Bhanga" : ""].filter(Boolean).join(", ") || "-";
            const hShow = PRO_S.varga === "D10" ? (v.d10_house || v.house) : (PRO_S.varga === "D9" ? v.d9_house : v.house);
            const dShow = PRO_S.varga === "D10" ? (v.d10_dignity || v.dignity) : (PRO_S.varga === "D9" ? (v.d9_dignity || v.dignity) : v.dignity);
            return `<tr><td><b>${esc(k)}</b></td><td class="mono">${esc(v.dms)}</td><td>H${hShow}</td><td>${esc(dShow)}</td><td><span class="pill ${(v.strength_score || 55) >= 68 ? "green" : (v.strength_score || 55) < 46 ? "red" : ""}">${v.strength_score ?? 55}</span></td><td class="mono">${v.bav_natal ?? 4}/8</td><td class="sub">${esc(tags)}</td></tr>`;
          }).join("")}</table></div></div></div>`;
      body.querySelectorAll("#pr-varga .seg-tab").forEach((b) => b.onclick = () => { PRO_S.varga = b.dataset.v; renderPro(root); });
      body.querySelectorAll("#pr-style .seg-tab").forEach((b) => b.onclick = () => { PRO_S.style = b.dataset.s; renderPro(root); });
    } else if (PRO_S.tab === "dasha") {
      body.innerHTML = `<div class="grid-2"><div class="card"><div class="card-kicker">Vimshottari Mahadasha</div>${pa.vimshottari.map((m) => `<div style="padding:6px 0;border-bottom:1px dashed var(--dot);"><b>${esc(m.lord)}</b> <span class="mono sub">${esc(m.start)} &rarr; ${esc(m.end)}</span></div>`).join("")}</div>
        <div class="card"><div class="card-kicker">KP House Cusps</div><div class="table-wrap"><table class="data-table"><tr><th>Cusp</th><th>Pos</th><th>Sub-Lord</th></tr>${kp.cusps.map((cu) => `<tr><td>H${cu.cusp}</td><td class="mono">${esc(cu.dms)}</td><td><b>${esc(cu.sub_lord)}</b></td></tr>`).join("")}</table></div></div></div>`;
    } else if (PRO_S.tab === "bazi") {
      body.innerHTML = `<div class="grid-4 mb-16">${bz.pillars.slice().reverse().map((p) => `<div class="card yellow" style="text-align:center;"><div class="card-kicker">${esc(p.name)}</div><div style="font-size:30px;font-weight:800;">${esc(p.zh)}</div><div class="mono">${esc(p.py)}</div></div>`).join("")}</div>
        <div class="svg-stage">${VidyutSVG.renderHellenisticWheel(c)}</div>`;
    } else {
      body.innerHTML = `<div class="card"><div class="card-kicker">${y.year} 12-Month Energy Wave</div><div class="svg-stage">${VidyutSVG.renderEnergyWaveSvg(y.monthly_curve, Number(st.refDate.slice(5, 7)))}</div></div>`;
    }
  }

  A().registerRoute("today", renderToday);
  A().registerRoute("reading", renderReading);
  A().registerRoute("proof", renderProof);
  A().registerRoute("people", renderPeople);
  A().registerRoute("ai", renderAi);
  A().registerRoute("pro", renderPro);

  window.VidyutPages = {
    onProfileChange: () => { PROOF.pastData = null; },
  };
})();
