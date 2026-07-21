import asyncio
import collections
import json
import logging
import os
import sys
import time
import uuid
from dataclasses import dataclass, field
from typing import Any

from fastapi import FastAPI, HTTPException, Query, Request, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, PlainTextResponse, StreamingResponse
import redis

# Adjust Python path to resolve backend core modules
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.app.core.config import settings
from backend.app.core.redis_client import cache_manager

# Configure logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s - WebSocketGateway - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

MAX_CLIENT_QUEUE = 120
PING_INTERVAL_SECONDS = 20
PONG_TIMEOUT_SECONDS = 45
CLIENT_IDLE_TIMEOUT_SECONDS = 90
MAX_INBOUND_MESSAGES = 120
INBOUND_WINDOW_SECONDS = 60
REDIS_CHANNEL = "flight_positions"

@dataclass
class ConnectionState:
    client_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    websocket: WebSocket | None = None
    queue: asyncio.Queue = field(default_factory=lambda: asyncio.Queue(maxsize=MAX_CLIENT_QUEUE))
    remote_addr: str = "unknown"
    connected_at: float = field(default_factory=time.monotonic)
    last_pong: float = field(default_factory=time.monotonic)
    message_timestamps: collections.deque = field(default_factory=lambda: collections.deque(maxlen=MAX_INBOUND_MESSAGES))
    disconnected: bool = False
    send_task: asyncio.Task | None = None
    receive_task: asyncio.Task | None = None

    def should_disconnect(self) -> bool:
        return time.monotonic() - self.last_pong > PONG_TIMEOUT_SECONDS

    def inbound_rate_exceeded(self) -> bool:
        now = time.monotonic()
        self.message_timestamps.append(now)
        while self.message_timestamps and now - self.message_timestamps[0] > INBOUND_WINDOW_SECONDS:
            self.message_timestamps.popleft()
        return len(self.message_timestamps) > MAX_INBOUND_MESSAGES

