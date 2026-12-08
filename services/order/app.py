import os,json,time
import requests,pika
from fastapi import FastAPI,HTTPException
from pydantic import BaseModel,Field
from sqlalchemy import create_engine,Column,Integer,String,Float,Text
from sqlalchemy.orm import declarative_base,sessionmaker
from prometheus_fastapi_instrumentator import Instrumentator
SERVICE="order"; DB=os.getenv("DATABASE_URL","sqlite:///./orders.db"); engine=create_engine(DB,connect_args={"check_same_thread":False} if DB.startswith("sqlite") else {}); Session=sessionmaker(bind=engine); Base=declarative_base()
class Order(Base):
 __tablename__="orders"
 id=Column(Integer,primary_key=True); user_id=Column(Integer); product_id=Column(Integer); quantity=Column(Integer); total=Column(Float); status=Column(String(40)); payment_ref=Column(String(80),nullable=True); detail=Column(Text,default="")
Base.metadata.create_all(engine); app=FastAPI(
    title="Order Service",
    version="1.0.0",
    openapi_url="/openapi/order.json",
    docs_url="/docs/order",
    redoc_url=None
); Instrumentator().instrument(app).expose(app)
PRODUCT_URL=os.getenv("PRODUCT_URL","http://product:8000");PAYMENT_URL=os.getenv("PAYMENT_URL","http://payment:8000"); RABBIT=os.getenv("RABBIT_URL","amqp://guest:guest@rabbitmq:5672/")
CB_FAILURE_THRESHOLD = 3
CB_RESET_TIMEOUT = 15

cb_failures = 0
cb_state = "CLOSED"
cb_opened_at = 0
def request_with_retry(method, url, retries=3, delay=1, **kwargs):
    for attempt in range(retries):
        print(f"Payment request attempt {attempt + 1}/{retries}")
        try:
            response = requests.request(
                method,
                url,
                **kwargs
            )
            return response

        except requests.RequestException:
            if attempt == retries - 1:
                raise

            time.sleep(delay * (attempt + 1))
def payment_request_with_circuit_breaker(method, url, **kwargs):
    global cb_failures, cb_state, cb_opened_at

    if cb_state == "OPEN":
        if time.time() - cb_opened_at < CB_RESET_TIMEOUT:
            print("Circuit Breaker is OPEN. Request blocked.")
            raise requests.ConnectionError("Circuit Breaker is OPEN")

        cb_state = "HALF_OPEN"
        print("Circuit Breaker is HALF_OPEN. Testing payment service.")

    try:
        response = request_with_retry(method, url, **kwargs)

        cb_failures = 0
        cb_state = "CLOSED"
        print("Circuit Breaker is CLOSED.")

        return response

    except requests.RequestException:
        cb_failures += 1
        print(f"Circuit Breaker failure count: {cb_failures}")

        if cb_failures >= CB_FAILURE_THRESHOLD or cb_state == "HALF_OPEN":
            cb_state = "OPEN"
            cb_opened_at = time.time()
            print("Circuit Breaker is OPEN.")

        raise
class OrderIn(BaseModel):
    user_id: int
    product_id: int
    quantity: int = Field(gt=0)
    simulate_payment_failure: bool = False
class OrderUpdate(BaseModel):
    detail: str = Field(max_length=500)
def publish(event):
 try:
  conn=pika.BlockingConnection(pika.URLParameters(RABBIT)); ch=conn.channel();ch.queue_declare(queue="order_notifications",durable=True);ch.basic_publish(exchange="",routing_key="order_notifications",body=json.dumps(event),properties=pika.BasicProperties(delivery_mode=2));conn.close();return True
 except Exception:return False
@app.get("/health")
def health():return {"status":"healthy","service":SERVICE}
@app.post("/orders",status_code=201)
def create(data:OrderIn):
 try:r=requests.get(f"{PRODUCT_URL}/products/{data.product_id}",timeout=3)
 except requests.RequestException:raise HTTPException(503,"Product service unavailable")
 if r.status_code!=200:raise HTTPException(404,"Product not found")
 product=r.json()
 if product["stock"]<data.quantity:raise HTTPException(400,"Insufficient stock")
 total=round(product["price"]*data.quantity,2); s=Session();o=Order(user_id=data.user_id,product_id=data.product_id,quantity=data.quantity,total=total,status="payment_pending");s.add(o);s.commit();s.refresh(o)
 try:
  pr = payment_request_with_circuit_breaker(
   "POST",
   f"{PAYMENT_URL}/payments",
   json={
    "order_id": o.id,
    "amount": total,
    "simulate_failure": data.simulate_payment_failure
   },
   timeout=4
  )
 except requests.RequestException:
  o.status = "payment_failed"
  s.commit()
  s.close()
  raise HTTPException(503, "Payment service unavailable")
 
 pay = pr.json()
 o.payment_ref = pay.get("payment_id")

 if pay.get("success"):
    try:
        stock_response = requests.post(
            f"{PRODUCT_URL}/products/{data.product_id}/deduct-stock",
            json={"quantity": data.quantity},
            timeout=4
        )

        if stock_response.status_code != 200:
            o.status = "payment_failed"
            s.commit()
            s.close()
            raise HTTPException(
                409,
                "Payment succeeded but stock deduction failed. Manual refund may be required."
            )

        o.status = "paid"

    except requests.RequestException:
        o.status = "payment_failed"
        s.commit()
        s.close()
        raise HTTPException(
            503,
            "Payment succeeded but product service is unavailable. Manual refund may be required."
        )

 else:
    o.status = "payment_failed"

 s.commit()

 result={"id":o.id,"user_id":o.user_id,"product_id":o.product_id,"quantity":o.quantity,"total":o.total,"status":o.status,"payment_id":o.payment_ref}
 if o.status=="paid":publish({"event":"order_paid","order":result,"product_name":product.get("name")})
 s.close();return result
@app.get("/orders")
def list_orders(user_id:int|None=None):
 s=Session();q=s.query(Order)
 if user_id is not None:q=q.filter_by(user_id=user_id)
 data=[{"id":o.id,"user_id":o.user_id,"product_id":o.product_id,"quantity":o.quantity,"total":o.total,"status":o.status,"payment_id":o.payment_ref} for o in q.order_by(Order.id.desc()).all()];s.close();return data
@app.get("/orders/{oid}")
def get_order(oid:int):
 s=Session();o=s.get(Order,oid)
 if not o:s.close();raise HTTPException(404,"Order not found")
 result={"id":o.id,"user_id":o.user_id,"product_id":o.product_id,"quantity":o.quantity,"total":o.total,"status":o.status,"payment_id":o.payment_ref};s.close();return result
@app.patch("/orders/{oid}")
def update_order(oid: int, data: OrderUpdate):
    s = Session()
    o = s.get(Order, oid)

    if not o:
        s.close()
        raise HTTPException(404, "Order not found")

    o.detail = data.detail
    s.commit()

    result = {
        "id": o.id,
        "user_id": o.user_id,
        "product_id": o.product_id,
        "quantity": o.quantity,
        "total": o.total,
        "status": o.status,
        "payment_id": o.payment_ref,
        "detail": o.detail
    }

    s.close()
    return result
