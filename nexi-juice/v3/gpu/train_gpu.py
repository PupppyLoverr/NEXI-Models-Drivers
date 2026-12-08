"""GPU LoRA training for juice v3 — runs on the remote GPU box.
Same data/config as CPU path but CUDA + fp16 + optional 4bit for bigger models.
Usage: python train_gpu.py --mix mix_v3/mix.jsonl --out adapter_v3 [--steps 200] [--seq-len 3072]
"""
import argparse, json, time
from pathlib import Path

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="Qwen/Qwen3.5-2B")
    ap.add_argument("--mix", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--steps", type=int, default=200)
    ap.add_argument("--seq-len", type=int, default=3072)
    ap.add_argument("--lr", type=float, default=2e-4)
    ap.add_argument("--rank", type=int, default=16)
    ap.add_argument("--grad-accum", type=int, default=8)
    ap.add_argument("--load-4bit", action="store_true")
    a = ap.parse_args()

    import torch
    from datasets import load_dataset
    from peft import LoraConfig, get_peft_model
    from transformers import AutoModelForCausalLM, AutoTokenizer, Trainer, TrainingArguments

    print("cuda:", torch.cuda.is_available(), torch.cuda.get_device_name(0) if torch.cuda.is_available() else "")
    ds = load_dataset("json", data_files=a.mix, split="train")
    tok = AutoTokenizer.from_pretrained(a.base)

    def to_text(row):
        return {"text": tok.apply_chat_template(row["messages"], tokenize=False, add_generation_prompt=False)}
    ds = ds.map(to_text, remove_columns=[c for c in ds.column_names if c != "text"])

    kw = {}
    if a.load_4bit:
        from transformers import BitsAndBytesConfig
        kw["quantization_config"] = BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_compute_dtype=torch.float16)
    else:
        kw["torch_dtype"] = torch.float16
    model = AutoModelForCausalLM.from_pretrained(a.base, device_map="auto", **kw)
    model.config.use_cache = False
    lora = LoraConfig(r=a.rank, lora_alpha=32, lora_dropout=0.05,
                      target_modules=["q_proj", "k_proj", "v_proj", "o_proj"], task_type="CAUSAL_LM")
    model = get_peft_model(model, lora)
    model.print_trainable_parameters()

    targs = TrainingArguments(
        output_dir=a.out, max_steps=a.steps,
        per_device_train_batch_size=1, gradient_accumulation_steps=a.grad_accum,
        learning_rate=a.lr, lr_scheduler_type="cosine", warmup_steps=10,
        logging_steps=5, save_steps=100, save_total_limit=2,
        fp16=True, report_to=[], dataloader_num_workers=2,
        remove_unused_columns=False,
    )

    def collate(feats):
        maxlen = max(len(f["input_ids"]) for f in feats)
        input_ids, labels, attn = [], [], []
        for f in feats:
            ids = f["input_ids"][:a.seq_len]
            pad = maxlen - len(ids)
            input_ids.append(ids + [tok.pad_token_id or 0] * pad)
            labels.append(ids + [-100] * pad)
            attn.append([1] * len(ids) + [0] * pad)
        return {"input_ids": torch.tensor(input_ids), "labels": torch.tensor(labels),
                "attention_mask": torch.tensor(attn)}

    def tokenize(row):
        return {"input_ids": tok(row["text"], truncation=True, max_length=a.seq_len).input_ids}
    ds = ds.map(tokenize, remove_columns=["text"])

    trainer = Trainer(model=model, args=targs, train_dataset=ds, data_collator=collate)
    t0 = time.time()
    trainer.train()
    wall = time.time() - t0
    trainer.save_model(a.out)
    tok.save_pretrained(a.out)
    json.dump({"base": a.base, "mix": a.mix, "steps": a.steps, "seq_len": a.seq_len,
               "rank": a.rank, "lr": a.lr, "wall_seconds": wall,
               "gpu": torch.cuda.get_device_name(0) if torch.cuda.is_available() else "cpu"},
              open(Path(a.out) / "train_report.json", "w"), indent=1)
    print(f"DONE wall={wall:.0f}s")

if __name__ == "__main__":
    main()
