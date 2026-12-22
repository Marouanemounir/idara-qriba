import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))


@pytest.fixture(scope="session")
def store():
    from idara.data import Store
    return Store()


@pytest.fixture(scope="session")
def bot(store):
    from idara.bot import Bot
    return Bot(store, llm=lambda *_: None)  # local rules only: tests never call the network
