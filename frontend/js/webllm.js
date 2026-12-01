// Vidyut In-Browser WebLLM (WebGPU) + Grounded Core Engine + Chat Persistence
window.VidyutAI = (function () {
  const GUEST_CHAT_KEY = "vidyut_guest_chats_v1";
  let ENGINE = null;
  let LOADED_MODEL = null;
  let LOAD_PROMISE = null;
  let SELECTED_BACKEND = (typeof navigator !== "undefined" && navigator.gpu) ? "webllm" : "vidyut-core";
  let SELECTED_MODEL = "Qwen2.5-1.5B-Instruct-q4f16_1-MLC";
  let STATUS_TEXT = SELECTED_BACKEND === "webllm" ? "Ready on demand" : "No WebGPU — Core Engine";

  function esc(s) {
    return String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
  }

  function mdToHtml(md) {
    const lines = esc(md).split("\n");
    let html = "";
    let inUl = false;
    const inline = (t) =>
      t.replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>")
        .replace(/\*(.+?)\*/g, "<em>$1</em>")
        .replace(/`([^`]+)`/g, "<code>$1</code>");
    for (const line of lines) {
      if (line.startsWith("### ")) {
        if (inUl) { html += "</ul>"; inUl = false; }
        html += `<h3>${inline(line.slice(4))}</h3>`;
      } else if (/^\s*[-*]\s+/.test(line) || /^\s*\d+\.\s+/.test(line)) {
        if (!inUl) { html += "<ul>"; inUl = true; }
        html += `<li>${inline(line.replace(/^\s*(?:[-*]|\d+\.)\s+/, ""))}</li>`;
      } else {
        if (inUl) { html += "</ul>"; inUl = false; }
        if (line.trim()) html += `<p style="margin-bottom:5px;">${inline(line)}</p>`;
      }
    }
    if (inUl) html += "</ul>";
    return html;
  }

  function syncUiBadges() {
    document.querySelectorAll("[data-ai-backend]").forEach((el) => { el.value = SELECTED_BACKEND; });
    document.querySelectorAll("[data-webllm-model]").forEach((el) => {
      el.value = SELECTED_MODEL;
      el.style.display = SELECTED_BACKEND === "webllm" ? "inline-block" : "none";
    });
    document.querySelectorAll("[data-webllm-load]").forEach((el) => {
      el.style.display = SELECTED_BACKEND === "webllm" ? "inline-flex" : "none";
      el.disabled = Boolean(LOAD_PROMISE);
    });
    document.querySelectorAll("[data-webllm-status]").forEach((el) => { el.textContent = STATUS_TEXT; });
  }

  function setBackend(val) {
    SELECTED_BACKEND = val;
    syncUiBadges();
  }

  function setModel(val) {
    SELECTED_MODEL = val;
    if (LOADED_MODEL && LOADED_MODEL !== val) {
      STATUS_TEXT = "Switch pending Load";
    }
    syncUiBadges();
  }

  function loadGuestChats(profileId) {
    try {
      const all = JSON.parse(localStorage.getItem(GUEST_CHAT_KEY) || "{}");
      return all[profileId] || [];
    } catch {
      return [];
    }
  }

  function saveGuestChats(profileId, msgs) {
    try {
      const all = JSON.parse(localStorage.getItem(GUEST_CHAT_KEY) || "{}");
      all[profileId] = msgs.slice(-30);
      localStorage.setItem(GUEST_CHAT_KEY, JSON.stringify(all));
    } catch {}
  }

  async function ensureEngine(progressCb) {
    if (typeof navigator === "undefined" || !navigator.gpu) {
      throw new Error("WebGPU is not available in this browser.");
    }
    if (ENGINE && LOADED_MODEL === SELECTED_MODEL) return ENGINE;
    if (LOAD_PROMISE) return LOAD_PROMISE;

    LOAD_PROMISE = (async () => {
      STATUS_TEXT = "Importing WebLLM...";
      syncUiBadges();
      if (progressCb) progressCb("Importing WebLLM runtime...");
      const webllm = await import("https://esm.run/@mlc-ai/web-llm");
      const eng = await webllm.CreateMLCEngine(SELECTED_MODEL, {
        initProgressCallback: (p) => {
          const pct = Math.round((p.progress || 0) * 100);
          STATUS_TEXT = pct > 0 ? `Loading ${pct}%` : (p.text || "Initializing...");
          syncUiBadges();
          if (progressCb) progressCb(p.text || `Caching model weights (${pct}%)...`);
        },
      });
      ENGINE = eng;
      LOADED_MODEL = SELECTED_MODEL;
      STATUS_TEXT = "Ready (WebGPU)";
      syncUiBadges();
      return eng;
    })();

    try {
      return await LOAD_PROMISE;
    } catch (err) {
      STATUS_TEXT = "Fallback: Core Engine";
      syncUiBadges();
      throw err;
    } finally {
      LOAD_PROMISE = null;
      syncUiBadges();
    }
  }

  async function preload() {
    try {
      await ensureEngine();
    } catch (err) {
      alert(err.message || "WebGPU unavailable — Vidyut Core Engine handles questions immediately.");
    }
  }

  async function ask({ query, state, apiUrl, onStatus, onToken }) {
    const headers = { "Content-Type": "application/json" };
    if (state.session && state.session.access_token) {
      headers.Authorization = "Bearer " + state.session.access_token;
    }
    const cloudPid = (state.session && state.activeId !== "sample") ? state.activeId : null;
    const refDate = state.refDate || null;

    if (SELECTED_BACKEND === "webllm") {
      if (onStatus) onStatus("Computing Swiss Ephemeris dossier...");
      const ctx = await fetch(apiUrl("/api/chat-context"), {
        method: "POST",
        headers,
        body: JSON.stringify({
          query,
          profile_id: cloudPid,
          profile: state.activeProfileObj,
          date: refDate,
        }),
      }).then((r) => r.json());
      if (ctx.error) throw new Error(ctx.error);

      let finalReply = "";
      let backendUsed = "";
      try {
        const eng = await ensureEngine(onStatus);
        const messages = [
          { role: "system", content: ctx.system_prompt },
          ...state.history.slice(-6).map((m) => ({ role: m.role, content: m.content })),
          { role: "user", content: query },
        ];
        const stream = await eng.chat.completions.create({
          messages,
          temperature: 0.15,
          max_tokens: 950,
          stream: true,
        });
        for await (const chunk of stream) {
          const delta = chunk.choices?.[0]?.delta?.content || "";
          if (delta) {
            finalReply += delta;
            if (onToken) onToken(finalReply);
          }
        }
        finalReply = finalReply.trim() || ctx.fallback_reply;
        backendUsed = `webllm (${SELECTED_MODEL})`;
      } catch {
        finalReply = ctx.fallback_reply;
        backendUsed = "vidyut-core-engine (WebGPU fallback)";
      }

      const dates = ctx.live_dates_computed || [];
      if (cloudPid) {
        fetch(apiUrl("/api/me/save-chat"), {
          method: "POST",
          headers,
          body: JSON.stringify({
            profile_id: cloudPid,
            query,
            reply: finalReply,
            backend_used: backendUsed,
            live_dates_computed: dates,
          }),
        }).catch(() => {});
      }
      return { reply: finalReply, backend_used: backendUsed, live_dates_computed: dates };
    }

    if (onStatus) onStatus("Synthesizing from Swiss Ephemeris...");
    const res = await fetch(apiUrl("/api/chat"), {
      method: "POST",
      headers,
      body: JSON.stringify({
        query,
        profile_id: cloudPid,
        profile: state.activeProfileObj,
        history: state.history.slice(-6).map((m) => ({ role: m.role, content: m.content })),
        backend: SELECTED_BACKEND,
        date: refDate,
      }),
    }).then((r) => r.json());
    if (res.error) throw new Error(res.error);
    return res;
  }

  return {
    esc,
    mdToHtml,
    syncUiBadges,
    setBackend,
    setModel,
    getBackend: () => SELECTED_BACKEND,
    getModel: () => SELECTED_MODEL,
    loadGuestChats,
    saveGuestChats,
    preload,
    ask,
  };
})();
