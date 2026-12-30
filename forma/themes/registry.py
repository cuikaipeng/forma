"""Dynamic registry of pluggable forma themes."""

from __future__ import annotations

from typing import Dict, List

from .bonsai import BonsaiTheme
from .city import CityTheme
from .galaxy import GalaxyTheme
from .plan import PlanTheme
from .sdk import ThemeInfo, ThemeRenderer
from .tower import TowerTheme

_REGISTRY: Dict[str, ThemeRenderer] = {}


def register_theme(renderer: ThemeRenderer) -> None:
    """Register a custom or built-in theme renderer by its unique name."""
    _REGISTRY[renderer.info.name.lower()] = renderer


def _ensure_defaults() -> None:
    if not _REGISTRY:
        register_theme(GalaxyTheme())
        register_theme(TowerTheme())
        register_theme(BonsaiTheme())
        register_theme(CityTheme())
        register_theme(PlanTheme())


def get_theme(name: str) -> ThemeRenderer:
    """Resolve a theme renderer by name."""
    _ensure_defaults()
    key = name.strip().lower()
    if key not in _REGISTRY:
        available = ", ".join(sorted(_REGISTRY.keys()))
        raise KeyError(f"Unknown theme '{name}'. Available themes: {available}")
    return _REGISTRY[key]


def list_themes() -> List[ThemeInfo]:
    """Return metadata for all registered themes."""
    _ensure_defaults()
    return [r.info for _, r in sorted(_REGISTRY.items())]
