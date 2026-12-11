"""Card C18 saved-searches: named queries in data/saved-searches.json. See BACKLOG.md."""

from __future__ import annotations

from pathlib import Path
from urllib.parse import urlencode

from kit.core import store

NAME = "saved-searches"


def _load(data_dir: str | Path) -> list[dict]:
    return store.load(data_dir, NAME, {"searches": []}).get("searches", [])


def _save(data_dir: str | Path, searches: list[dict]) -> None:
    store.save(data_dir, NAME, {"searches": searches})


def all_searches(data_dir: str | Path) -> list[dict]:
    """Return the saved searches in name order (upper and lower case are the same)."""
    return sorted(_load(data_dir), key=lambda s: (s["name"].casefold(), s["name"]))


def save(data_dir: str | Path, name: str, query: str) -> bool:
    """Save query with name. Return True if a search with this name existed and was replaced."""
    searches = _load(data_dir)
    replaced = any(s["name"] == name for s in searches)
    searches = [s for s in searches if s["name"] != name]
    searches.append({"name": name, "query": query})
    _save(data_dir, searches)
    return replaced


def delete(data_dir: str | Path, name: str) -> bool:
    """Delete the search with name. Return False if no search has this name."""
    searches = _load(data_dir)
    kept = [s for s in searches if s["name"] != name]
    if len(kept) == len(searches):
        return False
    _save(data_dir, kept)
    return True


def search_url(query: str) -> str:
    """Return the Search page URL for query, with the query encoded."""
    return "/search?" + urlencode({"q": query})
