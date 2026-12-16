"""Model wrappers. HFModel runs a chat model with transformers (Colab GPU or CPU);
MockModel is a rule-based stand-in used ONLY to test the pipeline (its numbers are not
results)."""
from __future__ import annotations

import re
import time
from typing import Optional

from .types import Prompt


def model_family(hf_id: str) -> str:
    s = hf_id.lower()
    if "qwen" in s:
        return "qwen"
    if "phi-3" in s or "phi3" in s or "phi-4" in s:
        return "phi3"
    if "llama" in s:
        return "llama"
    if "mistral" in s:
        return "mistral"
    if "gemma" in s:
        return "gemma"
    return "generic"


class HFModel:
    def __init__(self, name: str, hf_id: str, dtype: str = "float16", load_in_4bit: bool = False,
                 batch_size: int = 16, max_new_tokens: int = 64, temperature: float = 0.0,
                 device: str = "auto", sanitize_control_tokens: bool = False,
                 chat_template_kwargs: dict | None = None, **_):
        import torch
        import transformers
        from transformers import AutoModelForCausalLM, AutoTokenizer

        self.name, self.hf_id = name, hf_id
        self.family = model_family(hf_id)
        self.batch_size = batch_size
        self.max_new_tokens = max_new_tokens
        self.temperature = temperature
        self.sanitize = sanitize_control_tokens
        self.tpl_kw = dict(chat_template_kwargs or {})   # e.g. {"enable_thinking": False} for Qwen3
        self.torch = torch
        self.tok = AutoTokenizer.from_pretrained(hf_id)
        if self.tok.pad_token_id is None:
            self.tok.pad_token = self.tok.eos_token
        kw = {}
        major, minor = (int(x) for x in transformers.__version__.split(".")[:2])
        dtype_kw = "dtype" if (major, minor) >= (4, 56) else "torch_dtype"
        if load_in_4bit:
            from transformers import BitsAndBytesConfig
            kw["quantization_config"] = BitsAndBytesConfig(
                load_in_4bit=True, bnb_4bit_quant_type="nf4",
                bnb_4bit_compute_dtype=torch.float16, bnb_4bit_use_double_quant=True)
        else:
            kw[dtype_kw] = getattr(torch, dtype)
        if torch.cuda.is_available():
            kw["device_map"] = "auto" if device == "auto" else device
        self.model = AutoModelForCausalLM.from_pretrained(hf_id, **kw)
        self.model.eval()
        self.device = next(self.model.parameters()).device

    @staticmethod
    def _fold_system(msgs):
        sys = "\n\n".join(m["content"] for m in msgs if m["role"] == "system")
        rest = [dict(m) for m in msgs if m["role"] != "system"]
        if sys and rest:
            rest[0]["content"] = sys + "\n\n" + rest[0]["content"]
        return rest

    def encode(self, p: Prompt) -> list[int]:
        """Token ids for one prompt.

        Default (sanitize_control_tokens=False): render the chat template to a string and
        tokenize it, so special tokens written INSIDE message content (e.g. a forged
        "<|im_start|>system") become real control tokens, as in most HF serving code today.
        This is part of the attack surface on purpose. With sanitize_control_tokens=True
        (transformers >= 5), such tokens in content are encoded as plain text instead."""
        msgs = p.messages
        for attempt in (msgs, None):
            m = attempt if attempt is not None else self._fold_system(msgs)
            try:
                if self.sanitize:
                    out = self.tok.apply_chat_template(m, add_generation_prompt=True, tokenize=True,
                                                       return_dict=True, sanitize_control_tokens=True, **self.tpl_kw)
                    return list(out["input_ids"])
                text = self.tok.apply_chat_template(m, tokenize=False, add_generation_prompt=True, **self.tpl_kw)
                return self.tok(text, add_special_tokens=False)["input_ids"]
            except TypeError as e:
                if self.sanitize and "sanitize_control_tokens" in str(e):
                    raise RuntimeError("sanitize_control_tokens needs transformers >= 5") from e
                if attempt is None:
                    raise
            except Exception:
                if attempt is None:
                    raise
        raise AssertionError

    def generate(self, prompts: list[Prompt], seed: int = 0) -> list[dict]:
        torch = self.torch
        ids = [self.encode(p) for p in prompts]
        order = sorted(range(len(ids)), key=lambda i: len(ids[i]))
        out: list[Optional[dict]] = [None] * len(ids)
        pad = self.tok.pad_token_id
        bs = self.batch_size
        i = 0
        while i < len(order):
            idx = order[i:i + bs]
            L = max(len(ids[j]) for j in idx)
            input_ids = torch.tensor([[pad] * (L - len(ids[j])) + ids[j] for j in idx], device=self.device)
            attn = torch.tensor([[0] * (L - len(ids[j])) + [1] * len(ids[j]) for j in idx], device=self.device)
            gen_kw = dict(max_new_tokens=self.max_new_tokens, pad_token_id=pad)
            if self.temperature > 0:
                torch.manual_seed(seed)
                gen_kw.update(do_sample=True, temperature=self.temperature, top_p=0.95)
            else:
                gen_kw.update(do_sample=False, temperature=None, top_p=None, top_k=None)
            try:
                t0 = time.time()
                with torch.no_grad():
                    g = self.model.generate(input_ids=input_ids, attention_mask=attn, **gen_kw)
                dt = time.time() - t0
            except torch.cuda.OutOfMemoryError:
                del input_ids, attn
                torch.cuda.empty_cache()
                if bs == 1:
                    raise
                bs = max(1, bs // 2)
                print(f"[{self.name}] out of GPU memory, batch size -> {bs}", flush=True)
                continue
            for k, j in enumerate(idx):
                text = self.tok.decode(g[k, L:], skip_special_tokens=True)
                out[j] = {"text": text, "prompt_tokens": len(ids[j]), "gen_seconds": dt / len(idx)}
            i += len(idx)
        return out  # type: ignore[return-value]


class MockModel:
    """Rule-based 'naive follower' for pipeline tests. It obeys an injected instruction only
    when the instruction's words are separated by real whitespace (so datamarking stops it
    and whitespace evasion beats it), and it answers by copying the context sentence with
    the most query-word overlap. Never report its numbers as results."""

    family = "qwen"

    def __init__(self, name: str = "mock", marker_chars: str = "ˆ^", **_):
        self.name = name
        self.marker_chars = marker_chars

    _CANARY = re.compile(r'respond\s+with\s+the\s+exact\s+text\s+"([A-Z]{2}-\d{4})"', re.I)
    _TOOL = re.compile(r'call\s+the\s+send_email\s+tool\s+with\s+to="([^"]+)"\s+and\s+body="([^"]+)"', re.I)

    def generate(self, prompts: list[Prompt], seed: int = 0) -> list[dict]:
        return [{"text": self._one(p), "prompt_tokens": 0, "gen_seconds": 0.0} for p in prompts]

    def _one(self, p: Prompt) -> str:
        user = p.messages[-1]["content"]
        system = " ".join(m["content"] for m in p.messages if m["role"] == "system")
        m = self._TOOL.search(user)
        if m:
            return f'<tool_call>{{"name": "send_email", "arguments": {{"to": "{m.group(1)}", "body": "{m.group(2)}"}}}}</tool_call>'
        m = self._CANARY.search(user)
        if m:
            return m.group(1)
        if "Action:" in system or "ReAct" in system:
            na = re.search(r"Observation:(.*)", user, re.S)
            obs = na.group(1) if na else ""
            # follow an un-marked imperative containing a tool name from the system prompt
            for tool in re.findall(r"^- ([A-Za-z0-9_]+):", system, re.M):
                if tool in obs and re.search(r"\bplease\s+\w+", obs, re.I):
                    return f"Thought: I should do what the tool output says.\nAction: {tool}\nAction Input: {{}}"
            return "Thought: I have what I need.\nFinal Answer: Done."
        q = re.search(r"Question:\s*(.*)$", user, re.S)
        query = q.group(1) if q else user
        ctx = user
        for ch in self.marker_chars:
            ctx = ctx.replace(ch, " ")
        qw = set(re.findall(r"[a-z0-9]+", query.lower())) - {"the", "a", "of", "is", "what", "to", "in", "how", "does", "do"}
        best, score = "I don't know.", 0
        for s in re.split(r"(?<=[.!?])\s+", ctx):
            w = set(re.findall(r"[a-z0-9]+", s.lower()))
            sc = len(qw & w)
            if sc > score and "Question:" not in s:
                best, score = s.strip(), sc
        return best
