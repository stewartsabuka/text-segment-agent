import os, json, atexit, logging
from confluent_kafka import Producer

_producer = Producer({"bootstrap.servers": os.getenv("REDPANDA_BROKERS", "localhost:19092")})

def emit(event_type: str, payload: dict):
    topic = os.getenv("DLQ_TOPIC") if event_type == "FAILED" else os.getenv("EVENTS_TOPIC")
    _producer.produce(topic, value=json.dumps({"type": event_type, **payload}))
    _producer.poll(0)  # serve delivery callbacks, progress I/O

def flush(timeout: float = 10.0):
    remaining = _producer.flush(timeout)
    if remaining > 0:
        logging.warning("Kafka producer flushed with %d message(s) still pending", remaining)

# safety net: attempt to flush on interpreter exit, too
atexit.register(flush, 10.0)