// Vidyut Celestial Observatory — Multi-Page Controller, Cloud Sync & Diagnostics
window.VidyutApp = (function () {
  const CFG = window.VIDYUT_CONFIG || window.ASTRO_CONFIG || {};
  const API_BASE = (CFG.API_BASE || "").replace(/\/$/, "");
  const apiUrl = (p) => API_BASE + p;

  const GUEST_KEY = "vidyut_guest_profiles_v1";
  const AUTH_KEY = "vidyut_supa_session_v1";
  const NIGHT_KEY = "vidyut_night";
  const MODE_KEY = "vidyut_ui_mode";
  const PRO_ROUTES = ["overview", "today", "planner", "yearly", "charts", "timelines", "time-machine", "ai-guide"];
  const ROUTES = ["luck", "proof", "family", "decision", "checkin", "topics", "match", "bestday", "group", "timeline", "calendar", "learn", ...PRO_ROUTES];
  const EXTERNAL_ROUTES = {};

  function registerRoute(name, fn) {
    EXTERNAL_ROUTES[name] = fn;
  }

  function setUiMode(mode) {
    const next = mode === "pro" ? "pro" : "simple";
    localStorage.setItem(MODE_KEY, next);
    document.body.classList.toggle("simple-mode", next === "simple");
    const sb = document.getElementById("mode-simple-btn");
    const pb = document.getElementById("mode-pro-btn");
    if (sb) sb.classList.toggle("active", next === "simple");
    if (pb) pb.classList.toggle("active", next === "pro");
  }

  function localIsoDate(dtObj) {
    const d = dtObj || new Date();
    const y = d.getFullYear();
    const m = String(d.getMonth() + 1).padStart(2, "0");
    const day = String(d.getDate()).padStart(2, "0");
    return `${y}-${m}-${day}`;
  }

  const STATE = {
    route: "overview",
    chart: null,
    horizons: null,
    best_combo: null,
    profiles: [],
    activeId: "sample",
    activeProfileObj: null,
    editingId: null,
    refDate: localIsoDate(),
    yearlyOverride: null,
    session: null,
    history: [],
    feedback: [],
    tmDate: localIsoDate(),
    tmData: null,
    selectedWeekDayIdx: 0,
    vedicStyle: "north",
    varga: "D1",
    selectedHouse: 1,
    chartSub: "all",
    timelineSub: "vimshottari",
    openMdIdx: 0,
    healthOk: false,
  };

  const esc = (s) => String(s ?? "").replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");

  // ---------------- Theme & Navigation ----------------
  function applyTheme(isNight) {
    document.body.classList.toggle("night", isNight);
    localStorage.setItem(NIGHT_KEY, isNight ? "1" : "0");
    const btn = document.getElementById("theme-toggle-btn");
    if (btn) btn.textContent = isNight ? "Sketchbook Paper" : "Midnight Chalkboard";
  }

  function toggleTheme() {
    applyTheme(!document.body.classList.contains("night"));
  }

  function toggleMobileMenu() {
    document.getElementById("sidebar").classList.toggle("mobile-open");
  }

  function routeFromHash() {
    const h = (window.location.hash || "").replace(/^#\/?/, "").split("?")[0];
    if (ROUTES.includes(h)) return h;
    return (localStorage.getItem(MODE_KEY) || "simple") === "simple" ? "luck" : "overview";
  }

  function go(route) {
    if (!ROUTES.includes(route)) route = "luck";
    if (PRO_ROUTES.includes(route) && document.body.classList.contains("simple-mode")) {
      setUiMode("pro");
    }
    STATE.route = route;
    if (window.location.hash !== `#/${route}`) {
      history.replaceState(null, "", `#/${route}`);
    }
    document.querySelectorAll(".nav-btn").forEach((b) => {
      b.classList.toggle("active", b.getAttribute("data-route") === route);
    });
    document.getElementById("sidebar").classList.remove("mobile-open");
    renderCurrentPage();
    window.scrollTo({ top: 0, behavior: "smooth" });
  }

  function toggleCopilot(force) {
    const dr = document.getElementById("copilot-drawer");
    const next = typeof force === "boolean" ? force : !dr.classList.contains("open");
    dr.classList.toggle("open", next);
    if (next) renderChatFeeds();
  }

  // ---------------- Resilient Fetch + Render Cold-Start Awakening ----------------
  async function apiJson(path, opts) {
    for (let attempt = 0; attempt < 2; attempt++) {
      try {
        const res = await fetch(apiUrl(path), opts);
        if ((res.status === 502 || res.status === 503) && attempt === 0) {
          await new Promise((r) => setTimeout(r, 3500));
          continue;
        }
        const data = await res.json();
        if (data && data.error) throw new Error(data.error);
        return data;
      } catch (err) {
        if (attempt === 0 && !String(err.message || "").includes("Invalid")) {
          await new Promise((r) => setTimeout(r, 3500));
          continue;
        }
        throw err;
      }
    }
  }

  async function refreshSessionIfNeeded() {
    if (!STATE.session || !STATE.session.refresh_token || !CFG.SUPABASE_URL || !CFG.SUPABASE_ANON_KEY) return false;
    try {
      const r = await fetch(`${CFG.SUPABASE_URL}/auth/v1/token?grant_type=refresh_token`, {
        method: "POST",
        headers: { apikey: CFG.SUPABASE_ANON_KEY, "Content-Type": "application/json" },
        body: JSON.stringify({ refresh_token: STATE.session.refresh_token }),
      }).then((x) => x.json());
      if (r.access_token) {
        STATE.session = {
          access_token: r.access_token,
          refresh_token: r.refresh_token || STATE.session.refresh_token,
          email: (r.user && r.user.email) || STATE.session.email,
        };
        localStorage.setItem(AUTH_KEY, JSON.stringify(STATE.session));
        updateAuthUi();
        return true;
      }
    } catch {}
    return false;
  }

  async function authedJson(path, opts = {}) {
    const mkHeaders = () => ({
      ...(opts.headers || {}),
      Authorization: "Bearer " + (STATE.session ? STATE.session.access_token : ""),
    });
    let res = await fetch(apiUrl(path), { ...opts, headers: mkHeaders() });
    if (res.status === 401 && (await refreshSessionIfNeeded())) {
      res = await fetch(apiUrl(path), { ...opts, headers: mkHeaders() });
    }
    return res.json();
  }

  // ---------------- Profile Management ----------------
  function getGuestProfiles() {
    try { return JSON.parse(localStorage.getItem(GUEST_KEY) || "[]"); } catch { return []; }
  }
  function saveGuestProfiles(arr) {
    localStorage.setItem(GUEST_KEY, JSON.stringify(arr));
  }

  async function loadProfiles() {
    const sel = document.getElementById("profile-select");
    const storagePill = document.getElementById("storage-pill");
    if (STATE.session && STATE.session.access_token) {
      storagePill.textContent = "Cloud Sync (RLS)";
      storagePill.className = "pill green";
      const r = await authedJson("/api/me/profiles");
      if (r.error) {
        supaSignOut();
        return;
      }
      STATE.profiles = (r.profiles || []).map((row) => {
        const [y, m, d] = row.dob.split("-").map(Number);
        const [hh, mm, ss] = row.birth_time.split(":").map(Number);
        return {
          id: row.id, name: row.name, year: y, month: m, day: d,
          hour: hh, minute: mm, second: ss || 0, tz: row.tz,
          lat: row.lat, lon: row.lon, gender: row.gender, place: row.place,
        };
      });
    } else {
      storagePill.textContent = "Local Guest Mode";
      storagePill.className = "pill";
      STATE.profiles = getGuestProfiles();
    }

    sel.innerHTML = `<option value="sample">Sample Blueprint (2000-01-01 New Delhi)</option>` +
      STATE.profiles.map((p) => {
        const mm = String(p.month).padStart(2, "0");
        const dd = String(p.day).padStart(2, "0");
        return `<option value="${esc(p.id)}">${esc(p.name)} (${p.year}-${mm}-${dd})</option>`;
      }).join("");

    if (STATE.profiles.length && STATE.activeId === "sample") {
      STATE.activeId = STATE.profiles[0].id;
    } else if (STATE.activeId !== "sample" && !STATE.profiles.some((p) => p.id === STATE.activeId)) {
      STATE.activeId = "sample";
    }
    sel.value = STATE.activeId;
    await selectProfile(STATE.activeId);
  }

  async function selectProfile(id) {
    STATE.activeId = id;
    STATE.selectedWeekDayIdx = 0;
    STATE.yearlyOverride = null;
    STATE.tmData = null;

    const isSample = id === "sample";
    document.getElementById("edit-profile-btn").disabled = isSample;
    document.getElementById("del-profile-btn").disabled = isSample;

    if (isSample) {
      STATE.activeProfileObj = null;
      const r = await apiJson(`/api/sample-chart?date=${encodeURIComponent(STATE.refDate)}`);
      STATE.chart = r.chart;
      STATE.horizons = r.horizons;
      STATE.best_combo = r.best_combo;
    } else {
      const prof = STATE.profiles.find((p) => p.id === id);
      if (!prof) return;
      STATE.activeProfileObj = prof;
      const r = await apiJson("/api/chart", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ ...prof, date: STATE.refDate }),
      });
      STATE.chart = r.chart;
      STATE.horizons = r.horizons;
      STATE.best_combo = r.best_combo;
    }

    // Load per-profile chat history & feedback
    await loadConversationForActiveProfile();
    renderCurrentPage();
  }

  async function loadConversationForActiveProfile() {
    if (STATE.session && STATE.session.access_token && STATE.activeId !== "sample") {
      try {
        const res = await authedJson(`/api/me/profiles/${encodeURIComponent(STATE.activeId)}/messages`);
        STATE.history = (res.messages || []).map((m) => ({
          role: m.role,
          content: m.content,
          backend_used: m.backend_used,
          live_dates_computed: m.live_dates || [],
        }));
      } catch {
        STATE.history = [];
      }
      try {
        const fb = await authedJson("/api/me/feedback");
        STATE.feedback = fb.feedback || [];
      } catch {}
    } else {
      STATE.history = VidyutAI.loadGuestChats(STATE.activeId);
    }
    renderChatFeeds();
  }

  // ---------------- Date Controls ----------------
  async function setDate(newDateStr) {
    if (!newDateStr || !/^\d{4}-\d{2}-\d{2}$/.test(newDateStr)) return;
    STATE.refDate = newDateStr;
    document.getElementById("ref-date").value = newDateStr;
    STATE.yearlyOverride = null;
    STATE.selectedWeekDayIdx = 0;
    const r = await apiJson("/api/horizons", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ date: newDateStr, profile: STATE.activeProfileObj }),
    });
    STATE.horizons = r.horizons;
    renderCurrentPage();
  }

  function stepDate(deltaDays) {
    const [y, m, d] = STATE.refDate.split("-").map(Number);
    const dt = new Date(y, m - 1, d + deltaDays);
    setDate(localIsoDate(dt));
  }

  function jumpToday() {
    setDate(localIsoDate());
  }

  async function stepYear(delta) {
    const baseYr = STATE.yearlyOverride || (STATE.horizons && STATE.horizons.yearly.year) || Number(STATE.refDate.slice(0, 4));
    const nxt = Math.max(1800, Math.min(2200, baseYr + delta));
    STATE.yearlyOverride = nxt;
    const r = await apiJson("/api/horizons", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ date: STATE.refDate, year: nxt, profile: STATE.activeProfileObj }),
    });
    STATE.horizons = r.horizons;
    renderCurrentPage();
  }

  // ---------------- Birth Profile Modal + City Atlas + Geocoding ----------------
  function openProfileModal(isEdit) {
    STATE.editingId = isEdit ? STATE.activeId : null;
    document.getElementById("profile-modal-title").textContent = isEdit ? "Edit Birth Profile" : "New Birth Profile";
    document.getElementById("city-results").classList.remove("open");
    document.getElementById("p-city-search").value = "";

    const p = isEdit && STATE.activeProfileObj ? STATE.activeProfileObj : {
      name: "", year: 2000, month: 1, day: 1, hour: 12, minute: 0, second: 0,
      tz: 5.5, lat: 28.6139, lon: 77.2090, gender: "male", place: "New Delhi, India",
    };
    document.getElementById("p-name").value = p.name;
    document.getElementById("p-date").value = `${String(p.year).padStart(4, "0")}-${String(p.month).padStart(2, "0")}-${String(p.day).padStart(2, "0")}`;
    document.getElementById("p-time").value = `${String(p.hour).padStart(2, "0")}:${String(p.minute).padStart(2, "0")}:${String(p.second || 0).padStart(2, "0")}`;
    document.getElementById("p-tz").value = p.tz;
    document.getElementById("p-gender").value = p.gender || "male";
    document.getElementById("p-lat").value = p.lat;
    document.getElementById("p-lon").value = p.lon;
    document.getElementById("p-place").value = p.place;
    document.getElementById("profile-modal").classList.add("open");
  }

  function closeModals() {
    document.querySelectorAll(".modal-bg").forEach((m) => m.classList.remove("open"));
  }

  function filterCities(q) {
    const box = document.getElementById("city-results");
    const term = (q || "").trim().toLowerCase();
    if (!term) { box.classList.remove("open"); return; }
    const hits = (window.VIDYUT_CITIES || []).filter((c) => c.name.toLowerCase().includes(term)).slice(0, 12);
    if (!hits.length) {
      box.innerHTML = `<div class="city-item"><span class="sub">No local atlas hit — click "Lookup Web" for any town/PIN.</span></div>`;
      box.classList.add("open");
      return;
    }
    box.innerHTML = hits.map((c, idx) =>
      `<div class="city-item" onclick="VidyutApp.pickCity(${c.lat}, ${c.lon}, ${c.tz}, '${esc(c.name).replace(/'/g, "\\'")}')">
        <strong>${esc(c.name)}</strong>
        <span class="mono sub">${c.lat.toFixed(2)}, ${c.lon.toFixed(2)} (UTC${c.tz >= 0 ? "+" : ""}${c.tz})</span>
      </div>`
    ).join("");
    box.classList.add("open");
  }

  function pickCity(lat, lon, tz, name) {
    document.getElementById("p-lat").value = lat;
    document.getElementById("p-lon").value = lon;
    document.getElementById("p-tz").value = tz;
    document.getElementById("p-place").value = name;
    document.getElementById("p-city-search").value = name;
    document.getElementById("city-results").classList.remove("open");
  }

  async function geocodeOnline() {
    const q = document.getElementById("p-city-search").value.trim();
    if (!q) { alert("Enter a town, city, or PIN code first."); return; }
    const box = document.getElementById("city-results");
    box.innerHTML = `<div class="city-item"><span class="sub">Searching OpenStreetMap...</span></div>`;
    box.classList.add("open");
    try {
      const items = await fetch(`https://nominatim.openstreetmap.org/search?format=json&limit=5&q=${encodeURIComponent(q)}`).then((r) => r.json());
      if (!items.length) {
        box.innerHTML = `<div class="city-item"><span class="sub">No matches found. Try adding state or country.</span></div>`;
        return;
      }
      box.innerHTML = items.map((it) => {
        const lat = Number(it.lat);
        const lon = Number(it.lon);
        const tzEst = Math.round(lon / 15 * 2) / 2;
        const label = (it.display_name || q).split(",").slice(0, 3).join(", ");
        return `<div class="city-item" onclick="VidyutApp.pickCity(${lat.toFixed(4)}, ${lon.toFixed(4)}, ${tzEst}, '${esc(label).replace(/'/g, "\\'")}')">
          <span>${esc(label)}</span>
          <span class="mono sub">${lat.toFixed(2)}, ${lon.toFixed(2)} (~UTC${tzEst >= 0 ? "+" : ""}${tzEst})</span>
        </div>`;
      }).join("");
    } catch {
      box.innerHTML = `<div class="city-item"><span class="sub">Online lookup unavailable; choose from atlas or enter coordinates.</span></div>`;
    }
  }

  async function saveProfileObj(prof) {
    await apiJson("/api/chart", {
      method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(prof),
    });

    if (STATE.session && STATE.session.access_token) {
      if (STATE.editingId && STATE.editingId !== "sample") {
        await authedJson(`/api/me/profiles/${encodeURIComponent(STATE.editingId)}`, { method: "DELETE" });
      }
      const created = await authedJson("/api/me/profiles", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(prof),
      });
      if (created.error) throw new Error(created.error);
      STATE.activeId = created.profile.id;
    } else {
      let arr = getGuestProfiles();
      if (STATE.editingId) {
        arr = arr.map((x) => (x.id === STATE.editingId ? { id: STATE.editingId, ...prof } : x));
        STATE.activeId = STATE.editingId;
      } else {
        const id = "guest_" + Date.now();
        arr.unshift({ id, ...prof });
        STATE.activeId = id;
      }
      saveGuestProfiles(arr);
    }
    await loadProfiles();
  }

  async function saveProfile() {
    const [y, m, d] = document.getElementById("p-date").value.split("-").map(Number);
    const tParts = (document.getElementById("p-time").value || "12:00:00").split(":").map(Number);
    const prof = {
      name: document.getElementById("p-name").value.trim() || "My Chart",
      year: y, month: m, day: d,
      hour: tParts[0] || 0, minute: tParts[1] || 0, second: tParts[2] || 0,
      tz: parseFloat(document.getElementById("p-tz").value),
      lat: parseFloat(document.getElementById("p-lat").value),
      lon: parseFloat(document.getElementById("p-lon").value),
      gender: document.getElementById("p-gender").value,
      place: document.getElementById("p-place").value.trim(),
    };

    try {
      await saveProfileObj(prof);
      closeModals();
    } catch (err) {
      alert(err.message || "Could not validate birth profile.");
    }
  }

  async function deleteActiveProfile() {
    if (STATE.activeId === "sample") return;
    if (!confirm("Delete this birth profile?")) return;
    if (STATE.session && STATE.session.access_token) {
      await authedJson(`/api/me/profiles/${encodeURIComponent(STATE.activeId)}`, { method: "DELETE" });
    } else {
      saveGuestProfiles(getGuestProfiles().filter((p) => p.id !== STATE.activeId));
    }
    STATE.activeId = "sample";
    await loadProfiles();
  }

  // ---------------- Supabase Cloud Auth ----------------
  function openAuthModal() {
    updateAuthUi();
    document.getElementById("auth-msg").textContent = "";
    document.getElementById("auth-modal").classList.add("open");
  }

  function updateAuthUi() {
    const btn = document.getElementById("auth-btn");
    if (STATE.session && STATE.session.access_token) {
      btn.textContent = "Synced: " + (STATE.session.email || "User").split("@")[0];
      document.getElementById("auth-form").style.display = "none";
      document.getElementById("auth-signed").style.display = "block";
      document.getElementById("auth-user-email").textContent = "Signed in as " + STATE.session.email;
    } else {
      btn.textContent = "Cloud Sync / Sign In";
      document.getElementById("auth-form").style.display = "block";
      document.getElementById("auth-signed").style.display = "none";
    }
  }

  function hasSupa() {
    if (!CFG.SUPABASE_URL || !CFG.SUPABASE_ANON_KEY) {
      document.getElementById("auth-msg").textContent = "Supabase credentials missing in config.js — Guest Mode works 100% locally.";
      return false;
    }
    return true;
  }

  async function supaSignIn() {
    if (!hasSupa()) return;
    const email = document.getElementById("auth-email").value.trim();
    const password = document.getElementById("auth-pass").value;
    const r = await fetch(`${CFG.SUPABASE_URL}/auth/v1/token?grant_type=password`, {
      method: "POST", headers: { apikey: CFG.SUPABASE_ANON_KEY, "Content-Type": "application/json" },
      body: JSON.stringify({ email, password }),
    }).then((x) => x.json());
    if (r.access_token) {
      STATE.session = { access_token: r.access_token, refresh_token: r.refresh_token, email };
      localStorage.setItem(AUTH_KEY, JSON.stringify(STATE.session));
      updateAuthUi();
      closeModals();
      await loadProfiles();
    } else {
      document.getElementById("auth-msg").textContent = r.error_description || r.msg || "Sign in failed";
    }
  }

  async function supaSignUp() {
    if (!hasSupa()) return;
    const email = document.getElementById("auth-email").value.trim();
    const password = document.getElementById("auth-pass").value;
    const r = await fetch(`${CFG.SUPABASE_URL}/auth/v1/signup`, {
      method: "POST", headers: { apikey: CFG.SUPABASE_ANON_KEY, "Content-Type": "application/json" },
      body: JSON.stringify({ email, password }),
    }).then((x) => x.json());
    document.getElementById("auth-msg").textContent = r.access_token ? "Account created! Click Sign In." : (r.msg || "Check email to verify your account.");
  }

  async function supaMagicLink() {
    if (!hasSupa()) return;
    const email = document.getElementById("auth-email").value.trim();
    await fetch(`${CFG.SUPABASE_URL}/auth/v1/otp`, {
      method: "POST", headers: { apikey: CFG.SUPABASE_ANON_KEY, "Content-Type": "application/json" },
      body: JSON.stringify({ email }),
    });
    document.getElementById("auth-msg").textContent = "Magic link sent! Check your inbox.";
  }

  function supaSignOut() {
    STATE.session = null;
    localStorage.removeItem(AUTH_KEY);
    updateAuthUi();
    STATE.activeId = "sample";
    loadProfiles();
  }

  // ---------------- Interactive Chart & Timeline Sub-controls ----------------
  function setVedicStyle(st) { STATE.vedicStyle = st; renderCurrentPage(); }
  function setVarga(vg) { STATE.varga = vg; renderCurrentPage(); }
  function selectHouse(h) { STATE.selectedHouse = Number(h); renderCurrentPage(); }
  function setChartSub(sub) { STATE.chartSub = sub; renderCurrentPage(); }
  function setTimelineSub(sub) { STATE.timelineSub = sub; renderCurrentPage(); }
  function toggleDasha(idx) {
    STATE.openMdIdx = (STATE.openMdIdx === idx) ? -1 : idx;
    renderCurrentPage();
  }
  function inspectDay(idx) {
    STATE.selectedWeekDayIdx = idx;
    renderCurrentPage();
  }

  async function runTimeMachine(dateOverride) {
    const dt = dateOverride || document.getElementById("tm-date-input")?.value || STATE.tmDate;
    if (!dt) return;
    STATE.tmDate = dt;
    const r = await apiJson("/api/date", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ date: dt, profile: STATE.activeProfileObj }),
    });
    STATE.tmData = r.date_analysis;
    if (STATE.route !== "time-machine") go("time-machine");
    else renderCurrentPage();
  }

  // ---------------- AI Chat Feeds & Accuracy Calibrator ----------------
  function welcomeHtml() {
    const p = STATE.chart ? STATE.chart.profile : null;
    const who = p ? `<strong>${esc(p.name)}</strong> (${esc(p.dob)})` : "your active blueprint";
    return `<div class="msg bot md">
      <h3>Vidyut AI Copilot</h3>
      <p>Grounded strictly in computed celestial telemetry &amp; Pulse Windows for ${who}. Runs locally via <strong>Browser WebLLM (WebGPU · Free Unlimited)</strong> or instant <strong>Vidyut Core Engine</strong>.</p>
    </div>`;
  }

  function renderChatFeeds() {
    const msgsHtml = STATE.history.length
      ? STATE.history.map((m) => {
          if (m.role === "user") return `<div class="msg user">${esc(m.content)}</div>`;
          const datesHtml = (m.live_dates_computed || []).map((d) => `<span class="pill">${esc(d)}</span>`).join("");
          const bBadge = m.backend_used ? `<span class="pill">${esc(m.backend_used)}</span>` : "";
          return `<div class="msg bot md">${VidyutAI.mdToHtml(m.content)}<div class="meta">${bBadge}${datesHtml}</div></div>`;
        }).join("")
      : welcomeHtml();

    ["copilot-feed", "studio-feed"].forEach((id) => {
      const el = document.getElementById(id);
      if (el) {
        el.innerHTML = msgsHtml;
        el.scrollTop = el.scrollHeight;
      }
    });
    VidyutAI.syncUiBadges();
  }

  function clearChat() {
    STATE.history = [];
    if (!STATE.session || STATE.activeId === "sample") {
      VidyutAI.saveGuestChats(STATE.activeId, []);
    }
    renderChatFeeds();
  }

  async function submitChat(ev, source) {
    ev.preventDefault();
    const inp = document.getElementById(source === "studio" ? "studio-input" : "copilot-input");
    const q = inp ? inp.value.trim() : "";
    if (!q) return;
    inp.value = "";

    STATE.history.push({ role: "user", content: q });
    renderChatFeeds();

    const feedIds = ["copilot-feed", "studio-feed"];
    const tempBubbles = feedIds.map((fid) => {
      const f = document.getElementById(fid);
      if (!f) return null;
      const b = document.createElement("div");
      b.className = "msg bot md";
      b.innerHTML = `<p class="sub">Calibrating celestial voltage context...</p>`;
      f.appendChild(b);
      f.scrollTop = f.scrollHeight;
      return b;
    });

    try {
      const res = await VidyutAI.ask({
        query: q,
        state: STATE,
        apiUrl,
        onStatus: (txt) => tempBubbles.forEach((b) => { if (b) b.innerHTML = `<p class="sub">${esc(txt)}</p>`; }),
        onToken: (partial) => tempBubbles.forEach((b) => {
          if (b) {
            b.innerHTML = VidyutAI.mdToHtml(partial);
            b.parentElement.scrollTop = b.parentElement.scrollHeight;
          }
        }),
      });
      STATE.history.push({
        role: "assistant",
        content: res.reply,
        backend_used: res.backend_used,
        live_dates_computed: res.live_dates_computed || [],
      });
      if (!STATE.session || STATE.activeId === "sample") {
        VidyutAI.saveGuestChats(STATE.activeId, STATE.history);
      }
      renderChatFeeds();
    } catch (err) {
      tempBubbles.forEach((b) => { if (b) b.innerHTML = `<p style="color:var(--red);">${esc(err.message)}</p>`; });
    }
  }

  function askQuick(promptText) {
    if (STATE.route !== "ai-guide") toggleCopilot(true);
    const inp = document.getElementById(STATE.route === "ai-guide" ? "studio-input" : "copilot-input");
    if (inp) {
      inp.value = promptText;
      submitChat(new Event("submit"), STATE.route === "ai-guide" ? "studio" : "copilot");
    }
  }

  async function submitFeedback(ev) {
    ev.preventDefault();
    const topic = document.getElementById("fb-topic").value.trim() || "Daily Reading";
    const rating = document.getElementById("fb-rating").value;
    const note = document.getElementById("fb-note").value.trim();
    const msgEl = document.getElementById("fb-msg");

    if (!STATE.session || !STATE.session.access_token) {
      msgEl.textContent = "Sign in via Cloud Sync (Supabase RLS) to persist calibration ratings to Postgres.";
      return;
    }
    try {
      const r = await authedJson("/api/me/feedback", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          profile_id: STATE.activeId !== "sample" ? STATE.activeId : null,
          topic, rating, note,
        }),
      });
      if (r.saved) STATE.feedback.unshift(r.saved);
      document.getElementById("fb-note").value = "";
      msgEl.textContent = "Saved to Supabase calibration_feedback!";
      renderCurrentPage();
    } catch (err) {
      msgEl.textContent = err.message || "Save failed.";
    }
  }

  function exportDossier() {
    if (!STATE.chart || !STATE.horizons) return;
    const c = STATE.chart, p = c.profile, h = STATE.horizons;
    const md = [
      `# Vidyut Celestial Blueprint Dossier: ${p.name}`,
      `- Birth: ${p.dob} ${p.time} (TZ UTC${p.tz >= 0 ? "+" : ""}${p.tz}, Solar Time ${p.tst}) at ${p.place} [${p.lat}, ${p.lon}]`,
      `- Rising Anchor: ${c.parashari.lagna.dms} | Emotional Core: ${c.parashari.grahas.Moon.dms} (Star Zone: ${c.parashari.panchanga.nakshatra})`,
      `- 4-Pillar Elements: ${c.bazi.pillars.map((x) => `${x.name} ${x.zh} ${x.py}`).join(" | ")} | Balancing Elements: ${c.bazi.useful_gods.join(", ")}`,
      `- Operating Style: ${c.human_design.type} (${c.human_design.profile}) | Compass: ${c.human_design.authority} | Theme: ${c.human_design.incarnation_cross}`,
      `- Solar Grid: ${c.hellenistic.sect} | Horizon Rise ${c.hellenistic.asc} | Flow Point ${c.hellenistic.lot_of_fortune.dms} | Drive Point ${c.hellenistic.lot_of_spirit.dms}`,
      ``,
      `## Signal Blend Highlights`,
      ...STATE.best_combo.map((b) => `- **${b.title}** (${b.combo}): ${b.summary}`),
      ``,
      `## Pulse Window (${h.ref_date})`,
      `- Daily Vidyut Charge: ${h.daily.score}/100 (${h.daily.vibe}) | Moon ${h.daily.moon_sign} (Sector ${h.daily.moon_house_lagna}) | Star Beat: ${h.daily.tarabala}`,
      `- Year ${h.yearly.year} Orbit: Year Anchor ${h.yearly.varsha_lagna} | Focus Zone ${h.yearly.muntha} | Element Cycle ${h.yearly.bazi.annual_pillar}`,
    ].join("\n");

    const blob = new Blob([md], { type: "text/markdown;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `Vidyut_${p.name.replace(/\W+/g, "_")}_${p.dob}.md`;
    a.click();
    URL.revokeObjectURL(url);
  }

  // ---------------- Page Renderers (8 Distinct Full-Scale Workspaces) ----------------
  function bindHouseClicks(container) {
    container.querySelectorAll(".k-house[data-house]").forEach((el) => {
      el.addEventListener("click", () => selectHouse(el.getAttribute("data-house")));
    });
  }

  function vibeBadge(score, compact) {
    const label = score >= 74 ? "Peak Charge" : (score >= 54 ? "Steady Current" : "Recharge Mode");
    const cls = score >= 74 ? "green" : (score >= 54 ? "yellow" : "red");
    if (compact) return `<span class="pill compact ${cls}">${score}</span>`;
    return `<span class="pill ${cls}">${label} &middot; ${score}</span>`;
  }

  function renderOverview(root) {
    const c = STATE.chart, h = STATE.horizons, d = h.daily, y = h.yearly, w = h.weekly, m = h.monthly;
    const p = c.profile, pa = c.parashari, bz = c.bazi, hd = c.human_design;
    const activeV = STATE.horizons.monthly.vimshottari_start;

    root.innerHTML = `
      <div class="hero-banner">
        <div>
          <div class="card-kicker">Vidyut Command Deck · ${esc(p.place)}</div>
          <h1 style="font-size:28px; margin-bottom:6px;">${esc(p.name)}'s Command Deck</h1>
          <p class="sub mb-16">
            <strong>${esc(pa.lagna.sign_name)}</strong> Rising Anchor &middot;
            <strong>${esc(pa.rashi.sign_name)}</strong> Core Mind (${esc(pa.panchanga.nakshatra)}) &middot;
            Element Core <strong>${esc(bz.day_master)}</strong> &middot;
            <strong>${esc(hd.type)}</strong> (${esc(hd.profile)})
          </p>
          <div style="display:flex; gap:8px; flex-wrap:wrap;">
            <button class="btn blue" onclick="VidyutApp.go('charts')">Explore Sky Blueprints</button>
            <button class="btn yellow" onclick="VidyutApp.go('today')">Daily Power Windows</button>
            <button class="btn green" onclick="VidyutApp.go('timelines')">Open Life Chapters</button>
            <button class="btn" onclick="VidyutApp.exportDossier()">Export Dossier (.md)</button>
          </div>
        </div>
        <div style="display:flex; align-items:center; gap:14px; flex-wrap:wrap; justify-content:center;">
          ${VidyutSVG.brandDoodleHeroSvg()}
          <div style="text-align:center;">
            ${VidyutSVG.cosmicGaugeSvg(d.score)}
            <div>${vibeBadge(d.score)}</div>
          </div>
        </div>
      </div>

      <div class="grid-4 mb-16">
        <div class="card yellow card-hover" onclick="VidyutApp.go('today')" style="cursor:pointer;">
          <div class="card-kicker">Today · ${esc(d.weekday)} ${esc(d.date)}</div>
          <div style="display:flex; align-items:center; justify-content:space-between;">
            <div>
              <h3>${esc(d.moon_sign)} Moon</h3>
              <p class="sub">${esc(d.panchanga.tithi)}<br>Apex Spark: <strong class="mono">${esc(d.abhijit_muhurta)}</strong></p>
            </div>
            ${VidyutSVG.moonPhaseSvg(d.moon_illum_pct, d.moon_phase)}
          </div>
        </div>

        <div class="card green card-hover" onclick="VidyutApp.go('planner')" style="cursor:pointer;">
          <div class="card-kicker">This Week (${w.avg_score}/100 avg)</div>
          <h3>Peak Day: ${esc(w.best_day.weekday)} (${w.best_day.score})</h3>
          <p class="sub">${esc(w.best_day.date)} &middot; ${esc(w.best_day.reason)}<br>Moon Peaks This Month: <strong>${m.lunations.length}</strong></p>
        </div>

        <div class="card purple card-hover" onclick="VidyutApp.go('timelines')" style="cursor:pointer;">
          <div class="card-kicker">Active Life Chapter</div>
          <h3>${esc(activeV.md)}-${esc(activeV.ad)}-${esc(activeV.pd)}</h3>
          <p class="sub">Spotlight: <strong>Sector ${y.hellenistic_bday.profection_house} ${esc(y.hellenistic_bday.profection_sign)}</strong><br>10-Yr Wind: <strong>${esc(y.bazi.da_yun)}</strong></p>
        </div>

        <div class="card blue card-hover" onclick="VidyutApp.go('yearly')" style="cursor:pointer;">
          <div class="card-kicker">Year ${y.year} Orbit</div>
          <h3>${esc(y.bazi.annual_pillar)}</h3>
          <p class="sub">Focus Zone: <strong>${esc(y.muntha)}</strong><br>Orbit Shift: <strong>Age ${y.lal_kitab.running_age}</strong></p>
        </div>
      </div>

      <h2 class="mb-16">Signal Blend Highlights Across Calibrated Engines</h2>
      <div class="grid-2 mb-16">
        ${STATE.best_combo.map((b, i) => {
          const tones = ["blue", "purple", "yellow", "green", ""];
          return `<div class="card ${tones[i % tones.length]}">
            <div class="card-kicker">${esc(b.combo)}</div>
            <h3 style="margin-bottom:6px;">${esc(b.title)}</h3>
            <p style="font-size:13.5px;">${esc(b.summary)}</p>
          </div>`;
        }).join("")}
      </div>

      <div class="card">
        <div class="card-head">
          <div>
            <div class="card-kicker">Year ${y.year} Trajectory</div>
            <h3>12-Month Vidyut Charge Wave</h3>
          </div>
          <button class="btn sm" onclick="VidyutApp.go('yearly')">Full Annual Orbit &rarr;</button>
        </div>
        <div class="svg-stage">${VidyutSVG.renderEnergyWaveSvg(y.monthly_curve, Number(STATE.refDate.slice(5, 7)))}</div>
      </div>
    `;
  }

  function renderToday(root) {
    const d = STATE.horizons.daily;
    const br = d.score_breakdown || {};
    const breakdownRows = [
      ["Star Beat", br.tarabala || 0],
      ["Mind Sync", br.chandrabala || 0],
      ["Zone Battery", br.sav || 0],
      ["Element Fit", br.bazi || 0],
      ["Day Climate", br.officer || 0],
      ["Orbit Pulses", br.transits || 0],
    ];

    root.innerHTML = `
      <div class="hero-banner">
        <div>
          <div class="card-kicker">Daily Voltage, Power Windows &amp; Hourly Currents · ${esc(d.date)}</div>
          <h1 style="font-size:27px;">${esc(d.weekday)} &middot; ${esc(d.vibe)}</h1>
          <p class="sub">${esc(d.moon_phase)} (${d.moon_illum_pct}% illuminated) in <strong>${esc(d.moon_sign)}</strong> (Sector ${d.moon_house_lagna}) &middot; Sun in <strong>${esc(d.sun_sign)}</strong> &middot; Day Conductor: <strong>${esc(d.vara_lord)}</strong></p>
        </div>
        <div style="display:flex; align-items:center; gap:14px;">
          ${VidyutSVG.moonPhaseSvg(d.moon_illum_pct, d.moon_phase)}
          ${VidyutSVG.cosmicGaugeSvg(d.score)}
        </div>
      </div>

      <div class="grid-2 mb-16">
        <div class="card blue">
          <div class="card-kicker">Daily Power Windows</div>
          <table class="data-table">
            <tr><th>Window</th><th>Local Time</th><th>Best Use</th></tr>
            <tr><td><strong>Dawn Focus Slot</strong></td><td class="mono">${esc(d.brahma_muhurta)}</td><td>Reflection, deep study, planning</td></tr>
            <tr><td><strong>Light Span</strong></td><td class="mono">${esc(d.sunrise)} / ${esc(d.sunset)}</td><td>Daylight cycle</td></tr>
            <tr><td><strong>Apex Spark Slot</strong></td><td class="mono">${esc(d.abhijit_muhurta)}</td><td>Peak launches &amp; bold outreach</td></tr>
            <tr><td><strong>Static Drift Slot</strong></td><td class="mono">${esc(d.rahu_kalam)}</td><td>Avoid risky deals &amp; sudden bets</td></tr>
            <tr><td><strong>Routine Flow Slot</strong></td><td class="mono">${esc(d.gulika_kalam)}</td><td>Maintenance &amp; repeating work</td></tr>
            <tr><td><strong>Slow Check Slot</strong></td><td class="mono">${esc(d.yamaganda)}</td><td>Review &amp; double-check details</td></tr>
          </table>
        </div>

        <div class="card yellow">
          <div class="card-kicker">Vidyut Charge Breakdown (Base ${br.baseline || 50} &rarr; ${d.score})</div>
          <p class="sub mb-16"><strong>5-Beat Sky Pulse:</strong> ${esc(d.panchanga.tithi)} &middot; ${esc(d.panchanga.nakshatra)} &middot; ${esc(d.panchanga.yoga)} Sync &middot; ${esc(d.panchanga.karana)} Gate</p>
          ${breakdownRows.map(([k, val]) => {
            const pct = Math.min(100, Math.abs(val) * 7);
            const col = val >= 0 ? "var(--green)" : "var(--red)";
            return `<div class="bar-row">
              <span style="width:110px;">${esc(k)}</span>
              <div class="bar-track"><div class="bar-fill" style="width:${pct}%; background:${col};"></div></div>
              <span class="mono" style="width:44px; text-align:right; color:${col};">${val >= 0 ? "+" : ""}${val}</span>
            </div>`;
          }).join("")}
          <p class="sub" style="margin-top:8px;"><strong>Star Beat:</strong> ${esc(d.tarabala)} &middot; <strong>Mind Sync:</strong> Sector ${d.chandrabala_house} (${esc(d.chandrabala_status)}) &middot; <strong>Zone Battery:</strong> ${d.sav_bindus} pts</p>
        </div>
      </div>

      <div class="grid-2 mb-16">
        <div class="card green">
          <div class="card-kicker">Today's Peak-Voltage Moves</div>
          <ul style="margin-left:18px; font-size:13.5px;">${d.dos.map((x) => `<li>${esc(x)}</li>`).join("") || "<li>Steady execution of scheduled work.</li>"}</ul>
          <p class="sub" style="margin-top:10px;"><strong>Short-Range Orbit Hits:</strong> ${esc((d.inner_hits || []).join(" | ") || "Quiet sky today")}</p>
        </div>

        <div class="card red">
          <div class="card-kicker">Element Stamp &amp; Watch-Outs</div>
          <p style="font-size:14px; font-weight:700; margin-bottom:6px;">${esc(d.bazi_day_pillar)} (${esc(d.bazi_ten_god)}) &middot; Climate: ${esc(d.day_officer)}</p>
          <p class="sub" style="margin-bottom:8px;"><strong>Element Signals:</strong> ${esc((d.bazi_tags || []).join(", ") || "Balanced elemental flow")}</p>
          <ul style="margin-left:18px; font-size:13.5px;">${d.watch_outs.map((x) => `<li>${esc(x)}</li>`).join("") || "<li>No major friction warnings today.</li>"}</ul>
        </div>
      </div>

      <div class="card">
        <div class="card-head">
          <div>
            <div class="card-kicker">Daytime Energy Shifts</div>
            <h3>12 Hourly Currents (${esc(d.sunrise)} &rarr; ${esc(d.sunset)})</h3>
          </div>
          <button class="btn sm blue" onclick="VidyutApp.askQuick('Analyze my Apex Spark, Hourly Currents, and cautions for ${esc(d.date)}')">Ask Copilot About Today</button>
        </div>
        <div class="grid-4">
          ${(d.horas || []).map((hr, idx) => `<div class="heat-cell ${idx % 2 === 0 ? 'heat-hi' : ''}">
            <div class="sub">Current #${idx + 1}</div>
            <strong>${esc(hr.planet)}</strong>
            <div class="mono sub">${esc(hr.window)}</div>
          </div>`).join("")}
        </div>
      </div>
    `;
  }

  function renderPlanner(root) {
    const w = STATE.horizons.weekly, m = STATE.horizons.monthly;
    const selDay = w.days[STATE.selectedWeekDayIdx] || w.days[0];
    const blanks = Array.from({ length: m.first_weekday || 0 }).map(() => `<div class="cal-cell empty"></div>`).join("");
    const heatCells = (m.daily_scores || []).map((cell) => {
      const cls = cell.score >= 74 ? "green" : (cell.score >= 54 ? "yellow" : "red");
      const active = cell.date === STATE.refDate ? "active" : "";
      return `<div class="cal-cell ${cls} ${active}" title="${esc(cell.date)} · ${cell.score}/100 · ${esc(cell.moon_sign)} Moon" onclick="VidyutApp.setDate('${esc(cell.date)}')">
        <span class="cal-day">${cell.day}</span>
        <span class="cal-score">${cell.score}</span>
      </div>`;
    }).join("");

    root.innerHTML = `
      <div class="grid-2 mb-16">
        <div class="card green">
          <div class="card-kicker">7-Day Wave (${esc(w.start_date)} to ${esc(w.end_date)})</div>
          <h2>Peak Day: ${esc(w.best_day.weekday)} (${w.best_day.score}/100)</h2>
          <p class="sub">${esc(w.best_day.date)} &middot; ${esc(w.best_day.reason)}</p>
        </div>
        <div class="card purple">
          <div class="card-kicker">Weekly Avg ${w.avg_score}/100</div>
          <h2>Recharge Day: ${esc(w.rest_day.weekday)} (${w.rest_day.score}/100)</h2>
          <p class="sub">${esc(w.rest_day.date)} &middot; ${esc(w.rest_day.reason)}</p>
        </div>
      </div>

      <div class="card mb-16">
        <div class="card-head">
          <div>
            <div class="card-kicker">Interactive Wave &amp; Daily Cards &mdash; Click Any Day To Inspect</div>
            <h3>7-Day Vidyut Charge Wave</h3>
          </div>
        </div>
        <div class="svg-stage mb-16">${VidyutSVG.renderWeeklyWaveSvg(w.days, STATE.selectedWeekDayIdx)}</div>
        <div class="grid-7">
          ${w.days.map((day, idx) => {
            const active = idx === STATE.selectedWeekDayIdx;
            const vibeWord = day.score >= 74 ? "Peak Charge" : (day.score >= 54 ? "Steady Current" : "Recharge Mode");
            return `<div class="card ${active ? 'yellow' : ''} card-hover" style="padding:11px; cursor:pointer;" onclick="VidyutApp.inspectDay(${idx})">
              <div style="display:flex; justify-content:space-between; align-items:center; gap:6px;">
                <strong>${esc(day.weekday.slice(0, 3))}</strong>
                ${vibeBadge(day.score, true)}
              </div>
              <div style="font-size:11px; font-weight:800; color:var(--muted); margin-top:2px;">${vibeWord}</div>
              <div class="mono sub" style="margin:3px 0;">${esc(day.date)}</div>
              <p style="font-size:12px;"><strong>${esc(day.moon_sign)}</strong> (Sector ${day.moon_house_lagna})<br>${esc(day.panchanga.nakshatra)}<br>${esc(day.tarabala.split(" (")[0])}<br>${esc(day.bazi_day_pillar)}</p>
            </div>`;
          }).join("")}
        </div>
      </div>

      <div class="card blue mb-16">
        <div class="card-head">
          <div>
            <div class="card-kicker">Selected Day Inspector</div>
            <h3>${esc(selDay.weekday)} ${esc(selDay.date)} &mdash; Charge ${selDay.score}/100</h3>
          </div>
          <button class="btn sm" onclick="VidyutApp.setDate('${esc(selDay.date)}'); VidyutApp.go('today');">Open in Daily Voltage &rarr;</button>
        </div>
        <div class="grid-3">
          <div><strong>Sky Pulse &amp; Moon</strong><p class="sub">${esc(selDay.panchanga.tithi)} &middot; ${esc(selDay.panchanga.nakshatra)}<br>Star Beat: ${esc(selDay.tarabala)}<br>Zone Battery: ${selDay.sav_bindus} pts</p></div>
          <div><strong>Power Windows</strong><p class="sub">Apex Spark: <span class="mono">${esc(selDay.abhijit_muhurta)}</span><br>Static Drift: <span class="mono">${esc(selDay.rahu_kalam)}</span><br>Element: ${esc(selDay.bazi_day_pillar)} (${esc(selDay.day_officer)})</p></div>
          <div><strong>Action &amp; Caution</strong><p class="sub">${esc((selDay.dos || [])[0] || "Steady work")}<br>${esc((selDay.watch_outs || [])[0] || "Balanced currents")}</p></div>
        </div>
      </div>

      <div class="card mb-16">
        <div class="card-head">
          <div>
            <div class="card-kicker">${esc(m.month_label)} &middot; Full-Month Charge Heatmap &middot; Avg ${m.avg_score}/100</div>
            <h3>Click Any Calendar Date To Recalculate Daily Voltage</h3>
          </div>
        </div>
        <div class="cal-heatmap-head">
          <div>Mon</div><div>Tue</div><div>Wed</div><div>Thu</div><div>Fri</div><div>Sat</div><div>Sun</div>
        </div>
        <div class="cal-heatmap-grid">${blanks}${heatCells}</div>
      </div>

      <div class="grid-2">
        <div class="card yellow">
          <div class="card-kicker">${esc(m.month_label)} · Monthly Avg ${m.avg_score}/100</div>
          <h3 class="mb-16">Moon Peaks &amp; Eclipse Radar</h3>
          ${m.lunations.map((l) => `<div style="margin-bottom:10px; padding-bottom:8px; border-bottom:1.5px dashed var(--dot);">
            <strong>${esc(l.kind)}</strong> (<span class="mono">${esc(l.datetime)}</span>)
            ${l.eclipse_window ? '<span class="pill red">ECLIPSE WINDOW</span>' : ''}
            <div class="sub">Star Sky: ${esc(l.sidereal)} (Core Sector ${l.sidereal_house}) &middot; Solar Grid: ${esc(l.tropical)} (Sector ${l.ws_house})</div>
          </div>`).join("") || '<p class="sub">No primary moon peaks inside window.</p>'}
        </div>

        <div class="card">
          <div class="card-kicker">Macro Shifts Inside ${esc(m.month_label)}</div>
          <p style="font-size:13.5px;"><strong>Month Element Stamp:</strong> ${esc(m.bazi_month_pillar)}</p>
          <p class="sub" style="margin:4px 0 8px;"><strong>Season-Line Shift:</strong> ${esc(m.jie_transition || "Continuous inside single month wave")}</p>
          <p style="font-size:13.5px;"><strong>Chapter Handoff:</strong><br>
          ${esc(m.vimshottari_start.md)}-${esc(m.vimshottari_start.ad)}-${esc(m.vimshottari_start.pd)} &rarr; ${esc(m.vimshottari_end.md)}-${esc(m.vimshottari_end.ad)}-${esc(m.vimshottari_end.pd)}</p>
          <p style="font-size:13.5px; margin-top:8px;"><strong>Drive Tide:</strong> ${esc(m.hellenistic.zr_spirit.l1)} / ${esc(m.hellenistic.zr_spirit.l2)} (${esc(m.hellenistic.zr_spirit.l2_range)})</p>
          <hr style="border:none; border-top:1.5px dashed var(--dot); margin:10px 0;">
          <p class="sub"><strong>Sign Transitions:</strong> ${esc((m.ingresses || []).join(" | ") || "No major planet sign changes")}</p>
        </div>
      </div>
    `;
  }

  function renderYearly(root) {
    const y = STATE.horizons.yearly;
    const lk = y.lal_kitab || STATE.chart.lal_kitab.current_varshaphal;

    root.innerHTML = `
      <div class="hero-banner">
        <div>
          <div class="card-kicker">Annual Orbit &amp; Solar Reset</div>
          <h1 style="font-size:28px;">Year ${y.year} Master Clocks</h1>
          <p class="sub">Annual Solar Reset: <span class="mono">${esc(y.solar_return_dt)}</span> &middot; Year Anchor <strong>${esc(y.varsha_lagna)}</strong> &middot; Focus Zone <strong>${esc(y.muntha)}</strong></p>
        </div>
        <div style="display:flex; gap:8px; align-items:center;">
          <button class="btn" onclick="VidyutApp.stepYear(-1)">&larr; ${y.year - 1}</button>
          <span class="pill yellow" style="font-size:15px; padding:7px 14px;">${y.year}</span>
          <button class="btn" onclick="VidyutApp.stepYear(1)">${y.year + 1} &rarr;</button>
        </div>
      </div>

      <div class="card mb-16">
        <div class="card-head">
          <div>
            <div class="card-kicker">12-Month Vidyut Charge Curve</div>
            <h3>${y.year} Energy Wave</h3>
          </div>
          <button class="btn sm blue" onclick="VidyutApp.askQuick('Give me a deep yearly forecast for ${y.year} including career, slow transits, and my Annual Orbit Shift')">Ask Copilot About ${y.year}</button>
        </div>
        <div class="svg-stage">${VidyutSVG.renderEnergyWaveSvg(y.monthly_curve, null)}</div>
      </div>

      <div class="grid-3 mb-16">
        <div class="card purple">
          <div class="card-kicker">Annual Spotlight · Age ${y.hellenistic_bday.completed_age}</div>
          <h3>Spotlight Sector ${y.hellenistic_bday.profection_house} (${esc(y.hellenistic_bday.profection_sign)})</h3>
          <p class="sub">Year Guide: <strong>${esc(y.hellenistic_bday.lord_of_year)}</strong><br>
          Drive Tide: ${esc(y.hellenistic_bday.zr_spirit?.l1 || "?")} / ${esc(y.hellenistic_bday.zr_spirit?.l2 || "?")}<br>
          Alt Chapter Clock: <strong>${esc(y.ashtottari_mid.md)}</strong></p>
        </div>

        <div class="card green">
          <div class="card-kicker">Annual Element Cycle (Reset ${esc(y.bazi.lichun)})</div>
          <h3>${esc(y.bazi.annual_pillar)}</h3>
          <p class="sub">${esc(y.bazi.ten_god)} &middot; ${esc(y.bazi.nayin)}<br>
          Active 10-Year Wind: <strong>${esc(y.bazi.da_yun)}</strong><br>
          Signals: ${esc((y.bazi.alerts || []).join("; ") || "Steady elemental flow")}</p>
        </div>

        <div class="card blue">
          <div class="card-kicker">Slow Orbit Shifts &amp; Chapters</div>
          <p style="font-size:13px;"><strong>Saturn:</strong> ${esc(y.slow_transits.saturn)}<br>
          <strong>Jupiter:</strong> ${esc(y.slow_transits.jupiter)}<br>
          <strong>Jan:</strong> ${esc(y.vimshottari.jan.md)}-${esc(y.vimshottari.jan.ad)}-${esc(y.vimshottari.jan.pd)}<br>
          <strong>Jul:</strong> ${esc(y.vimshottari.jul.md)}-${esc(y.vimshottari.jul.ad)}-${esc(y.vimshottari.jul.pd)}<br>
          <strong>Dec:</strong> ${esc(y.vimshottari.dec.md)}-${esc(y.vimshottari.dec.ad)}-${esc(y.vimshottari.dec.pd)}</p>
        </div>
      </div>

      <div class="card yellow">
        <div class="card-kicker">Annual Orbit Shift (Running Age ${lk.running_age})</div>
        <h3 class="mb-16">Shifted Planet Sectors For This Year</h3>
        <p class="sub mb-16">Power House Planets: <strong>${esc((lk.pakka_active || []).join(", ") || "None")}</strong> &middot; Peak Boost Planets: <strong>${esc((lk.uchcha_active || []).join(", ") || "None")}</strong></p>
        <div class="grid-4">
          ${Object.entries(lk.houses || {}).map(([pl, hh]) => `<div class="heat-cell ${(lk.pakka_active || []).includes(pl) ? 'heat-hi' : ''}">
            <strong>${esc(pl)}</strong> &rarr; <span class="mono">Sector ${hh}</span>
          </div>`).join("")}
        </div>
      </div>
    `;
  }

  function renderCharts(root) {
    const c = STATE.chart, pa = c.parashari, bz = c.bazi, hd = c.human_design, hell = c.hellenistic;
    const isD9 = STATE.varga === "D9";
    const selH = STATE.selectedHouse || 1;
    const signInSelH = ((isD9 ? (() => {
      const s = pa.lagna.sign;
      const pada = Math.floor((pa.lagna.lon % 30) / (30 / 9));
      return ({ 0: 0, 1: 9, 2: 6, 3: 3 }[s % 4] + pada) % 12;
    })() : pa.lagna.sign) + selH - 1) % 12;
    const SIGN_NAMES = ["Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo", "Libra", "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces"];
    const plsInSel = Object.entries(pa.grahas).filter(([, g]) => (isD9 ? g.d9_house : g.house) === selH);

    const vedicHtml = `
      <div class="card mb-16">
        <div class="card-head">
          <div>
            <div class="card-kicker">Click Any Sector (S1–S12) To Inspect Planet Coordinates</div>
            <h3>Sky Sector Grid (${isD9 ? "Deep Inner Layer · D9" : "Core Star Sky · D1"} &middot; Shift ${esc(pa.ayanamsa)})</h3>
          </div>
          <div style="display:flex; gap:8px; flex-wrap:wrap;">
            <div class="seg-tabs">
              <button class="seg-tab ${STATE.vedicStyle === 'north' ? 'active' : ''}" onclick="VidyutApp.setVedicStyle('north')">Diamond View</button>
              <button class="seg-tab ${STATE.vedicStyle === 'south' ? 'active' : ''}" onclick="VidyutApp.setVedicStyle('south')">Square Grid</button>
            </div>
            <div class="seg-tabs">
              <button class="seg-tab ${STATE.varga === 'D1' ? 'active' : ''}" onclick="VidyutApp.setVarga('D1')">Core Sky (D1)</button>
              <button class="seg-tab ${STATE.varga === 'D9' ? 'active' : ''}" onclick="VidyutApp.setVarga('D9')">Deep Layer (D9)</button>
            </div>
          </div>
        </div>
        <div class="grid-2">
          <div class="svg-stage" id="vedic-chart-stage">
            ${STATE.vedicStyle === "north"
              ? VidyutSVG.renderNorthIndianKundali(pa, STATE.varga, selH)
              : VidyutSVG.renderSouthIndianKundali(pa, STATE.varga, selH)}
          </div>
          <div>
            <div class="card blue mb-16" style="box-shadow:none;">
              <div class="card-kicker">Sector ${selH} Inspector · ${SIGN_NAMES[signInSelH]}</div>
              <h3>Zone Battery: ${pa.sav_by_house[selH]} pts</h3>
              ${plsInSel.length
                ? plsInSel.map(([pn, g]) => `<p style="font-size:13px; margin-top:4px;"><strong>${esc(pn)}</strong> <span class="mono">${esc(g.dms)}</span> &middot; ${esc(g.dignity)} &middot; Star Zone: ${esc(g.nakshatra)} (${g.pada})</p>`).join("")
                : '<p class="sub">No planets occupy this sector in ' + (isD9 ? 'Deep Layer' : 'Core Sky') + '.</p>'}
            </div>
            <table class="data-table">
              <tr><th>Planet</th><th>Position</th><th>Sec</th><th>Inner Sign</th><th>Power State</th></tr>
              ${Object.entries(pa.grahas).map(([k, v]) => `<tr>
                <td><strong>${esc(k)}</strong>${v.retro && k !== 'Rahu' && k !== 'Ketu' ? ' <span class="pill red" style="padding:1px 5px;">R</span>' : ''}</td>
                <td class="mono">${esc(v.dms)}</td>
                <td>S${v.house}</td>
                <td>${esc(v.d9_sign_name)}</td>
                <td>${esc(v.dignity)}</td>
              </tr>`).join("")}
            </table>
          </div>
        </div>
      </div>
    `;

    const hellHtml = `
      <div class="card mb-16">
        <div class="card-head">
          <div>
            <div class="card-kicker">Solar-Grid Wheel &amp; Focus Points</div>
            <h3>Orbit Mandala &amp; Aspect Grid (${esc(hell.sect)} Sky)</h3>
          </div>
          <span class="pill yellow">Rise ${esc(hell.asc)} · Peak ${esc(hell.mc)}</span>
        </div>
        <div class="grid-2">
          <div class="svg-stage">${VidyutSVG.renderHellenisticWheel(c)}</div>
          <div>
            <p class="sub mb-16"><strong>Flow Point:</strong> <span class="mono">${esc(hell.lot_of_fortune.dms)}</span><br>
            <strong>Drive Point:</strong> <span class="mono">${esc(hell.lot_of_spirit.dms)}</span></p>
            <table class="data-table mb-16">
              <tr><th>Orbit Link (&lt;= 4&deg;)</th><th>Spread</th></tr>
              ${(c.western_aspects || []).slice(0, 12).map((a) => `<tr><td><strong>${esc(a.a)}</strong> ${esc(a.aspect)} <strong>${esc(a.b)}</strong></td><td class="mono">${a.orb}&deg;</td></tr>`).join("")}
            </table>
          </div>
        </div>
      </div>
    `;

    const hdHtml = `
      <div class="card mb-16">
        <div class="card-head">
          <div>
            <div class="card-kicker">Pre-Birth Baseline Sync: ${esc(hd.design_datetime)}</div>
            <h3>Circuit Map &middot; ${esc(hd.type)} (${esc(hd.profile)})</h3>
          </div>
          <span class="pill purple">${esc(hd.authority)} · ${esc(hd.definition)}</span>
        </div>
        <div class="grid-2">
          <div class="svg-stage">${VidyutSVG.renderHumanDesignBodyGraph(hd)}</div>
          <div>
            <p class="sub mb-16"><strong>Action Strategy:</strong> ${esc(hd.strategy)}<br>
            <strong>Core Life Theme:</strong> <span class="mono">${esc(hd.incarnation_cross)}</span><br>
            <strong>Active Hubs:</strong> ${esc(hd.defined_centers.join(", ") || "None")}<br>
            <strong>Active Circuits:</strong> ${esc((hd.defined_channels || []).map((x) => `${x.channel} ${x.name}`).join(" | ") || "Open Receiver")}</p>
            <table class="data-table">
              <tr><th>Planet</th><th>Unconscious Wire (Red)</th><th>Conscious Wire (Dark)</th></tr>
              ${Object.keys(hd.personality).map((k) => `<tr>
                <td><strong>${esc(k)}</strong></td>
                <td class="mono" style="color:var(--red);">${esc(hd.design[k].label)} (${esc(hd.design[k].name)})</td>
                <td class="mono">${esc(hd.personality[k].label)} (${esc(hd.personality[k].name)})</td>
              </tr>`).join("")}
            </table>
          </div>
        </div>
      </div>
    `;

    const baziHtml = `
      <div class="card mb-16">
        <div class="card-head">
          <div>
            <div class="card-kicker">Solar Time: ${esc(bz.tst)} · 10-Year Wind Starts Age ${bz.da_yun_start_age}</div>
            <h3>4-Pillar Elements &amp; 5-Element Balance</h3>
          </div>
          <span class="pill green">Balancing Elements: ${esc(bz.useful_gods.join(", "))}</span>
        </div>
        <div class="grid-4 mb-16">
          ${bz.pillars.slice().reverse().map((pil) => `<div class="card yellow" style="text-align:center; box-shadow:none;">
            <div class="card-kicker" style="justify-content:center;">${esc(pil.name)} Pillar</div>
            <div style="font-size:34px; font-weight:800; line-height:1.15;">${esc(pil.zh)}</div>
            <div class="mono" style="font-weight:700; margin-top:4px;">${esc(pil.py)} (${esc(pil.animal)})</div>
            <div class="sub">${esc(pil.ten_god)}<br>${esc(pil.nayin)}</div>
          </div>`).join("")}
        </div>
        <div class="grid-2">
          <div>
            ${Object.entries(bz.elem_pct).map(([el, pct]) => {
              const colMap = { Wood: "#34A853", Fire: "#EA4335", Earth: "#FBBC04", Metal: "#8B5CF6", Water: "#4285F4" };
              return `<div class="bar-row"><span style="width:54px;">${esc(el)}</span><div class="bar-track"><div class="bar-fill" style="width:${pct}%; background:${colMap[el] || 'var(--blue)'};"></div></div><span class="mono" style="width:45px; text-align:right;">${pct}%</span></div>`;
            }).join("")}
          </div>
          <div class="sub">
            <p><strong>Core Element Strength:</strong> ${bz.dm_strong ? "Strong" : "Balanced/Moderate"} (${bz.support_pct}% resource + ally support)</p>
            <p><strong>Creative Solitude Sparks:</strong> ${esc((bz.hua_gai_pillars || []).join(", ") || "None")}</p>
            <p><strong>Quiet Void Zones:</strong> ${esc((bz.kong_wang_branches || []).join(", "))}</p>
          </div>
        </div>
      </div>
    `;

    const savHtml = `
      <div class="grid-2">
        <div class="card">
          <div class="card-kicker">12-Zone Battery Strength (Total = ${pa.sav_sum} pts)</div>
          <h3 class="mb-16">Sector Battery Matrix</h3>
          <div class="grid-4">
            ${Array.from({ length: 12 }, (_, i) => i + 1).map((hn) => {
              const val = pa.sav_by_house[hn];
              const cls = val >= 30 ? "heat-hi" : (val <= 24 ? "heat-low" : "heat-mid");
              return `<div class="heat-cell ${cls}"><strong>S${hn}</strong><div class="mono" style="font-size:18px; font-weight:800;">${val}</div></div>`;
            }).join("")}
          </div>
        </div>

        <div class="card">
          <div class="card-kicker">Soul Compass, Elemental Trios &amp; Resonance</div>
          <p class="sub mb-16"><strong>Soul Compass:</strong> Soul Driver ${esc(pa.jaimini.chara_karakas["Atmakaraka (AK)"].planet)} &middot; Career Compass ${esc(pa.jaimini.chara_karakas["Amatyakaraka (AmK)"].planet)} &middot; Public Mirror ${esc(pa.jaimini.arudha_lagna)} &middot; Bond Anchor ${esc(pa.jaimini.upapada_lagna)} &middot; Core Calling ${esc(pa.jaimini.karakamsha)}</p>
          <p class="sub mb-16"><strong>Birth-Day Tune:</strong> ${esc(c.supporting.javanese_weton)} (Score ${c.supporting.neptu} &mdash; ${esc(c.supporting.lakuning)})<br>
          <strong>Harmony Number:</strong> ${esc(c.supporting.tibetan_mewa)} &middot; <strong>Power Compass #${c.supporting.vietnamese_kua}:</strong> ${esc(c.supporting.favorable_directions.join(", "))}</p>
          <p class="sub"><strong>Elemental Trio Links:</strong><br>${Object.entries(c.bnn.trikonas).map(([k, v]) => `<strong>${esc(k)}:</strong> ${v.map((x) => `${esc(x.planet)}(${esc(x.sign)})`).join(", ") || "Empty"}`).join("<br>")}</p>
        </div>
      </div>
    `;

    const tabs = [
      ["all", "All Layers"],
      ["vedic", "Sky Sector Grid"],
      ["hellenistic", "Orbit Mandala"],
      ["hd", "Circuit Map"],
      ["bazi", "4-Pillar Elements"],
      ["sav", "Battery & Compass"],
    ];

    root.innerHTML = `
      <div class="card-head mb-16">
        <div>
          <div class="card-kicker">Interactive Blueprint Studio</div>
          <h1>Sky Blueprints</h1>
        </div>
        <div class="seg-tabs">
          ${tabs.map(([id, lbl]) => `<button class="seg-tab ${STATE.chartSub === id ? 'active' : ''}" onclick="VidyutApp.setChartSub('${id}')">${lbl}</button>`).join("")}
        </div>
      </div>
      ${STATE.chartSub === "all" || STATE.chartSub === "vedic" ? vedicHtml : ""}
      ${STATE.chartSub === "all" || STATE.chartSub === "hellenistic" ? hellHtml : ""}
      ${STATE.chartSub === "all" || STATE.chartSub === "hd" ? hdHtml : ""}
      ${STATE.chartSub === "all" || STATE.chartSub === "bazi" ? baziHtml : ""}
      ${STATE.chartSub === "all" || STATE.chartSub === "sav" ? savHtml : ""}
    `;
    bindHouseClicks(root);
  }

  function renderTimelines(root) {
    const c = STATE.chart, pa = c.parashari, kp = c.kp, bz = c.bazi, hell = c.hellenistic;
    const todayStr = STATE.refDate;
    const isNow = (s, e) => s && e && s <= todayStr && todayStr <= e;

    const vimHtml = pa.vimshottari.map((md, idx) => {
      const actMd = isNow(md.start, md.end);
      const isOpen = STATE.openMdIdx === idx || (STATE.openMdIdx === 0 && actMd);
      return `<div class="dasha-row ${actMd ? 'active-now' : ''} ${isOpen ? 'open' : ''}">
        <div class="dasha-head" onclick="VidyutApp.toggleDasha(${idx})">
          <span>${esc(md.lord)} Major Arc ${actMd ? '<span class="pill green" style="margin-left:6px;">ACTIVE NOW</span>' : ''}</span>
          <span class="mono sub">${esc(md.start)} &rarr; ${esc(md.end)} (${md.years}y)</span>
        </div>
        <div class="dasha-body">
          <table class="data-table">
            <tr><th>Sub-Arc</th><th>Start</th><th>End</th><th>Inspect</th></tr>
            ${md.ads.map((ad) => {
              const adNow = isNow(ad.start, ad.end);
              return `<tr style="${adNow ? 'background:var(--pastel-green); font-weight:700;' : ''}">
                <td><strong>${esc(md.lord)}-${esc(ad.lord)}</strong>${adNow ? ' <span class="pill green" style="padding:1px 6px;">NOW</span>' : ''}</td>
                <td class="mono">${esc(ad.start || md.start)}</td>
                <td class="mono">${esc(ad.end || md.end)}</td>
                <td><button class="btn sm" onclick="VidyutApp.runTimeMachine('${esc(ad.start || md.start)}')">Epoch Scanner</button></td>
              </tr>`;
            }).join("")}
          </table>
        </div>
      </div>`;
    }).join("");

    const kpHtml = `
      <div class="grid-2 mb-16">
        <div class="card">
          <div class="card-kicker">Precision Grid Offset ${esc(kp.ayanamsa)}</div>
          <h3 class="mb-16">12 Sector Boundary Triggers</h3>
          <table class="data-table">
            <tr><th>Sector</th><th>Position</th><th>Zone / Star / Final Trigger</th></tr>
            ${kp.cusps.map((cu) => `<tr><td><strong>Sector ${cu.cusp}</strong></td><td class="mono">${esc(cu.dms)}</td><td>${esc(cu.sign_lord)} / ${esc(cu.star_lord)} / <strong>${esc(cu.sub_lord)}</strong></td></tr>`).join("")}
          </table>
        </div>
        <div class="card">
          <div class="card-kicker">4-Layer Precision Planet Links</div>
          <h3 class="mb-16">Primary Active Sectors</h3>
          <table class="data-table">
            <tr><th>Planet</th><th>Sec</th><th>Active Sector Links</th><th>Trigger</th></tr>
            ${Object.entries(kp.planets).map(([p, pd]) => {
              const sig = (kp.significators || {})[p] || {};
              const houses = [...new Set([...(sig.L1_star_occupant || []), ...(sig.L2_occupant || []), ...(sig.L3_star_lordship || []), ...(sig.L4_lordship || [])])].sort((a, b) => a - b);
              return `<tr><td><strong>${esc(p)}</strong></td><td>S${pd.house}</td><td class="mono">${houses.map((x) => `S${x}`).join(", ")}</td><td><strong>${esc(pd.sub_lord)}</strong></td></tr>`;
            }).join("")}
          </table>
        </div>
      </div>
    `;

    const dyHtml = `
      <div class="card mb-16">
        <div class="card-kicker">10-Year Element Cycles (Starts Age ${bz.da_yun_start_age} on ${esc(bz.da_yun_onset)})</div>
        <h3 class="mb-16">90-Year Wind Roadmap</h3>
        <div class="grid-3">
          ${bz.da_yun.map((dy) => `<div class="card ${STATE.refDate.slice(0, 4) >= dy.years.split('-')[0] && STATE.refDate.slice(0, 4) <= dy.years.split('-')[1] ? 'yellow' : ''}" style="box-shadow:none;">
            <div class="sub">Age ${dy.age_start}+ &middot; <span class="mono">${esc(dy.years)}</span></div>
            <h3>${esc(dy.pillar.zh)} ${esc(dy.pillar.py)}</h3>
            <div class="sub">${esc(dy.ten_god)} &middot; ${esc(dy.pillar.nayin)}</div>
          </div>`).join("")}
        </div>
      </div>
    `;

    const zrHtml = `
      <div class="card">
        <div class="card-kicker">Orbit Action &amp; Career Momentum</div>
        <h3 class="mb-16">Drive Momentum Tides (Major &amp; Sub Waves)</h3>
        ${hell.zr_spirit.slice(0, 6).map((l1) => `<div class="dasha-row ${isNow(l1.start, l1.end) ? 'active-now' : 'open'}">
          <div class="dasha-head">
            <span>Tide ${esc(l1.sign_name)} (Guide: ${esc(l1.ruler)})</span>
            <span class="mono sub">${esc(l1.start)} &rarr; ${esc(l1.end)} (${l1.years}y)</span>
          </div>
          <div class="dasha-body">
            <div style="display:flex; gap:6px; flex-wrap:wrap;">
              ${(l1.l2 || []).map((l2) => `<span class="pill ${l2.fortune_peak ? 'green' : (l2.lb ? 'red' : '')}">${esc(l2.sign_name)} (${esc(l2.start.slice(0, 7))})${l2.fortune_peak ? ' ★ Peak' : ''}${l2.lb ? ' ↻ Pivot' : ''}</span>`).join("")}
            </div>
          </div>
        </div>`).join("")}
      </div>
    `;

    const subs = [
      ["vimshottari", "Life Chapters"],
      ["kp", "Precision Triggers"],
      ["dayun", "10-Year Winds"],
      ["zr", "Momentum Tides"],
    ];

    root.innerHTML = `
      <div class="card-head mb-16">
        <div>
          <div class="card-kicker">Multi-Layer Timing Atlas</div>
          <h1>Life Chapters &amp; Winds</h1>
        </div>
        <div class="seg-tabs">
          ${subs.map(([id, lbl]) => `<button class="seg-tab ${STATE.timelineSub === id ? 'active' : ''}" onclick="VidyutApp.setTimelineSub('${id}')">${lbl}</button>`).join("")}
        </div>
      </div>
      ${STATE.timelineSub === "vimshottari" ? vimHtml : ""}
      ${STATE.timelineSub === "kp" ? kpHtml : ""}
      ${STATE.timelineSub === "dayun" ? dyHtml : ""}
      ${STATE.timelineSub === "zr" ? zrHtml : ""}
    `;
  }

  function renderTimeMachine(root) {
    const p = STATE.chart.profile;
    const by = Number(p.dob.slice(0, 4));
    const presets = [
      ["Today", localIsoDate()],
      ["Age 18", `${by + 18}-${p.dob.slice(5)}`],
      ["Age 21", `${by + 21}-${p.dob.slice(5)}`],
      ["Age 25", `${by + 25}-${p.dob.slice(5)}`],
      ["Age 30", `${by + 30}-${p.dob.slice(5)}`],
      ["Next Year", `${Number(localIsoDate().slice(0, 4)) + 1}-06-15`],
    ];
    const tm = STATE.tmData;

    root.innerHTML = `
      <div class="card yellow mb-16">
        <div class="card-kicker">1800–2200 Epoch Date Scanner</div>
        <h1 class="mb-16">Epoch Scanner</h1>
        <div style="display:flex; gap:10px; flex-wrap:wrap; align-items:center;">
          <input id="tm-date-input" type="date" value="${esc(STATE.tmDate)}" style="width:170px;">
          <button class="btn blue" onclick="VidyutApp.runTimeMachine()">Scan Exact Moment</button>
          ${presets.map(([lbl, dt]) => `<button class="btn sm" onclick="VidyutApp.runTimeMachine('${dt}')">${lbl} (${dt})</button>`).join("")}
        </div>
      </div>

      ${tm ? `
        <div class="grid-3 mb-16">
          <div class="card">
            <div class="card-kicker">Chapter &amp; Orbit Shift (${esc(tm.date)})</div>
            <h3>${esc(tm.vimshottari.md)}-${esc(tm.vimshottari.ad)}-${esc(tm.vimshottari.pd)}</h3>
            <p class="sub">Micro-Step: ${esc(tm.vimshottari.pd_range)}<br>Alt Clock: <strong>${esc(tm.ashtottari.md)}</strong><br>${esc(tm.lal_kitab ? tm.lal_kitab.summary : '')}</p>
          </div>
          <div class="card green">
            <div class="card-kicker">Element Winds &amp; Echoes</div>
            <h3>${esc(tm.bazi.annual_pillar.zh)} ${esc(tm.bazi.annual_pillar.py)}</h3>
            <p class="sub">Month Element: ${esc(tm.bazi.month_pillar.zh)} ${esc(tm.bazi.month_pillar.py)}<br>
            10-Year Wind: ${esc(tm.bazi.da_yun ? tm.bazi.da_yun.pillar.py : 'N/A')}<br>
            <strong>${esc((tm.bazi.interactions || []).join("; ") || "Smooth Elemental Flow")}</strong></p>
          </div>
          <div class="card purple">
            <div class="card-kicker">Annual Spotlight &middot; Age ${tm.hellenistic.completed_age}</div>
            <h3>Sector ${tm.hellenistic.profection_house} (${esc(tm.hellenistic.profection_sign)})</h3>
            <p class="sub">Year Guide: <strong>${esc(tm.hellenistic.lord_of_year)}</strong><br>
            Drive Tide: ${esc(tm.hellenistic.zr_spirit?.l1 || "?")} / ${esc(tm.hellenistic.zr_spirit?.l2 || "?")}<br>
            Flow Tide: ${esc(tm.hellenistic.zr_fortune?.l1 || "?")} / ${esc(tm.hellenistic.zr_fortune?.l2 || "?")}</p>
          </div>
        </div>

        <div class="grid-2">
          <div class="card">
            <div class="card-kicker">Tight Star-Sky Alignments (&lt;= 3.5&deg;)</div>
            <ul style="margin-left:18px; font-size:13px;">${tm.sidereal_hits.map((x) => `<li>${esc(x)}</li>`).join("") || "<li>No exact direct alignments within 3.5°.</li>"}</ul>
          </div>
          <div class="card">
            <div class="card-kicker">Tight Outer Solar-Grid Shifts (&lt;= 2.5&deg;)</div>
            <ul style="margin-left:18px; font-size:13px;">${tm.tropical_hits.map((x) => `<li>${esc(x)}</li>`).join("") || "<li>No outer-planet shifts within 2.5°.</li>"}</ul>
          </div>
        </div>
      ` : `<div class="card"><p class="sub">Pick any past or future date above and click <strong>Scan Exact Moment</strong> to view every active timing layer simultaneously.</p></div>`}
    `;
  }

  function renderAiStudio(root) {
    root.innerHTML = `
      <div class="card-head mb-16">
        <div>
          <div class="card-kicker">Grounded In-Browser AI + Supabase Calibration</div>
          <h1>Vidyut Copilot Studio &amp; Accuracy Log</h1>
        </div>
        <div style="display:flex; gap:8px; flex-wrap:wrap;">
          <button class="btn sm" onclick="VidyutApp.exportDossier()">Download Dossier (.md)</button>
          <button class="btn sm" onclick="window.print()">Print Report</button>
          <button class="btn sm red" onclick="VidyutApp.clearChat()">Clear History</button>
        </div>
      </div>

      <div class="grid-2" style="grid-template-columns: 1.55fr 1fr; align-items:start;">
        <div class="card" style="padding:0; overflow:hidden; display:flex; flex-direction:column; height:640px;">
          <div style="padding:10px 14px; background:var(--pastel-blue); border-bottom:2px solid var(--border); display:flex; gap:8px; flex-wrap:wrap; align-items:center;">
            <select data-ai-backend onchange="VidyutAI.setBackend(this.value)" style="width:auto; min-width:210px;">
              <option value="webllm">Vidyut Browser LLM (WebGPU · Free Unlimited)</option>
              <option value="vidyut-core">Vidyut Core Engine (Instant)</option>
              <option value="vidyut-llm">Vidyut Server LLM (Optional HF)</option>
            </select>
            <select data-webllm-model onchange="VidyutAI.setModel(this.value)" style="width:auto; min-width:190px;">
              <option value="Qwen2.5-1.5B-Instruct-q4f16_1-MLC">Qwen2.5 1.5B (~950 MB)</option>
              <option value="Qwen2.5-0.5B-Instruct-q4f16_1-MLC">Qwen2.5 0.5B (~380 MB)</option>
            </select>
            <button data-webllm-load class="btn sm green" type="button" onclick="VidyutAI.preload()">Load Model</button>
            <span data-webllm-status class="pill">Ready</span>
          </div>
          <div style="padding:8px 14px; border-bottom:1.5px dashed var(--dot); display:flex; gap:6px; flex-wrap:wrap;">
            <button class="btn sm yellow" onclick="VidyutApp.askQuick('Give me a complete summary of today, this week, and this month.')">Pulse Summary</button>
            <button class="btn sm" onclick="VidyutApp.askQuick('Analyze my career, money flow (Sector 11 Battery, Career Compass), and Balancing Elements.')">Career &amp; Money Flow</button>
            <button class="btn sm" onclick="VidyutApp.askQuick('Explain my Operating Style, Decision Compass, and mind wiring.')">Decision Wiring</button>
            <button class="btn sm" onclick="VidyutApp.askQuick('Give me a deep forecast for 2027 including Life Chapters and Annual Orbit Shift.')">2027 Deep Dive</button>
          </div>
          <div id="studio-feed" class="chat-feed"></div>
          <form class="chat-compose" onsubmit="VidyutApp.submitChat(event, 'studio')">
            <input id="studio-input" type="text" placeholder="Ask about today, any year (1800–2200), Life Chapters, Circuit Map, or career..." autocomplete="off">
            <button class="btn blue" type="submit">Ask AI</button>
          </form>
        </div>

        <div class="card yellow">
          <div class="card-kicker">Track Real-World Fit</div>
          <h3 class="mb-16">Accuracy Calibration Log</h3>
          <form onsubmit="VidyutApp.submitFeedback(event)">
            <label>Reading / Topic</label>
            <input id="fb-topic" placeholder="e.g. Today Charge Score / Career / 2027 Orbit" required>
            <label>Outcome Fit</label>
            <select id="fb-rating">
              <option value="hit">Hit (Accurate)</option>
              <option value="partial">Partial Match</option>
              <option value="miss">Miss / Off</option>
            </select>
            <label>Real-World Note</label>
            <textarea id="fb-note" rows="3" placeholder="Optional note on what actually happened..."></textarea>
            <button class="btn blue" style="width:100%; margin-top:10px;" type="submit">Save Calibration Rating</button>
          </form>
          <div id="fb-msg" class="sub" style="margin-top:8px;"></div>
          <hr style="border:none; border-top:1.5px dashed var(--dot); margin:14px 0;">
          <div class="card-kicker">Recent Saved Notes</div>
          ${STATE.feedback.length
            ? STATE.feedback.slice(0, 6).map((f) => `<div style="padding:6px 0; border-bottom:1px dashed var(--dot); font-size:12px;">
                <strong>${esc(f.topic)}</strong> &mdash; <span class="pill">${esc(f.rating)}</span>
                ${f.note ? `<div class="sub">${esc(f.note)}</div>` : ""}
              </div>`).join("")
            : '<p class="sub">No saved cloud ratings yet.</p>'}
        </div>
      </div>
    `;
    renderChatFeeds();
  }

  function dismissOnboarding() {
    localStorage.setItem("vidyut_onboard_dismissed", "1");
    const el = document.querySelector(".onboard-banner");
    if (el) el.remove();
  }

  function renderCurrentPage() {
    const root = document.getElementById("page-root");
    if (!STATE.chart || !STATE.horizons) return;
    if (EXTERNAL_ROUTES[STATE.route]) {
      EXTERNAL_ROUTES[STATE.route]();
    } else {
      if (STATE.route === "overview") renderOverview(root);
      else if (STATE.route === "today") renderToday(root);
      else if (STATE.route === "planner") renderPlanner(root);
      else if (STATE.route === "yearly") renderYearly(root);
      else if (STATE.route === "charts") renderCharts(root);
      else if (STATE.route === "timelines") renderTimelines(root);
      else if (STATE.route === "time-machine") renderTimeMachine(root);
      else if (STATE.route === "ai-guide") renderAiStudio(root);
      if (window.VidyutGuide && VidyutGuide.decoratePage) VidyutGuide.decoratePage(root, STATE.route);
      if (window.VidyutGuide2 && VidyutGuide2.decorateCards) VidyutGuide2.decorateCards(root, STATE.route);
    }
    if (STATE.profiles.length === 0 && !localStorage.getItem("vidyut_onboard_dismissed") && !root.querySelector(".onboard-banner")) {
      const ob = document.createElement("div");
      ob.className = "onboard-banner";
      ob.innerHTML = `<div><strong>Viewing Sample Person (2000-01-01, New Delhi).</strong> Add your own birth details to unlock your personal sky.</div>
        <div style="display:flex; gap:8px; flex-wrap:wrap;">
          <button type="button" class="btn sm blue" onclick="VidyutApp.openProfileModal(false)">+ Enter My Birth Details</button>
          <button type="button" class="btn sm" onclick="VidyutApp.dismissOnboarding()">Preview with Sample</button>
        </div>`;
      root.insertBefore(ob, root.firstChild);
    }
  }

  // ---------------- Boot & Auto-Awakening Loop ----------------
  async function connectWithWakeRetry() {
    const pill = document.getElementById("health-pill");
    const wake = document.getElementById("wake-banner");
    const delays = [3000, 6000, 10000, 15000, 15000];

    for (let attempt = 0; attempt <= delays.length; attempt++) {
      try {
        const h = await fetch(apiUrl("/health")).then((x) => x.json());
        if (h.status === "ok") {
          STATE.healthOk = true;
          const modes = navigator.gpu ? ["webllm", ...(h.ai_providers || [])] : (h.ai_providers || []);
          pill.textContent = `Online · ${modes.join("/")}`;
          pill.className = "pill green";
          wake.style.display = "none";
          return true;
        }
      } catch {}

      if (attempt < delays.length) {
        const waitSec = delays[attempt] / 1000;
        pill.textContent = "Waking Backend...";
        pill.className = "pill yellow";
        wake.style.display = "flex";
        wake.innerHTML = `<span><strong>Free Render instance is waking up from idle sleep</strong> (takes ~30–50s on first load). Retrying automatically in ${waitSec}s...</span>
          <button class="btn sm" onclick="location.reload()">Retry Now</button>`;
        await new Promise((r) => setTimeout(r, delays[attempt]));
      }
    }
    pill.textContent = "Backend Unreachable";
    pill.className = "pill red";
    return false;
  }

  (async function boot() {
    applyTheme(localStorage.getItem(NIGHT_KEY) === "1");
    setUiMode(localStorage.getItem(MODE_KEY) || "simple");
    document.getElementById("ref-date").value = STATE.refDate;
    try { STATE.session = JSON.parse(localStorage.getItem(AUTH_KEY) || "null"); } catch {}
    updateAuthUi();

    STATE.route = routeFromHash();
    if (PRO_ROUTES.includes(STATE.route)) setUiMode("pro");
    window.addEventListener("hashchange", () => go(routeFromHash()));
    document.querySelectorAll(".nav-btn").forEach((b) => {
      b.classList.toggle("active", b.getAttribute("data-route") === STATE.route);
    });
    VidyutAI.syncUiBadges();

    const ok = await connectWithWakeRetry();
    if (!ok) {
      document.getElementById("page-root").innerHTML = `<div class="card red">
        <h2>Backend Server Offline or Asleep</h2>
        <p class="sub mb-16">Could not reach the Vidyut Swiss Ephemeris API. Click below to retry connection once Render wakes up.</p>
        <button class="btn blue" onclick="location.reload()">Reconnect Now</button>
      </div>`;
      return;
    }
    await loadProfiles();
  })();

  return {
    go, toggleTheme, toggleMobileMenu, setUiMode, registerRoute, dismissOnboarding,
    getState: () => STATE, apiJson, authedJson, saveProfileObj,
    openAuthModal, supaSignIn, supaSignUp, supaMagicLink, supaSignOut,
    selectProfile, openProfileModal, closeModals, filterCities, pickCity, geocodeOnline, saveProfile, deleteActiveProfile,
    stepDate, setDate, jumpToday, stepYear,
    setVedicStyle, setVarga, selectHouse, setChartSub, setTimelineSub, toggleDasha, inspectDay,
    runTimeMachine, toggleCopilot, submitChat, askQuick, submitFeedback, exportDossier, clearChat,
  };
})();
