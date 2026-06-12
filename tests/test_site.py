"""Keeps the GitHub Pages bundle (docs/specs.json) in sync with the package specs.

docs/specs.json is a generated artifact (`model-formulary build-site`) and is
not committed; the Pages workflow regenerates it at deploy time. When it does
exist locally, it must match the current specs.
"""

import json
from pathlib import Path

import pytest

from model_formulary import get_registry

BUNDLE_PATH = Path(__file__).resolve().parent.parent / "docs" / "specs.json"


def test_specs_json_matches_registry():
    if not BUNDLE_PATH.exists():
        pytest.skip("docs/specs.json not generated; run `model-formulary build-site`")
    bundled = json.loads(BUNDLE_PATH.read_text(encoding="utf-8"))
    registry = get_registry(include_env_path=False)
    current = [tool.describe() for tool in registry.tools()]
    assert bundled == current, "docs/specs.json is stale — run `model-formulary build-site`"
