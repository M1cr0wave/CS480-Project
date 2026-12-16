"""Prompt-injection detectors (secondary result): flag untrusted chunks that carry
instruction-like injected text. See ipi/detector/models.py and scripts/eval_detector.py."""
from .models import (BaseDetector, EmbeddingDetector, TfidfDetector, VARIANTS,  # noqa: F401
                     load_detector, make_detector, normalize_text)
from .metrics import auroc, threshold_at_fpr, rate_above  # noqa: F401
