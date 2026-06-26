import sys
import os
import json
import logging
from datetime import datetime

# Adjust Python path to resolve backend modules
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.app.core.config import settings
from backend.app.core.db import SessionLocal
from backend.app.services.decoder import adsb_decoder

# Configure logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s - StreamProcessor - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

# Kafka imports with fallback check
KAFKA_AVAILABLE = False
try:
    from confluent_kafka import Consumer, Producer, KafkaError
    KAFKA_AVAILABLE = True
except ImportError:
    logger.warning("confluent_kafka not installed. Stream processor requires confluent_kafka to run in Kafka Streaming Mode.")

class RealTimeStreamProcessor:
    """Consumes raw ADS-B frame streams from Kafka, decodes and enriches them, and writes to TimescaleDB, Redis, and ES."""

    def __init__(self):
        self.consumer = None
        self.producer = None
        
        if KAFKA_AVAILABLE:
            try:
                self.consumer = Consumer({
                    'bootstrap.servers': settings.KAFKA_BOOTSTRAP_SERVERS,
                    'group.id': 'aviation-processor-group',
                    'auto.offset.reset': 'latest',
                    'enable.auto.commit': True
                })
                self.producer = Producer({'bootstrap.servers': settings.KAFKA_BOOTSTRAP_SERVERS})
                logger.info("Connected to Redpanda/Kafka cluster.")
            except Exception as e:
                logger.error(f"Failed to initialize Kafka connections: {e}")
                self.consumer = None
                self.producer = None

    def publish_clean_position(self, flight_data: dict):
        """Publish processed positions to Kafka topic `flight.positions`."""
        if not self.producer:
            return
        try:
            payload = json.dumps(flight_data).encode('utf-8')
            self.producer.produce('flight.positions', value=payload)
            self.producer.flush()
        except Exception as e:
            logger.error(f"Failed to publish to flight.positions: {e}")

    def run(self):
        """Main streaming consume loop."""
        if not self.consumer:
            logger.error("No active Kafka consumer. Exiting processor.")
            return

        self.consumer.subscribe(['flight.raw'])
        logger.info("Stream Processor listening to 'flight.raw' topic. Ready for incoming ADS-B feeds...")

        db = SessionLocal()
        try:
            while True:
                msg = self.consumer.poll(timeout=1.0)
                if msg is None:
                    continue
                if msg.error():
                    if msg.error().code() == KafkaError._PARTITION_EOF:
                        continue
                    else:
                        logger.error(f"Kafka error: {msg.error()}")
                        break

                # Process payload
                try:
                    payload = json.loads(msg.value().decode('utf-8'))
                    # Decode, analyze anomalies, predict delays, save to DB, and cache
                    processed_data = adsb_decoder.process_bundle(payload, db)
                    
                    # Publish clean outputs to downstream analytics topic
                    self.publish_clean_position(processed_data)
                except Exception as ex:
                    logger.error(f"Error processing message: {ex}")
                    
        except KeyboardInterrupt:
            logger.info("Stream Processor stopped manually.")
        finally:
            db.close()
            self.consumer.close()

if __name__ == "__main__":
    processor = RealTimeStreamProcessor()
    processor.run()
