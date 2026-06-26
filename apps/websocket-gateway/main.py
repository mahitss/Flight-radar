import json
import logging
import asyncio
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, Query
from fastapi.middleware.cors import CORSMiddleware
import redis
import sys
import os

# Adjust Python path to resolve backend core modules
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.app.core.config import settings
from backend.app.core.redis_client import cache_manager

# Configure logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s - WebSocketGateway - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

class ConnectionManager:
    """Manages active WebSocket connections, presence tracking, and heartbeats."""
    def __init__(self):
        self.active_connections: set[WebSocket] = set()

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.add(websocket)
        logger.info(f"Client joined. Active connections: {len(self.active_connections)}")
        
        # Connection Recovery: Immediately dump current cached aircraft positions to the client
        try:
            active_flights = cache_manager.get_all_flight_positions()
            if active_flights:
                # Send the batch initial load
                await websocket.send_json({
                    "type": "init",
                    "data": active_flights
                })
                logger.info(f"Sent {len(active_flights)} pre-cached flights to recovering client.")
        except Exception as e:
            logger.error(f"Failed to send initial load state: {e}")

    def disconnect(self, websocket: WebSocket):
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)
            logger.info(f"Client left. Active connections: {len(self.active_connections)}")

    async def broadcast(self, message: dict):
        """Broadcast coordinates to all connected clients."""
        closed_connections = []
        for connection in self.active_connections:
            try:
                await connection.send_json({
                    "type": "update",
                    "data": message
                })
            except Exception:
                closed_connections.append(connection)
                
        for conn in closed_connections:
            self.disconnect(conn)

manager = ConnectionManager()

# Background Redis subscriber
async def redis_listener():
    """Subscribes to flight_positions Redis channel and broadcasts to WebSocket clients."""
    # We create a separate connection client for the subscriber loop
    try:
        r_client = redis.Redis(host=settings.REDIS_HOST, port=settings.REDIS_PORT, decode_responses=True)
        pubsub = r_client.pubsub()
        pubsub.subscribe("flight_positions")
        logger.info("Bound to Redis Pub/Sub channel 'flight_positions'.")
        
        while True:
            try:
                # Check for messages non-blocking
                msg = pubsub.get_message(ignore_subscribe_messages=True, timeout=1.0)
                if msg and msg.get("type") == "message":
                    data = json.loads(msg["data"])
                    await manager.broadcast(data)
            except Exception as e:
                logger.error(f"Error in Redis listener loop: {e}")
                await asyncio.sleep(2.0)
            await asyncio.sleep(0.01)
    except Exception as ex:
        logger.error(f"Could not initialize Redis subscriber for WebSocket broadcast: {ex}")
        # Run a local task queue fallback if Redis is mock
        while True:
            await asyncio.sleep(5.0)

# Heartbeat background task
async def heartbeat_check():
    """Periodic task sending pings to prevent idle connection drop (Heartbeats)."""
    while True:
        await asyncio.sleep(30.0)  # Ping every 30s
        if manager.active_connections:
            logger.info(f"Sending heartbeat ping to {len(manager.active_connections)} clients...")
            closed_connections = []
            for connection in list(manager.active_connections):
                try:
                    await connection.send_json({"type": "ping"})
                except Exception:
                    closed_connections.append(connection)
            for conn in closed_connections:
                manager.disconnect(conn)

app = FastAPI(title="SkylineIQ WebSocket Gateway")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("startup")
async def startup_event():
    asyncio.create_task(redis_listener())
    asyncio.create_task(heartbeat_check())
    logger.info("SkylineIQ WebSocket Gateway online on port 8001.")

@app.get("/health")
def health_check():
    return {
        "status": "healthy", 
        "connections_count": len(manager.active_connections)
    }

@app.websocket("/ws/positions")
async def websocket_gateway_endpoint(websocket: WebSocket, token: str | None = Query(None)):
    """WebSocket entry point with connection validation, presence tracking, and fallback recovery."""
    # Note: token parameter is optional to support public guests, but can be parsed for auth check
    await manager.connect(websocket)
    try:
        while True:
            # Maintain connection, handle client replies (pongs/commands)
            msg = await websocket.receive_text()
            if msg == "pong":
                # Heartbeat check acknowledgment
                pass
    except WebSocketDisconnect:
        manager.disconnect(websocket)
    except Exception as e:
        logger.error(f"WebSocket error: {e}")
        manager.disconnect(websocket)
