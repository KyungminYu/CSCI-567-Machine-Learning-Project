"""Model loading with device/dtype selection that works on CUDA, Apple MPS and CPU."""
from __future__ import annotations

import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

DTYPES = {"float32": torch.float32, "float16": torch.float16, "bfloat16": torch.bfloat16}


def pick_device(requested: str = "auto") -> str:
    if requested != "auto":
        return requested
    if torch.cuda.is_available():
        return "cuda"
    if torch.backends.mps.is_available():
        return "mps"
    return "cpu"


def pick_dtype(requested: str, device: str) -> torch.dtype:
    # fp32 on CPU (fp16 matmuls are slow/unsupported); fp16 on accelerators to fit 7B-class models.
    # Log-probs are always computed from logits upcast to fp32 (see scoring.py).
    if requested == "auto":
        return torch.float32 if device == "cpu" else torch.float16
    return DTYPES[requested]


def load_lm(name: str, device: str = "auto", dtype: str = "auto"):
    device = pick_device(device)
    torch_dtype = pick_dtype(dtype, device)
    tokenizer = AutoTokenizer.from_pretrained(name)
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token
    tokenizer.padding_side = "right"
    model = AutoModelForCausalLM.from_pretrained(name, dtype=torch_dtype)
    model.to(device).eval()
    return model, tokenizer
