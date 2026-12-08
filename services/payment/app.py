import os,uuid
from fastapi import FastAPI
from pydantic import BaseModel,Field
from sqlalchemy import create_engine,Column,Integer,String,Float,Boolean
from sqlalchemy.orm import declarative_base,sessionmaker
from prometheus_fastapi_instrumentator import Instrumentator
SERVICE="payment"; DATABASE_URL=os.getenv("DATABASE_URL","sqlite:///./payments.db")
engine=create_engine(DATABASE_URL,connect_args={"check_same_thread":False} if DATABASE_URL.startswith("sqlite") else {}); Session=sessionmaker(bind=engine); Base=declarative_base()
class Payment(Base):
 __tablename__="payments"
 id=Column(Integer,primary_key=True); payment_ref=Column(String(80),unique=True); order_id=Column(Integer); amount=Column(Float); success=Column(Boolean); status=Column(String(40))

Base.metadata.create_all(engine)

app=FastAPI(
    title="Payment Service",
    version="1.0.0",
    openapi_url="/openapi/payment.json",
    docs_url="/docs/payment",
    redoc_url=None
)

Instrumentator().instrument(app).expose(app)
class PayIn(BaseModel): order_id:int; amount:float=Field(gt=0); simulate_failure:bool=False
@app.get("/health")
def health():return {"status":"healthy","service":SERVICE}

@app.post("/payments")
def pay(data:PayIn):
    success = not data.simulate_failure
    ref = "pay_" + uuid.uuid4().hex[:12]
    status = "succeeded" if success else "failed"

    s = Session()
    p = Payment(
        payment_ref=ref,
        order_id=data.order_id,
        amount=data.amount,
        success=success,
        status=status
    )
    s.add(p)
    s.commit()
    s.close()

    return {
        "payment_id": ref,
        "order_id": data.order_id,
        "amount": data.amount,
        "success": success,
        "status": status
    }

def lookup(ref:str):
 s=Session();p=s.query(Payment).filter_by(payment_ref=ref).first();s.close()
 if not p:return {"detail":"not found"}
 return {"payment_id":p.payment_ref,"order_id":p.order_id,"amount":p.amount,"success":p.success,"status":p.status}