class ConnectionManager:
    def __init__(self):
        self.websockets: dict[str, ConnectionState] = {}
        self.sse_connections: dict[str, ConnectionState] = {}
        self.lock = asyncio.Lock()
        self.messages_forwarded = 0
        self.slow_clients_dropped = 0

    async def connect_websocket(self, websocket: WebSocket) -> ConnectionState:
        await websocket.accept()
        state = ConnectionState(websocket=websocket)
        state.remote_addr = websocket.client.host if websocket.client else "unknown"
        state.send_task = asyncio.create_task(self._ws_sender(state))
        state.receive_task = asyncio.create_task(self._ws_receiver(state))

        async with self.lock:
            self.websockets[state.client_id] = state

        logger.info(f"WS client connected {state.client_id} from {state.remote_addr}. Total connections: {len(self.websockets)}")
        await self._send_initial_snapshot(state)
        return state

    async def _send_initial_snapshot(self, state: ConnectionState) -> None:
        try:
            active_flights = cache_manager.get_all_flight_positions()
            if active_flights:
                await self._offer_message(state, {"type": "init", "data": active_flights})
                logger.debug(f"Queued initial snapshot for {state.client_id} ({len(active_flights)} flights).")
        except Exception as e:
            logger.warning(f"Failed initial snapshot for {state.client_id}: {e}")

    async def _ws_sender(self, state: ConnectionState) -> None:
        try:
            while True:
                message = await state.queue.get()
                if state.websocket is None:
                    break
                try:
                    await asyncio.wait_for(state.websocket.send_json(message), timeout=5.0)
                except asyncio.TimeoutError:
                    logger.warning(f"Timeout sending to slow WS client {state.client_id}.")
                    await self.disconnect_websocket(state.client_id)
                    break
                except Exception as exc:
                    logger.warning(f"Send failure for client {state.client_id}: {exc}")
                    await self.disconnect_websocket(state.client_id)
                    break
        except asyncio.CancelledError:
            logger.debug(f"Sender task cancelled for {state.client_id}")

    async def _ws_receiver(self, state: ConnectionState) -> None:
        try:
            while True:
                if state.websocket is None:
                    break
                msg = await state.websocket.receive_text()
                if state.inbound_rate_exceeded():
                    logger.warning(f"Inbound message rate exceeded for {state.client_id}. Disconnecting.")
                    await self.disconnect_websocket(state.client_id)
                    break
                if msg == "pong":
                    state.last_pong = time.monotonic()
                else:
                    logger.debug(f"Unhandled WS payload from {state.client_id}: {msg}")
        except WebSocketDisconnect:
            await self.disconnect_websocket(state.client_id)
        except asyncio.CancelledError:
            logger.debug(f"Receiver task cancelled for {state.client_id}")
        except Exception as exc:
            logger.error(f"Receiver loop error {state.client_id}: {exc}")
            await self.disconnect_websocket(state.client_id)

    async def disconnect_websocket(self, client_id: str) -> None:
        async with self.lock:
            state = self.websockets.pop(client_id, None)
        if not state:
            return
        state.disconnected = True
        if state.receive_task:
            state.receive_task.cancel()
        if state.send_task:
            state.send_task.cancel()
        if state.websocket:
            try:
                await state.websocket.close(code=1001)
            except Exception:
                pass
        logger.info(f"WS client disconnected {client_id}. Remaining connections: {len(self.websockets)}")

    async def connect_sse(self, remote_addr: str) -> ConnectionState:
        state = ConnectionState(websocket=None)
        state.remote_addr = remote_addr
        async with self.lock:
            self.sse_connections[state.client_id] = state
        logger.info(f"SSE client connected {state.client_id} from {remote_addr}. Total SSE connections: {len(self.sse_connections)}")
        await self._send_initial_snapshot(state)
        return state

    async def disconnect_sse(self, client_id: str) -> None:
        async with self.lock:
            state = self.sse_connections.pop(client_id, None)
        if not state:
            return
        state.disconnected = True
        logger.info(f"SSE client disconnected {client_id}. Remaining SSE connections: {len(self.sse_connections)}")

    async def broadcast(self, message: dict) -> None:
        self.messages_forwarded += 1
        async with self.lock:
            states = list(self.websockets.values()) + list(self.sse_connections.values())
        for state in states:
            await self._offer_message(state, {"type": "update", "data": message})

    async def _offer_message(self, state: ConnectionState, message: dict) -> None:
        if state.disconnected:
            return
        try:
            state.queue.put_nowait(message)
        except asyncio.QueueFull:
            self.slow_clients_dropped += 1
            try:
                _ = state.queue.get_nowait()
                state.queue.put_nowait(message)
                logger.warning(f"Slow client buffer full, dropped oldest message for {state.client_id}.")
            except Exception:
                logger.warning(f"Disconnecting extremely slow client {state.client_id}.")
                await self.disconnect_websocket(state.client_id)

    async def send_ping(self, state: ConnectionState) -> None:
        await self._offer_message(state, {"type": "ping"})

    async def health_check(self) -> dict[str, Any]:
        return {
            "status": "healthy",
            "active_websockets": len(self.websockets),
            "active_sse": len(self.sse_connections),
            "messages_forwarded": self.messages_forwarded,
            "slow_clients_dropped": self.slow_clients_dropped,
        }

    async def purge_stale_connections(self) -> None:
        async with self.lock:
            stale_ws = [client_id for client_id, state in self.websockets.items() if state.should_disconnect()]
        for client_id in stale_ws:
            logger.info(f"Disconnecting stale client {client_id} due to missed heartbeat.")
            await self.disconnect_websocket(client_id)

manager = ConnectionManager()

async def redis_listener() -> None:
    reconnect_delay = 1.0
    while True:
        try:
            r_client = redis.Redis(
                host=settings.REDIS_HOST,
                port=settings.REDIS_PORT,
                decode_responses=True,
                socket_timeout=5.0,
                socket_connect_timeout=5.0,
            )
            pubsub = r_client.pubsub(ignore_subscribe_messages=True)
            pubsub.subscribe(REDIS_CHANNEL)
            logger.info(f"Bound to Redis Pub/Sub channel '{REDIS_CHANNEL}'.")

            while True:
                msg = pubsub.get_message(timeout=1.0)
                if msg and msg.get("type") == "message":
                    try:
                        data = json.loads(msg["data"])
                        await manager.broadcast(data)
                    except Exception as ex:
                        logger.error(f"Invalid Redis payload: {ex}")
                await asyncio.sleep(0.01)
        except Exception as ex:
            logger.error(f"Redis listener error: {ex}")
            await asyncio.sleep(reconnect_delay)
            reconnect_delay = min(30.0, reconnect_delay * 2)

