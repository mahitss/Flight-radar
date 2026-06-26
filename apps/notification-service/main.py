import os
import sys
import json
import logging
import asyncio
import redis
from datetime import datetime

# Adjust Python path to resolve backend core modules if needed
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - NotificationService - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

# Attempt to load configuration from backend
try:
    from backend.app.core.config import settings
    REDIS_HOST = settings.REDIS_HOST
    REDIS_PORT = settings.REDIS_PORT
    KAFKA_BOOTSTRAP_SERVERS = settings.KAFKA_BOOTSTRAP_SERVERS
except ImportError:
    REDIS_HOST = os.getenv("REDIS_HOST", "localhost")
    REDIS_PORT = int(os.getenv("REDIS_PORT", 6379))
    KAFKA_BOOTSTRAP_SERVERS = os.getenv("KAFKA_BOOTSTRAP_SERVERS", "localhost:19092")

# Kafka imports with fallback check
KAFKA_AVAILABLE = False
try:
    from confluent_kafka import Consumer, KafkaError
    KAFKA_AVAILABLE = True
except ImportError:
    logger.warning("confluent_kafka not installed. Notification Service will default to Redis Pub/Sub channel.")

class NotificationDistributor:
    """Consumes flight alerts and distributes them to Slack, Discord, and SMTP (simulated)."""

    def __init__(self):
        self.redis_client = None
        self.kafka_consumer = None
        
        # Initialize Redis Connection
        try:
            self.redis_client = redis.Redis(host=REDIS_HOST, port=REDIS_PORT, decode_responses=True)
            self.redis_client.ping()
            logger.info(f"Connected to Redis for Alert Subscriptions at {REDIS_HOST}:{REDIS_PORT}")
        except Exception as e:
            logger.error(f"Failed to connect to Redis: {e}")
            self.redis_client = None

        # Initialize Kafka Consumer if available
        if KAFKA_AVAILABLE:
            try:
                self.kafka_consumer = Consumer({
                    'bootstrap.servers': KAFKA_BOOTSTRAP_SERVERS,
                    'group.id': 'notification-service-group',
                    'auto.offset.reset': 'latest',
                    'enable.auto.commit': True
                })
                logger.info(f"Connected to Kafka bootstrap servers: {KAFKA_BOOTSTRAP_SERVERS}")
            except Exception as e:
                logger.error(f"Failed to initialize Kafka consumer: {e}")
                self.kafka_consumer = None

    def trigger_slack_webhook(self, alert: dict):
        """Simulates sending a formatted block layout notification to Slack."""
        blocks = [
            {
                "type": "header",
                "text": {
                    "type": "plain_text",
                    "text": f"🚨 Airline Anomaly Alert: {alert.get('anomaly_type')}"
                }
            },
            {
                "type": "section",
                "fields": [
                    {"type": "mrkdwn", "text": f"*Flight:* {alert.get('flight_callsign')} ({alert.get('icao24')})"},
                    {"type": "mrkdwn", "text": f"*Severity:* `{alert.get('severity').upper()}`"},
                    {"type": "mrkdwn", "text": f"*Timestamp:* {alert.get('timestamp')}"}
                ]
            },
            {
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": f"*Details:* {alert.get('description')}"
                }
            }
        ]
        logger.info(f"[SLACK INTEGRATION] Dispatched webhook payload successfully:\n{json.dumps(blocks, indent=2)}")

    def trigger_discord_webhook(self, alert: dict):
        """Simulates sending a Discord rich embed notification."""
        # Color mapping (hex decimal)
        color = 3447003 # default blue
        sev = alert.get("severity", "").lower()
        if sev == "high":
            color = 15158332 # red
        elif sev == "medium":
            color = 15105570 # orange

        embed = {
            "title": f"SkylineIQ - {alert.get('anomaly_type')}",
            "description": alert.get("description"),
            "color": color,
            "fields": [
                {"name": "Aircraft Callsign", "value": alert.get("flight_callsign"), "inline": True},
                {"name": "ICAO24 Hex", "value": alert.get("icao24"), "inline": True},
                {"name": "Incident Severity", "value": alert.get("severity").upper(), "inline": True}
            ],
            "footer": {"text": f"Telemetry logged: {alert.get('timestamp')}"}
        }
        logger.info(f"[DISCORD INTEGRATION] Dispatched embed notification successfully:\n{json.dumps(embed, indent=2)}")

    def trigger_smtp_email(self, alert: dict):
        """Simulates sending a formal SMTP alert report email."""
        email_body = f"""
Subject: SkylineIQ Alert: {alert.get('anomaly_type')} on flight {alert.get('flight_callsign')}
To: safety-officer@skylineiq.com
Date: {alert.get('timestamp')}

Dear Safety Officer,

SkylineIQ has flagged an active telemetry anomaly in our real-time tracking stream.

Flight Details:
- Callsign: {alert.get('flight_callsign')}
- ICAO24: {alert.get('icao24')}
- Severity Level: {alert.get('severity').upper()}

Incident Description:
{alert.get('description')}

Please check the enterprise console to inspect coordinates and initiate diagnostic procedures.

Sincerely,
SkylineIQ Automated Safety Daemon
"""
        logger.info(f"[SMTP INTEGRATION] Connected to mock SMTP relay server. Message sent successfully:\n{email_body}")

    def dispatch_alert(self, alert: dict):
        """Distributes the alert across all communication channels."""
        logger.info(f"Processing inbound alert: {alert.get('anomaly_type')} for {alert.get('flight_callsign')}")
        self.trigger_slack_webhook(alert)
        self.trigger_discord_webhook(alert)
        self.trigger_smtp_email(alert)

    async def run_redis_subscriber(self):
        """Subscribes to Redis Pub/Sub channel 'flight_alerts' and processes messages."""
        if not self.redis_client:
            logger.error("Redis client not initialized. Cannot run Redis Alert listener.")
            return

        pubsub = self.redis_client.pubsub()
        pubsub.subscribe("flight_alerts")
        logger.info("Bound to Redis channel 'flight_alerts'. Listening for telemetry events...")

        while True:
            try:
                msg = pubsub.get_message(ignore_subscribe_messages=True, timeout=1.0)
                if msg and msg.get("type") == "message":
                    alert_payload = json.loads(msg["data"])
                    self.dispatch_alert(alert_payload)
            except Exception as e:
                logger.error(f"Error in Redis Alert subscription loop: {e}")
                await asyncio.sleep(2.0)
            await asyncio.sleep(0.05)

    async def run_kafka_subscriber(self):
        """Subscribes to Kafka topic 'flight.alerts' and processes messages."""
        if not self.kafka_consumer:
            logger.info("Kafka consumer not active. Kafka alert listener disabled.")
            return

        self.kafka_consumer.subscribe(['flight.alerts'])
        logger.info("Subscribed to Kafka topic 'flight.alerts'. Listening for telemetry events...")

        try:
            while True:
                # Poll in a non-blocking way using run_in_executor to avoid blocking the event loop
                loop = asyncio.get_running_loop()
                msg = await loop.run_in_executor(None, self.kafka_consumer.poll, 1.0)
                
                if msg is None:
                    continue
                if msg.error():
                    if msg.error().code() == KafkaError._PARTITION_EOF:
                        continue
                    else:
                        logger.error(f"Kafka consumer error: {msg.error()}")
                        await asyncio.sleep(2.0)
                        continue

                try:
                    alert_payload = json.loads(msg.value().decode('utf-8'))
                    self.dispatch_alert(alert_payload)
                except Exception as ex:
                    logger.error(f"Failed to process Kafka alert message: {ex}")
        except Exception as e:
            logger.error(f"Error in Kafka Alert subscription loop: {e}")
        finally:
            self.kafka_consumer.close()

    async def start(self):
        """Starts both Redis and Kafka subscribers concurrently."""
        tasks = []
        if self.redis_client:
            tasks.append(asyncio.create_task(self.run_redis_subscriber()))
        if self.kafka_consumer:
            tasks.append(asyncio.create_task(self.run_kafka_subscriber()))
        
        if not tasks:
            logger.error("No active messaging subscriber triggers could be initialized. Exiting.")
            return
            
        await asyncio.gather(*tasks)

if __name__ == "__main__":
    distributor = NotificationDistributor()
    asyncio.run(distributor.start())
