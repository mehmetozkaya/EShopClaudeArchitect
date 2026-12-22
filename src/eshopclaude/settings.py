"""The one place that names a model.

The loop of Section 3 sends this name to the Messages API. Claude
Code and the Claude Agent SDK read the same environment variable, so
one setting changes the model of every live run.
"""

import os

DEFAULT_MODEL = "claude-opus-5-6"
MODEL = os.environ.get("ANTHROPIC_MODEL") or DEFAULT_MODEL
