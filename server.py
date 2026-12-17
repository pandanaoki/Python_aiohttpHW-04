import asyncio
from pathlib import Path
from aiohttp import web, WSMsgType

clients = set()


# Главная страница
async def index(request):
    return web.FileResponse(
        Path(__file__).parent / "index.html"
    )


# Подключение через WebSocket
async def websocket_handler(request):
    ws = web.WebSocketResponse(heartbeat=10)
    await ws.prepare(request)

    clients.add(ws)
    print("Клиент подключился")

    try:
        async for msg in ws:
            if msg.type == WSMsgType.TEXT:
                if msg.data == "ping":
                    await ws.send_str("pong")

            elif msg.type == WSMsgType.ERROR:
                print(ws.exception())
    finally:
        clients.discard(ws)
        print("Клиент отключился")

    return ws


# Отправка новости клиенту
async def send_news(ws, news):
    try:
        await ws.send_json(news)
    except (ConnectionError, RuntimeError):
        clients.discard(ws)


# Получение и рассылка новостей
async def news_handler(request):
    try:
        data = await request.json()
    except ValueError:
        return web.json_response(
            {"error": "Invalid JSON"}, status=400
        )

    if not isinstance(data, dict) or not isinstance(
        data.get("message"), str
    ):
        return web.json_response(
            {"error": "Message is required"}, status=400
        )

    await asyncio.gather(
        *(send_news(ws, data) for ws in list(clients))
    )

    return web.json_response({"status": "ok"})


# Проверка доступности сервера
async def health_handler(request):
    return web.json_response({"status": "ok"})


app = web.Application()

app.router.add_get("/", index)
app.router.add_get("/ws", websocket_handler)
app.router.add_post("/news", news_handler)
app.router.add_get("/health", health_handler)

web.run_app(app, port=8080)
