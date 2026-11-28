#!/usr/bin/env python3
r"""Merge a distil labs LoRA adapter into its base model, ready for GGUF conversion (plan T3.2).

distil labs delivers the trained model as a LoRA adapter (model-adapter/ in the tarball from
`distil slm download`), meant for vLLM. llama-server needs one GGUF file instead:

  python tools/merge_lora.py --adapter data/models/iter1/model-adapter \
      --out data/models/iter1/merged --base-out data/models/base
  python <llama.cpp>/convert_hf_to_gguf.py data/models/iter1/merged --outtype q8_0 \
      --outfile data/models/iter1/my-model-q8_0.gguf
  python <llama.cpp>/convert_hf_to_gguf.py data/models/base --outtype q8_0 \
      --outfile data/models/base-q8_0.gguf
  llama-server -m data/models/iter1/my-model-q8_0.gguf --jinja --port 8080   # tuned
  llama-server -m data/models/base-q8_0.gguf --jinja --port 8081             # stock, for the base pane

Needs torch, transformers and peft. CPU is enough for a 0.6B model (about 3 GB of RAM).
The base model defaults to base_model_name_or_path in adapter_config.json; pass --base if the
adapter names a path that doesn't exist here. The tokenizer, and with it the chat template that
carries the enable_thinking switch, comes from the adapter folder when it has one (as vLLM does),
otherwise from the base, so the GGUF keeps it.
--base-out also saves the untouched base, so the base pane is converted exactly like the tuned
model. Then check the result with tools/score_labels.py against the platform's predictions.
"""
import argparse
import json
import sys
from pathlib import Path


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--adapter", required=True, help="the extracted model-adapter/ folder")
    ap.add_argument("--out", required=True, help="where to write the merged Hugging Face model")
    ap.add_argument("--base", help="base model id or path (default: from adapter_config.json)")
    ap.add_argument("--base-out", help="also save the untouched base model here")
    ap.add_argument("--dtype", default="bfloat16", choices=("bfloat16", "float16", "float32"))
    args = ap.parse_args()

    cfg_path = Path(args.adapter) / "adapter_config.json"
    if not cfg_path.exists():
        sys.exit(f"{cfg_path} not found: point --adapter at the extracted model-adapter/ folder")
    cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
    base_id = args.base or cfg.get("base_model_name_or_path")
    if not base_id:
        sys.exit("adapter_config.json names no base model: pass --base, e.g. Qwen/Qwen3-0.6B")
    print(f"base {base_id} | LoRA r={cfg.get('r')} alpha={cfg.get('lora_alpha')} "
          f"targets={cfg.get('target_modules')}")

    import torch
    from peft import PeftModel
    from transformers import AutoModelForCausalLM, AutoTokenizer

    dtype = getattr(torch, args.dtype)
    try:
        base = AutoModelForCausalLM.from_pretrained(base_id, dtype=dtype)
    except TypeError:  # transformers before 4.56 calls the argument torch_dtype
        base = AutoModelForCausalLM.from_pretrained(base_id, torch_dtype=dtype)
    base_tokenizer = AutoTokenizer.from_pretrained(base_id)

    if args.base_out:  # before the adapter is attached, which changes the base in place
        base.save_pretrained(args.base_out, safe_serialization=True)
        base_tokenizer.save_pretrained(args.base_out)
        print(f"base model saved to {args.base_out}")

    own = (Path(args.adapter) / "tokenizer_config.json").exists()
    tokenizer = AutoTokenizer.from_pretrained(args.adapter) if own else base_tokenizer
    merged = PeftModel.from_pretrained(base, args.adapter).merge_and_unload()
    merged.save_pretrained(args.out, safe_serialization=True)
    tokenizer.save_pretrained(args.out)
    print(f"merged model saved to {args.out} (tokenizer from the {'adapter' if own else 'base'})")


if __name__ == "__main__":
    main()
