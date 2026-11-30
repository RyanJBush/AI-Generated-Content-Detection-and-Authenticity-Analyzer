"""R1 text origin scorer (Binoculars-style, Addendum A4). Uncalibrated in R1-B1."""

import platform
import sys

# CPython can invoke the Windows version command on its first platform query.
# Resolve it when the scorer is selected, before per-input subprocess blocking.
if sys.platform == "win32":
    platform.uname()