async def heartbeat_loop() -> None:
    while True:
        await asyncio.sleep(PING_INTERVAL_SECONDS)
        async with manager.lock:
            states = list(manager.websockets.values())
        for state in states:
            if state.disconnected:
                continue
            await manager.send_ping(state)
        await manager.purge_stale_connections()

async def sse_event_stream(state: ConnectionState):
    try:
        yield "retry: 10000\n\n"
        while True:
            try:
                event = await asyncio.wait_for(state.queue.get(), timeout=15.0)
                encoded = json.dumps(event)
                yield f"data: {encoded}\n\n"
            except asyncio.TimeoutError:
                yield ": keep-alive\n\n"
    except asyncio.CancelledError:
        logger.debug(f"SSE generator cancelled for {state.client_id}")
    finally:
        await manager.disconnect_sse(state.client_id)

app = FastAPI(title="SkylineIQ WebSocket Gateway")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("startup")
async def startup_event() -> None:
    app.state.redis_task = asyncio.create_task(redis_listener())
    app.state.heartbeat_task = asyncio.create_task(heartbeat_loop())
    logger.info("SkylineIQ WebSocket Gateway online on port 8001.")

@app.on_event("shutdown")
async def shutdown_event() -> None:
    for task_name in ("redis_task", "heartbeat_task"):
        task = getattr(app.state, task_name, None)
        if task:
            task.cancel()
    await asyncio.gather(*(task for task in (getattr(app.state, "redis_task", None), getattr(app.state, "heartbeat_task", None)) if task), return_exceptions=True)

@app.get("/live")
def liveness_probe() -> dict[str, str]:
    return {"status": "alive"}

@app.get("/ready")
def readiness_probe() -> dict[str, str]:
    try:
        cache_manager.client.ping()
    except Exception:
        raise HTTPException(status_code=503, detail="Redis dependency is not ready.")
    return {"status": "ready"}

@app.get("/health")
async def health_check() -> JSONResponse:
    health = await manager.health_check()
    return JSONResponse(content=health)

@app.get("/metrics")
async def metrics() -> PlainTextResponse:
    health = await manager.health_check()
    metrics = [
        "# HELP skylineiq_websocket_gateway_active_websockets Current active WebSocket connections",
        "# TYPE skylineiq_websocket_gateway_active_websockets gauge",
        f"skylineiq_websocket_gateway_active_websockets {health['active_websockets']}",
        "# HELP skylineiq_websocket_gateway_active_sse Current active SSE connections",
        "# TYPE skylineiq_websocket_gateway_active_sse gauge",
        f"skylineiq_websocket_gateway_active_sse {health['active_sse']}",
        "# HELP skylineiq_websocket_gateway_messages_forwarded_total Total flight position messages forwarded",
        "# TYPE skylineiq_websocket_gateway_messages_forwarded_total counter",
        f"skylineiq_websocket_gateway_messages_forwarded_total {health['messages_forwarded']}",
        "# HELP skylineiq_websocket_gateway_slow_clients_dropped_total Total slow consumers dropped to protect the gateway",
        "# TYPE skylineiq_websocket_gateway_slow_clients_dropped_total counter",
        f"skylineiq_websocket_gateway_slow_clients_dropped_total {health['slow_clients_dropped']}",
    ]
    return PlainTextResponse("\n".join(metrics), media_type="text/plain; version=0.0.4")

@app.websocket("/ws/positions")
async def websocket_gateway_endpoint(websocket: WebSocket, token: str | None = Query(None)) -> None:
    state = await manager.connect_websocket(websocket)
    try:
        if state.receive_task:
            await state.receive_task
    except WebSocketDisconnect:
        pass
    except Exception as exc:
        logger.error(f"WebSocket endpoint error: {exc}")
    finally:
        await manager.disconnect_websocket(state.client_id)

@app.get("/sse/positions")
async def sse_positions(request: Request) -> StreamingResponse:
    remote_addr = request.client.host if request.client else "unknown"
    state = await manager.connect_sse(remote_addr)
    return StreamingResponse(sse_event_stream(state), media_type="text/event-stream")
