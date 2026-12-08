import os,json,time
from fastapi import FastAPI
from prometheus_fastapi_instrumentator import Instrumentator
SERVICE="notification";app=FastAPI(title="Notification Service",version="1.0.0");Instrumentator().instrument(app).expose(app);last_event=None
@app.get("/health")
def health():return {"status":"healthy","service":SERVICE,"last_notification":last_event}
def consume():
 import pika
 global last_event
 url=os.getenv("RABBIT_URL","amqp://guest:guest@rabbitmq:5672/")
 while True:
  try:
   c=pika.BlockingConnection(pika.URLParameters(url));ch=c.channel();ch.queue_declare(queue="order_notifications",durable=True);ch.basic_qos(prefetch_count=1)
   def callback(channel,method,props,body):
    global last_event
    event=json.loads(body);last_event=event;print("NOTIFICATION (demo): order paid notification:",json.dumps(event));channel.basic_ack(method.delivery_tag)
   ch.basic_consume(queue="order_notifications",on_message_callback=callback);ch.start_consuming()
  except Exception as e:print("RabbitMQ consumer reconnecting:",e);time.sleep(4)
@app.on_event("startup")
def startup():
 import threading;threading.Thread(target=consume,daemon=True).start()
