# Vidyut — Multi-Horizon Astrology Product & Dedicated Vidyut LLM

A 100% free, privacy-hardened astrology web app combining **Vedic Parashari**, **Bhrigu Nandi Nadi**, **Chinese BaZi**, **Hellenistic Profections & Zodiacal Releasing**, **Human Design**, **KP 249-Sub**, and **Lal Kitab** into **Daily, Weekly, Monthly, and Yearly** forecasts plus a dedicated **Vidyut LLM**—styled in a playful **Google Doodle Sketchbook** UI (with Cozy Night Sketch toggle).

---

## Features

- **Daily (`Today`):** Personalized `0–100` Cosmic Score, Sunrise/Sunset, **Abhijit Muhurta** & **Rahu Kalam**, Tarabala, Chandrabala, SAV bindus, BaZi Daily Pillar & 12 Day Officer, and Do's/Watch-outs.
- **Weekly (`7d`):** 7-day forecast grid picking your **Best Day** and **Rest Day** using Lunar Nakshatras, BaZi clashes/harmonies, and tight inner-planet transits.
- **Monthly:** Exact New/Full Moons (plus Eclipse alerts), Vimshottari MD–AD–PD transitions, BaZi Solar Month + *Jie* boundary, and planetary sign ingresses.
- **Yearly:** Exact Sidereal Solar Return (*Varshapravesh*), Varsha Lagna & Muntha, Hellenistic Annual Profection, BaZi Annual Pillar + *Da Yun*, Saturn/Jupiter slow transits, and an SVG **12-Month Energy Wave**.
- **Dedicated Vidyut AI Guide (Unlimited Free WebLLM):** Runs `Qwen2.5-1.5B` / `0.5B` directly inside the user's browser on **WebGPU (`@mlc-ai/web-llm`)** for `$0` forever, grounded strictly in live Swiss Ephemeris context from `POST /api/chat-context`, with instant fallback to **Vidyut Core Engine** on devices without WebGPU (plus optional `VIDYUT_LLM_URL` server endpoint).
- **Self-Trainable LLM Pipeline (`llm_training/`):** Generate privacy-clean Swiss-Ephemeris ChatML SFT data (`generate_dataset.py`) and fine-tune a custom `Qwen2.5-1.5B-Instruct` QLoRA GGUF (`train_vidyut_qlora.py`) for `$0` on Google Colab T4.
- **Security & Privacy:**
  - Instant **Guest Mode** stores profiles strictly in your browser's `localStorage`.
  - Optional **Supabase Auth + Row-Level Security (`(select auth.uid()) = user_id`)** ensures every user sees only their own saved charts & chats.
  - Hardened backend (`security.py`): `64 KB` payload cap (`413`), strict date/coordinate validation (`400`), sliding-window rate limiting (`429`), `system`-role injection stripping, CSP + `X-Frame-Options: DENY`, and multi-stage non-root Docker build.

---

## Free Cloud Architecture (Supabase + Render + Vercel + Browser WebGPU)

1. **Supabase (`supabase/schema.sql`):** Postgres Auth + multi-tenant RLS (`profiles`, `chat_messages`, `calibration_feedback`).
2. **In-Browser WebLLM (Zero Server Cost):** Runs `Qwen2.5-1.5B` / `0.5B` inside the browser via WebGPU (`@mlc-ai/web-llm`), cached locally after first load. No external API keys or paid Space hardware needed.
3. **Render (`render.yaml`):** Free Docker backend (`vidyut-api`) exposing Swiss Ephemeris, Multi-Horizon, and `/api/chat-context` endpoints.
4. **Vercel (`frontend/`):** Fast static frontend connected to `vidyut-api` via [`frontend/vercel.json`](frontend/vercel.json).

---

## Run Locally

```bash
python3 -m venv .venv && .venv/bin/pip install -r backend/requirements.txt
.venv/bin/python backend/server.py
# Open http://127.0.0.1:8765
```
