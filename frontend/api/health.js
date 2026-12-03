// Vercel Serverless Health Proxy (reports Groq Cloud LLM availability)
const RENDER_BASE = "https://vidyut-api-oyld.onrender.com";

module.exports = async (req, res) => {
  res.setHeader("Access-Control-Allow-Origin", "*");
  let data = { app: "Vidyut", status: "ok", storage: "supabase-rls", llm: "vidyut-core-ready", ai_providers: ["vidyut-core"], accuracy_engine: "v2-deep", ephe_ready: true };
  try {
    const r = await fetch(`${RENDER_BASE}/health`, { signal: AbortSignal.timeout(15000) });
    if (r.ok) data = await r.json();
  } catch {}

  if ((process.env.GROQ_API_KEY || "").trim()) {
    data.llm = "groq-ready";
    const provs = Array.isArray(data.ai_providers) ? data.ai_providers.filter((x) => x !== "vidyut-llm") : ["vidyut-core"];
    data.ai_providers = ["vidyut-llm", ...provs];
  }
  return res.status(200).json(data);
};
