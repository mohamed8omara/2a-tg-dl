"""Shared test setup."""

from __future__ import annotations

import pytest

from bot import apify


@pytest.fixture(autouse=True)
def isolated_apify_counter(tmp_path, monkeypatch):
    """Keep the monthly Apify counter out of the real data/ directory."""
    real = apify.UsageTracker

    class Isolated(real):
        def __init__(self, path, limit):
            super().__init__(tmp_path / "apify_usage.json", limit)

    monkeypatch.setattr(apify, "UsageTracker", Isolated)
