import json
import logging

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

import events
from auth import CurrentUser
from config import settings
from schemas import Ticket

router = APIRouter(tags=["realtime"])
log = logging.getLogger("catalog")

MAX_MESSAGE = 1024


@router.post("/ws/ticket", response_model=Ticket, summary="One-time WebSocket ticket")
def ws_ticket(user: CurrentUser):
    return Ticket(ticket=events.issue_ticket(user.id))


@router.websocket("/ws")
async def ws(websocket: WebSocket, ticket: str | None = None):
    if websocket.headers.get("origin") != settings.frontend_origin:
        log.warning("websocket refused: foreign origin")
        await websocket.close(code=4403)
        return
    user_id = events.redeem_ticket(ticket)
    if user_id is None:
        log.warning("websocket refused: no valid ticket")
        await websocket.close(code=4401)
        return
    await websocket.accept()
    if not events.add_connection(user_id, websocket):
        await websocket.close(code=4429)
        return
    try:
        while True:
            message = await websocket.receive_text()
            if len(message.encode()) > MAX_MESSAGE:
                await websocket.close(code=1008)
                break
            try:
                data = json.loads(message)
            except ValueError:
                data = None
            if data != {"type": "ping"}:
                await websocket.close(code=1008)
                break
            await websocket.send_text(json.dumps({"type": "pong"}))
    except WebSocketDisconnect:
        pass
    finally:
        events.remove_connection(user_id, websocket)
