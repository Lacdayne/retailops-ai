"""Write local random demo credentials once. Never print them to logs."""

import os
from secrets import token_hex

keys = [
    "DB_ADMIN_PASSWORD",
    "DB_READER_PASSWORD",
    "MANAGER_TOKEN",
    "ANALYST_TOKEN",
    "APPROVER_TOKEN",
    "SUPPORT_TOKEN",
]
if not os.path.exists(".env"):
    with os.fdopen(os.open(".env", os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600), "w") as out:
        out.write("".join(f"{name}={token_hex(24)}\n" for name in keys))
        out.write("LLM_MODE=mock\nGEMINI_MODEL=gemini-3.1-flash-lite\n")
