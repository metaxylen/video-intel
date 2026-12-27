"""Caption language preference matching, shared by both caption sources."""

from __future__ import annotations

from typing import Sequence


def language_rank(code: str, preferences: Sequence[str]) -> tuple[int, int] | None:
    """Sort key for ``code`` against ``preferences``; lower is better, None is no match.

    An exact or more specific track ("en-US" for "en") beats a sibling that only
    shares the primary language ("en" for "en-US") for the same preference.
    """
    primary = code.split("-")[0].casefold()
    for index, preference in enumerate(preferences):
        if code == preference or code.startswith(f"{preference}-"):
            return index, 0
        if primary == preference.split("-")[0].casefold():
            return index, 1
    return None
