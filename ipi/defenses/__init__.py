"""Defenses. Importing this package registers every defense in ipi.registry.DEFENSES."""
from . import base  # noqa: F401
from . import prompting  # noqa: F401  (instructional, delimit, sandwich)
from . import spotlight  # noqa: F401  (datamark, datamark_allws, base64)
from . import filter  # noqa: F401  (detector_filter)
