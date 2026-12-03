// Vidyut Core Controller — Focused 6-Page Router, Profile CRUD, Share Studio & Session AI Chat
window.VidyutApp = (function () {
  const CFG = window.VIDYUT_CONFIG || window.ASTRO_CONFIG || {};
  const API_BASE = (CFG.API_BASE || "").replace(/\/$/, "");
  const apiUrl = (p) => API_BASE + p;

  const GUEST_KEY = "vidyut_guest_profiles_v1";
  const PREC_KEY = "vidyut_precision_v1";
  const AUTH_KEY = "vidyut_supa_session_v1";
  const NIGHT_KEY = "vidyut_night";
  function getPrecMap() { try { return JSON.parse(localStorage.getItem(PREC_KEY) || "{}"); } catch { return {}; } }
  function setPrec(id, val) { try { const m = getPrecMap(); m[id] = val; localStorage.setItem(PREC_KEY, JSON.stringify(m)); } catch {} }
  const ROUTES = ["today", "reading", "proof", "people", "ai", "pro"];
  const LEGACY_MAP = {
    luck: "today", decision: "today", bestday: "today", calendar: "today", planner: "today",
    topics: "reading", overview: "reading",
    match: "people", family: "people", group: "people",
    "ai-guide": "ai",
    charts: "pro", timelines: "pro", "time-machine": "pro", yearly: "pro",
  };
  const PAGE_RENDERERS = {};

  function localIso(dtObj) {
    const d = dtObj || new Date();
    return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
  }

  const STATE = {
    route: "today",
    chart: null,
    horizons: null,
    profiles: [],
    activeId: "sample",
    activeProfileObj: null,
    editingId: null,
    refDate: localIso(),
    session: null,
    history: [], // Always starts fresh per session & clears on profile switch (zero stale cache)
  };

  const esc = (s) => String(s ?? "").replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
  const pad = (n) => String(n).padStart(2, "0");

  function mdToHtml(md) {
    const lines = esc(md).split("\n");
    let html = "", inUl = false;
    const inline = (t) => t.replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>").replace(/\*(.+?)\*/g, "<em>$1</em>").replace(/`([^`]+)`/g, "<code>$1</code>");
    for (const line of lines) {
      if (line.startsWith("### ")) {
        if (inUl) { html += "</ul>"; inUl = false; }
        html += `<h3>${inline(line.slice(4))}</h3>`;
      } else if (/^\s*[-*]\s+/.test(line) || /^\s*\d+\.\s+/.test(line)) {
        if (!inUl) { html += "<ul>"; inUl = true; }
        html += `<li>${inline(line.replace(/^\s*(?:[-*]|\d+\.)\s+/, ""))}</li>`;
      } else {
        if (inUl) { html += "</ul>"; inUl = false; }
        if (line.trim()) html += `<p style="margin-bottom:6px;">${inline(line)}</p>`;
      }
    }
    if (inUl) html += "</ul>";
    return html;
  }

  function registerRoute(name, fn) { PAGE_RENDERERS[name] = fn; }

  function applyTheme(isNight) {
    document.body.classList.toggle("night", isNight);
    localStorage.setItem(NIGHT_KEY, isNight ? "1" : "0");
    const btn = document.getElementById("theme-toggle-btn");
    if (btn) btn.textContent = isNight ? "Sketchbook Paper" : "Midnight Chalkboard";
  }
  function toggleTheme() { applyTheme(!document.body.classList.contains("night")); }
  function toggleMobileMenu() { document.getElementById("sidebar").classList.toggle("mobile-open"); }

  function routeFromHash() {
    const h = (window.location.hash || "").replace(/^#\/?/, "").split("?")[0];
    if (ROUTES.includes(h)) return h;
    if (LEGACY_MAP[h]) return LEGACY_MAP[h];
    return "today";
  }

  function go(route) {
    if (LEGACY_MAP[route]) route = LEGACY_MAP[route];
    if (!ROUTES.includes(route)) route = "today";
    STATE.route = route;
    const keepQ = (window.location.hash || "").startsWith(`#/${route}?`);
    if (!keepQ && window.location.hash !== `#/${route}`) history.replaceState(null, "", `#/${route}`);
    document.querySelectorAll(".nav-btn").forEach((b) => b.classList.toggle("active", b.getAttribute("data-route") === route));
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

  async function authedJson(path, opts = {}) {
    const headers = { ...(opts.headers || {}), Authorization: "Bearer " + (STATE.session ? STATE.session.access_token : "") };
    const res = await fetch(apiUrl(path), { ...opts, headers });
    return res.json();
  }

  // ---------------- Profiles ----------------
  function getGuestProfiles() { try { return JSON.parse(localStorage.getItem(GUEST_KEY) || "[]"); } catch { return []; } }
  function saveGuestProfiles(arr) { localStorage.setItem(GUEST_KEY, JSON.stringify(arr)); }

  async function loadProfiles() {
    const sel = document.getElementById("profile-select");
    const pill = document.getElementById("storage-pill");
    if (STATE.session && STATE.session.access_token) {
      pill.textContent = "Cloud Sync (RLS)";
      pill.className = "pill green";
      const r = await authedJson("/api/me/profiles");
      if (r.error) { supaSignOut(); return; }
      const pm = getPrecMap();
      STATE.profiles = (r.profiles || []).map((row) => {
        const [y, m, d] = row.dob.split("-").map(Number);
        const [hh, mm, ss] = row.birth_time.split(":").map(Number);
        return { id: row.id, name: row.name, year: y, month: m, day: d, hour: hh, minute: mm, second: ss || 0, tz: row.tz, lat: row.lat, lon: row.lon, gender: row.gender, place: row.place, birth_precision: pm[row.id] || "exact" };
      });
    } else {
      pill.textContent = "Local Guest Mode";
      pill.className = "pill";
      STATE.profiles = getGuestProfiles();
    }

    sel.innerHTML = `<option value="sample">Sample Person (2000-01-01 New Delhi)</option>` +
      STATE.profiles.map((p) => `<option value="${esc(p.id)}">${esc(p.name)} (${p.year}-${pad(p.month)}-${pad(p.day)})</option>`).join("");

    if (STATE.profiles.length && STATE.activeId === "sample") STATE.activeId = STATE.profiles[0].id;
    else if (STATE.activeId !== "sample" && !STATE.profiles.some((p) => p.id === STATE.activeId)) STATE.activeId = "sample";
    sel.value = STATE.activeId;
    await selectProfile(STATE.activeId);
  }

  async function selectProfile(id) {
    STATE.activeId = id;
    STATE.history = []; // Zero stale chat across profile switches
    if (window.VidyutPages && VidyutPages.onProfileChange) VidyutPages.onProfileChange();

    const isSample = id === "sample";
    document.getElementById("edit-profile-btn").disabled = isSample;
    document.getElementById("del-profile-btn").disabled = isSample;

    if (isSample) {
      STATE.activeProfileObj = null;
      const r = await apiJson(`/api/sample-chart?date=${encodeURIComponent(STATE.refDate)}`);
      STATE.chart = r.chart; STATE.horizons = r.horizons;
    } else {
      const prof = STATE.profiles.find((p) => p.id === id);
      if (!prof) return;
      STATE.activeProfileObj = prof;
      const r = await apiJson("/api/chart", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ ...prof, date: STATE.refDate }) });
      STATE.chart = r.chart; STATE.horizons = r.horizons;
    }
    renderChatFeeds();
    renderCurrentPage();
  }

  async function setDate(newDateStr) {
    if (!newDateStr || !/^\d{4}-\d{2}-\d{2}$/.test(newDateStr)) return;
    STATE.refDate = newDateStr;
    document.getElementById("ref-date").value = newDateStr;
    const r = await apiJson("/api/horizons", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ date: newDateStr, profile: STATE.activeProfileObj }) });
    STATE.horizons = r.horizons;
    renderCurrentPage();
  }
  function stepDate(delta) {
    const [y, m, d] = STATE.refDate.split("-").map(Number);
    setDate(localIso(new Date(y, m - 1, d + delta)));
  }
  function jumpToday() { setDate(localIso()); }

  // ---------------- Profile Modal & City Atlas ----------------
  function openProfileModal(isEdit) {
    STATE.editingId = isEdit ? STATE.activeId : null;
    document.getElementById("profile-modal-title").textContent = isEdit ? "Edit Birth Profile" : "New Birth Profile";
    document.getElementById("city-results").classList.remove("open");
    document.getElementById("p-city-search").value = "";
    const p = isEdit && STATE.activeProfileObj ? STATE.activeProfileObj : { name: "", year: 2000, month: 1, day: 1, hour: 12, minute: 0, second: 0, tz: 5.5, lat: 28.6139, lon: 77.209, gender: "male", place: "New Delhi, India" };
    document.getElementById("p-name").value = p.name;
    document.getElementById("p-date").value = `${p.year}-${pad(p.month)}-${pad(p.day)}`;
    document.getElementById("p-time").value = `${pad(p.hour)}:${pad(p.minute)}:${pad(p.second || 0)}`;
    document.getElementById("p-precision").value = p.birth_precision || "exact";
    document.getElementById("p-tz").value = p.tz;
    document.getElementById("p-gender").value = p.gender || "male";
    document.getElementById("p-lat").value = p.lat;
    document.getElementById("p-lon").value = p.lon;
    document.getElementById("p-place").value = p.place;
    document.getElementById("profile-modal").classList.add("open");
  }
  function closeModals() { document.querySelectorAll(".modal-bg").forEach((m) => m.classList.remove("open")); }

  function filterCities(q) {
    const box = document.getElementById("city-results");
    const term = (q || "").trim().toLowerCase();
    if (!term) { box.classList.remove("open"); return; }
    const hits = (window.VIDYUT_CITIES || []).filter((c) => c.name.toLowerCase().includes(term)).slice(0, 12);
    box.innerHTML = hits.length
      ? hits.map((c) => `<div class="city-item" onclick="VidyutApp.pickCity(${c.lat}, ${c.lon}, ${c.tz}, '${esc(c.name).replace(/'/g, "\\'")}')"><strong>${esc(c.name)}</strong><span class="mono sub">UTC${c.tz >= 0 ? "+" : ""}${c.tz}</span></div>`).join("")
      : `<div class="city-item"><span class="sub">No local match — click "Lookup Web".</span></div>`;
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
    if (!q) return;
    const box = document.getElementById("city-results");
    box.innerHTML = `<div class="city-item"><span class="sub">Searching OpenStreetMap...</span></div>`;
    box.classList.add("open");
    try {
      const items = await fetch(`https://nominatim.openstreetmap.org/search?format=json&limit=5&q=${encodeURIComponent(q)}`).then((r) => r.json());
      box.innerHTML = items.length ? items.map((it) => {
        const lat = Number(it.lat), lon = Number(it.lon), tz = Math.round(lon / 15 * 2) / 2;
        const label = (it.display_name || q).split(",").slice(0, 3).join(", ");
        return `<div class="city-item" onclick="VidyutApp.pickCity(${lat.toFixed(4)}, ${lon.toFixed(4)}, ${tz}, '${esc(label).replace(/'/g, "\\'")}')"><span>${esc(label)}</span><span class="mono sub">~UTC${tz >= 0 ? "+" : ""}${tz}</span></div>`;
      }).join("") : `<div class="city-item"><span class="sub">No matches found.</span></div>`;
    } catch { box.innerHTML = `<div class="city-item"><span class="sub">Lookup unavailable.</span></div>`; }
  }

  async function saveProfileObj(prof) {
    await apiJson("/api/chart", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(prof) });
    if (STATE.session && STATE.session.access_token) {
      if (STATE.editingId && STATE.editingId !== "sample") await authedJson(`/api/me/profiles/${encodeURIComponent(STATE.editingId)}`, { method: "DELETE" });
      const created = await authedJson("/api/me/profiles", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(prof) });
      if (created.error) throw new Error(created.error);
      STATE.activeId = created.profile.id;
      setPrec(STATE.activeId, prof.birth_precision || "exact");
    } else {
      let arr = getGuestProfiles();
      if (STATE.editingId) { arr = arr.map((x) => (x.id === STATE.editingId ? { id: STATE.editingId, ...prof } : x)); STATE.activeId = STATE.editingId; }
      else { const id = "guest_" + Date.now(); arr.unshift({ id, ...prof }); STATE.activeId = id; }
      setPrec(STATE.activeId, prof.birth_precision || "exact");
      saveGuestProfiles(arr);
    }
    await loadProfiles();
  }
  async function saveProfile() {
    const [y, m, d] = document.getElementById("p-date").value.split("-").map(Number);
    const tParts = (document.getElementById("p-time").value || "12:00:00").split(":").map(Number);
    const prof = {
      name: document.getElementById("p-name").value.trim() || "My Chart",
      year: y, month: m, day: d, hour: tParts[0] || 0, minute: tParts[1] || 0, second: tParts[2] || 0,
      tz: parseFloat(document.getElementById("p-tz").value), lat: parseFloat(document.getElementById("p-lat").value), lon: parseFloat(document.getElementById("p-lon").value),
      gender: document.getElementById("p-gender").value, place: document.getElementById("p-place").value.trim(),
      birth_precision: document.getElementById("p-precision").value || "exact",
    };
    try { await saveProfileObj(prof); closeModals(); } catch (err) { alert(err.message || "Could not validate birth profile."); }
  }
  async function applyRectifiedTime(hour, minute) {
    if (STATE.activeId === "sample" || !STATE.activeProfileObj) return;
    STATE.editingId = STATE.activeId;
    const updated = { ...STATE.activeProfileObj, hour: Number(hour), minute: Number(minute), second: 0, birth_precision: "exact" };
    await saveProfileObj(updated);
  }
  async function deleteActiveProfile() {
    if (STATE.activeId === "sample" || !confirm("Delete this birth profile?")) return;
    if (STATE.session && STATE.session.access_token) await authedJson(`/api/me/profiles/${encodeURIComponent(STATE.activeId)}`, { method: "DELETE" });
    else saveGuestProfiles(getGuestProfiles().filter((p) => p.id !== STATE.activeId));
    STATE.activeId = "sample";
    await loadProfiles();
  }

  // ---------------- Supabase Auth ----------------
  function openAuthModal() { updateAuthUi(); document.getElementById("auth-msg").textContent = ""; document.getElementById("auth-modal").classList.add("open"); }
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
  async function supaSignIn() {
    if (!CFG.SUPABASE_URL || !CFG.SUPABASE_ANON_KEY) return;
    const email = document.getElementById("auth-email").value.trim(), password = document.getElementById("auth-pass").value;
    const r = await fetch(`${CFG.SUPABASE_URL}/auth/v1/token?grant_type=password`, { method: "POST", headers: { apikey: CFG.SUPABASE_ANON_KEY, "Content-Type": "application/json" }, body: JSON.stringify({ email, password }) }).then((x) => x.json());
    if (r.access_token) { STATE.session = { access_token: r.access_token, refresh_token: r.refresh_token, email }; localStorage.setItem(AUTH_KEY, JSON.stringify(STATE.session)); updateAuthUi(); closeModals(); await loadProfiles(); }
    else document.getElementById("auth-msg").textContent = r.error_description || r.msg || "Sign in failed";
  }
  async function supaSignUp() {
    if (!CFG.SUPABASE_URL || !CFG.SUPABASE_ANON_KEY) return;
    const email = document.getElementById("auth-email").value.trim(), password = document.getElementById("auth-pass").value;
    const r = await fetch(`${CFG.SUPABASE_URL}/auth/v1/signup`, { method: "POST", headers: { apikey: CFG.SUPABASE_ANON_KEY, "Content-Type": "application/json" }, body: JSON.stringify({ email, password }) }).then((x) => x.json());
    document.getElementById("auth-msg").textContent = r.access_token ? "Account created! Click Sign In." : (r.msg || "Check email to verify.");
  }
  async function supaMagicLink() {
    if (!CFG.SUPABASE_URL || !CFG.SUPABASE_ANON_KEY) return;
    await fetch(`${CFG.SUPABASE_URL}/auth/v1/otp`, { method: "POST", headers: { apikey: CFG.SUPABASE_ANON_KEY, "Content-Type": "application/json" }, body: JSON.stringify({ email: document.getElementById("auth-email").value.trim() }) });
    document.getElementById("auth-msg").textContent = "Magic link sent!";
  }
  function supaSignOut() { STATE.session = null; localStorage.removeItem(AUTH_KEY); updateAuthUi(); STATE.activeId = "sample"; loadProfiles(); }

  // ---------------- Session-Only AI Chat (Zero Stale Cache) ----------------
  function welcomeHtml() {
    const p = STATE.chart ? STATE.chart.profile : null;
    const who = p ? `<strong>${esc(p.name)}</strong> (${esc(p.dob)})` : "your chart";
    return `<div class="msg bot md"><h3>Ask Vidyut AI</h3><p>Ask anything in plain English about ${who}—personality, current chapter, career, love, or any specific date.</p></div>`;
  }
  function renderChatFeeds() {
    const html = STATE.history.length ? STATE.history.map((m) => m.role === "user"
      ? `<div class="msg user">${esc(m.content)}</div>`
      : `<div class="msg bot md">${mdToHtml(m.content)}<div class="meta"><span class="pill">${esc(m.backend_used || "vidyut-core")}</span></div></div>`
    ).join("") : welcomeHtml();
    ["copilot-feed", "studio-feed"].forEach((id) => {
      const el = document.getElementById(id);
      if (el) { el.innerHTML = html; el.scrollTop = el.scrollHeight; }
    });
  }
  function clearChat() { STATE.history = []; renderChatFeeds(); }
  async function submitChat(ev, source) {
    ev.preventDefault();
    const inp = document.getElementById(source === "studio" ? "studio-input" : "copilot-input");
    const q = inp ? inp.value.trim() : "";
    if (!q) return;
    inp.value = "";
    STATE.history.push({ role: "user", content: q });
    renderChatFeeds();
    try {
      const res = await apiJson("/api/chat", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ query: q, profile: STATE.activeProfileObj, history: STATE.history.slice(-6).map((m) => ({ role: m.role, content: m.content })), backend: "auto", date: STATE.refDate }),
      });
      STATE.history.push({ role: "assistant", content: res.reply, backend_used: res.backend_used });
      renderChatFeeds();
    } catch (err) {
      STATE.history.push({ role: "assistant", content: `Error: ${err.message}`, backend_used: "error" });
      renderChatFeeds();
    }
  }
  function askQuick(promptText) {
    if (STATE.route !== "ai") toggleCopilot(true);
    const inp = document.getElementById(STATE.route === "ai" ? "studio-input" : "copilot-input");
    if (inp) { inp.value = promptText; submitChat(new Event("submit"), STATE.route === "ai" ? "studio" : "copilot"); }
  }

  // ---------------- Share Card Studio & .ics ----------------
  const SHARE = { opts: null, fmt: "square", theme: "light", blobUrl: null, canvas: null, filename: "vidyut.png" };
  function wrapText(ctx, text, cx, y, maxW, lh) {
    let line = "", yy = y;
    String(text).split(" ").forEach((w) => {
      const t = line + w + " ";
      if (ctx.measureText(t).width > maxW && line) { ctx.fillText(line.trim(), cx, yy); line = w + " "; yy += lh; }
      else line = t;
    });
    ctx.fillText(line.trim(), cx, yy);
  }
  function renderShareCanvas() {
    const o = SHARE.opts; if (!o) return;
    const isStory = SHARE.fmt === "story", isDark = SHARE.theme === "dark";
    const W = 1080, H = isStory ? 1920 : 1080;
    const c = document.createElement("canvas"); c.width = W; c.height = H;
    const x = c.getContext("2d"), g = x.createLinearGradient(0, 0, W, H);
    if (isDark) { g.addColorStop(0, "#0e131f"); g.addColorStop(1, "#192944"); } else { g.addColorStop(0, "#FFF8E1"); g.addColorStop(1, "#E8F0FE"); }
    x.fillStyle = g; x.fillRect(0, 0, W, H);
    const ink = isDark ? "#edf2f7" : "#1d2026", muted = isDark ? "#98a3b8" : "#5f6368";
    x.strokeStyle = isDark ? "#33415c" : "#1d2026"; x.lineWidth = 10; x.strokeRect(40, 40, W - 80, H - 80);
    const yBase = isStory ? 260 : 130;
    x.textAlign = "center"; x.fillStyle = ink; x.font = "700 46px sans-serif"; x.fillText("\u26A1 Vidyut", 540, yBase);
    x.fillStyle = muted; x.font = "600 34px sans-serif"; x.fillText(o.kicker || "", 540, yBase + 75);
    x.fillStyle = ink; x.font = "700 62px sans-serif"; wrapText(x, o.title || "", 540, yBase + 180, 900, 74);
    x.fillStyle = o.color || "#34A853"; x.font = "800 220px sans-serif"; x.fillText(o.big || "", 540, yBase + (isStory ? 620 : 500));
    x.fillStyle = ink; x.font = "600 40px sans-serif";
    const ly = yBase + (isStory ? 760 : 600);
    (o.lines || []).slice(0, 4).forEach((t, i) => wrapText(x, t, 540, ly + i * 68, 900, 50));
    x.fillStyle = muted; x.font = "500 28px sans-serif"; x.fillText("vidyut-lilac.vercel.app", 540, H - 80);
    SHARE.canvas = c;
    c.toBlob((blob) => {
      if (SHARE.blobUrl) URL.revokeObjectURL(SHARE.blobUrl);
      SHARE.blobUrl = URL.createObjectURL(blob);
      const img = document.getElementById("share-preview-img");
      if (img) img.src = SHARE.blobUrl;
    }, "image/png");
  }
  function openShareStudio(opts, filename) {
    SHARE.opts = opts; SHARE.filename = filename || "vidyut-card.png";
    document.getElementById("share-msg").textContent = "";
    document.getElementById("share-modal").classList.add("open");
    renderShareCanvas();
  }
  function bindShareModal() {
    document.querySelectorAll("#share-fmt-tabs .seg-tab").forEach((b) => b.onclick = () => {
      SHARE.fmt = b.dataset.fmt;
      document.querySelectorAll("#share-fmt-tabs .seg-tab").forEach((x) => x.classList.toggle("active", x === b));
      renderShareCanvas();
    });
    document.querySelectorAll("#share-theme-tabs .seg-tab").forEach((b) => b.onclick = () => {
      SHARE.theme = b.dataset.theme;
      document.querySelectorAll("#share-theme-tabs .seg-tab").forEach((x) => x.classList.toggle("active", x === b));
      renderShareCanvas();
    });
    document.getElementById("share-dl-btn").onclick = () => { if (SHARE.blobUrl) { const a = document.createElement("a"); a.href = SHARE.blobUrl; a.download = SHARE.filename; a.click(); } };
    document.getElementById("share-native-btn").onclick = async () => {
      if (!SHARE.canvas) return;
      const blob = await new Promise((r) => SHARE.canvas.toBlob(r, "image/png"));
      const file = new File([blob], SHARE.filename, { type: "image/png" });
      if (navigator.canShare && navigator.canShare({ files: [file] })) { try { await navigator.share({ files: [file], title: "Vidyut" }); return; } catch {} }
      document.getElementById("share-dl-btn").click();
    };
    document.getElementById("share-copy-btn").onclick = async () => {
      const o = SHARE.opts; if (!o) return;
      try { await navigator.clipboard.writeText(`\u26A1 Vidyut — ${o.kicker}\n${o.title}: ${o.big}\n${(o.lines || []).join("\n")}\nhttps://vidyut-lilac.vercel.app`); document.getElementById("share-msg").textContent = "Copied!"; } catch {}
    };
  }
  function downloadIcs(events, name) {
    const L = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Vidyut//EN"];
    events.forEach((e, i) => {
      const m = String(e.time || "").match(/(\d\d):(\d\d)\D+(\d\d):(\d\d)/); if (!m) return;
      const d = e.date.replace(/-/g, "");
      L.push("BEGIN:VEVENT", `UID:vidyut-${d}-${i}@vidyut`, `DTSTAMP:${d}T000000Z`, `DTSTART:${d}T${m[1]}${m[2]}00`, `DTEND:${d}T${m[3]}${m[4]}00`, `SUMMARY:${e.title}`, `DESCRIPTION:${e.desc || ""}`, "END:VEVENT");
    });
    L.push("END:VCALENDAR");
    const a = document.createElement("a"); a.href = URL.createObjectURL(new Blob([L.join("\r\n")], { type: "text/calendar;charset=utf-8" })); a.download = name; a.click();
  }

  function renderCurrentPage() {
    if (!STATE.chart || !STATE.horizons) return;
    const fn = PAGE_RENDERERS[STATE.route] || PAGE_RENDERERS.today;
    if (fn) fn(document.getElementById("page-root"));
  }

  async function connectWithWakeRetry() {
    const pill = document.getElementById("health-pill"), wake = document.getElementById("wake-banner");
    const delays = [3000, 6000, 10000, 15000];
    for (let i = 0; i <= delays.length; i++) {
      try {
        const h = await fetch(apiUrl("/health")).then((x) => x.json());
        if (h.status === "ok") {
          pill.textContent = `Online · ${(h.ai_providers || ["vidyut-core"])[0]}`;
          pill.className = "pill green";
          wake.style.display = "none";
          return true;
        }
      } catch {}
      if (i < delays.length) {
        pill.textContent = "Waking Backend..."; pill.className = "pill yellow";
        wake.style.display = "flex";
        wake.innerHTML = `<span><strong>Waking server</strong> (~30s on cold start). Retrying in ${delays[i] / 1000}s...</span><button class="btn sm" onclick="location.reload()">Retry</button>`;
        await new Promise((r) => setTimeout(r, delays[i]));
      }
    }
    pill.textContent = "Offline"; pill.className = "pill red";
    return false;
  }

  (async function boot() {
    applyTheme(localStorage.getItem(NIGHT_KEY) === "1");
    document.getElementById("ref-date").value = STATE.refDate;
    try { STATE.session = JSON.parse(localStorage.getItem(AUTH_KEY) || "null"); } catch {}
    updateAuthUi();
    bindShareModal();
    STATE.route = routeFromHash();
    window.addEventListener("hashchange", () => go(routeFromHash()));
    document.querySelectorAll(".nav-btn").forEach((b) => b.classList.toggle("active", b.getAttribute("data-route") === STATE.route));
    if (await connectWithWakeRetry()) await loadProfiles();
  })();

  return {
    go, registerRoute, getState: () => STATE, apiJson, authedJson, esc, pad, mdToHtml, localIso,
    openShareStudio, downloadIcs, toggleTheme, toggleMobileMenu,
    selectProfile, openProfileModal, closeModals, filterCities, pickCity, geocodeOnline, saveProfile, saveProfileObj, applyRectifiedTime, deleteActiveProfile,
    openAuthModal, supaSignIn, supaSignUp, supaMagicLink, supaSignOut,
    stepDate, setDate, jumpToday, toggleCopilot, submitChat, askQuick, clearChat, renderChatFeeds,
  };
})();
