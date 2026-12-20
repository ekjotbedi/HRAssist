import json
import os
import tempfile
from pathlib import Path

# Tests use their own folder and never call a real model. This must run before hrassist is imported.
os.environ["DATA_DIR"] = tempfile.mkdtemp()
os.environ["LLM_URL"] = ""

import pytest  # noqa: E402

from hrassist import etl  # noqa: E402
from hrassist.generate import generate  # noqa: E402
from hrassist.search import PolicySearch  # noqa: E402


@pytest.fixture(scope="session", autouse=True)
def database():
    folder = Path(os.environ["DATA_DIR"])
    employees, leave = generate()
    employees.to_csv(folder / "employees.csv", index=False)
    (folder / "leave.json").write_text(json.dumps(leave))
    return etl.run()


@pytest.fixture(scope="session")
def search(database):
    return PolicySearch.from_database()
