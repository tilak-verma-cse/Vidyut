#!/usr/bin/env python3
"""Vidyut LLM — Free Gradio + FastAPI Space serving OpenAI-compatible /v1/chat/completions."""
import os
import threading
import gradio as gr
import uvicorn
from fastapi import FastAPI, HTTPException, Request
from huggingface_hub import hf_hub_download
from llama_cpp import Llama

MODEL_REPO = os.environ.get("MODEL_REPO", "Qwen/Qwen2.5-1.5B-Instruct-GGUF").strip()
MODEL_FILE = os.environ.get("MODEL_FILE", "qwen2.5-1.5b-instruct-q4_k_m.gguf").strip()
MODEL_ALIAS = os.environ.get("MODEL_ALIAS", "vidyut-astro-1.5b").strip()
HF_TOKEN = os.environ.get("HF_TOKEN", "").strip() or None

_MODEL = None
_LOCK = threading.Lock()


def get_model():
    global _MODEL
    if _MODEL is not None:
        return _MODEL
    with _LOCK:
        if _MODEL is None:
            os.makedirs("/tmp/models", exist_ok=True)
            model_path = hf_hub_download(
                repo_id=MODEL_REPO,
                filename=MODEL_FILE,
                local_dir="/tmp/models",
                token=HF_TOKEN,
            )
            _MODEL = Llama(
                model_path=model_path,
                n_ctx=4096,
                n_threads=2,
                verbose=False,
            )
    return _MODEL


def run_chat(messages, temperature=0.15, max_tokens=1200):
    llm = get_model()
    with _LOCK:
        return llm.create_chat_completion(
            messages=messages,
            temperature=float(temperature),
            max_tokens=int(max_tokens),
        )


def quick_test(prompt):
    if not prompt or not prompt.strip():
        return "Enter a prompt to test Vidyut LLM."
    res = run_chat(
        [
            {"role": "system", "content": "You are Vidyut LLM. Answer concisely and only from given facts."},
            {"role": "user", "content": prompt.strip()},
        ],
        temperature=0.15,
        max_tokens=400,
    )
    return res["choices"][0]["message"]["content"]


fastapi_app = FastAPI(title="Vidyut LLM")


@fastapi_app.get("/health")
def health():
    return {
        "status": "ok",
        "model": MODEL_ALIAS,
        "repo": MODEL_REPO,
        "file": MODEL_FILE,
        "loaded": _MODEL is not None,
    }


@fastapi_app.post("/v1/chat/completions")
async def chat_completions(request: Request):
    try:
        body = await request.json()
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid JSON payload")
    messages = body.get("messages")
    if not isinstance(messages, list) or not messages:
        raise HTTPException(status_code=400, detail="Non-empty 'messages' list required")
    temperature = body.get("temperature", 0.15)
    max_tokens = min(int(body.get("max_tokens", 1200)), 2048)
    result = run_chat(messages, temperature=temperature, max_tokens=max_tokens)
    result["model"] = MODEL_ALIAS
    return result


with gr.Blocks(title="Vidyut LLM") as demo:
    gr.Markdown(
        f"# ⚡ Vidyut LLM\n"
        f"- **Model Repo:** `{MODEL_REPO}` (`{MODEL_FILE}`)\n"
        f"- **Alias:** `{MODEL_ALIAS}`\n"
        f"- **API Endpoint:** `POST /v1/chat/completions` & `GET /health`"
    )
    inp = gr.Textbox(label="Quick Grounded Prompt Test", placeholder="Ask a test question...")
    out = gr.Textbox(label="Vidyut LLM Reply", lines=6)
    btn = gr.Button("Test Model")
    btn.click(fn=quick_test, inputs=inp, outputs=out)

app = gr.mount_gradio_app(fastapi_app, demo, path="/")

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=int(os.environ.get("PORT", "7860")))
