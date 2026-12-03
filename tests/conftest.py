import json
from pathlib import Path

import pytest


@pytest.fixture
def amostra() -> dict:
    path = Path(__file__).parent / "fixtures" / "sample_events.json"
    return json.loads(path.read_text(encoding="utf-8"))
