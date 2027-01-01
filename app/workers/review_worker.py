import pika

from app.agent.graph import run_review_agent
from app.core.config import settings
from app.db.models import ReviewRun
from app.db.session import SessionLocal

QUEUE_NAME = "review_queue"


def process_review(review_id: int) -> None:
    """Fetch a ReviewRun from Postgres, run the LangGraph agent, and save findings."""
    db = SessionLocal()
    try:
        review = db.get(ReviewRun, review_id)
        if not review:
            print(f" [!] ReviewRun id={review_id} not found in Postgres.")
            return

        review.status = "running"
        db.commit()

        result = run_review_agent(review.diff)
        review.findings = result["final_findings"]
        review.trace_steps = result["trace_steps"]
        review.status = "completed"
        db.commit()

        print(f" [✓] ReviewRun id={review_id} trace steps: {result['trace_steps']}")
        print(f" [✓] ReviewRun id={review_id} saved {len(result['final_findings'])} finding(s)")
    except Exception as exc:
        db.rollback()
        print(f" [x] Error processing ReviewRun id={review_id}: {exc}")
        review = db.get(ReviewRun, review_id)
        if review:
            review.status = "failed"
            db.commit()
    finally:
        db.close()


def on_message(ch, method, properties, body: bytes) -> None:
    """RabbitMQ callback: only ack AFTER process_review finishes."""
    review_id = int(body.decode())
    print(f" [>] Received review_id={review_id}")
    process_review(review_id)
    ch.basic_ack(delivery_tag=method.delivery_tag)
    print(f" [x] Acked review_id={review_id}")


def main() -> None:
    connection = pika.BlockingConnection(pika.URLParameters(settings.RABBITMQ_URL))
    channel = connection.channel()

    channel.queue_declare(queue=QUEUE_NAME, durable=True)
    channel.basic_qos(prefetch_count=1)
    channel.basic_consume(queue=QUEUE_NAME, on_message_callback=on_message)

    print(" [*] Worker waiting for review jobs. Press CTRL+C to stop.")
    try:
        channel.start_consuming()
    except KeyboardInterrupt:
        print(" [*] Stopping worker...")
        channel.stop_consuming()
    finally:
        connection.close()


if __name__ == "__main__":
    main()
