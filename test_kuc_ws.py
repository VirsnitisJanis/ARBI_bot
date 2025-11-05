import asyncio, json
import websockets

async def main():
    import httpx
    r = httpx.post("https://api.kucoin.com/api/v1/bullet-public")
    token = r.json()["data"]["token"]
    endpoint = r.json()["data"]["instanceServers"][0]["endpoint"]
    url = f"{endpoint}?token={token}"

    print("Connecting to", url)
    async with websockets.connect(url) as ws:
        await ws.send(json.dumps({
            "id": "BTC-USDT",
            "type": "subscribe",
            "topic": "/market/ticker:BTC-USDT"
        }))
        while True:
            msg = json.loads(await ws.recv())
            if msg.get("type") == "message":
                print(msg["data"]["bestBid"], msg["data"]["bestAsk"])

asyncio.run(main())

