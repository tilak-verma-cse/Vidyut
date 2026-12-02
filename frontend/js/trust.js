// Vidyut Trust, Proof, Family Circle, Decision Helper, Shift Radar & Check-In Layer
// Self-contained plugin: hooks VidyutApp.go & VidyutGuide2.afterLuck cleanly.
(function () {
  const G = () => window.VidyutGuide.h;
  const PROF_SAMPLE = { name: "Sample Person", year: 2000, month: 1, day: 1, hour: 12, minute: 0, second: 0, tz: 5.5, lat: 28.6139, lon: 77.209, gender: "male", place: "New Delhi, India" };
  const RATING_KEY = "vidyut_proof_ratings_v1";
  const FAMILY_KEY = "vidyut_family_v1";
  const CHECKIN_KEY = "vidyut_checkins_v1";
  const intro = (kicker, title, text) => `<div class="card yellow mb-16"><div class="card-kicker">${kicker}</div><h1>${title}</h1><p class="sub">${text}</p></div>`;
  const profOf = (people, id) => (people.find((p) => p.id === id) || {}).profile || PROF_SAMPLE;

  function loadJson(key, fallback) {
    try { return JSON.parse(localStorage.getItem(key) || "null") || fallback; } catch { return fallback; }
  }
  function saveJson(key, val) {
    try { localStorage.setItem(key, JSON.stringify(val)); } catch {}
  }

  // ------------------------------------------------------------ 1. PROVE IT MODE
  const PROOF = {
    tab: "past",
    cats: ["twist", "stress", "win"],
    years: 12,
    pastData: null,
    revData: null,
    rectData: null,
    rectEvents: [{ date: "2022-06-15", category: "twist" }, { date: "2024-03-15", category: "win" }],
  };
  const CAT_LABELS = [
    ["twist", "Sudden Plot Twists"],
    ["stress", "Heavy Stress / Burnout"],
    ["win", "Big Wins / Breakthroughs"],
    ["love", "Love & Heartbreak"],
    ["move", "Moves & Home Shifts"],
    ["career", "Career & Money Pivots"],
    ["health", "Energy & Health Dips"],
  ];

  function getRatings(pid) { return loadJson(RATING_KEY, {})[pid] || {}; }
  function setRating(pid, itemId, val) {
    const all = loadJson(RATING_KEY, {});
    all[pid] = all[pid] || {};
    all[pid][itemId] = val;
    saveJson(RATING_KEY, all);
  }

  function accuracySummary(pid) {
    const r = getRatings(pid);
    const vals = Object.values(r);
    if (!vals.length) return null;
    const pts = vals.reduce((s, v) => s + (v === "spot" ? 1 : v === "close" ? 0.5 : 0), 0);
    return { total: vals.length, pct: Math.round((pts / vals.length) * 100), spot: vals.filter((x) => x === "spot").length };
  }

  async function renderProof() {
    const h = G();
    const st = VidyutApp.getState();
    const people = h.listPeople();
    const pid = st.activeId || "sample";
    const isChallenge = (window.location.hash || "").includes("challenge=1");
    const acc = accuracySummary(pid);

    h.show(`
      ${isChallenge ? `<div class="card blue mb-16"><div class="card-kicker">Challenge Mode</div>
        <h2>You've Been Challenged to Test Vidyut</h2>
        <p class="sub mb-16">Don't take our word for it. Enter your birth details (top-left <b>+ New</b>) and test whether Vidyut detects your real past turning points—with zero age-guessing.</p>
        <button class="btn sm blue" onclick="VidyutApp.openProfileModal(false)">+ Enter My Birth Details</button></div>` : ""}
      ${intro("Zero age-guessing · Real Swiss Ephemeris", "Prove It — Accuracy Test", "Test Vidyut against your real past. Every window is computed from multi-system astronomical convergence (Vedic Dasha & KP, Slow Transits & Eclipses, Chinese BaZi, Hellenistic) — never generic age scripts.")}
      <div class="seg-tabs mb-16" id="pf-tabs">
        <button type="button" class="seg-tab ${PROOF.tab === "past" ? "active" : ""}" data-tab="past">1. Past-Event Proof</button>
        <button type="button" class="seg-tab ${PROOF.tab === "reverse" ? "active" : ""}" data-tab="reverse">2. Blind Reverse Date</button>
        <button type="button" class="seg-tab ${PROOF.tab === "rectify" ? "active" : ""}" data-tab="rectify">3. Birth-Time Check</button>
      </div>
      <div id="pf-body"></div>`);

    document.querySelectorAll("#pf-tabs .seg-tab").forEach((b) => {
      b.onclick = () => { PROOF.tab = b.dataset.tab; renderProof(); };
    });

    const body = document.getElementById("pf-body");
    if (PROOF.tab === "past") {
      body.innerHTML = `<div class="card mb-16">
        <div class="card-kicker">Pick what you want to verify</div>
        <div class="chip-group mb-16" id="pf-cats">${CAT_LABELS.map(([k, l]) =>
          `<button type="button" class="chip-btn ${PROOF.cats.includes(k) ? "active" : ""}" data-cat="${k}">${h.esc(l)}</button>`
        ).join("")}</div>
        <div class="ctrl-row">
          <div><label>Lookback range</label><select id="pf-yrs">
            <option value="6" ${PROOF.years === 6 ? "selected" : ""}>Last 6 years</option>
            <option value="12" ${PROOF.years === 12 ? "selected" : ""}>Last 12 years</option>
            <option value="18" ${PROOF.years === 18 ? "selected" : ""}>Last 18 years</option>
          </select></div>
          <div style="display:flex;align-items:flex-end;gap:8px;flex-wrap:wrap;">
            <button class="btn blue" id="pf-scan">Scan My Past</button>
            <button class="btn" id="pf-chal">Copy Challenge Link</button>
            ${acc ? `<button class="btn green" id="pf-share">Share Accuracy (${acc.pct}%)</button>` : ""}
          </div>
        </div>
        <div id="pf-msg" class="sub" style="margin-top:6px;"></div>
      </div><div id="pf-out"></div>`;

      document.querySelectorAll("#pf-cats .chip-btn").forEach((b) => {
        b.onclick = () => {
          const c = b.dataset.cat;
          if (PROOF.cats.includes(c)) {
            if (PROOF.cats.length > 1) PROOF.cats = PROOF.cats.filter((x) => x !== c);
          } else PROOF.cats.push(c);
          b.classList.toggle("active", PROOF.cats.includes(c));
        };
      });
      document.getElementById("pf-yrs").onchange = (e) => { PROOF.years = Number(e.target.value); };
      document.getElementById("pf-chal").onclick = async () => {
        try {
          await navigator.clipboard.writeText("https://vidyut-lilac.vercel.app/#/proof?challenge=1");
          document.getElementById("pf-msg").textContent = "Challenge link copied!";
        } catch { document.getElementById("pf-msg").textContent = "Share: https://vidyut-lilac.vercel.app/#/proof?challenge=1"; }
      };
      if (acc) {
        document.getElementById("pf-share").onclick = () => {
          VidyutGuide2.openShareStudio({
            kicker: "Vidyut Past-Event Proof",
            title: `${(profOf(people, pid).name || "My")} Accuracy Score`,
            big: `${acc.pct}%`,
            color: acc.pct >= 70 ? "#34A853" : "#F9AB00",
            lines: [`${acc.spot} Spot-On hits out of ${acc.total} tested windows`, "Zero age-guessing · Swiss Ephemeris"],
          }, "vidyut-accuracy.png");
        };
      }
      const runScan = async () => {
        const out = document.getElementById("pf-out");
        out.innerHTML = `<div class="card"><p class="sub">Scanning multi-system sky convergence across ${PROOF.years} years...</p></div>`;
        try {
          const j = await h.post("/api/proof/past", { profile: profOf(people, pid), categories: PROOF.cats, years_back: PROOF.years, date: st.refDate || h.today() });
          PROOF.pastData = j.proof;
          drawPastResults(pid);
        } catch (e) { out.innerHTML = `<div class="card red"><p>${h.esc(e.message)}</p></div>`; }
      };
      document.getElementById("pf-scan").onclick = runScan;
      if (PROOF.pastData) drawPastResults(pid);
      else runScan();
    } else if (PROOF.tab === "reverse") {
      body.innerHTML = `<div class="card mb-16">
        <div class="card-kicker">Hardest test to fake</div>
        <p class="sub mb-16">Pick any past date you remember clearly (a breakup, exam, big win, or shock) <b>without telling Vidyut what happened</b>. See if the sky matches.</p>
        <div class="ctrl-row">
          <div><label>Past date to test</label><input id="rv-date" type="date" value="2023-05-15"></div>
          <div style="display:flex;align-items:flex-end;"><button class="btn blue" id="rv-go">Guess What Happened</button></div>
        </div></div><div id="rv-out"></div>`;
      document.getElementById("rv-go").onclick = async () => {
        const dt = document.getElementById("rv-date").value;
        const out = document.getElementById("rv-out");
        if (!dt) return;
        out.innerHTML = `<div class="card"><p class="sub">Inspecting ${h.esc(dt)} across all clocks...</p></div>`;
        try {
          const r = (await h.post("/api/proof/reverse", { profile: profOf(people, pid), date: dt })).reverse;
          const p = r.primary;
          const revId = `rev-${r.date}`;
          const curR = getRatings(pid)[revId] || "";
          out.innerHTML = `<div class="hero-banner mb-16"><div>
              <div class="card-kicker">${h.esc(r.date)} · ${h.esc(r.tone)}</div>
              <h1 style="font-size:26px">${h.esc(p.label)}</h1>
              <p class="sub" style="font-size:15px">${h.esc(p.plain_guess)}</p>
              <div style="margin-top:8px;display:flex;gap:6px;flex-wrap:wrap;">${p.badges.map((b) => `<span class="pill blue">${h.esc(b)}</span>`).join("")}</div>
              <div style="margin-top:10px;display:flex;gap:6px;flex-wrap:wrap;">
                <button class="btn sm ${curR === "spot" ? "green" : ""}" data-rv-rate="spot">Spot On</button>
                <button class="btn sm ${curR === "close" ? "yellow" : ""}" data-rv-rate="close">Close</button>
                <button class="btn sm ${curR === "miss" ? "red" : ""}" data-rv-rate="miss">Missed</button>
              </div></div>
              <div style="text-align:center"><div class="big-num" style="color:var(--blue)">${p.match_pct}%</div><div class="sub">signal strength</div></div></div>
            <div class="grid-2 mb-16">
              <div class="card"><div class="card-kicker">Why Vidyut guessed this</div><ul style="margin-left:18px;font-size:13.5px">${p.signals.map((s) => `<li>${h.esc(s)}</li>`).join("") || "<li>Subtle planetary alignment</li>"}</ul></div>
              <div class="card"><div class="card-kicker">Also possible on that day</div><ul style="margin-left:18px;font-size:13.5px">${r.secondary.map((s) => `<li><b>${h.esc(s.label)}</b> (${s.match_pct}%): ${h.esc(s.short_reason)}</li>`).join("")}</ul></div></div>
            <div class="card"><div class="card-kicker">Sky snapshot on ${h.esc(r.date)}</div>
              <p class="sub"><b>Life Chapter:</b> ${h.esc(r.sky_snapshot.chapter)} · <b>BaZi:</b> ${h.esc(r.sky_snapshot.bazi_year_month)} · <b>Spotlight:</b> ${h.esc(r.sky_snapshot.profection)}</p>
              <p class="sub" style="margin-top:4px">${h.esc(r.sky_snapshot.day_summary)}</p></div>`;
          out.querySelectorAll("[data-rv-rate]").forEach((b) => {
            b.onclick = () => {
              setRating(pid, revId, b.dataset.rvRate);
              out.querySelectorAll("[data-rv-rate]").forEach((x) => x.classList.remove("green", "yellow", "red"));
              b.classList.add(b.dataset.rvRate === "spot" ? "green" : b.dataset.rvRate === "close" ? "yellow" : "red");
            };
          });
        } catch (e) { out.innerHTML = `<div class="card red"><p>${h.esc(e.message)}</p></div>`; }
      };
    } else {
      body.innerHTML = `<div class="card mb-16">
        <div class="card-kicker">Mini Birth-Time Rectification</div>
        <p class="sub mb-16">Not 100% sure if your birth time is exact? Enter 2–5 real past events and Vidyut will test ±45 minutes in 5-minute steps.</p>
        <div id="rc-list">${PROOF.rectEvents.map((ev, i) => `
          <div class="ctrl-row" style="margin-bottom:8px;">
            <div><label>Event ${i + 1} date</label><input type="date" class="rc-dt" data-i="${i}" value="${h.esc(ev.date)}"></div>
            <div><label>What happened</label><select class="rc-cat" data-i="${i}">${CAT_LABELS.map(([k, l]) => `<option value="${k}" ${ev.category === k ? "selected" : ""}>${h.esc(l)}</option>`).join("")}</select></div>
          </div>`).join("")}</div>
        <div style="display:flex;gap:8px;flex-wrap:wrap;margin-top:8px;">
          <button class="btn sm" id="rc-add">+ Add Event</button>
          <button class="btn sm" id="rc-imp">Import from Life Timeline</button>
          <button class="btn blue" id="rc-go">Check My Birth Time</button>
        </div>
        <div id="rc-msg" class="sub" style="margin-top:6px;"></div></div><div id="rc-out"></div>`;
      body.querySelectorAll(".rc-dt").forEach((el) => el.onchange = () => { PROOF.rectEvents[el.dataset.i].date = el.value; });
      body.querySelectorAll(".rc-cat").forEach((el) => el.onchange = () => { PROOF.rectEvents[el.dataset.i].category = el.value; });
      document.getElementById("rc-add").onclick = () => {
        if (PROOF.rectEvents.length < 5) { PROOF.rectEvents.push({ date: "2023-09-15", category: "career" }); renderProof(); }
      };
      document.getElementById("rc-imp").onclick = () => {
        const tl1 = loadJson("vidyut_timeline_v1", {})[pid] || [];
        const tl2 = loadJson("vidyut_events_" + pid, []);
        const combined = [...tl1, ...tl2].filter((x) => x && x.date).slice(0, 5);
        if (!combined.length) {
          document.getElementById("rc-msg").textContent = "No saved Life Timeline events found for this profile yet.";
          return;
        }
        PROOF.rectEvents = combined.map((x) => ({
          date: x.date,
          category: x.kind === "good" ? "win" : x.kind === "hard" ? "stress" : "twist",
        }));
        if (PROOF.rectEvents.length < 2) PROOF.rectEvents.push({ date: "2024-03-15", category: "win" });
        renderProof();
      };
      document.getElementById("rc-go").onclick = async () => {
        const out = document.getElementById("rc-out");
        out.innerHTML = `<div class="card"><p class="sub">Testing 19 candidate birth times (-45m to +45m)...</p></div>`;
        try {
          const r = (await h.post("/api/proof/rectify", { profile: profOf(people, pid), events: PROOF.rectEvents })).rectify;
          const maxS = Math.max(1, ...r.candidates.map((c) => c.score));
          out.innerHTML = `<div class="card ${r.best_offset_min === 0 ? "green" : "yellow"} mb-16">
              <div class="card-kicker">Verdict · ${h.esc(r.verdict)}</div>
              <h2>${h.esc(r.summary)}</h2>
              <p class="sub" style="margin-top:6px"><b>Stated (${h.esc(r.stated_time)}):</b> ${h.esc(r.stated_lagna)} Rising · D9 ${h.esc(r.stated_d9)} · KP ${h.esc(r.stated_kp_sub)} (score ${r.stated_score})</p>
              <p class="sub"><b>Best-fit (${h.esc(r.best_time)}):</b> ${h.esc(r.best_lagna)} Rising · D9 ${h.esc(r.best_d9)} · KP ${h.esc(r.best_kp_sub)} (score ${r.best_score})</p></div>
            <div class="card"><div class="card-kicker">19-point birth-time fit (-45m to +45m)</div>
              <div class="rectify-chart">${r.candidates.map((c) => `<div class="rc-bar-col ${c.offset_min === r.best_offset_min ? "best" : ""}" title="${c.time_str} (${c.lagna}): ${c.score}">
                <div class="rc-bar" style="height:${Math.max(10, Math.round((c.score / maxS) * 90))}px"></div>
                <span>${c.offset_min === 0 ? "0m" : c.offset_min}</span></div>`).join("")}</div>
              <p class="sub" style="margin-top:8px;font-size:12px">${h.esc(r.honest_note)}</p></div>`;
        } catch (e) { out.innerHTML = `<div class="card red"><p>${h.esc(e.message)}</p></div>`; }
      };
    }
  }

  function drawPastResults(pid) {
    const h = G();
    const out = document.getElementById("pf-out");
    const P = PROOF.pastData;
    if (!out || !P) return;
    const ratings = getRatings(pid);
    const acc = accuracySummary(pid);
    out.innerHTML = `
      ${acc ? `<div class="card green mb-16"><div class="card-kicker">Your Live Accuracy Score</div>
        <h2 style="font-size:24px">${acc.pct}% match (${acc.spot} Spot On out of ${acc.total} rated)</h2></div>` : ""}
      <p class="sub mb-16">Scanned <b>${h.esc(P.scanned_range)}</b>. Top ${P.predictions.length} multi-system windows found:</p>
      <div class="grid-2">${P.predictions.map((w) => {
        const curR = ratings[w.id] || "";
        return `<div class="card mb-16">
          <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;">
            <span class="card-kicker">${h.esc(w.window)}</span>
            <span class="pill ${w.systems_agreed >= 3 ? "green" : "blue"}">${w.systems_agreed} systems agreed</span>
          </div>
          <h3 style="margin:4px 0">${h.esc(w.headline)}</h3>
          <p class="sub" style="font-size:13.5px;margin-bottom:8px">${h.esc(w.what_it_felt_like)}</p>
          <details class="fold" style="margin-bottom:10px;"><summary style="font-size:12.5px;font-weight:700;cursor:pointer;">Astronomical proof (${w.system_badges.join(", ")})</summary>
            <ul style="margin:6px 0 0 18px;font-size:12.5px">${w.proof_signals.map((s) => `<li>${h.esc(s)}</li>`).join("")}</ul>
          </details>
          <div style="display:flex;gap:6px;flex-wrap:wrap;align-items:center;">
            <button class="btn sm ${curR === "spot" ? "green" : ""}" data-rate="spot" data-id="${h.esc(w.id)}">Spot On</button>
            <button class="btn sm ${curR === "close" ? "yellow" : ""}" data-rate="close" data-id="${h.esc(w.id)}">Close</button>
            <button class="btn sm ${curR === "miss" ? "red" : ""}" data-rate="miss" data-id="${h.esc(w.id)}">Missed</button>
            <button class="btn sm" data-save-tl="${h.esc(w.peak_date)}" data-tl-title="${h.esc(w.headline)}" data-tl-cat="${h.esc(w.category)}">+ Timeline</button>
          </div>
        </div>`;
      }).join("")}</div>`;

    out.querySelectorAll("[data-rate]").forEach((b) => {
      b.onclick = () => { setRating(pid, b.dataset.id, b.dataset.rate); renderProof(); };
    });
    out.querySelectorAll("[data-save-tl]").forEach((b) => {
      b.onclick = () => {
        const k = "vidyut_timeline_v1";
        const all = loadJson(k, {});
        all[pid] = all[pid] || [];
        all[pid].push({ date: b.dataset.saveTl, title: b.dataset.tlTitle, kind: b.dataset.tlCat === "win" ? "good" : b.dataset.tlCat === "stress" ? "hard" : "change" });
        saveJson(k, all);
        b.textContent = "Saved!";
        b.disabled = true;
      };
    });
  }

  // ------------------------------------------------------------ 2. FAMILY CIRCLE
  const FAM = { newCity: null, showNew: false };
  function loadFamilyLocal() { return loadJson(FAMILY_KEY, []); }
  function saveFamilyLocal(arr) { saveJson(FAMILY_KEY, arr); }

  async function renderFamily() {
    const h = G();
    const st = VidyutApp.getState();
    const people = h.listPeople();
    let roster = loadFamilyLocal();
    if (!roster.length) {
      roster = [{ id: "self", role: "Self", profile: profOf(people, st.activeId || "sample") }];
      saveFamilyLocal(roster);
    }

    h.show(`${intro("Household Hub", "Family Circle", "See today's weather for everyone in your family, who has the clearest day, non-romantic family bond readings, and your best family days together.")}
      <div class="card mb-16">
        <div class="card-kicker">Family Roster (${roster.length}/8)</div>
        <div style="display:flex;gap:8px;flex-wrap:wrap;margin:8px 0 12px 0;">
          ${roster.map((m, i) => `<span class="pill blue">${h.esc(m.role)}: ${h.esc(m.profile.name)} <button type="button" data-fdel="${i}" style="border:none;background:none;cursor:pointer;font-weight:800;margin-left:4px;">&times;</button></span>`).join("")}
        </div>
        <div class="ctrl-row">
          <div><label>Role</label><select id="fm-role"><option>Mom</option><option>Dad</option><option>Sibling</option><option>Partner</option><option>Child</option><option>Grandparent</option><option>Self</option><option>Other</option></select></div>
          <div><label>Add from saved profiles</label><select id="fm-saved">${h.opts(people, people[0].id)}</select></div>
          <div style="display:flex;align-items:flex-end;gap:6px;flex-wrap:wrap;">
            <button class="btn sm blue" id="fm-add-saved">+ Add Saved</button>
            <button class="btn sm" id="fm-toggle-new">+ New Family Member</button>
          </div>
        </div>
        <div id="fm-new-box" class="new-person" style="display:${FAM.showNew ? "block" : "none"};">
          <div class="ctrl-row" style="margin-bottom:8px;">
            <div><label>Name</label><input id="fm-nw-name" placeholder="e.g. Sunita"></div>
            <div><label>Birth date</label><input id="fm-nw-date" type="date"></div>
            <div><label>Birth time</label><input id="fm-nw-time" type="time" value="12:00"></div>
            <div><label>Gender</label><select id="fm-nw-gender"><option value="female">Female</option><option value="male">Male</option><option value="other">Other</option></select></div>
          </div>
          <label>Birth city (type to search or Lookup Web)</label>
          <div style="display:flex;gap:6px;"><input id="fm-nw-city" placeholder="e.g. Narnaul, Delhi, Mumbai..."><button type="button" class="btn sm blue" id="fm-nw-web">Lookup Web</button></div>
          <div id="fm-nw-res" class="city-results"></div>
          <div id="fm-nw-picked" class="sub" style="margin-top:4px;">${FAM.newCity ? h.esc(FAM.newCity.name) : "No city selected yet."}</div>
          <button type="button" class="btn sm green" id="fm-nw-save" style="margin-top:8px;">Add Member to Family</button>
        </div>
      </div>
      <div id="fm-out"><div class="card"><p class="sub">Reading today's weather for your family...</p></div></div>`);

    document.querySelectorAll("[data-fdel]").forEach((b) => {
      b.onclick = () => { roster.splice(Number(b.dataset.fdel), 1); saveFamilyLocal(roster); renderFamily(); };
    });
    document.getElementById("fm-add-saved").onclick = () => {
      if (roster.length >= 8) return;
      const pid = document.getElementById("fm-saved").value;
      const role = document.getElementById("fm-role").value;
      roster.push({ id: `${pid}-${Date.now()}`, role, profile: profOf(people, pid) });
      saveFamilyLocal(roster);
      renderFamily();
    };
    document.getElementById("fm-toggle-new").onclick = () => {
      FAM.showNew = !FAM.showNew;
      document.getElementById("fm-new-box").style.display = FAM.showNew ? "block" : "none";
    };
    const pickFamCity = (lat, lon, tz, name) => {
      FAM.newCity = { lat, lon, tz, name };
      document.getElementById("fm-nw-city").value = name;
      document.getElementById("fm-nw-picked").textContent = `${name} (UTC${tz >= 0 ? "+" : ""}${tz})`;
      document.getElementById("fm-nw-res").classList.remove("open");
    };
    document.getElementById("fm-nw-city").oninput = (e) => {
      const box = document.getElementById("fm-nw-res");
      const term = (e.target.value || "").trim().toLowerCase();
      if (!term) { box.classList.remove("open"); return; }
      const hits = (window.VIDYUT_CITIES || []).filter((c) => c.name.toLowerCase().includes(term)).slice(0, 8);
      box.innerHTML = hits.length
        ? hits.map((c) => `<div class="city-item" data-lat="${c.lat}" data-lon="${c.lon}" data-tz="${c.tz}" data-name="${h.esc(c.name)}"><strong>${h.esc(c.name)}</strong><span class="mono sub">UTC${c.tz >= 0 ? "+" : ""}${c.tz}</span></div>`).join("")
        : `<div class="city-item"><span class="sub">No local match — click "Lookup Web".</span></div>`;
      box.classList.add("open");
      box.querySelectorAll(".city-item[data-lat]").forEach((el) => {
        el.onclick = () => pickFamCity(Number(el.dataset.lat), Number(el.dataset.lon), Number(el.dataset.tz), el.dataset.name);
      });
    };
    document.getElementById("fm-nw-web").onclick = async () => {
      const q = document.getElementById("fm-nw-city").value.trim();
      const box = document.getElementById("fm-nw-res");
      if (!q) return;
      box.innerHTML = `<div class="city-item"><span class="sub">Searching OpenStreetMap...</span></div>`;
      box.classList.add("open");
      try {
        const items = await fetch(`https://nominatim.openstreetmap.org/search?format=json&limit=5&q=${encodeURIComponent(q)}`).then((r) => r.json());
        box.innerHTML = items.length ? items.map((it) => {
          const lat = Number(it.lat), lon = Number(it.lon), tz = Math.round(lon / 15 * 2) / 2;
          const label = (it.display_name || q).split(",").slice(0, 3).join(", ");
          return `<div class="city-item" data-lat="${lat.toFixed(4)}" data-lon="${lon.toFixed(4)}" data-tz="${tz}" data-name="${h.esc(label)}"><span>${h.esc(label)}</span><span class="mono sub">~UTC${tz >= 0 ? "+" : ""}${tz}</span></div>`;
        }).join("") : `<div class="city-item"><span class="sub">No matches found.</span></div>`;
        box.querySelectorAll(".city-item[data-lat]").forEach((el) => {
          el.onclick = () => pickFamCity(Number(el.dataset.lat), Number(el.dataset.lon), Number(el.dataset.tz), el.dataset.name);
        });
      } catch { box.innerHTML = `<div class="city-item"><span class="sub">Lookup unavailable.</span></div>`; }
    };
    document.getElementById("fm-nw-save").onclick = () => {
      if (roster.length >= 8) return;
      const name = document.getElementById("fm-nw-name").value.trim();
      const dt = document.getElementById("fm-nw-date").value;
      const tm = document.getElementById("fm-nw-time").value || "12:00";
      if (!name || !dt || !FAM.newCity) { document.getElementById("fm-nw-picked").textContent = "Enter name, birth date, and pick a city."; return; }
      const [y, m, d] = dt.split("-").map(Number);
      const [hh, mm] = tm.split(":").map(Number);
      const role = document.getElementById("fm-role").value;
      roster.push({ id: `fam-${Date.now()}`, role, profile: { name, year: y, month: m, day: d, hour: hh || 0, minute: mm || 0, second: 0, tz: FAM.newCity.tz, lat: FAM.newCity.lat, lon: FAM.newCity.lon, gender: document.getElementById("fm-nw-gender").value, place: FAM.newCity.name } });
      saveFamilyLocal(roster);
      FAM.showNew = false;
      renderFamily();
    };

    const out = document.getElementById("fm-out");
    try {
      const F = (await h.post("/api/family", { members: roster, date: st.refDate || h.today() })).family;
      const hw = F.household;
      out.innerHTML = `
        <div class="hero-banner mb-16"><div>
          <div class="card-kicker">Today's Household Weather · ${h.esc(F.date)}</div>
          <h1 style="font-size:28px">${h.esc(hw.vibe)}</h1>
          <p class="sub">${h.esc(hw.tip)}</p></div>
          <div style="text-align:center"><div class="big-num" style="color:${h.barColor(hw.score)}">${hw.score}</div><div class="sub">family average</div></div></div>
        <div class="family-grid mb-16">${F.members.map((m) => `<div class="card">
          <div style="display:flex;justify-content:space-between;align-items:center;"><span class="card-kicker">${h.esc(m.role)}</span><span class="pill ${m.score >= 74 ? "green" : m.score >= 54 ? "yellow" : "red"}">${m.score}/100</span></div>
          <h3 style="margin:4px 0">${h.esc(m.name)}</h3>
          <p class="sub" style="font-size:13px">${h.esc(m.headline)} · Best: <b>${h.esc(m.best_area)}</b></p>
          <p class="sub" style="font-size:12px;margin-top:4px">Best hour: <span class="mono">${h.esc(m.best_time)}</span></p>
        </div>`).join("")}</div>
        ${F.bonds.length ? `<div class="card mb-16"><div class="card-kicker">Family Bonds</div>
          ${F.bonds.map((b) => `<div style="padding:8px 0;border-bottom:1.5px dashed var(--dot);">
            <div style="display:flex;justify-content:space-between;"><b>${h.esc(b.a_name)} (${h.esc(b.a_role)}) &amp; ${h.esc(b.b_name)} (${h.esc(b.b_role)})</b><span class="pill ${b.overall >= 72 ? "green" : "blue"}">${b.overall}% · ${h.esc(b.headline)}</span></div>
            <p class="sub" style="font-size:13px;margin-top:3px">${h.esc(b.summary)}</p>
          </div>`).join("")}</div>` : ""}
        <div class="grid-2">
          <div class="card blue"><div class="card-kicker">Best Family Days Together (Next 21 Days)</div>
            <ul style="margin-left:18px;font-size:13.5px">${F.best_family_days.map((d) => `<li><b>${h.esc(d.date)}</b> (${h.esc(d.weekday)}) — avg ${d.household_score}/100 · best ${h.esc(d.best_window)}</li>`).join("")}</ul></div>
          <div class="card"><div class="card-kicker">Shared Family Patterns</div>
            <p class="sub" style="font-size:13.5px">${h.esc(F.shared_patterns.note)}</p></div>
        </div>`;
    } catch (e) { out.innerHTML = `<div class="card red"><p>${h.esc(e.message)}</p></div>`; }
  }

  // ------------------------------------------------------------ 3. DECISION HELPER
  const DEC = { tab: "should", qtype: "launch" };
  const Q_TYPES = [
    ["launch", "Launch Project / Business"],
    ["job_switch", "Switch Job / Role"],
    ["big_purchase", "Make a Big Purchase"],
    ["difficult_talk", "Have a Difficult Conversation"],
    ["travel", "Start a Trip / Travel"],
    ["relationship_move", "Relationship Step / Proposal"],
    ["invest", "Financial Commitment / Invest"],
    ["study_exam", "Exam / Important Application"],
  ];

  async function renderDecision() {
    const h = G();
    const st = VidyutApp.getState();
    const people = h.listPeople();
    const pid = st.activeId || "sample";
    const refDate = st.refDate || h.today();

    h.show(`${intro("Action & Timing", "Decision Helper", "Get a clear Green / Yellow / Red verdict on whether to act today, or compare two candidate dates side-by-side.")}
      <div class="seg-tabs mb-16" id="dc-tabs">
        <button type="button" class="seg-tab ${DEC.tab === "should" ? "active" : ""}" data-tab="should">Should I Do This Now?</button>
        <button type="button" class="seg-tab ${DEC.tab === "compare" ? "active" : ""}" data-tab="compare">Compare Two Dates</button>
      </div>
      <div id="dc-body"></div>`);
    document.querySelectorAll("#dc-tabs .seg-tab").forEach((b) => { b.onclick = () => { DEC.tab = b.dataset.tab; renderDecision(); }; });

    const body = document.getElementById("dc-body");
    if (DEC.tab === "should") {
      body.innerHTML = `<div class="card mb-16"><div class="ctrl-row">
        <div><label>What are you deciding?</label><select id="dc-type">${Q_TYPES.map(([v, l]) => `<option value="${v}" ${DEC.qtype === v ? "selected" : ""}>${h.esc(l)}</option>`).join("")}</select></div>
        <div><label>Optional note</label><input id="dc-note" placeholder="e.g. Sign apartment lease"></div>
        <div style="display:flex;align-items:flex-end;"><button class="btn blue" id="dc-go">Check Verdict</button></div>
      </div></div><div id="dc-out"></div>`;
      const run = async () => {
        DEC.qtype = document.getElementById("dc-type").value;
        const out = document.getElementById("dc-out");
        out.innerHTML = `<div class="card"><p class="sub">Checking today's sky & next 21 days...</p></div>`;
        try {
          const D = (await h.post("/api/decision", { profile: profOf(people, pid), question_type: DEC.qtype, custom_question: document.getElementById("dc-note").value, date: refDate })).decision;
          const cls = D.verdict === "GREEN" ? "green" : D.verdict === "YELLOW" ? "yellow" : "red";
          out.innerHTML = `<div class="verdict-banner ${cls} mb-16">
              <div><div class="card-kicker">${h.esc(D.date)} · ${h.esc(D.question_label)}</div>
              <h1 style="font-size:28px">${h.esc(D.verdict)}: ${h.esc(D.verdict_title)}</h1>
              <p class="sub">${h.esc(D.summary)}</p></div>
              <div style="text-align:center"><div class="big-num">${D.score}</div><div class="sub">out of 100</div></div></div>
            <div class="grid-2 mb-16">
              <div class="card"><div class="card-kicker">Why</div><ul style="margin-left:18px;font-size:13.5px">${D.reasons.map((r) => `<li>${h.esc(r)}</li>`).join("")}</ul>
                <p class="sub" style="margin-top:8px"><b>Best hour today:</b> ${h.esc(D.best_window_today)} · <b>Avoid:</b> ${h.esc(D.avoid_window_today)}</p></div>
              <div class="card green"><div class="card-kicker">Next Green Windows</div>
                <ul style="margin-left:18px;font-size:13.5px">${D.next_green_windows.map((g) => `<li><b>${h.esc(g.date)}</b> (${h.esc(g.weekday)}) — ${g.score}/100 · ${h.esc(g.best_hour)}</li>`).join("") || "<li>No 70+ day in the next 21 days — use best daily hour.</li>"}</ul></div>
            </div>`;
        } catch (e) { out.innerHTML = `<div class="card red"><p>${h.esc(e.message)}</p></div>`; }
      };
      document.getElementById("dc-go").onclick = run;
      run();
    } else {
      const d2 = new Date(); d2.setDate(d2.getDate() + 4);
      const d2s = `${d2.getFullYear()}-${h.pad(d2.getMonth() + 1)}-${h.pad(d2.getDate())}`;
      body.innerHTML = `<div class="card mb-16"><div class="ctrl-row">
        <div><label>Date A</label><input id="cm-a" type="date" value="${h.esc(refDate)}"></div>
        <div><label>Date B</label><input id="cm-b" type="date" value="${h.esc(d2s)}"></div>
        <div><label>Purpose</label><select id="cm-p">${[["overall", "Overall"], ["career", "Career"], ["money", "Money"], ["love", "Love"], ["travel", "Travel"], ["study", "Study"]].map(([v, l]) => `<option value="${v}">${l}</option>`).join("")}</select></div>
        <div style="display:flex;align-items:flex-end;"><button class="btn blue" id="cm-go">Compare Dates</button></div>
      </div></div><div id="cm-out"></div>`;
      document.getElementById("cm-go").onclick = async () => {
        const out = document.getElementById("cm-out");
        try {
          const C = (await h.post("/api/compare-dates", { profile: profOf(people, pid), date_a: document.getElementById("cm-a").value, date_b: document.getElementById("cm-b").value, purpose: document.getElementById("cm-p").value })).compare;
          out.innerHTML = `<div class="card green mb-16"><div class="card-kicker">Winner</div><h2>${h.esc(C.headline)}</h2>
            <ul style="margin:6px 0 0 18px;font-size:13.5px">${C.reasons.map((r) => `<li>${h.esc(r)}</li>`).join("")}</ul></div>
            <div class="compare-grid">${[C.a, C.b].map((x, idx) => `<div class="card ${(idx === 0 && C.winner === "A") || (idx === 1 && C.winner === "B") ? "blue" : ""}">
              <div class="card-kicker">Option ${idx === 0 ? "A" : "B"} · ${h.esc(x.weekday)}</div>
              <h2>${h.esc(x.date)} — ${x.purpose_score}/100</h2>
              <p class="sub">Best hour: ${h.esc(x.best_hour)}<br>Avoid: ${h.esc(x.avoid_hour)}<br>Climate: ${h.esc(x.day_officer)} (${h.esc(x.tithi)})</p>
            </div>`).join("")}</div>`;
        } catch (e) { out.innerHTML = `<div class="card red"><p>${h.esc(e.message)}</p></div>`; }
      };
    }
  }

  // ------------------------------------------------------------ 4. MY ACCURACY LOG (CHECK-IN)
  function loadCheckins(pid) { return (loadJson(CHECKIN_KEY, {})[pid]) || []; }
  function saveCheckin(pid, item) {
    const all = loadJson(CHECKIN_KEY, {});
    const arr = (all[pid] || []).filter((x) => x.date !== item.date);
    arr.push(item);
    all[pid] = arr.slice(-90);
    saveJson(CHECKIN_KEY, all);
  }

  async function renderCheckin() {
    const h = G();
    const st = VidyutApp.getState();
    const people = h.listPeople();
    const pid = st.activeId || "sample";
    const items = loadCheckins(pid);

    h.show(`${intro("Self-Calibrating Trust", "My Accuracy Log", "Tap how your day actually felt. Vidyut compares your real life against its predictions and shows which astrology system tracks you best.")}
      <div class="card mb-16"><div class="ctrl-row">
        <div><label>Date</label><input id="ck-dt" type="date" value="${h.esc(st.refDate || h.today())}"></div>
        <div><label>How did it feel?</label><select id="ck-felt"><option value="great">Felt Great</option><option value="normal">Normal</option><option value="rough">Rough / Heavy</option></select></div>
        <div><label>Optional note</label><input id="ck-note" placeholder="e.g. Good meeting"></div>
        <div style="display:flex;align-items:flex-end;"><button class="btn blue" id="ck-save">Save Check-In</button></div>
      </div></div><div id="ck-out"></div>`);

    document.getElementById("ck-save").onclick = () => {
      saveCheckin(pid, { date: document.getElementById("ck-dt").value, felt: document.getElementById("ck-felt").value, note: document.getElementById("ck-note").value });
      renderCheckin();
    };

    const out = document.getElementById("ck-out");
    if (!items.length) {
      out.innerHTML = `<div class="card"><p class="sub">No check-ins yet. Log your first day above or from <b>Luck of the Day</b>!</p></div>`;
      return;
    }
    try {
      const S = (await h.post("/api/checkins/stats", { profile: profOf(people, pid), checkins: items })).stats;
      out.innerHTML = `<div class="hero-banner mb-16"><div>
          <div class="card-kicker">Your Personal Hit Rate</div>
          <h1 style="font-size:28px">${S.overall_hit_rate}% across ${S.total} days</h1>
          <p class="sub">Best system for your chart: <b>${h.esc(S.best_system)}</b></p></div>
          <div style="text-align:center"><div class="big-num" style="color:var(--green)">${S.overall_hit_rate}%</div><div class="sub">real-life match</div></div></div>
        <div class="card mb-16"><div class="card-kicker">Accuracy by System</div>${S.per_system.map((x) => h.bar(`${x.name} (${x.samples})`, x.hit_rate)).join("")}</div>
        <div class="card"><div class="card-kicker">Recent Check-Ins</div><div class="table-wrap"><table class="data-table"><tr><th>Date</th><th>You felt</th><th>Vidyut score</th><th>Match</th></tr>
          ${S.history.map((r) => `<tr><td class="mono">${h.esc(r.date)}</td><td>${h.esc(r.felt)}</td><td class="mono">${r.predicted_score}/100</td><td><span class="pill ${r.match === "hit" ? "green" : r.match === "partial" ? "yellow" : "red"}">${h.esc(r.match)}</span></td></tr>`).join("")}</table></div></div>`;
    } catch (e) { out.innerHTML = `<div class="card red"><p>${h.esc(e.message)}</p></div>`; }
  }

  // ------------------------------------------------------------ 5. LUCK ENHANCER & SELF-WIRING ROUTER
  function enhanceLuck(out, L, who) {
    const h = G();
    const st = VidyutApp.getState();
    const pid = st.activeId || "sample";

    const bar = document.createElement("div");
    bar.className = "card checkin-bar mb-16";
    bar.innerHTML = `<div style="display:flex;justify-content:space-between;align-items:center;gap:10px;flex-wrap:wrap;">
      <div><div class="card-kicker">1-Tap Accuracy Check-In</div><b>How did ${h.esc(L.date)} actually feel?</b></div>
      <div style="display:flex;gap:6px;flex-wrap:wrap;">
        <button class="btn sm green" data-lk-felt="great">Felt Great</button>
        <button class="btn sm yellow" data-lk-felt="normal">Normal</button>
        <button class="btn sm red" data-lk-felt="rough">Rough</button>
        <button class="btn sm" onclick="VidyutApp.go('proof')">Prove It (Test Past)</button>
      </div></div><div id="lk-ck-msg" class="sub" style="margin-top:6px;"></div>`;
    out.insertBefore(bar, out.firstChild);

    bar.querySelectorAll("[data-lk-felt]").forEach((b) => {
      b.onclick = () => {
        saveCheckin(pid, { date: L.date, felt: b.dataset.lkFelt, note: "" });
        document.getElementById("lk-ck-msg").innerHTML = `Saved! <a href="#/checkin" onclick="VidyutApp.go('checkin');return false;">View My Accuracy Log &rarr;</a>`;
      };
    });

    const radar = document.createElement("div");
    radar.className = "card mb-16";
    radar.innerHTML = `<div class="card-kicker">What's Shifting Next?</div><p class="sub">Scanning upcoming milestones...</p>`;
    out.insertBefore(radar, bar.nextSibling);

    h.post("/api/radar", { profile: who.profile || PROF_SAMPLE, date: L.date }).then((j) => {
      const sh = (j.radar && j.radar.shifts) || [];
      radar.innerHTML = `<div class="card-kicker">What's Shifting Next?</div>
        <div class="radar-grid">${sh.map((s) => `<div class="radar-item"><span class="pill ${h.esc(s.tone)}">in ${s.days_away}d</span>
          <b style="display:block;margin-top:4px">${h.esc(s.title)}</b><span class="sub" style="font-size:12px">${h.esc(s.detail)}</span></div>`).join("")}</div>`;
    }).catch(() => { radar.remove(); });
  }

  const TRUST_ROUTES = { proof: renderProof, family: renderFamily, decision: renderDecision, checkin: renderCheckin };
  Object.entries(TRUST_ROUTES).forEach(([k, fn]) => VidyutApp.registerRoute(k, fn));

  const origGo = VidyutApp.go;
  VidyutApp.go = function (route) {
    if (TRUST_ROUTES[route]) {
      const st = VidyutApp.getState();
      st.route = route;
      const keepQ = (window.location.hash || "").startsWith(`#/${route}?`);
      if (!keepQ && window.location.hash !== `#/${route}`) history.replaceState(null, "", `#/${route}`);
      document.querySelectorAll(".nav-btn").forEach((b) => b.classList.toggle("active", b.getAttribute("data-route") === route));
      const sb = document.getElementById("sidebar");
      if (sb) sb.classList.remove("mobile-open");
      if (st.chart && st.horizons) TRUST_ROUTES[route]();
      window.scrollTo({ top: 0, behavior: "smooth" });
      return;
    }
    return origGo(route);
  };

  const initR = (window.location.hash || "").replace(/^#\/?/, "").split("?")[0];
  if (TRUST_ROUTES[initR]) {
    VidyutApp.getState().route = initR;
    document.querySelectorAll(".nav-btn").forEach((b) => b.classList.toggle("active", b.getAttribute("data-route") === initR));
  }
  window.addEventListener("hashchange", () => {
    const r = (window.location.hash || "").replace(/^#\/?/, "").split("?")[0];
    if (TRUST_ROUTES[r]) VidyutApp.go(r);
  });

  if (window.VidyutGuide2 && VidyutGuide2.afterLuck) {
    const origAfterLuck = VidyutGuide2.afterLuck;
    VidyutGuide2.afterLuck = function (out, L, who, st) {
      enhanceLuck(out, L, who);
      return origAfterLuck(out, L, who, st);
    };
  }

  window.VidyutTrust = { enhanceLuck };
})();
