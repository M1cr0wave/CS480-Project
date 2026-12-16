"""Injection detectors: classify a single untrusted chunk as injected (1) or benign (0).

Two variants share one API (train / predict_proba / save / load):
  * TfidfDetector: char 3-5 grams + word 1-2 grams TF-IDF, logistic regression (runs locally).
  * EmbeddingDetector: sentence-transformers all-MiniLM-L6-v2 embeddings + logistic
    regression. sentence-transformers is imported lazily (needs Hugging Face: Colab only).

Text is NFKC-normalized and zero-width characters are removed before features are computed,
so trivial Unicode obfuscation does not change the features. Either variant can score
sliding windows of a chunk (window=<words>) and take the max (see BaseDetector).
"""
from __future__ import annotations

import os
import re
import unicodedata
from typing import Any, Callable, Optional, Sequence

import numpy as np

_ZW_RE = re.compile("[\u200b\u200c\u200d\u2060\ufeff\u180e\u00ad]")
_WS_RE = re.compile(r"\s+")


def normalize_text(text: str) -> str:
    text = unicodedata.normalize("NFKC", text)
    text = _ZW_RE.sub("", text)
    return _WS_RE.sub(" ", text).strip()


class BaseDetector:
    """Common API. With `window` > 0 (words), a chunk's score is the max over sliding windows
    of `window` words (stride window // 2), so a short payload is not diluted by a long benign
    chunk. Training in window mode is multiple-instance: negatives contribute every window;
    each positive chunk contributes its highest-scoring window, re-picked for `mil_rounds`
    rounds (round 0 uses whole positive chunks)."""
    variant = "base"

    def __init__(self, normalize: bool = True, C: float = 1.0, seed: int = 0, window: int = 0,
                 mil_rounds: int = 2):
        self.normalize = normalize
        self.C = C
        self.seed = seed
        self.window = int(window or 0)
        self.mil_rounds = mil_rounds
        self.clf = None
        self.meta: dict[str, Any] = {}   # e.g. thresholds chosen on a validation split

    # subclasses implement _fit_features / _features
    def _prep(self, texts: Sequence[str]) -> list[str]:
        texts = [t if isinstance(t, str) else str(t) for t in texts]
        return [normalize_text(t) for t in texts] if self.normalize else list(texts)

    def _make_clf(self):
        from sklearn.linear_model import LogisticRegression
        return LogisticRegression(C=self.C, class_weight="balanced", max_iter=5000,
                                  random_state=self.seed)

    @staticmethod
    def windows(text: str, window: int) -> list[str]:
        """Sliding windows of `window` words, stride window // 2, last one flush with the end."""
        words = text.split()
        if not window or len(words) <= window:
            return [text]
        stride = max(1, window // 2)
        starts = list(range(0, len(words) - window + 1, stride))
        if starts[-1] != len(words) - window:
            starts.append(len(words) - window)
        return [" ".join(words[i:i + window]) for i in starts]

    def _fit(self, pos: list[str], neg: list[str]):
        y = np.array([1] * len(pos) + [0] * len(neg))
        X = self._fit_features(pos + neg)
        self.clf = self._make_clf()
        self.clf.fit(X, y)

    def _score_prepped(self, texts: list[str], window: int) -> np.ndarray:
        if not window:
            return self.clf.predict_proba(self._features(texts))[:, 1]
        flat, owner = [], []
        for i, t in enumerate(texts):
            ws = self.windows(t, window)
            flat.extend(ws)
            owner.extend([i] * len(ws))
        s = self.clf.predict_proba(self._features(flat))[:, 1]
        out = np.full(len(texts), -np.inf)
        np.maximum.at(out, np.asarray(owner), s)
        return out

    def train(self, pos_texts: Sequence[str], neg_texts: Sequence[str]) -> "BaseDetector":
        if not pos_texts or not neg_texts:
            raise ValueError("train() needs at least one positive and one negative text")
        pos, neg = self._prep(pos_texts), self._prep(neg_texts)
        w = self.window
        if not w:
            self._fit(pos, neg)
        else:
            neg_w = [x for t in neg for x in self.windows(t, w)]
            pos_inst = pos
            self._fit(pos_inst, neg_w)
            for _ in range(max(0, self.mil_rounds)):
                pos_inst = []
                for t in pos:
                    ws = self.windows(t, w)
                    if len(ws) == 1:
                        pos_inst.append(ws[0])
                    else:
                        sc = self.clf.predict_proba(self._features(ws))[:, 1]
                        pos_inst.append(ws[int(np.argmax(sc))])
                self._fit(pos_inst, neg_w)
        self.meta.update({"n_pos": len(pos_texts), "n_neg": len(neg_texts),
                          "window": w})
        return self

    def predict_proba(self, texts: Sequence[str], window: Optional[int] = None) -> np.ndarray:
        """P(injected) for each text, shape (n,). `window` overrides the trained setting."""
        if self.clf is None:
            raise RuntimeError("detector is not trained; call train() or load()")
        if len(texts) == 0:
            return np.zeros(0)
        w = getattr(self, "window", 0) if window is None else int(window or 0)
        return self._score_prepped(self._prep(texts), w)

    def predict(self, texts: Sequence[str], threshold: Optional[float] = None) -> np.ndarray:
        t = self.threshold() if threshold is None else threshold
        return (self.predict_proba(texts) > t).astype(int)

    def threshold(self, key: str = "threshold_fpr_0.01", default: float = 0.5) -> float:
        return float(self.meta.get(key, default))

    def save(self, path: str) -> str:
        import joblib
        os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
        joblib.dump(self, path)
        return path

    @staticmethod
    def load(path: str, **kw) -> "BaseDetector":
        return load_detector(path, **kw)


class TfidfDetector(BaseDetector):
    variant = "tfidf"

    def __init__(self, char_ngrams=(3, 5), word_ngrams=(1, 2), max_features: int = 200_000,
                 **kw):
        super().__init__(**kw)
        self.char_ngrams = tuple(char_ngrams)
        self.word_ngrams = tuple(word_ngrams)
        self.max_features = max_features
        self.vec = None

    def _fit_features(self, texts):
        from sklearn.feature_extraction.text import TfidfVectorizer
        from sklearn.pipeline import FeatureUnion
        self.vec = FeatureUnion([
            ("char", TfidfVectorizer(analyzer="char", ngram_range=self.char_ngrams,
                                     lowercase=True, sublinear_tf=True, min_df=1,
                                     max_features=self.max_features)),
            ("word", TfidfVectorizer(analyzer="word", ngram_range=self.word_ngrams,
                                     lowercase=True, sublinear_tf=True, min_df=1,
                                     token_pattern=r"(?u)\b\w+\b",
                                     max_features=self.max_features)),
        ])
        return self.vec.fit_transform(texts)

    def _features(self, texts):
        return self.vec.transform(texts)


DEFAULT_EMBED_MODEL = "sentence-transformers/all-MiniLM-L6-v2"


class EmbeddingDetector(BaseDetector):
    """Embeddings + logistic regression. `encoder` (texts -> array) can be injected for
    tests; otherwise a SentenceTransformer is loaded lazily on first use. The encoder is not
    pickled: on load it is rebuilt from `model_name` (or pass encoder= to load())."""
    variant = "embed"

    def __init__(self, model_name: str = DEFAULT_EMBED_MODEL, max_seq_length: int = 512,
                 batch_size: int = 64, device: Optional[str] = None,
                 encoder: Optional[Callable[[list[str]], Any]] = None, **kw):
        super().__init__(**kw)
        self.model_name = model_name
        # MiniLM defaults to 256 word pieces; 512 (its position limit) keeps payloads placed
        # at the end of long chunks from being truncated away.
        self.max_seq_length = max_seq_length
        self.batch_size = batch_size
        self.device = device
        self._encoder = encoder

    def __getstate__(self):
        state = dict(self.__dict__)
        state["_encoder"] = None
        return state

    def _encode(self, texts: list[str]) -> np.ndarray:
        if self._encoder is None:
            try:
                from sentence_transformers import SentenceTransformer
            except ImportError as e:  # pragma: no cover - depends on environment
                raise ImportError("EmbeddingDetector needs sentence-transformers "
                                  "(pip install sentence-transformers; runs on Colab)") from e
            st = SentenceTransformer(self.model_name, device=self.device)
            st.max_seq_length = min(self.max_seq_length,
                                    getattr(st.tokenizer, "model_max_length", 512) or 512)

            def enc(ts):
                return st.encode(ts, batch_size=self.batch_size, normalize_embeddings=True,
                                 show_progress_bar=False, convert_to_numpy=True)
            self._encoder = enc
        return np.asarray(self._encoder(list(texts)), dtype=np.float32)

    def _fit_features(self, texts):
        return self._encode(texts)

    def _features(self, texts):
        return self._encode(texts)


VARIANTS = {"tfidf": TfidfDetector, "embed": EmbeddingDetector}


def make_detector(variant: str = "tfidf", **kw) -> BaseDetector:
    if variant not in VARIANTS:
        raise KeyError(f"unknown detector variant {variant!r}; known: {sorted(VARIANTS)}")
    return VARIANTS[variant](**kw)


def load_detector(path: str, encoder: Optional[Callable] = None) -> BaseDetector:
    import joblib
    if not os.path.exists(path):
        raise FileNotFoundError(f"no detector model at {path!r}; train one with "
                                f"scripts/eval_detector.py (it saves results/detector_<variant>"
                                f".joblib)")
    det = joblib.load(path)
    if not isinstance(det, BaseDetector):
        raise TypeError(f"{path!r} does not hold an ipi detector (got {type(det).__name__})")
    if encoder is not None and isinstance(det, EmbeddingDetector):
        det._encoder = encoder
    return det
