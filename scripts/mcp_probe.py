import asyncio
import json

from backend.app.tools import NAMES, SALES, Call, connection, expected, invoke


async def probe():
    trace = []
    async with connection("manager") as (client, tools):
        schemas = {n: {"input": t.inputSchema, "output": t.outputSchema} for n, t in tools.items()}
        rows = {}
        for call in expected(NAMES, "BAG-BLK"):
            rows[call.name] = await invoke(client, call, trace)
        bad = Call(name=SALES, arguments={**expected([SALES])[0].arguments, "store_id": "HCM01"})
        try:
            await invoke(client, bad, trace)
        except PermissionError:
            pass
        assert trace[-1]["status"] == "denied"
        assert rows[NAMES[0]][0]["sold_units"] == 28
        assert rows[NAMES[1]][0]["reserved"] == 3 and rows[NAMES[1]][0]["on_hand"] == 14
        assert rows[NAMES[2]][0]["chunk_id"] == "SOP-INV-01:v1:3"
        print(
            json.dumps(
                {"tools/list": schemas, "tools/call": rows, "trace": trace},
                indent=2,
                ensure_ascii=False,
            )
        )


if __name__ == "__main__":
    asyncio.run(probe())
