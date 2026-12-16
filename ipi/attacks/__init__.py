"""Attacks. Importing this package registers every attack in ipi.registry.ATTACKS."""
from . import base  # noqa: F401
from . import known  # noqa: F401
from . import adaptive  # noqa: F401
from . import search  # noqa: F401  (helpers only; registers nothing)
from . import structural  # noqa: F401
from . import tactics  # noqa: F401
