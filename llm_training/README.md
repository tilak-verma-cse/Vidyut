# Vidyut LLM Training & Free Hugging Face Deployment

Train your own dedicated **Vidyut Astrologer LLM** (`Qwen2.5-1.5B-Instruct` QLoRA) on verified Swiss-Ephemeris calculations for **$0**, export to `Q4_K_M` GGUF, and serve unlimited free inference on **Hugging Face Spaces (CPU)**.

---

## 4-Step Guide

1. **Generate Privacy-Clean Synthetic Training Data Locally**
   ```bash
   .venv/bin/python llm_training/generate_dataset.py --count 600 --out llm_training/vidyut_sft_dataset.jsonl
   ```
   Generates 600 ChatML conversations using random synthetic birth charts across Parashari, BNN, BaZi, Hellenistic, Human Design, KP, Weton, Mewa, and Kua — plus explicit refusal examples when data is outside computed ranges.

2. **Fine-Tune on Free Google Colab / Kaggle T4 GPU**
   Upload `llm_training/vidyut_sft_dataset.jsonl` and run:
   ```bash
   export HF_TOKEN=hf_your_write_token
   python train_vidyut_qlora.py --dataset vidyut_sft_dataset.jsonl --hf-repo <your-hf-user>/vidyut-astro-1.5b-gguf
   ```

3. **Host Unlimited Free Inference on Hugging Face Spaces**
   - Create a **Gradio (Blank)** Space (Free **CPU Basic**) on huggingface.co/new-space and upload the `huggingface_space/` directory (`app.py`, `requirements.txt`, `README.md`).
   - Set Space variables `MODEL_REPO=<your-hf-user>/vidyut-astro-1.5b-gguf` and `MODEL_FILE=qwen2.5-1.5b-instruct.Q4_K_M.gguf` (or leave defaults to boot immediately with `Qwen/Qwen2.5-1.5B-Instruct-GGUF`).

4. **Connect to Vidyut Backend on Render**
   Set `VIDYUT_LLM_URL=https://<your-hf-user>-vidyut-llm.hf.space` on Render.
