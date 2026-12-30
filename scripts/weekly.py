import json
from pathlib import Path

from backend.app.settings import START, STORE
from backend.app.store import connect


def summary():
    with connect() as db:
        return db.execute(
            Path("db/weekly.sql").read_text(), dict(start=START, store=STORE)
        ).fetchall()


if __name__ == "__main__":
    print(json.dumps(summary(), indent=2, default=str))
