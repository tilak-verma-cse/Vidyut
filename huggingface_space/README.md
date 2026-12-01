---
title: Vidyut LLM
emoji: ⚡
colorFrom: yellow
colorTo: blue
sdk: docker
app_port: 7860
---

# Vidyut LLM — Dedicated Grounded Astrology Inference Space

Runs a free-tier, OpenAI-compatible `/v1/chat/completions` endpoint using `llama-cpp-python[server]` on Hugging Face Spaces (`2 vCPU / 16 GB RAM`, port `7860`).

## Environment Variables (Space Settings -> Variables & Secrets)
- `MODEL_REPO`: Hugging Face GGUF repository ID (default: `Qwen/Qwen2.5-1.5B-Instruct-GGUF`; replace with `<your-hf-username>/vidyut-astro-1.5b-gguf` once fine-tuned via `llm_training/train_vidyut_qlora.py`).
- `MODEL_FILE`: GGUF filename inside `MODEL_REPO` (default: `qwen2.5-1.5b-instruct-q4_k_m.gguf`).
- `MODEL_ALIAS`: Served model alias (default: `vidyut-astro-1.5b`).
- `HF_TOKEN`: Optional secret token if `MODEL_REPO` is private.

Connect your deployed Space URL (`https://<user>-vidyut-llm.hf.space`) to `VIDYUT_LLM_URL` on Render.
