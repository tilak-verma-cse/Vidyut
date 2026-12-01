# DoodleAstro — Multi-Horizon Astrology Product & Grounded AI Guide

A 100% free, privacy-hardened astrology web app combining **Vedic Parashari**, **Bhrigu Nandi Nadi**, **Chinese BaZi**, **Hellenistic Profections & Zodiacal Releasing**, **Human Design**, **KP 249-Sub**, and **Lal Kitab** into **Daily, Weekly, Monthly, and Yearly** forecasts plus a grounded **AI Astro Guide**—styled in a playful **Google Doodle Sketchbook** UI (with Cozy Night Sketch toggle).

---

## Features

- **Daily (`Today`):** Personalized `0–100` Cosmic Score, Sunrise/Sunset, **Abhijit Muhurta** & **Rahu Kalam**, Tarabala, Chandrabala, SAV bindus, BaZi Daily Pillar & 12 Day Officer, and Do's/Watch-outs.
- **Weekly (`7d`):** 7-day forecast grid picking your **Best Day** and **Rest Day** using Lunar Nakshatras, BaZi clashes/harmonies, and tight inner-planet transits.
- **Monthly:** Exact New/Full Moons (plus Eclipse alerts), Vimshottari MD–AD–PD transitions, BaZi Solar Month + *Jie* boundary, and planetary sign ingresses.
- **Yearly:** Exact Sidereal Solar Return (*Varshapravesh*), Varsha Lagna & Muntha, Hellenistic Annual Profection, BaZi Annual Pillar + *Da Yun*, Saturn/Jupiter slow transits, and an SVG **12-Month Energy Wave**.
- **AI Astro Guide:** Answers questions grounded strictly in your live computed chart & horizons (`Groq`, `Gemini`, `OpenRouter :free`, or built-in **100% Free Offline Smart Astro-RAG**).
- **Security & Privacy:**
  - Instant **Guest Mode** stores profiles strictly in your browser's `localStorage`.
  - Optional **Supabase Auth + Row-Level Security (`auth.uid() = user_id`)** ensures every user sees only their own saved charts & chats.
  - Hardened backend (`security.py`): `64 KB` payload cap (`413`), strict date/coordinate validation (`400`), sliding-window rate limiting (`429`), `system`-role injection stripping, CSP + `X-Frame-Options: DENY`, and multi-stage non-root Docker build.

---

## Free Cloud Deployment (Supabase + Render + Vercel)

### 1. Supabase (Free Database & Auth)
1. Create a free project at [supabase.com](https://supabase.com) → **SQL Editor** → paste & run [`supabase/schema.sql`](supabase/schema.sql).
2. In **Project Settings → API**, copy `Project URL` (`SUPABASE_URL`) and `anon public` key (`SUPABASE_ANON_KEY`).

### 2. Render (Free Docker Backend)
1. Push this repo to GitHub.
2. On [render.com](https://render.com) → **New + → Blueprint** (uses [`render.yaml`](render.yaml), `rootDir: backend`, `plan: free`).
3. Set environment variables on Render:
   - `ALLOWED_ORIGINS` = `https://<your-app>.vercel.app` (or `*` initially)
   - `SUPABASE_URL` & `SUPABASE_ANON_KEY` (optional, for Cloud Sync)
   - `GROQ_API_KEY` and/or `GEMINI_API_KEY` (optional free AI keys; falls back to Offline Astro-RAG automatically)

### 3. Vercel (Free Frontend)
1. Replace `REPLACE-WITH-YOUR-RENDER-URL.onrender.com` in [`frontend/vercel.json`](frontend/vercel.json) with your live Render domain (and optionally add `SUPABASE_URL` + `SUPABASE_ANON_KEY` to [`frontend/config.js`](frontend/config.js)).
2. Import your GitHub repo on [vercel.com](https://vercel.com) with **Root Directory = `frontend`** and **Framework Preset = `Other`**.

---

## Run Locally

```bash
python3 -m venv .venv && .venv/bin/pip install -r backend/requirements.txt
.venv/bin/python backend/server.py
# Open http://127.0.0.1:8765
```
