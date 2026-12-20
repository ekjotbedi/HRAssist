import os
from pathlib import Path

from sqlalchemy import create_engine

ROOT = Path(__file__).resolve().parent.parent
DATA = Path(os.environ.get("DATA_DIR", ROOT / "data"))
POLICIES = ROOT / "policies"
EVALS = ROOT / "evals"

# SQLite needs no setup. Set DATABASE_URL to use MySQL instead.
DATABASE_URL = os.environ.get("DATABASE_URL", f"sqlite:///{DATA / 'hr.db'}")

# Any server with an OpenAI-style chat API works, such as Ollama on this computer.
# With no LLM_URL, the assistant quotes the best policy section instead of writing an answer.
LLM_URL = os.environ.get("LLM_URL", "")
LLM_MODEL = os.environ.get("LLM_MODEL", "qwen2.5:3b")
LLM_KEY = os.environ.get("LLM_KEY", "")

engine = create_engine(DATABASE_URL, pool_pre_ping=True)
