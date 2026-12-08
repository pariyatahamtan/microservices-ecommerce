import os
from fastapi import FastAPI,HTTPException,Depends,Query
from pydantic import BaseModel,Field
from sqlalchemy import create_engine,Column,Integer,String,Float,Boolean,Text
from sqlalchemy.orm import declarative_base,sessionmaker
from prometheus_fastapi_instrumentator import Instrumentator
SERVICE="product"; DATABASE_URL=os.getenv("DATABASE_URL","sqlite:///./products.db")
engine=create_engine(DATABASE_URL,connect_args={"check_same_thread":False} if DATABASE_URL.startswith("sqlite") else {}); Session=sessionmaker(bind=engine); Base=declarative_base()
class Product(Base):
 __tablename__="products"
 id=Column(Integer,primary_key=True); name=Column(String(200),index=True); description=Column(Text,default=""); price=Column(Float); stock=Column(Integer,default=0); active=Column(Boolean,default=True)
Base.metadata.create_all(engine)
app=FastAPI(
    title="Product Service",
    version="1.0.0",
    openapi_url="/openapi/product.json",
    docs_url="/docs/product",
    redoc_url=None
)
Instrumentator().instrument(app).expose(app)
def db():
 s=Session()
 try: yield s
 finally: s.close()
class ProductIn(BaseModel): name:str; description:str=""; price:float=Field(gt=0); stock:int=Field(ge=0); active:bool=True
class ProductUpdate(BaseModel): name:str|None=None; description:str|None=None; price:float|None=Field(default=None,gt=0); stock:int|None=Field(default=None,ge=0); active:bool|None=None
def out(p): return {"id":p.id,"name":p.name,"description":p.description,"price":p.price,"stock":p.stock,"active":p.active}
@app.get("/health")
def health():return {"status":"healthy","service":SERVICE}
@app.post("/products",status_code=201)
def create(data:ProductIn,s=Depends(db)):
 p=Product(**data.model_dump());s.add(p);s.commit();s.refresh(p);return out(p)
@app.get("/products")
def list_products(search:str|None=None,s=Depends(db)):
 q=s.query(Product).filter(Product.active==True)
 if search:q=q.filter(Product.name.ilike(f"%{search}%"))
 return [out(p) for p in q.order_by(Product.id).all()]
@app.get("/products/{pid}")
def get_product(pid:int,s=Depends(db)):
 p=s.get(Product,pid)
 if not p or not p.active:raise HTTPException(404,"Product not found")
 return out(p)
@app.put("/products/{pid}")
def update(pid:int,data:ProductUpdate,s=Depends(db)):
 p=s.get(Product,pid)
 if not p:raise HTTPException(404,"Product not found")
 for k,v in data.model_dump(exclude_unset=True).items():setattr(p,k,v)
 s.commit();return out(p)
@app.delete("/products/{pid}",status_code=204)
def delete(pid:int,s=Depends(db)):
 p=s.get(Product,pid)
 if not p:raise HTTPException(404,"Product not found")
 p.active=False;s.commit();return None

class StockDeduct(BaseModel):
    quantity: int = Field(gt=0)


@app.post("/products/{pid}/deduct-stock")
def deduct_stock(pid: int, data: StockDeduct, s=Depends(db)):
    p = s.query(Product).filter(
        Product.id == pid,
        Product.active == True
    ).with_for_update().first()

    if not p:
        raise HTTPException(404, "Product not found")

    if p.stock < data.quantity:
        raise HTTPException(400, "Insufficient stock")

    p.stock -= data.quantity
    s.commit()
    s.refresh(p)

    return {
        "message": "Stock deducted successfully",
        "product": out(p)
    }

