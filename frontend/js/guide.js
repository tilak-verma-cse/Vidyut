// Vidyut Plain-Speak Layer: Luck of the Day, Compatibility, Start-Here & Glossary,
// per-page "What am I looking at?" help, and tap/click glossary popovers.
(function () {
  const esc = (s) => String(s ?? "").replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
  const pad = (n) => String(n).padStart(2, "0");
  const today = () => { const d = new Date(); return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`; };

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
    ["Vedic (Parashari) Astrology", "India", "Your main birth chart using the star-based (sidereal) zodiac: planets, 12 houses, 27 birth-stars (nakshatras), strengths and yogas."],
    ["Panchanga (Hindu almanac)", "India", "The five limbs of the day: tithi, nakshatra, yoga, karana and weekday. Also gives auspicious windows like Abhijit and Rahu Kalam."],
    ["Vimshottari & Ashtottari Dasha", "India", "Planetary life chapters. Vimshottari is the main one, Ashtottari is a cross-check."],
    ["Ashtakavarga", "India", "Point system rating the strength of each zone of the sky for you. Powers 'Zone Battery'."],
    ["KP System", "India", "Krishnamurti Paddhati, a precise sub-lord method for timing events."],
    ["Jaimini Astrology", "India", "A separate Indian school using soul-significators (Karakas) and special points."],
    ["Bhrigu Nandi Nadi", "India", "A planet-linking approach that reads groups of connected planets."],
    ["Lal Kitab", "India / Punjab", "A folk-astrology tradition with a yearly planet shuffle."],
    ["BaZi (Four Pillars)", "China", "Your year, month, day and hour as Chinese stems and branches. Gives elements, 10-year luck periods, day officers and solar terms."],
    ["Hellenistic Astrology", "Ancient Greece", "Lots (Fortune, Spirit), annual profections and zodiacal releasing for yearly and long-term timing."],
    ["Western Tropical Astrology", "West", "The season-based zodiac with planets (including Uranus, Neptune, Pluto), aspects, synastry, lunations and eclipses."],
    ["Human Design", "Modern synthesis", "A body-graph built from planetary positions at birth and 88 days before: type, strategy, authority, channels."],
    ["Javanese Weton", "Indonesia", "Neptu value from the weekday plus the 5-day pasaran cycle."],
    ["Tibetan Mewa", "Tibet", "Nine 'Mewa' numbers cycling by birth year."],
    ["Kua / Feng Shui", "Vietnam / China", "Favourable directions based on year and gender."],
    ["Guna Milan (Ashtakoota) & Manglik", "India", "The 36-point Vedic compatibility test with dosha cancellations and Manglik (Kuja Dosha) check."],
  ];

  const PAGE_HELP = {
    overview: ["Your home screen",
      "The big gauge is today's <b>Vidyut Charge</b> (0-100). Higher means a smoother day for you personally. The four cards below show <b>today</b>, <b>this week</b>, your current <b>life chapter</b> and <b>this year</b>.",
      ["Charge 74+ = go for it", "54-73 = normal day", "Under 54 = take it easy", "Tap any underlined word for its meaning"]],
    today: ["Today in detail",
      "This page breaks today's score into reasons. The table lists good and avoid time slots. The bars show what pushed your score up (green) or down (red).",
      ["Green bar = helping you", "Red bar = pulling against you", "Apex Spark = best slot, Static Drift = avoid slot"]],
    planner: ["This week and this month",
      "The wave shows your score for the next 7 days. Click any day to inspect it. The calendar colours every day of the month: green = good, yellow = average, red = low.",
      ["Pick big-meeting days on green dates", "Moon Peaks = new and full Moon dates"]],
    yearly: ["This year",
      "A year-level view. The curve shows how your energy rises and falls through the 12 months. Use the arrows to switch years.",
      ["Focus Zone = the life area in the spotlight", "Slow Orbit Shifts = Saturn and Jupiter"]],
    charts: ["Your birth blueprints",
      "These are the detailed maps behind everything else. Click any box in the Sky Sector Grid to see the planets in that life area.",
      ["S1-S12 = the 12 life areas", "Circuit Map = how you make decisions", "Tap any underlined word for its meaning"]],
    timelines: ["Your life chapters",
      "Long-range timing. Life Chapters show which planet's era you are in now (marked ACTIVE NOW).",
      ["ACTIVE NOW = the chapter you are in", "Click Epoch Scanner on any sub-arc to inspect that date"]],
    "time-machine": ["Check any date",
      "Pick any date from 1800 to 2200 to see which chapter, element and orbit shifts applied.",
      ["Use the preset buttons for quick ages", "'Tight alignments' = strong planet links on that date"]],
    "ai-guide": ["Ask in your own words",
      "Type any question about your day, year, career, money or relationships. Answers use your real calculated chart.",
      ["Vidyut Core Engine = instant answers", "Browser WebLLM = optional local GPU AI"]],
  };

  const post = (path, body) => VidyutApp.apiJson(path, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
  const root = () => document.getElementById("page-root");
  const show = (html) => { root().innerHTML = html; };

  function listPeople() {
    const st = VidyutApp.getState();
    const out = [{ id: "sample", label: "Sample Person (2000-01-01, New Delhi)", profile: null }];
    (st.profiles || []).forEach((p) => {
      out.push({ id: p.id, label: `${p.name} (${p.year}-${pad(p.month)}-${pad(p.day)})`, profile: p });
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

  // ---------------------------------------------------------------- Tap/Click Glossary Popover
  const termMap = {};
  GLOSSARY.forEach((g) => { termMap[g[0]] = g; });
  const termRe = new RegExp("(" + GLOSSARY.map((g) => g[0]).sort((a, b) => b.length - a.length).map((t) => t.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")).join("|") + ")", "g");

  function closePopover() {
    const pop = document.getElementById("gl-popover");
    if (pop) pop.classList.remove("open");
  }

  function openPopover(el) {
    const pop = document.getElementById("gl-popover");
    const entry = termMap[el.dataset.term];
    if (!pop || !entry) return;
    pop.innerHTML = `<div style="display:flex;justify-content:space-between;align-items:center;gap:8px;margin-bottom:4px;">
        <strong>${esc(entry[0])}</strong>
        <button type="button" class="btn sm" id="gl-pop-x" style="padding:1px 7px;">&times;</button>
      </div>
      <div class="sub" style="font-weight:700;margin-bottom:4px;">Traditional: ${esc(entry[1])}</div>
      <div>${esc(entry[2])}</div>`;
    pop.classList.add("open");
    const rect = el.getBoundingClientRect();
    const top = Math.min(window.innerHeight - pop.offsetHeight - 12, rect.bottom + 8);
    const left = Math.max(10, Math.min(window.innerWidth - pop.offsetWidth - 10, rect.left));
    pop.style.top = `${Math.max(10, top)}px`;
    pop.style.left = `${left}px`;
    const x = document.getElementById("gl-pop-x");
    if (x) x.onclick = closePopover;
  }

  document.addEventListener("click", (ev) => {
    const t = ev.target.closest(".gl-term");
    if (t) { ev.stopPropagation(); openPopover(t); return; }
    if (!ev.target.closest("#gl-popover")) closePopover();
  });
  document.addEventListener("keydown", (ev) => {
    if (ev.key === "Escape") closePopover();
    const t = ev.target.closest(".gl-term");
    if (t && (ev.key === "Enter" || ev.key === " ")) { ev.preventDefault(); openPopover(t); }
  });

  function decoratePage(container, route) {
    if (!container) return;
    closePopover();
    if (PAGE_HELP[route] && !container.querySelector(".help-box")) {
      const [title, text, bullets] = PAGE_HELP[route];
      const d = document.createElement("details");
      d.className = "help-box";
      d.open = true;
      d.innerHTML = `<summary>What am I looking at? ${esc(title)}</summary><p style="margin-top:6px">${text}</p><ul>${bullets.map((b) => `<li>${esc(b)}</li>`).join("")}</ul>`;
      container.insertBefore(d, container.firstChild);
    }
    const walker = document.createTreeWalker(container, NodeFilter.SHOW_TEXT, {
      acceptNode: (n) => {
        const p = n.parentElement;
        if (!p || p.closest("script,style,svg,input,textarea,select,option,.gl-term,button,.help-box,.chat-feed,.onboard-banner")) return NodeFilter.FILTER_REJECT;
        termRe.lastIndex = 0;
        return termRe.test(n.nodeValue) ? NodeFilter.FILTER_ACCEPT : NodeFilter.FILTER_REJECT;
      },
    });
    const nodes = [];
    while (walker.nextNode()) nodes.push(walker.currentNode);
    nodes.forEach((n) => {
      const frag = document.createDocumentFragment();
      n.nodeValue.split(termRe).forEach((part, i) => {
        if (i % 2 === 1 && termMap[part]) {
          const sp = document.createElement("span");
          sp.className = "gl-term";
          sp.tabIndex = 0;
          sp.setAttribute("role", "button");
          sp.dataset.term = part;
          sp.textContent = part;
          frag.appendChild(sp);
        } else if (part) {
          frag.appendChild(document.createTextNode(part));
        }
      });
      n.parentNode.replaceChild(frag, n);
    });
  }

  // ---------------------------------------------------------------- Luck of the Day
  const LUCK = { cat: "overall" };
  async function renderLuck() {
    const st = VidyutApp.getState();
    const people = listPeople();
    const activeId = st.activeId || "sample";
    const refDate = st.refDate || today();
    const who = people.find((p) => p.id === activeId) || people[0];

    show(`<div class="card yellow mb-16"><div class="card-kicker">Plain-speak tool</div><h1>Luck of the Day</h1>
      <p class="sub">Pick who, which day and what you care about. You get a simple answer: how lucky the day is, the best time to act, and what to avoid.</p></div>
      <div class="card mb-16"><div class="ctrl-row">
        <div><label>Whose luck?</label><select id="lk-person">${opts(people, activeId)}</select></div>
        <div><label>Which day?</label><input id="lk-date" type="date" value="${esc(refDate)}"></div>
        <div><label>What do you care about?</label><select id="lk-cat">
          ${[["overall", "Overall"], ["love", "Love & relationships"], ["money", "Money"], ["career", "Career & work"], ["health", "Health & energy"], ["travel", "Travel"], ["study", "Study & learning"]].map(([v, l]) => `<option value="${v}" ${LUCK.cat === v ? "selected" : ""}>${l}</option>`).join("")}
        </select></div></div></div>
      <div id="lk-out"><div class="card"><p class="sub">Reading the sky for ${esc(who.label)}...</p></div></div>`);

    document.getElementById("lk-person").onchange = (e) => {
      document.getElementById("profile-select").value = e.target.value;
      VidyutApp.selectProfile(e.target.value);
    };
    document.getElementById("lk-date").onchange = (e) => {
      if (e.target.value) VidyutApp.setDate(e.target.value);
    };
    document.getElementById("lk-cat").onchange = (e) => {
      LUCK.cat = e.target.value;
      renderLuck();
    };

    const out = document.getElementById("lk-out");
    try {
      const j = await post("/api/luck", { profile: who.profile, date: refDate, category: LUCK.cat });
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
      if (window.VidyutGuide2 && VidyutGuide2.afterLuck) VidyutGuide2.afterLuck(out, L, who, LUCK);
    } catch (e) {
      out.innerHTML = `<div class="card red"><p>${esc(e.message || "Could not load luck.")}</p></div>`;
    }
  }

  // ---------------------------------------------------------------- Compatibility
  const MATCH = { a: null, b: null, rel: "romantic", city: null };
  const SAMPLE = { name: "Sample Person", year: 2000, month: 1, day: 1, hour: 12, minute: 0, second: 0, tz: 5.5, lat: 28.6139, lon: 77.209, gender: "male", place: "New Delhi, India" };

  function pickMatchCity(lat, lon, tz, name) {
    MATCH.city = { lat, lon, tz, name };
    const inp = document.getElementById("nw-city-search");
    const box = document.getElementById("nw-city-results");
    const lbl = document.getElementById("nw-city-picked");
    if (inp) inp.value = name;
    if (lbl) lbl.textContent = `${name} (${lat.toFixed(2)}, ${lon.toFixed(2)}, UTC${tz >= 0 ? "+" : ""}${tz})`;
    if (box) box.classList.remove("open");
  }

  function filterMatchCities(q) {
    const box = document.getElementById("nw-city-results");
    if (!box) return;
    const term = (q || "").trim().toLowerCase();
    if (!term) { box.classList.remove("open"); return; }
    const hits = (window.VIDYUT_CITIES || []).filter((c) => c.name.toLowerCase().includes(term)).slice(0, 10);
    if (!hits.length) {
      box.innerHTML = `<div class="city-item"><span class="sub">No local match — click "Lookup Web".</span></div>`;
      box.classList.add("open");
      return;
    }
    box.innerHTML = hits.map((c) =>
      `<div class="city-item" data-lat="${c.lat}" data-lon="${c.lon}" data-tz="${c.tz}" data-name="${esc(c.name)}">
        <strong>${esc(c.name)}</strong><span class="mono sub">UTC${c.tz >= 0 ? "+" : ""}${c.tz}</span>
      </div>`
    ).join("");
    box.classList.add("open");
    box.querySelectorAll(".city-item[data-lat]").forEach((el) => {
      el.onclick = () => pickMatchCity(Number(el.dataset.lat), Number(el.dataset.lon), Number(el.dataset.tz), el.dataset.name);
    });
  }

  async function geocodeMatchCity() {
    const q = (document.getElementById("nw-city-search")?.value || "").trim();
    const box = document.getElementById("nw-city-results");
    if (!q || !box) return;
    box.innerHTML = `<div class="city-item"><span class="sub">Searching OpenStreetMap...</span></div>`;
    box.classList.add("open");
    try {
      const items = await fetch(`https://nominatim.openstreetmap.org/search?format=json&limit=5&q=${encodeURIComponent(q)}`).then((r) => r.json());
      if (!items.length) { box.innerHTML = `<div class="city-item"><span class="sub">No matches found.</span></div>`; return; }
      box.innerHTML = items.map((it) => {
        const lat = Number(it.lat), lon = Number(it.lon), tz = Math.round(lon / 15 * 2) / 2;
        const label = (it.display_name || q).split(",").slice(0, 3).join(", ");
        return `<div class="city-item" data-lat="${lat.toFixed(4)}" data-lon="${lon.toFixed(4)}" data-tz="${tz}" data-name="${esc(label)}">
          <span>${esc(label)}</span><span class="mono sub">~UTC${tz >= 0 ? "+" : ""}${tz}</span>
        </div>`;
      }).join("");
      box.querySelectorAll(".city-item[data-lat]").forEach((el) => {
        el.onclick = () => pickMatchCity(Number(el.dataset.lat), Number(el.dataset.lon), Number(el.dataset.tz), el.dataset.name);
      });
    } catch {
      box.innerHTML = `<div class="city-item"><span class="sub">Lookup unavailable; pick from city list.</span></div>`;
    }
  }

  function freshProfile() {
    const v = (id) => document.getElementById(id).value;
    const name = v("nw-name").trim(), date = v("nw-date"), time = v("nw-time") || "12:00";
    if (!name || !date || !MATCH.city) throw new Error("Please enter name, birth date, and pick a birth city for the new person.");
    const [y, m, d] = date.split("-").map(Number);
    const [hh, mm] = time.split(":").map(Number);
    return { name, year: y, month: m, day: d, hour: hh || 0, minute: mm || 0, second: 0, tz: MATCH.city.tz, lat: MATCH.city.lat, lon: MATCH.city.lon, gender: v("nw-gender"), place: MATCH.city.name };
  }

  async function renderMatch() {
    const st = VidyutApp.getState();
    const people = listPeople();
    if (!MATCH.a || !people.some((p) => p.id === MATCH.a)) MATCH.a = st.activeId || "sample";
    if (!MATCH.b) MATCH.b = (people.find((p) => p.id !== MATCH.a) || {}).id || "__new";
    const relOpts = [["romantic", "Romantic partner"], ["friend", "Friend"], ["business", "Business partner"], ["family", "Family member"]];

    show(`<div class="card yellow mb-16"><div class="card-kicker">Plain-speak tool</div><h1>Compatibility</h1>
      <p class="sub">Choose two people and the kind of relationship. You get a simple score, Manglik &amp; dosha checks, shared best days, and the technical tests behind it.</p></div>
      <div class="card mb-16"><div class="ctrl-row">
        <div><label>Person 1</label><select id="mt-a">${opts(people, MATCH.a)}</select></div>
        <div><label>Person 2</label><select id="mt-b">${opts(people, MATCH.b)}<option value="__new" ${MATCH.b === "__new" ? "selected" : ""}>+ Someone new (enter details)</option></select></div>
        <div><label>Relationship</label><select id="mt-rel">${relOpts.map(([v, l]) => `<option value="${v}" ${MATCH.rel === v ? "selected" : ""}>${l}</option>`).join("")}</select></div></div>
        <div id="nw-box" class="new-person" style="display:${MATCH.b === "__new" ? "block" : "none"}">
          <div class="ctrl-row" style="margin-bottom:8px;">
            <div><label>Name</label><input id="nw-name" placeholder="e.g. Mira"></div>
            <div><label>Birth date</label><input id="nw-date" type="date"></div>
            <div><label>Birth time (24h, if unknown use 12:00)</label><input id="nw-time" type="time" value="12:00"></div>
            <div><label>Gender</label><select id="nw-gender"><option value="female">Female</option><option value="male">Male</option><option value="other">Other</option></select></div>
          </div>
          <label>Birth city (type to search or Lookup Web)</label>
          <div style="display:flex;gap:6px;"><input id="nw-city-search" placeholder="e.g. Mumbai, Narnaul, London..."><button type="button" class="btn sm blue" id="nw-city-web">Lookup Web</button></div>
          <div id="nw-city-results" class="city-results"></div>
          <div id="nw-city-picked" class="sub" style="margin-top:4px;">${MATCH.city ? esc(MATCH.city.name) : "No city selected yet."}</div>
          <label style="display:flex;gap:8px;align-items:center;margin-top:8px;font-size:12.5px;"><input type="checkbox" id="nw-save" style="width:auto;"> Save this person to my profiles</label>
        </div>
        <button class="btn blue" id="mt-go">Check compatibility</button></div>
      <div id="mt-out"></div>`);

    const sync = () => { MATCH.a = document.getElementById("mt-a").value; MATCH.b = document.getElementById("mt-b").value; MATCH.rel = document.getElementById("mt-rel").value; };
    document.getElementById("mt-b").onchange = () => { sync(); document.getElementById("nw-box").style.display = MATCH.b === "__new" ? "block" : "none"; };
    document.getElementById("nw-city-search").oninput = (e) => filterMatchCities(e.target.value);
    document.getElementById("nw-city-web").onclick = geocodeMatchCity;
    document.getElementById("mt-go").onclick = async () => {
      sync();
      const out = document.getElementById("mt-out");
      try {
        const pa = people.find((p) => p.id === MATCH.a);
        const isNew = MATCH.b === "__new";
        const pb = isNew ? { id: "__new", label: "", profile: freshProfile() } : people.find((p) => p.id === MATCH.b);
        if (MATCH.a === MATCH.b && !isNew) throw new Error("Please choose two different people.");
        out.innerHTML = `<div class="card"><p class="sub">Comparing the two charts...</p></div>`;
        if (isNew && document.getElementById("nw-save")?.checked) {
          await VidyutApp.saveProfileObj(pb.profile);
        }
        const j = await post("/api/match", { profile_a: pa.profile || SAMPLE, profile_b: pb.profile || SAMPLE, relation: MATCH.rel, date: st.refDate || today() });
        out.innerHTML = matchHtml(j.match);
        if (window.VidyutGuide2 && VidyutGuide2.afterMatch) VidyutGuide2.afterMatch(out, j.match);
      } catch (e) { out.innerHTML = `<div class="card red"><p>${esc(e.message)}</p></div>`; }
    };
  }

  function matchHtml(M) {
    const S = M.systems;
    const mg = M.manglik || {};
    const sd = M.shared_days || [];
    const wh = (S.western && S.western.highlights) || [];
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
      ${mg.verdict ? `<div class="card ${mg.verdict === "Note" ? "yellow" : "green"} mb-16">
        <div class="card-kicker">Manglik (Kuja Dosha) check &middot; ${esc(mg.verdict)}</div>
        <p style="font-size:13.5px">${esc(mg.note)}</p></div>` : ""}
      ${sd.length ? `<div class="card blue mb-16"><div class="card-kicker">Best days together (next 21 days)</div>
        <div class="table-wrap"><table class="data-table"><tr><th>Date</th><th>Day</th><th>Shared score</th><th>Best hour</th><th>Avoid</th></tr>
        ${sd.map((d) => `<tr><td class="mono">${esc(d.date)}</td><td>${esc(d.weekday)}</td><td><span class="pill ${d.score >= 74 ? "green" : d.score >= 54 ? "yellow" : "red"}">${d.score}</span></td><td class="mono">${esc(d.best_time)}</td><td class="mono">${esc(d.avoid || "-")}</td></tr>`).join("")}</table></div></div>` : ""}
      <details class="fold card mb-16"><summary>Show the technical tests behind this (optional)</summary>
        <p class="sub" style="margin-top:8px"><b>Guna Milan (Vedic 36-point test): ${S.ashtakoota.score} / 36.</b> Moon stars: ${esc(S.ashtakoota.moons[0])} and ${esc(S.ashtakoota.moons[1])}.</p>
        <div class="table-wrap"><table class="data-table"><tr><th>Test</th><th>What it checks</th><th>Score</th><th>Note</th></tr>
        ${S.ashtakoota.table.map((r) => `<tr><td><b>${esc(r.name)}</b></td><td>${esc(r.meaning)}</td><td class="mono">${r.got} / ${r.max}</td><td class="sub">${esc(r.note || "")}</td></tr>`).join("")}</table></div>
        <p class="sub" style="margin-top:10px"><b>Chinese BaZi:</b> inner-self animals ${esc(S.bazi.day[2])} + ${esc(S.bazi.day[3])} (${esc(S.bazi.day[1])}); birth-year animals ${esc(S.bazi.year[2])} + ${esc(S.bazi.year[3])} (${esc(S.bazi.year[1])}); elements: ${esc(S.bazi.element[1])}.</p>
        <p class="sub"><b>Western:</b> Sun signs ${esc(S.western.names[0])} / ${esc(S.western.names[1])}, Moon signs ${esc(S.western.names[2])} / ${esc(S.western.names[3])}.${wh.length ? " Key links: " + esc(wh.join("; ")) + "." : ""}</p>
        <p class="sub"><b>Kua (Feng Shui):</b> ${esc(S.kua.a)} with ${esc(S.kua.b)}.</p></details>
      <p class="sub" style="font-size:12px">${esc(M.disclaimer)}</p>`;
  }

  // ---------------------------------------------------------------- Start Here & Glossary
  function renderLearn() {
    show(`<div class="card yellow mb-16"><div class="card-kicker">Start here</div><h1>How to read Vidyut</h1>
      <p style="font-size:15px">Vidyut takes your birth date, time and place, calculates your sky with real astronomy software, and reads that sky through <b>${SYSTEMS.length} traditional systems</b>—then translates it into plain English.</p></div>
      <div class="grid-3 mb-16">
        <div class="card blue"><h3>1. Add your birth details</h3><p class="sub">Use <b>+ New</b> at the top. Exact time matters: it changes your rising sign.</p></div>
        <div class="card green"><h3>2. Check Luck &amp; Deep Dive</h3><p class="sub">Use <b>Luck of the Day</b> for daily timing and <b>Life Deep Dive</b> for career, love, money or health.</p></div>
        <div class="card purple"><h3>3. Check Compatibility</h3><p class="sub">Compare two people for relationship fit, Manglik check and your best shared days.</p></div></div>
      <div class="card mb-16"><div class="card-kicker">Reading the score</div>
        <div class="lucky-grid"><div class="heat-cell heat-hi"><strong>74+</strong><div class="sub">Peak: go for it</div></div>
        <div class="heat-cell heat-mid"><strong>54-73</strong><div class="sub">Steady: normal day</div></div>
        <div class="heat-cell heat-low"><strong>Under 54</strong><div class="sub">Recharge: take it easy</div></div></div>
        <p class="sub" style="margin-top:8px">Tap or click any dotted-underlined word anywhere in the app to see what it means.</p></div>
      <div class="card mb-16"><div class="card-kicker">The astrology systems used</div><h3 class="mb-16">${SYSTEMS.length} systems, one place</h3>
        <div class="table-wrap"><table class="data-table"><tr><th>System</th><th>Origin</th><th>What it gives you</th></tr>
        ${SYSTEMS.map((s) => `<tr><td><b>${esc(s[0])}</b></td><td>${esc(s[1])}</td><td>${esc(s[2])}</td></tr>`).join("")}</table></div></div>
      <div class="card mb-16"><div class="card-kicker">Glossary</div><h3 class="mb-16">Vidyut word &rarr; real name &rarr; simple meaning</h3>
        <input id="gl-search" placeholder="Search a word..." style="margin-bottom:10px">
        <div class="table-wrap"><table class="data-table gl-table" id="gl-table"><tr><th>Vidyut word</th><th>Traditional name</th><th>Plain meaning</th></tr>
        ${GLOSSARY.map((g) => `<tr><td>${esc(g[0])}</td><td>${esc(g[1])}</td><td>${esc(g[2])}</td></tr>`).join("")}</table></div></div>
      <div class="card"><div class="card-kicker">Honest note</div><p class="sub">Astrology is a reflection tool, not science and not a guarantee. Planet positions are calculated precisely; the meanings come from centuries-old traditions. Use Vidyut to think, plan and notice patterns, not to make medical, legal or financial decisions.</p></div>`);
    document.getElementById("gl-search").addEventListener("input", (e) => {
      const q = e.target.value.toLowerCase();
      document.querySelectorAll("#gl-table tr").forEach((tr, i) => { if (i) tr.style.display = tr.textContent.toLowerCase().includes(q) ? "" : "none"; });
    });
  }

  VidyutApp.registerRoute("luck", renderLuck);
  VidyutApp.registerRoute("match", renderMatch);
  VidyutApp.registerRoute("learn", renderLearn);

  window.VidyutGuide = {
    decoratePage,
    h: { post, listPeople, opts, bar, barColor, esc, pad, today, show, root },
  };
})();
