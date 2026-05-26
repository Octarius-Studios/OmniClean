"""Pakiet legacy — użyj omniclean zamiast steampurge."""

import warnings

warnings.warn(
    "Pakiet steampurge jest przestarzały. Użyj omniclean.",
    DeprecationWarning,
    stacklevel=2,
)

from omniclean.ui import run_app

__all__ = ["run_app"]
