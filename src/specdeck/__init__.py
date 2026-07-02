"""SpecDeck public API."""

from __future__ import annotations

from specdeck.config import SpecDeckConfig
from specdeck.renderer import render_specdeck_html

__all__ = ["SpecDeckConfig", "render_specdeck_html"]
__version__ = "0.1.0"
