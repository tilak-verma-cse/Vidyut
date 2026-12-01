// Vidyut Plain-Speak Layer: Luck of the Day, Compatibility, Start-Here Guide,
// per-page "What am I looking at?" help and hover meanings for every Vidyut term.
(function () {
  const CFG = window.VIDYUT_CONFIG || {};
  const api = (p) => (CFG.API_BASE || "").replace(/\/$/, "") + p;
  const esc = (s) => String(s ?? "").replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
  const pad = (n) => String(n).padStart(2, "0");
  const today = () => { const d = new Date(); return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`; };

  // ---------------------------------------------------------------- Glossary
  // [Vidyut term, real traditional name, plain meaning]
  const GLOSSARY = [
    ["Vidyut Charge", "Our blended daily score", "A 0-100 number for how smoothly today flows for you. Higher = easier day."],
    ["Peak Charge", "Score 74+", "A high-energy, favourable day. Good for important moves."],
    ["Steady Current", "Score 54-73", "A normal day. Neither special nor difficult."],
    ["Recharge Mode", "Score under 54", "A low-energy day. Rest, finish small things, avoid big gambles."],
    ["Rising Anchor", "Lagna / Ascendant", "The zodiac sign rising on the horizon at your birth. How you come across to others."],
    ["Core Mind", "Moon sign (Rashi)", "Your emotional nature and instincts. Most Indian predictions start from this."],
    ["Element Core", "BaZi Day Master", "Your core self in Chinese astrology, shown as one of five elements (Wood, Fire, Earth, Metal, Water)."],
    ["Operating Style", "Human Design Type", "How you work best: initiate, respond, guide or reflect."],
    ["Apex Spark", "Abhijit Muhurta", "A roughly 48-minute window around midday that tradition treats as the most auspicious slot of the day."],
    ["Static Drift", "Rahu Kalam", "A roughly 90-minute slot each day that tradition says to avoid for starting important things or signing deals."],
    ["Routine Flow", "Gulika Kalam", "A slot suited to repeating, routine work rather than new beginnings."],
    ["Slow Check", "Yamaganda", "A slot good for reviewing and double-checking, not launching."],
    ["Dawn Focus", "Brahma Muhurta", "The calm pre-sunrise window. Best for study, planning and quiet thinking."],
    ["Hourly Currents", "Hora (planetary hours)", "The day is split into 12 daytime slots, each ruled by a planet. Each planet colours what the hour is good for."],
    ["Star Beat", "Tarabala", "How friendly today's Moon-star is toward your birth-star. Friendly = smooth, unfriendly = friction."],
    ["Mind Sync", "Chandrabala", "Whether today's Moon sits in a supportive position counted from your own Moon."],
    ["Zone Battery", "Sarvashtakavarga points", "How well-charged the sky zone the Moon is in is for you. Over 30 is strong, under 25 is weak."],
    ["Element Fit", "BaZi day-pillar interaction", "Whether today's Chinese element supports or pressures your own."],
    ["Day Climate", "Chinese 12 Day Officers", "The 'type' of day in the Chinese calendar: some are for building, some for clearing out, some for resting."],
    ["Orbit Pulses", "Transits", "Where the slow-moving planets are right now compared to your chart."],
    ["Life Chapters", "Vimshottari Dasha", "Your life is divided into long chapters ruled by planets. Each chapter has its own themes. The 'Major Arc' is the big chapter and 'Sub-Arc' the smaller one inside it."],
    ["Alt Chapter Clock", "Ashtottari Dasha", "A second, alternative chapter system that is cross-checked with the main one."],
    ["Precision Triggers", "KP (Krishnamurti Paddhati) sub-lords", "A fine-grained Indian method used to time specific events precisely."],
    ["10-Year Winds", "BaZi Da Yun (Luck Pillars)", "Chinese 10-year periods of your life, each with its own flavour and elements."],
    ["Momentum Tides", "Zodiacal Releasing", "A Greek method that shows which area of life is in focus and when it changes."],
    ["Annual Orbit Shift", "Lal Kitab Varshaphal", "A yearly rearrangement of planets from the Lal Kitab tradition, showing what moves this year."],
    ["Annual Solar Reset", "Solar Return", "The exact moment each year when the Sun returns to its birth position. A new yearly chart starts here."],
    ["Year Anchor", "Varsha Lagna", "The rising sign of your yearly chart. Colours the whole year."],
    ["Focus Zone", "Muntha", "The area of life that gets extra spotlight this year."],
    ["Annual Spotlight", "Annual Profection", "A Greek technique: each year of age lights up one sector of your chart. That sector's themes dominate the year."],
    ["Flow Point", "Lot of Fortune", "A sensitive point in your chart linked to body, circumstances and material luck."],
    ["Drive Point", "Lot of Spirit", "A sensitive point linked to purpose, intention and career drive."],
    ["Circuit Map", "Human Design Bodygraph", "A diagram of nine energy hubs. Coloured hubs are consistent in you; white ones are open and take in others' energy."],
    ["Decision Compass", "Human Design Authority", "The most reliable way for you personally to decide things (gut, emotions, talking it out, etc.)."],
    ["Sky Sector Grid", "Kundali / birth chart", "The classic chart of 12 boxes (S1-S12 = the 12 houses). Each box is an area of life."],
    ["S1-S12", "Houses / Bhavas", "S1 = self, S2 = money, S3 = effort, S4 = home, S5 = creativity, S6 = work and health, S7 = partner, S8 = change, S9 = luck, S10 = career, S11 = gains, S12 = rest and loss."],
    ["Core Sky (D1)", "Rashi chart (D1)", "Your main birth chart."],
    ["Deep Layer (D9)", "Navamsha chart (D9)", "A detail chart about inner strength, marriage and the 'real' quality of planets."],
    ["Soul Compass", "Jaimini Karakas", "A Jaimini method that shows your soul-driver, career planet, public image and partner point."],
    ["Elemental Trio Links", "Bhrigu Nandi Nadi Trikonas", "Groups of planets that link and work together in your chart."],
    ["Birth-Day Tune", "Javanese Weton", "A Javanese system based on your day of the week and a 5-day market cycle."],
    ["Harmony Number", "Tibetan Mewa", "A number 1-9 from the Tibetan system based on your birth year."],
    ["Power Compass", "Kua number (Feng Shui)", "A number that tells which directions are favourable for you to sit, sleep or work facing."],
    ["Balancing Elements", "BaZi Useful Gods (Yong Shen)", "The elements that bring you balance when present in your surroundings."],
    ["Signal Blend Highlights", "Cross-system synthesis", "Themes where several different systems agree. More agreement = more weight."],
    ["Epoch Scanner", "Time machine", "Check what any date between 1800 and 2200 looked like for you."],
    ["Pulse Windows", "Short-term timing", "Today, this week, this month, this year."],
  ];

  const SYSTEMS = [
    ["Vedic (Parashari) Astrology", "India", "Your main birth chart using the star-based (sidereal) zodiac: planets, 12 houses, 27 birth-stars (nakshatras), strengths and yogas. The backbone of Vidyut."],
    ["Panchanga (Hindu almanac)", "India", "The five limbs of the day: tithi, nakshatra, yoga, karana and weekday. Also gives auspicious windows like Abhijit and Rahu Kalam."],
    ["Vimshottari & Ashtottari Dasha", "India", "Planetary life chapters. Vimshottari is the main one, Ashtottari is a cross-check."],
    ["Ashtakavarga", "India", "Point system rating the strength of each zone of the sky for you. Powers 'Zone Battery'."],
    ["KP System", "India", "Krishnamurti Paddhati, a precise sub-lord method for timing events."],
    ["Jaimini Astrology", "India", "A separate Indian school using soul-significators (Karakas) and special points."],
    ["Bhrigu Nandi Nadi", "India", "A planet-linking approach that reads groups of connected planets."],
    ["Lal Kitab", "India / Punjab", "A folk-astrology tradition with a yearly planet shuffle."],
    ["BaZi (Four Pillars)", "China", "Your year, month, day and hour as Chinese stems and branches. Gives elements, 10-year luck periods, day officers and solar terms."],
    ["Hellenistic Astrology", "Ancient Greece", "Lots (Fortune, Spirit), annual profections and zodiacal releasing for yearly and long-term timing."],
    ["Western Tropical Astrology", "West", "The season-based zodiac with planets (including Uranus, Neptune, Pluto), aspects, lunations and eclipses."],
    ["Human Design", "Modern synthesis", "A body-graph built from planetary positions at birth and 88 days before: type, strategy, authority, channels."],
    ["Javanese Weton", "Indonesia", "Neptu value from the weekday plus the 5-day pasaran cycle."],
    ["Tibetan Mewa", "Tibet", "Nine 'Mewa' numbers cycling by birth year."],
    ["Kua / Feng Shui", "Vietnam / China", "Favourable directions based on year and gender."],
    ["Guna Milan (Ashtakoota)", "India", "The 36-point Vedic compatibility test, used by the new Compatibility page together with BaZi, Western and Kua checks."],
  ];

  const PAGE_HELP = {
    overview: ["Your home screen",
      "The big gauge is today's <b>Vidyut Charge</b> (0-100). Higher means a smoother day for you personally. The four cards below show <b>today</b>, <b>this week</b>, your current <b>life chapter</b> and <b>this year</b>. 'Signal Blend Highlights' are 5 life themes where different astrology systems agree.",
      ["Charge 74+ = go for it", "54-73 = normal day", "Under 54 = take it easy", "Tap any card to open its full page"]],
    today: ["Today in detail",
      "This page breaks today's score into reasons. The table lists good and avoid time slots. The bars show what pushed your score up (green) or down (red).",
      ["Green bar = helping you", "Red bar = pulling against you", "Apex Spark = best slot, Static Drift = avoid slot", "Hourly Currents = which planet rules each hour"]],
    planner: ["This week and this month",
      "The wave shows your score for the next 7 days. Click any day to inspect it. The calendar colours every day of the month: green = good, yellow = average, red = low. Click a date to jump to that day.",
      ["Pick your big-meeting days on green dates", "Moon Peaks = new and full Moon dates", "Eclipse windows are times to stay calm and avoid starting things"]],
    yearly: ["This year",
      "A year-level view. The curve shows how your energy is likely to rise and fall through the 12 months. The cards below explain the year's focus area, the Chinese element of the year and slow-moving planets.",
      ["Use the arrows to see other years", "Focus Zone = the life area in the spotlight", "Slow Orbit Shifts = Saturn and Jupiter, the big long-term movers"]],
    charts: ["Your birth blueprints",
      "These are the detailed maps behind everything else. Most people can skip straight to 'Battery & Compass'. If you want to explore, click any box in the Sky Sector Grid to see the planets in that life area.",
      ["S1-S12 = the 12 life areas", "Circuit Map = how you make decisions", "4-Pillar Elements = your Chinese element mix", "Hover underlined words for meanings, or open Learn & Glossary"]],
    timelines: ["Your life chapters",
      "Long-range timing. Life Chapters show which planet's era you are in now (marked ACTIVE NOW). 10-Year Winds are the Chinese equivalent. Momentum Tides show which life area is in focus.",
      ["ACTIVE NOW = the chapter you are in", "Click a sub-arc's Epoch Scanner button to see that date"]],
    "time-machine": ["Check any date",
      "Pick any date from 1800 to 2200, past or future, to see which chapter, element and orbit shifts applied. Great for understanding why a past year felt the way it did.",
      ["Use the preset buttons for quick ages", "'Tight alignments' = strong planet links on that date"]],
    "ai-guide": ["Ask in your own words",
      "Type any question about your day, year, career, money or relationships. The assistant answers using your real calculated chart. Start with 'Pulse Summary'.",
      ["Vidyut Core Engine = instant answers", "Browser LLM = free AI running on your device"]],
  };

  // ---------------------------------------------------------------- Styles
  const css = document.createElement("style");
  css.textContent = `
    .help-box{border:2px dashed var(--border);border-radius:14px;background:var(--pastel-blue,#E8F0FE);padding:10px 14px;margin-bottom:16px;font-size:13.5px}
    .help-box summary{cursor:pointer;font-weight:800;list-style:none}
    .help-box summary::before{content:"\\1F4A1  ";}
    .help-box ul{margin:8px 0 0 18px;font-size:13px}
    abbr.gl{text-decoration:underline dotted;cursor:help;text-underline-offset:3px}
    .stars{font-size:28px;letter-spacing:3px;color:var(--yellow)}
    .big-num{font-family:Fredoka,sans-serif;font-size:64px;font-weight:700;line-height:1}
    .ctrl-row{display:flex;gap:12px;flex-wrap:wrap;align-items:flex-end;margin-bottom:16px}
    .ctrl-row > div{min-width:170px;flex:1}
    .ctrl-row select,.ctrl-row input{width:100%}
    .lucky-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:10px}
    .lucky-grid .heat-cell{text-align:center}
    .week-strip{display:grid;grid-template-columns:repeat(7,1fr);gap:6px}
    .week-strip div{border:2px solid var(--border);border-radius:10px;padding:6px;text-align:center;font-size:12px;background:var(--surface)}
    .week-strip b{display:block;font-size:17px}
    details.fold{margin-top:12px}
    details.fold summary{cursor:pointer;font-weight:800}
    .new-person{border:2px dashed var(--border);border-radius:12px;padding:10px 12px;margin-bottom:14px;background:var(--surface)}
    .gl-table td:first-child{font-weight:800;white-space:nowrap}
  `;
  document.head.appendChild(css);

  // ---------------------------------------------------------------- Helpers
  async function post(path, body) {
    const r = await fetch(api(path), { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
    const j = await r.json();
    if (j.error) throw new Error(j.error);
    return j;
  }

  async function listPeople() {
    const out = [{ id: "sample", label: "Sample Person (2000-01-01, New Delhi)", profile: null }];
    let rows = [];
    let sess = null;
    try { sess = JSON.parse(localStorage.getItem("vidyut_supa_session_v1") || "null"); } catch {}
    if (sess && sess.access_token) {
      try {
        const r = await fetch(api("/api/me/profiles"), { headers: { Authorization: "Bearer " + sess.access_token } }).then((x) => x.json());
        rows = (r.profiles || []).map((row) => {
          const [y, m, d] = row.dob.split("-").map(Number);
          const [hh, mm, ss] = row.birth_time.split(":").map(Number);
          return { id: row.id, name: row.name, year: y, month: m, day: d, hour: hh, minute: mm, second: ss || 0, tz: row.tz, lat: row.lat, lon: row.lon, gender: row.gender, place: row.place };
        });
      } catch {}
    } else {
      try { rows = JSON.parse(localStorage.getItem("vidyut_guest_profiles_v1") || "[]"); } catch {}
    }
    rows.forEach((p) => {
      const { id, ...profile } = p;
      out.push({ id, label: `${p.name} (${p.year}-${pad(p.month)}-${pad(p.day)})`, profile });
    });
    return out;
  }

  const opts = (people, sel) => people.map((p) => `<option value="${esc(p.id)}" ${p.id === sel ? "selected" : ""}>${esc(p.label)}</option>`).join("");
  const barColor = (v) => (v >= 74 ? "var(--green)" : v >= 54 ? "var(--yellow)" : "var(--red)");
  const bar = (label, v, note) => `<div style="margin-bottom:10px">
      <div class="bar-row"><span style="width:170px;font-weight:700">${esc(label)}</span>
      <div class="bar-track"><div class="bar-fill" style="width:${v}%;background:${barColor(v)}"></div></div>
      <span class="mono" style="width:44px;text-align:right">${v}%</span></div>
      ${note ? `<div class="sub" style="margin:2px 0 0 0;font-size:12.5px">${esc(note)}</div>` : ""}</div>`;

  let busy = false;
  const root = () => document.getElementById("page-root");
  function setActive(route) {
    document.querySelectorAll(".nav-btn").forEach((b) => b.classList.toggle("active", b.getAttribute("data-route") === route));
    const sb = document.getElementById("sidebar"); if (sb) sb.classList.remove("mobile-open");
    try { history.replaceState(null, "", "#/" + route); } catch {}
  }
  function show(html) { busy = true; root().innerHTML = html; busy = false; window.scrollTo({ top: 0, behavior: "smooth" }); }

  // ---------------------------------------------------------------- Luck page
  const LUCK = { person: null, date: today(), cat: "overall" };
  async function renderLuck() {
    setActive("luck");
    const people = await listPeople();
    const cur = document.getElementById("profile-select");
    if (!LUCK.person || !people.some((p) => p.id === LUCK.person)) LUCK.person = cur && people.some((p) => p.id === cur.value) ? cur.value : "sample";
    const who = people.find((p) => p.id === LUCK.person);
    show(`<div class="card yellow mb-16"><div class="card-kicker">Plain-speak tool</div><h1>Luck of the Day</h1>
      <p class="sub">Pick who, which day and what you care about. You get a simple answer: how lucky the day is, the best time to act, and what to avoid.</p></div>
      <div class="card mb-16"><div class="ctrl-row">
        <div><label>Whose luck?</label><select id="lk-person">${opts(people, LUCK.person)}</select></div>
        <div><label>Which day?</label><input id="lk-date" type="date" value="${esc(LUCK.date)}"></div>
        <div><label>What do you care about?</label><select id="lk-cat">
          ${[["overall", "Overall"], ["love", "Love & relationships"], ["money", "Money"], ["career", "Career & work"], ["health", "Health & energy"], ["travel", "Travel"], ["study", "Study & learning"]].map(([v, l]) => `<option value="${v}" ${LUCK.cat === v ? "selected" : ""}>${l}</option>`).join("")}
        </select></div></div></div>
      <div id="lk-out"><div class="card"><p class="sub">Reading the sky for ${esc(who.label)}...</p></div></div>`);
    const out = document.getElementById("lk-out");
    const go = () => { LUCK.person = document.getElementById("lk-person").value; LUCK.date = document.getElementById("lk-date").value || today(); LUCK.cat = document.getElementById("lk-cat").value; renderLuck(); };
    ["lk-person", "lk-date", "lk-cat"].forEach((id) => document.getElementById(id).addEventListener("change", go));
    try {
      const j = await post("/api/luck", { profile: who.profile, date: LUCK.date, category: LUCK.cat });
      const L = j.luck;
      const stars = "\u2605".repeat(L.stars) + "\u2606".repeat(5 - L.stars);
      out.innerHTML = `
      <div class="hero-banner mb-16"><div>
        <div class="card-kicker">${esc(L.weekday)} ${esc(L.date)} \u00b7 ${esc(L.category_label)}</div>
        <h1 style="font-size:30px">${esc(L.headline)}</h1>
        <p class="sub" style="font-size:15px">${esc(L.advice)}</p>
        <div class="stars">${stars}</div></div>
        <div style="text-align:center"><div class="big-num" style="color:${barColor(L.score)}">${L.score}</div><div class="sub">luck score out of 100</div></div></div>
      <div class="grid-2 mb-16">
        <div class="card green"><div class="card-kicker">Best time to act</div><h2 style="font-size:20px">${esc(L.lucky.time)}</h2>
          <p class="sub">Use this slot for the thing that matters most to you (${esc(L.category_label.toLowerCase())}).</p></div>
        <div class="card red"><div class="card-kicker">Avoid starting things</div><h2 style="font-size:20px">${esc(L.lucky.avoid_time || "-")}</h2>
          <p class="sub">Fine for routine tasks. Not ideal for new beginnings, deals or big decisions.</p></div></div>
      <div class="card mb-16"><div class="card-kicker">Today's lucky extras</div><div class="lucky-grid">
        <div class="heat-cell heat-hi"><div class="sub">Colour</div><strong>${esc(L.lucky.color)}</strong></div>
        <div class="heat-cell heat-hi"><div class="sub">Number</div><strong>${L.lucky.number}</strong></div>
        <div class="heat-cell heat-hi"><div class="sub">Direction</div><strong>${esc(L.lucky.direction)}</strong></div>
        <div class="heat-cell"><div class="sub">Strongest area</div><strong>${esc(L.best_area)}</strong></div>
        <div class="heat-cell"><div class="sub">Be careful with</div><strong>${esc(L.worst_area)}</strong></div></div></div>
      <div class="grid-2 mb-16">
        <div class="card"><div class="card-kicker">Luck by area today</div>${L.areas.map((a) => bar(a.label, a.score)).join("")}</div>
        <div class="card"><div class="card-kicker">Why this score (in plain words)</div>
          <ul style="margin-left:18px;font-size:13.5px">${L.drivers.map((d) => `<li><b>${esc(d.label)}:</b> ${esc(d.text)} <span class="pill ${d.effect > 0 ? "green" : "red"}">${d.effect > 0 ? "+" : ""}${d.effect}</span></li>`).join("") || "<li>Balanced day with no strong push either way.</li>"}</ul></div></div>
      <div class="grid-2 mb-16">
        <div class="card green"><div class="card-kicker">Good things to do</div><ul style="margin-left:18px;font-size:13.5px">${L.do.map((x) => `<li>${esc(x)}</li>`).join("") || "<li>Keep to your normal plans.</li>"}</ul></div>
        <div class="card red"><div class="card-kicker">Watch out for</div><ul style="margin-left:18px;font-size:13.5px">${L.watch_out.map((x) => `<li>${esc(x)}</li>`).join("") || "<li>Nothing major today.</li>"}</ul></div></div>
      <div class="card mb-16"><div class="card-kicker">Next 7 days (${esc(L.category_label)})</div>
        <div class="week-strip">${L.week.map((d) => `<div style="border-color:${barColor(d.score)}">${esc(d.weekday.slice(0, 3))}<b>${d.score}</b>${esc(d.date.slice(5))}</div>`).join("")}</div></div>
      <p class="sub" style="font-size:12px">${esc(L.disclaimer)}</p>`;
      if (window.VidyutGuide2) VidyutGuide2.afterLuck(out, L, who, LUCK);
    } catch (e) {
      out.innerHTML = `<div class="card red"><p>${esc(e.message || "Could not load luck.")}</p></div>`;
    }
  }

  // ---------------------------------------------------------------- Match page
  const MATCH = { a: null, b: null, rel: "romantic", fresh: null };
  function cityOptions() {
    return `<option value="">Choose a city...</option>` + (window.VIDYUT_CITIES || []).map((c, i) => `<option value="${i}">${esc(c.name)}</option>`).join("");
  }
  function freshProfile() {
    const v = (id) => document.getElementById(id).value;
    const name = v("nw-name").trim(), date = v("nw-date"), time = v("nw-time") || "12:00", ci = v("nw-city");
    if (!name || !date || ci === "") throw new Error("Please fill in name, birth date and birth city for the new person.");
    const [y, m, d] = date.split("-").map(Number); const [hh, mm] = time.split(":").map(Number);
    const c = window.VIDYUT_CITIES[Number(ci)];
    return { name, year: y, month: m, day: d, hour: hh || 0, minute: mm || 0, second: 0, tz: c.tz, lat: c.lat, lon: c.lon, gender: v("nw-gender"), place: c.name };
  }
  async function renderMatch(result, err) {
    setActive("match");
    const people = await listPeople();
    const cur = document.getElementById("profile-select");
    if (!MATCH.a || !people.some((p) => p.id === MATCH.a)) MATCH.a = cur && people.some((p) => p.id === cur.value) ? cur.value : "sample";
    if (!MATCH.b) MATCH.b = (people.find((p) => p.id !== MATCH.a) || {}).id || "__new";
    const relOpts = [["romantic", "Romantic partner"], ["friend", "Friend"], ["business", "Business partner"], ["family", "Family member"]];
    show(`<div class="card yellow mb-16"><div class="card-kicker">Plain-speak tool</div><h1>Compatibility</h1>
      <p class="sub">Choose two people and the kind of relationship. You get a simple score and plain-English reasons, plus the technical tests behind it for anyone curious.</p></div>
      <div class="card mb-16"><div class="ctrl-row">
        <div><label>Person 1</label><select id="mt-a">${opts(people, MATCH.a)}</select></div>
        <div><label>Person 2</label><select id="mt-b">${opts(people, MATCH.b)}<option value="__new" ${MATCH.b === "__new" ? "selected" : ""}>+ Someone new (enter details)</option></select></div>
        <div><label>Relationship</label><select id="mt-rel">${relOpts.map(([v, l]) => `<option value="${v}" ${MATCH.rel === v ? "selected" : ""}>${l}</option>`).join("")}</select></div></div>
        <div id="nw-box" class="new-person" style="display:${MATCH.b === "__new" ? "block" : "none"}">
          <div class="ctrl-row" style="margin-bottom:0">
            <div><label>Name</label><input id="nw-name" placeholder="e.g. Aarav"></div>
            <div><label>Birth date</label><input id="nw-date" type="date"></div>
            <div><label>Birth time (24h, if unknown use 12:00)</label><input id="nw-time" type="time" value="12:00"></div>
            <div><label>Birth city</label><select id="nw-city">${cityOptions()}</select></div>
            <div><label>Gender</label><select id="nw-gender"><option value="male">Male</option><option value="female">Female</option><option value="other">Other</option></select></div></div></div>
        <button class="btn blue" id="mt-go">Check compatibility</button></div>
      <div id="mt-out">${err ? `<div class="card red"><p>${esc(err)}</p></div>` : ""}</div>`);
    const sync = () => { MATCH.a = document.getElementById("mt-a").value; MATCH.b = document.getElementById("mt-b").value; MATCH.rel = document.getElementById("mt-rel").value; };
    document.getElementById("mt-b").addEventListener("change", () => { sync(); document.getElementById("nw-box").style.display = MATCH.b === "__new" ? "block" : "none"; });
    document.getElementById("mt-go").addEventListener("click", async () => {
      sync();
      const out = document.getElementById("mt-out");
      try {
        const pa = people.find((p) => p.id === MATCH.a);
        const pb = MATCH.b === "__new" ? { id: "__new", label: "", profile: freshProfile() } : people.find((p) => p.id === MATCH.b);
        if (MATCH.a === MATCH.b && MATCH.b !== "__new") throw new Error("Please choose two different people.");
        out.innerHTML = `<div class="card"><p class="sub">Comparing the two charts...</p></div>`;
        const j = await post("/api/match", { profile_a: pa.profile || SAMPLE, profile_b: pb.profile || SAMPLE, relation: MATCH.rel });
        out.innerHTML = matchHtml(j.match);
        if (window.VidyutGuide2) VidyutGuide2.afterMatch(out, j.match);
      } catch (e) { out.innerHTML = `<div class="card red"><p>${esc(e.message)}</p></div>`; }
    });
  }
  const SAMPLE = { name: "Sample Person", year: 2000, month: 1, day: 1, hour: 12, minute: 0, second: 0, tz: 5.5, lat: 28.6139, lon: 77.209, gender: "male", place: "New Delhi, India" };

  function matchHtml(M) {
    const S = M.systems;
    return `
      <div class="hero-banner mb-16"><div>
        <div class="card-kicker">${esc(M.names[0])} &amp; ${esc(M.names[1])}</div>
        <h1 style="font-size:30px">${esc(M.headline)}</h1>
        <p class="sub" style="font-size:15px">${esc(M.summary)}</p></div>
        <div style="text-align:center"><div class="big-num" style="color:${barColor(M.overall)}">${M.overall}%</div><div class="sub">overall match</div></div></div>
      <div class="card mb-16"><div class="card-kicker">How you fit, area by area</div>${M.areas.map((a) => bar(a.label, a.score, a.note)).join("")}</div>
      <div class="grid-2 mb-16">
        <div class="card green"><div class="card-kicker">What to keep in mind</div><ul style="margin-left:18px;font-size:13.5px">${M.tips.map((t) => `<li>${esc(t)}</li>`).join("")}</ul></div>
        <div class="card ${M.flags.length ? "red" : ""}"><div class="card-kicker">Cautions</div><ul style="margin-left:18px;font-size:13.5px">${M.flags.map((t) => `<li>${esc(t)}</li>`).join("") || "<li>No traditional red flags found.</li>"}</ul></div></div>
      <details class="fold card mb-16"><summary>Show the technical tests behind this (optional)</summary>
        <p class="sub" style="margin-top:8px"><b>Guna Milan (Vedic 36-point test): ${S.ashtakoota.score} / 36.</b> Moon stars: ${esc(S.ashtakoota.moons[0])} and ${esc(S.ashtakoota.moons[1])}.</p>
        <table class="data-table"><tr><th>Test</th><th>What it checks</th><th>Score</th></tr>
        ${S.ashtakoota.table.map((r) => `<tr><td><b>${esc(r.name)}</b></td><td>${esc(r.meaning)}</td><td class="mono">${r.got} / ${r.max}</td></tr>`).join("")}</table>
        <p class="sub" style="margin-top:10px"><b>Chinese BaZi:</b> inner-self animals ${esc(S.bazi.day[2])} + ${esc(S.bazi.day[3])} (${esc(S.bazi.day[1])}); birth-year animals ${esc(S.bazi.year[2])} + ${esc(S.bazi.year[3])} (${esc(S.bazi.year[1])}); elements: ${esc(S.bazi.element[1])}.</p>
        <p class="sub"><b>Western:</b> Sun signs ${esc(S.western.names[0])} / ${esc(S.western.names[1])}, Moon signs ${esc(S.western.names[2])} / ${esc(S.western.names[3])}.</p>
        <p class="sub"><b>Kua (Feng Shui):</b> ${esc(S.kua.a)} with ${esc(S.kua.b)}.</p></details>
      <p class="sub" style="font-size:12px">${esc(M.disclaimer)}</p>`;
  }

  // ---------------------------------------------------------------- Learn page
  function renderLearn() {
    setActive("learn");
    show(`<div class="card yellow mb-16"><div class="card-kicker">Start here</div><h1>How to read Vidyut</h1>
      <p style="font-size:15px">Vidyut takes your birth date, time and place, calculates your sky with real astronomy software, and then reads that sky through <b>${SYSTEMS.length} traditional systems</b>. It then tells you what it means in plain words.</p></div>
      <div class="grid-3 mb-16">
        <div class="card blue"><h3>1. Add your birth details</h3><p class="sub">Use <b>+ New</b> at the top. Exact time matters: it changes your rising sign.</p></div>
        <div class="card green"><h3>2. Check Luck of the Day</h3><p class="sub">Pick a day and a focus (love, money, work). Get the score, best time and what to avoid.</p></div>
        <div class="card purple"><h3>3. Check Compatibility</h3><p class="sub">Choose two people and the relationship type for a simple match score.</p></div></div>
      <div class="card mb-16"><div class="card-kicker">Reading the score</div>
        <div class="lucky-grid"><div class="heat-cell heat-hi"><strong>74+</strong><div class="sub">Peak: go for it</div></div>
        <div class="heat-cell heat-mid"><strong>54-73</strong><div class="sub">Steady: normal day</div></div>
        <div class="heat-cell heat-low"><strong>Under 54</strong><div class="sub">Recharge: take it easy</div></div></div>
        <p class="sub" style="margin-top:8px">Hover any dotted-underlined word anywhere in the app to see what it means.</p></div>
      <div class="card mb-16"><div class="card-kicker">The astrology systems used</div><h3 class="mb-16">${SYSTEMS.length} systems, one place</h3>
        <table class="data-table"><tr><th>System</th><th>Origin</th><th>What it gives you</th></tr>
        ${SYSTEMS.map((s) => `<tr><td><b>${esc(s[0])}</b></td><td>${esc(s[1])}</td><td>${esc(s[2])}</td></tr>`).join("")}</table></div>
      <div class="card mb-16"><div class="card-kicker">Glossary</div><h3 class="mb-16">Vidyut word &rarr; real name &rarr; simple meaning</h3>
        <input id="gl-search" placeholder="Search a word..." style="margin-bottom:10px">
        <table class="data-table gl-table" id="gl-table"><tr><th>Vidyut word</th><th>Traditional name</th><th>Plain meaning</th></tr>
        ${GLOSSARY.map((g) => `<tr><td>${esc(g[0])}</td><td>${esc(g[1])}</td><td>${esc(g[2])}</td></tr>`).join("")}</table></div>
      <div class="card"><div class="card-kicker">Honest note</div><p class="sub">Astrology is a reflection tool, not science and not a guarantee. Planet positions are calculated precisely; the meanings come from centuries-old traditions. Use Vidyut to think, plan and notice patterns, not to make medical, legal or financial decisions.</p></div>`);
    document.getElementById("gl-search").addEventListener("input", (e) => {
      const q = e.target.value.toLowerCase();
      document.querySelectorAll("#gl-table tr").forEach((tr, i) => { if (i) tr.style.display = tr.textContent.toLowerCase().includes(q) ? "" : "none"; });
    });
  }

  // ---------------------------------------------------------------- Help box + hover meanings on existing pages
  const termRe = new RegExp("(" + GLOSSARY.map((g) => g[0]).sort((a, b) => b.length - a.length).map((t) => t.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")).join("|") + ")", "g");
  const meaning = {}; GLOSSARY.forEach((g) => { meaning[g[0]] = `${g[1]}: ${g[2]}`; });

  function decorate() {
    const r = root(); if (!r || busy) return;
    const route = (document.querySelector(".nav-btn.active") || {}).dataset?.route;
    busy = true;
    try {
      if (PAGE_HELP[route] && !r.querySelector(".help-box")) {
        const [title, text, bullets] = PAGE_HELP[route];
        const d = document.createElement("details");
        d.className = "help-box"; d.open = true;
        d.innerHTML = `<summary>What am I looking at? ${esc(title)}</summary><p style="margin-top:6px">${text}</p><ul>${bullets.map((b) => `<li>${esc(b)}</li>`).join("")}</ul>`;
        r.insertBefore(d, r.firstChild);
      }
      const walker = document.createTreeWalker(r, NodeFilter.SHOW_TEXT, {
        acceptNode: (n) => {
          const p = n.parentElement;
          if (!p || p.closest("script,style,svg,input,textarea,select,option,abbr,button,.help-box,.chat-feed")) return NodeFilter.FILTER_REJECT;
          termRe.lastIndex = 0;
          return termRe.test(n.nodeValue) ? NodeFilter.FILTER_ACCEPT : NodeFilter.FILTER_REJECT;
        },
      });
      const nodes = []; while (walker.nextNode()) nodes.push(walker.currentNode);
      nodes.forEach((n) => {
        const frag = document.createDocumentFragment();
        n.nodeValue.split(termRe).forEach((part, i) => {
          if (i % 2 === 1 && meaning[part]) { const a = document.createElement("abbr"); a.className = "gl"; a.title = meaning[part]; a.textContent = part; frag.appendChild(a); }
          else if (part) frag.appendChild(document.createTextNode(part));
        });
        n.parentNode.replaceChild(frag, n);
      });
    } finally { busy = false; }
  }

  // ---------------------------------------------------------------- Boot
  function boot() {
    const sb = document.getElementById("sidebar"); if (!sb) return;
    const label = document.createElement("div"); label.className = "nav-section-label"; label.textContent = "Plain-Speak Tools";
    const nav = document.createElement("nav"); nav.className = "nav-list";
    nav.innerHTML = `
      <button class="nav-btn" data-route="luck"><span class="nav-dot" style="background:var(--yellow)"></span>Luck of the Day</button>
      <button class="nav-btn" data-route="match"><span class="nav-dot" style="background:var(--red)"></span>Compatibility</button>
      <button class="nav-btn" data-route="learn"><span class="nav-dot" style="background:var(--green)"></span>Start Here &amp; Glossary</button>`;
    const brand = sb.querySelector(".brand-box");
    brand.insertAdjacentElement("afterend", nav); brand.insertAdjacentElement("afterend", label);
    nav.querySelector('[data-route="luck"]').onclick = () => renderLuck();
    nav.querySelector('[data-route="match"]').onclick = () => renderMatch();
    nav.querySelector('[data-route="learn"]').onclick = () => renderLearn();
    new MutationObserver(() => decorate()).observe(root(), { childList: true });
    const h = (location.hash || "").replace(/^#\/?/, "");
    if (["luck", "match", "learn"].includes(h)) setTimeout(() => ({ luck: renderLuck, match: renderMatch, learn: renderLearn })[h](), 1200);
    // first-time visitors land on the plain-English guide
    if (!localStorage.getItem("vidyut_seen_guide") && !h) {
      localStorage.setItem("vidyut_seen_guide", "1");
      const intro = document.createElement("div");
      intro.className = "wake-banner"; intro.style.display = "flex";
      intro.innerHTML = `<span><b>New here?</b> Vidyut turns your birth sky into plain-English answers. Try <b>Luck of the Day</b> and <b>Compatibility</b> in the left menu, or open <b>Start Here &amp; Glossary</b>.</span><button class="btn sm" id="intro-open">Start Here</button><button class="btn sm" id="intro-x">&times;</button>`;
      const main = document.querySelector("main.page-wrap"); if (main) main.insertBefore(intro, main.firstChild);
      intro.querySelector("#intro-open").onclick = () => { intro.remove(); renderLearn(); };
      intro.querySelector("#intro-x").onclick = () => intro.remove();
    }
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", boot); else boot();
  window.VidyutGuide = { renderLuck, renderMatch, renderLearn,
    h: { post, listPeople, opts, bar, barColor, esc, pad, today, show, setActive, cityOptions, freshProfile: () => freshProfile(), SAMPLE, root, decorate } };
})();
