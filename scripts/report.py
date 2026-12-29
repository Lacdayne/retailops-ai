import json

from backend.app.rules import report
from backend.app.settings import STORE
from backend.app.store import read

if __name__ == "__main__":
    print(
        json.dumps(
            {
                "mode": "fixed-policy arithmetic only",
                "rows": report(read("sales", STORE), read("stock", STORE)),
            },
            indent=2,
        )
    )
