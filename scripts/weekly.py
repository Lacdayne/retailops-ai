import json

from backend.app.finance import get_sales_summary, overview
from backend.app.store import connect


def summary():
    with connect() as db:
        return get_sales_summary(db)


if __name__ == "__main__":
    print(json.dumps(overview("analyst"), indent=2, default=str))
