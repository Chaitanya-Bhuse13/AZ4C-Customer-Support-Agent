import sys
from pathlib import Path
from urllib.error import URLError

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))


@pytest.fixture(autouse=True)
def disable_live_llm(monkeypatch):
    import llm

    def offline_chat(*args, **kwargs):
        raise URLError("Live Ollama calls are disabled in automated tests.")

    monkeypatch.setattr(llm, "chat", offline_chat)
