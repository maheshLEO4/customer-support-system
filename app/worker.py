"""Relays unpublished tickets to department queues and consumes them."""
import json, os, logging, time, pika
from sqlalchemy import select
from .db import Session, Ticket
from .graph import DEPARTMENTS

log = logging.getLogger("worker")

def consume(ch, method, props, body):
    try:
        e = json.loads(body)
        with Session() as db:
            if not db.get(Ticket, e["ticket_id"]): raise ValueError("unknown ticket")
        log.info("%s received %s (%s)", method.routing_key, e["ticket_id"], e["priority"])
        ch.basic_ack(method.delivery_tag)
    except Exception:
        log.exception("processing failed")
        ch.basic_nack(method.delivery_tag, requeue=not method.redelivered)  # second failure -> DLQ

def run():
    ch = pika.BlockingConnection(pika.URLParameters(os.environ["RABBITMQ_URL"])).channel()
    ch.confirm_delivery(); ch.basic_qos(prefetch_count=10)
    ch.queue_declare("dead_letter", durable=True)
    for q in DEPARTMENTS:
        ch.queue_declare(q, durable=True, arguments={"x-dead-letter-exchange": "", "x-dead-letter-routing-key": "dead_letter"})
        ch.basic_consume(q, consume)
    while True:
        with Session.begin() as db:
            for t in db.scalars(select(Ticket).where(Ticket.published.is_(False)).limit(50).with_for_update(skip_locked=True)):
                ch.basic_publish("", t.department, json.dumps(t.event), pika.BasicProperties(delivery_mode=2), mandatory=True)
                t.published = True
        ch.connection.process_data_events(time_limit=2)

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    while True:
        try: run()
        except Exception: log.exception("reconnecting"); time.sleep(5)
