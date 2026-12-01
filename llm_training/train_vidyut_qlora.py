#!/usr/bin/env python3
"""Free Google Colab T4 / Kaggle QLoRA Training Script for Vidyut LLM (Qwen2.5-1.5B -> GGUF).

Install dependencies in Colab before running:
  pip install unsloth trl datasets accelerate bitsandbytes
"""
import argparse
import os
from datasets import load_dataset
from trl import SFTConfig, SFTTrainer
from unsloth import FastLanguageModel


def main():
    ap = argparse.ArgumentParser(description="Fine-tune Qwen2.5-1.5B-Instruct on Vidyut JSONL and export GGUF.")
    ap.add_argument("--dataset", default="vidyut_sft_dataset.jsonl", help="Path to ChatML JSONL dataset")
    ap.add_argument("--base-model", default="unsloth/Qwen2.5-1.5B-Instruct-bnb-4bit")
    ap.add_argument("--output-dir", default="outputs/vidyut-astro-1.5b")
    ap.add_argument("--max-steps", type=int, default=180)
    ap.add_argument("--hf-repo", default="", help="Optional HF repo e.g. tilak/vidyut-astro-1.5b-gguf")
    args = ap.parse_args()

    model, tokenizer = FastLanguageModel.from_pretrained(
        model_name=args.base_model,
        max_seq_length=4096,
        load_in_4bit=True,
    )
    model = FastLanguageModel.get_peft_model(
        model,
        r=16,
        lora_alpha=16,
        lora_dropout=0.0,
        target_modules=["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"],
        bias="none",
        use_gradient_checkpointing="unsloth",
    )

    ds = load_dataset("json", data_files=args.dataset, split="train")

    def format_chat(batch):
        texts = [
            tokenizer.apply_chat_template(m, tokenize=False, add_generation_prompt=False)
            for m in batch["messages"]
        ]
        return {"text": texts}

    ds = ds.map(format_chat, batched=True, remove_columns=ds.column_names)

    trainer = SFTTrainer(
        model=model,
        tokenizer=tokenizer,
        train_dataset=ds,
        args=SFTConfig(
            output_dir=args.output_dir,
            dataset_text_field="text",
            max_seq_length=4096,
            per_device_train_batch_size=2,
            gradient_accumulation_steps=4,
            warmup_steps=10,
            max_steps=args.max_steps,
            learning_rate=2e-4,
            logging_steps=10,
            optim="adamw_8bit",
            save_strategy="no",
        ),
    )
    trainer.train()

    gguf_dir = f"{args.output_dir}-gguf"
    model.save_pretrained_gguf(gguf_dir, tokenizer, quantization_method="q4_k_m")
    print(f"Saved quantized Q4_K_M GGUF to {gguf_dir}")

    if args.hf_repo:
        hf_token = os.environ.get("HF_TOKEN")
        model.push_to_hub_gguf(args.hf_repo, tokenizer, quantization_method="q4_k_m", token=hf_token)
        print(f"Pushed Vidyut GGUF to https://huggingface.co/{args.hf_repo}")


if __name__ == "__main__":
    main()
