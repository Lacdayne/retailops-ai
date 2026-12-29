import os
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

TZ = ZoneInfo("Asia/Ho_Chi_Minh")
AS_OF = datetime(2026, 6, 15, tzinfo=TZ)
START = AS_OF - timedelta(days=14)
STORE = "HN01"
SKUS = ("BAG-BLK", "BAG-RED", "BELT-TAN", "CAP-BLU", "SCARF-PNK", "WAL-GRN", "BAG-WHT", "HAT-GRY")
QDRANT = os.getenv("QDRANT_URL", "http://127.0.0.1:56333")
SOURCE = "SOP-INV-01:v1:3"
