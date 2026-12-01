# Vidyut — Multi-Horizon Astrology Product & Dedicated Vidyut LLM

A 100% free, privacy-hardened astrology web app combining **Vedic Parashari**, **Bhrigu Nandi Nadi**, **Chinese BaZi**, **Hellenistic Profections & Zodiacal Releasing**, **Human Design**, **KP 249-Sub**, and **Lal Kitab** into **Daily, Weekly, Monthly, and Yearly** forecasts plus a dedicated **Vidyut LLM**—styled in a playful **Google Doodle Sketchbook** UI (with Cozy Night Sketch toggle).

---

## Features

- **Daily (`Today`):** Personalized `0–100` Cosmic Score, Sunrise/Sunset, **Abhijit Muhurta** & **Rahu Kalam**, Tarabala, Chandrabala, SAV bindus, BaZi Daily Pillar & 12 Day Officer, and Do's/Watch-outs.
- **Weekly (`7d`):** 7-day forecast grid picking your **Best Day** and **Rest Day** using Lunar Nakshatras, BaZi clashes/harmonies, and tight inner-planet transits.
- **Monthly:** Exact New/Full Moons (plus Eclipse alerts), Vimshottari MD–AD–PD transitions, BaZi Solar Month + *Jie* boundary, and planetary sign ingresses.
- **Yearly:** Exact Sidereal Solar Return (*Varshapravesh*), Varsha Lagna & Muntha, Hellenistic Annual Profection, BaZi Annual Pillar + *Da Yun*, Saturn/Jupiter slow transits, and an SVG **12-Month Energy Wave**.
- **Dedicated Vidyut AI Guide:** Reasons strictly from your live Swiss Ephemeris charts via your own self-hosted **Vidyut LLM** (`huggingface_space/` on Hugging Face Spaces), with instant deterministic fallback to **Vidyut Core Engine**—zero external commercial horoscope AIs.
- **Self-Trainable LLM Pipeline (`llm_training/`):** Generate privacy-clean Swiss-Ephemeris ChatML SFT data (`generate_dataset.py`) and fine-tune a custom `Qwen2.5-1.5B-Instruct` QLoRA GGUF (`train_vidyut_qlora.py`) for `$0` on Google Colab T4.
- **Security & Privacy:**
  - Instant **Guest Mode** stores profiles strictly in your browser's `localStorage`.
  - Optional **Supabase Auth + Row-Level Security (`(select auth.uid()) = user_id`)** ensures every user sees only their own saved charts & chats.
  - Hardened backend (`security.py`): `64 KB` payload cap (`413`), strict date/coordinate validation (`400`), sliding-window rate limiting (`429`), `system`-role injection stripping, CSP + `X-Frame-Options: DENY`, and multi-stage non-root Docker build.

---

## Free Cloud Architecture (Supabase + Render + Hugging Face + Vercel)

1. **Supabase (`supabase/schema.sql`):** Postgres Auth + multi-tenant RLS (`profiles`, `chat_messages`, `calibration_feedback`).
2. **Hugging Face Space (`huggingface_space/`):** Unlimited free **Gradio (Blank)** CPU Space serving `Vidyut LLM` (`/v1/chat/completions`, port `7860`).
3. **Render (`render.yaml`):** Free Docker backend (`vidyut-api`) exposing Swiss Ephemeris + Multi-Horizon endpoints. Set `VIDYUT_LLM_URL` to your HF Space URL, plus `SUPABASE_URL` and `SUPABASE_ANON_KEY`.
4. **Vercel (`frontend/`):** Fast static frontend connected to `vidyut-api` via [`frontend/vercel.json`](frontend/vercel.json).

---

## Run Locally

```bash
python3 -m venv .venv && .venv/bin/pip install -r backend/requirements.txt
.venv/bin/python backend/server.py
# Open http://127.0.0.1:8765
```
