
import pika

from app.core.config import settings
def publish(review_id:int)->None:
    connection = pika.BlockingConnection(pika.URLParameters(settings.RABBITMQ_URL))    
    channel = connection.channel()

    channel.queue_declare(queue='review_queue', durable=True)

    message = str(review_id)
    channel.basic_publish(exchange='',
                          routing_key='review_queue',
                          body=message,
                          properties=pika.BasicProperties(
                              delivery_mode=2,  # make message persistent
                          ))
    print(f" [x] Sent '{message}'")
    connection.close()