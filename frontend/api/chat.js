// Vercel Serverless Groq Gateway for Vidyut AI Guide
// Fetches Master Astrological Dossier from Render /api/chat-context, then synthesizes via Groq.
const RENDER_BASE = "https://vidyut-api-oyld.onrender.com";

module.exports = async (req, res) => {
  res.setHeader("Access-Control-Allow-Origin", "*");
  res.setHeader("Access-Control-Allow-Methods", "POST, OPTIONS");
  res.setHeader("Access-Control-Allow-Headers", "Content-Type, Authorization");
  if (req.method === "OPTIONS") return res.status(204).end();
  if (req.method !== "POST") return res.status(405).json({ error: "Method not allowed" });

  let body = req.body;
  if (typeof body === "string") {
    try { body = JSON.parse(body); } catch { return res.status(400).json({ error: "Invalid JSON" }); }
  }
  body = body || {};

  const fwdHeaders = { "Content-Type": "application/json" };
  if (req.headers.authorization) fwdHeaders["Authorization"] = req.headers.authorization;

  let ctx;
  try {
    const ctxRes = await fetch(`${RENDER_BASE}/api/chat-context`, {
      method: "POST",
      headers: fwdHeaders,
      body: JSON.stringify(body),
      signal: AbortSignal.timeout(25000),
    });
    if (!ctxRes.ok) {
      const errTxt = await ctxRes.text().catch(() => "");
      return res.status(ctxRes.status).json({ error: errTxt || "Context calculation failed" });
    }
    ctx = await ctxRes.json();
  } catch {
    return res.status(502).json({ error: "Backend chart service is waking up. Please retry in a few seconds." });
  }

  const groqKey = (process.env.GROQ_API_KEY || "").trim();
  const model = (process.env.GROQ_MODEL || "openai/gpt-oss-120b").trim();

  if (groqKey && body.backend !== "vidyut-core") {
    const cleanHist = Array.isArray(body.history)
      ? body.history
          .filter((h) => h && (h.role === "user" || h.role === "assistant") && typeof h.content === "string" && h.content.trim())
          .slice(-8)
          .map((h) => ({ role: h.role, content: h.content.slice(0, 1800) }))
      : [];

    const messages = [
      { role: "system", content: ctx.system_prompt },
      ...cleanHist,
      { role: "user", content: String(body.query || "").slice(0, 1200) },
    ];

    try {
      const gRes = await fetch("https://api.groq.com/openai/v1/chat/completions", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "Authorization": `Bearer ${groqKey}`,
          "User-Agent": "Vidyut/2.0",
        },
        body: JSON.stringify({ model, messages, temperature: 0.3, max_tokens: 1500 }),
        signal: AbortSignal.timeout(30000),
      });
      if (gRes.ok) {
        const gData = await gRes.json();
        const reply = gData?.choices?.[0]?.message?.content;
        if (reply) {
          if (req.headers.authorization && body.profile_id) {
            fetch(`${RENDER_BASE}/api/me/save-chat`, {
              method: "POST",
              headers: fwdHeaders,
              body: JSON.stringify({
                profile_id: body.profile_id,
                query: body.query,
                reply,
                backend_used: `groq (${model})`,
                live_dates_computed: ctx.live_dates_computed || [],
              }),
            }).catch(() => {});
          }
          return res.status(200).json({
            reply,
            backend_used: `groq (${model})`,
            warning: null,
            live_dates_computed: ctx.live_dates_computed || [],
            citations: ctx.citations || [],
          });
        }
      }
    } catch {
      // Fall through cleanly to Vidyut Core fallback
    }
  }

  return res.status(200).json({
    reply: ctx.fallback_reply,
    backend_used: "vidyut-core-engine",
    warning: groqKey && body.backend !== "vidyut-core" ? "Cloud LLM temporarily busy; answered via Vidyut Deep Engine." : null,
    live_dates_computed: ctx.live_dates_computed || [],
    citations: ctx.citations || [],
  });
};
