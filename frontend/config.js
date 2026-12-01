// DoodleAstro Frontend Configuration
// 1. After deploying Backend on Render, set API_BASE (or use vercel.json rewrites with "").
// 2. To enable optional Supabase Email/Magic-Link Cloud Sync, paste your public SUPABASE_URL
//    and public SUPABASE_ANON_KEY below (anon key is safe for browser when RLS is enabled!).
window.ASTRO_CONFIG = {
  API_BASE: "",
  SUPABASE_URL: "",
  SUPABASE_ANON_KEY: ""
};
