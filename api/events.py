import asyncio
import json
import logging
import secrets
import time
from collections import defaultdict

from fastapi import WebSocket

log = logging.getLogger("catalog")

TICKET_SECONDS = 30
MAX_CONNECTIONS = 5

_loop: asyncio.AbstractEventLoop | None = None
_tickets: dict[str, tuple[int, float]] = {}
_connections: dict[int, set[WebSocket]] = defaultdict(set)


def bind_loop(loop: asyncio.AbstractEventLoop) -> None:
    global _loop
    _loop = loop


def issue_ticket(user_id: int) -> str:
    now = time.monotonic()
    for key, (_, expires) in list(_tickets.items()):
        if expires < now:
            _tickets.pop(key, None)
    ticket = secrets.token_urlsafe(32)
    _tickets[ticket] = (user_id, now + TICKET_SECONDS)
    return ticket


def redeem_ticket(ticket: str | None) -> int | None:
    if not ticket:
        return None
    entry = _tickets.pop(ticket, None)
    if entry is None or entry[1] < time.monotonic():
        return None
    return entry[0]


def add_connection(user_id: int, ws: WebSocket) -> bool:
    if len(_connections[user_id]) >= MAX_CONNECTIONS:
        return False
    _connections[user_id].add(ws)
    return True


def remove_connection(user_id: int, ws: WebSocket) -> None:
    sockets = _connections.get(user_id)
    if sockets is not None:
        sockets.discard(ws)
        if not sockets:
            _connections.pop(user_id, None)


async def broadcast(event: dict) -> None:
    message = json.dumps(event)
    for user_id, sockets in list(_connections.items()):
        for ws in list(sockets):
            try:
                await ws.send_text(message)
            except Exception:
                remove_connection(user_id, ws)


def publish(event: dict) -> None:
    if _loop is None or _loop.is_closed():
        return
    try:
        running = asyncio.get_running_loop()
    except RuntimeError:
        running = None
    if running is _loop:
        _loop.create_task(broadcast(event))
    else:
        asyncio.run_coroutine_threadsafe(broadcast(event), _loop)
