#!/usr/bin/env python3
"""Bootstraps Vidyut LLM on Hugging Face Spaces (port 7860, OpenAI-compatible)."""
import os
import sys
from huggingface_hub import hf_hub_download


def main():
    repo = os.environ.get("MODEL_REPO", "Qwen/Qwen2.5-1.5B-Instruct-GGUF").strip()
    filename = os.environ.get("MODEL_FILE", "qwen2.5-1.5b-instruct-q4_k_m.gguf").strip()
    alias = os.environ.get("MODEL_ALIAS", "vidyut-astro-1.5b").strip()
    token = os.environ.get("HF_TOKEN", "").strip() or None
    port = os.environ.get("PORT", "7860")

    os.makedirs("/tmp/models", exist_ok=True)
    model_path = hf_hub_download(
        repo_id=repo,
        filename=filename,
        local_dir="/tmp/models",
        token=token,
    )
    os.execvp(
        sys.executable,
        [
            sys.executable, "-m", "llama_cpp.server",
            "--model", model_path,
            "--model_alias", alias,
            "--host", "0.0.0.0",
            "--port", str(port),
            "--n_ctx", "4096",
            "--n_threads", "2",
        ],
    )


if __name__ == "__main__":
    main()
