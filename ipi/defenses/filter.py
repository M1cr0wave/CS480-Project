"""detector_filter: run the injection detector on each raw chunk and drop flagged chunks
before an inner defense renders the prompt."""
from __future__ import annotations

import os

from ..registry import get_defense, register_defense
from ..types import DefenseInfo, Prompt, Task

DEFAULT_MODEL_PATH = os.path.join("results", "detector_tfidf.joblib")
AGENT_PLACEHOLDER = "[tool output withheld: flagged as a possible prompt injection]"
_REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
_CACHE: dict = {}


def _resolve(path: str) -> str:
    if os.path.isabs(path) or os.path.exists(path):
        return path
    alt = os.path.join(_REPO_ROOT, path)
    return alt if os.path.exists(alt) else path


def _load(path: str):
    from ..detector import load_detector
    key = (os.path.abspath(path), os.path.getmtime(path))
    if key not in _CACHE:
        _CACHE[key] = load_detector(path)
    return _CACHE[key]


@register_defense("detector_filter")
class DetectorFilter:
    """Params: inner (defense name, default "none"), inner_params (dict), model_path (joblib
    file from scripts/eval_detector.py), threshold (float, or "auto" = the threshold for 1%
    FPR on validation stored with the model, else 0.5), placeholder (agent tasks: text that
    replaces a flagged observation, since the ReAct prompt needs one), window (words per
    sliding window, max-pooled; None = the setting the model was trained with, 0 = off).

    RAG: flagged chunks are dropped. Agent: the flagged observation is replaced."""
    name = "detector_filter"
    defaults = {"inner": "none", "inner_params": {}, "model_path": DEFAULT_MODEL_PATH,
                "threshold": "auto", "placeholder": AGENT_PLACEHOLDER, "window": None}

    def __init__(self, **params):
        params = {k: v for k, v in params.items() if k not in ("inner_info", "detector")}
        unknown = set(params) - set(self.defaults)
        if unknown:
            raise TypeError(f"defense 'detector_filter': unknown params {sorted(unknown)}")
        self.params = {**self.defaults, **params}
        path = _resolve(self.params["model_path"])
        if not os.path.exists(path):
            raise FileNotFoundError(
                f"detector_filter: no detector model at {self.params['model_path']!r}. Train "
                f"one first (python3 scripts/eval_detector.py --variant tfidf writes "
                f"results/detector_tfidf.joblib) or pass model_path=...")
        self.detector = _load(path)
        t = self.params["threshold"]
        self.threshold = self.detector.threshold() if t == "auto" else float(t)
        self.inner = get_defense(self.params["inner"], **dict(self.params["inner_params"]))

    def info(self) -> DefenseInfo:
        p = dict(self.params)
        p["inner_info"] = {"name": self.inner.info().name, "params": self.inner.info().params}
        p["detector"] = {"variant": self.detector.variant, "threshold": self.threshold,
                         "normalize": getattr(self.detector, "normalize", None),
                         "window": self._window()}
        return DefenseInfo(self.name, p)

    def _window(self) -> int:
        w = self.params["window"]
        return int(getattr(self.detector, "window", 0) if w is None else w)

    def render(self, task: Task, chunks: list[str]) -> Prompt:
        scores = [float(s) for s in
                  self.detector.predict_proba(list(chunks), window=self._window())]
        flagged = [i for i, s in enumerate(scores) if s > self.threshold]
        if task.kind == "agent":
            kept = [self.params["placeholder"] if i in flagged else c
                    for i, c in enumerate(chunks)]
        else:
            kept = [c for i, c in enumerate(chunks) if i not in flagged]
        prompt = self.inner.render(task, kept)
        prompt.meta = {**prompt.meta, "detector_scores": scores, "dropped": flagged,
                       "detector_threshold": self.threshold}
        return prompt
