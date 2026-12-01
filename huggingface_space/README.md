---
title: Vidyut LLM
emoji: ⚡
colorFrom: yellow
colorTo: blue
sdk: gradio
sdk_version: 5.23.1
app_file: app.py
pinned: false
---

# Vidyut LLM — Free Grounded Astrology Inference Space

Runs a 100% free Gradio + FastAPI Space on Hugging Face (`CPU Basic`), exposing an OpenAI-compatible `POST /v1/chat/completions` endpoint on port `7860` for the Vidyut backend.

## Optional Space Variables (Settings -> Variables & Secrets)
- `MODEL_REPO`: GGUF repo ID (default: `Qwen/Qwen2.5-1.5B-Instruct-GGUF`; switch to `<your-hf-user>/vidyut-astro-1.5b-gguf` after QLoRA training).
- `MODEL_FILE`: GGUF filename (default: `qwen2.5-1.5b-instruct-q4_k_m.gguf`).
- `MODEL_ALIAS`: Served model alias (default: `vidyut-astro-1.5b`).
- `HF_TOKEN`: Optional read token if `MODEL_REPO` is private.
