"""Imports each dataset module so it registers itself. Data workstream owns this file."""
from . import bipia, custom_rag, injecagent, toy  # noqa: F401
from . import variants  # noqa: F401,E402
