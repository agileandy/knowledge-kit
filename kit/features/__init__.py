"""Feature pages. The app finds each module in this folder automatically.

A feature module has:
  TITLE    the menu label
  handle   a function: handle(request) -> Response
and can have:
  SLUG     the page path (default: the module name, with "_" changed to "-")
  MENU     False to keep the page out of the menu (default True)
  ORDER    the menu position, low numbers first (default 50)
"""

from __future__ import annotations

import importlib
import pkgutil


def discover() -> list:
    """Import each feature module in this package that has a handle function."""
    found = []
    for info in sorted(pkgutil.iter_modules(__path__), key=lambda item: item.name):
        if info.name.startswith("_"):
            continue
        module = importlib.import_module(f"{__name__}.{info.name}")
        if callable(getattr(module, "handle", None)):
            found.append(module)
    return found
