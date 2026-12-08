import os
from datetime import datetime, timedelta, timezone
from fastapi import FastAPI, HTTPException, Depends
from fastapi.security import OAuth2PasswordBearer
from pydantic import BaseModel, EmailStr
from sqlalchemy import create_engine, Column, Integer, String, DateTime
from sqlalchemy.orm import declarative_base, sessionmaker
from passlib.context import CryptContext
from jose import jwt, JWTError
from prometheus_fastapi_instrumentator import Instrumentator
SERVICE="user"; TITLE="User Service"
DATABASE_URL=os.getenv("DATABASE_URL","sqlite:///./users.db")
engine=create_engine(DATABASE_URL, connect_args={"check_same_thread":False} if DATABASE_URL.startswith("sqlite") else {})
Session=sessionmaker(bind=engine,autoflush=False,autocommit=False); Base=declarative_base()
pwd=CryptContext(schemes=["bcrypt"],deprecated="auto"); SECRET=os.getenv("JWT_SECRET","change-me-in-production"); ALG="HS256"
class User(Base):
 __tablename__="users"
 id=Column(Integer,primary_key=True); email=Column(String(255),unique=True,index=True,nullable=False); name=Column(String(120),nullable=False); password_hash=Column(String(255),nullable=False); created_at=Column(DateTime,default=datetime.utcnow)
Base.metadata.create_all(engine)
app=FastAPI(
    title=TITLE,
    version="1.0.0",
    openapi_url="/openapi/user.json",
    docs_url="/docs/user",
    redoc_url=None
)
Instrumentator().instrument(app).expose(app)
oauth=OAuth2PasswordBearer(tokenUrl="/login")
def db():
 s=Session()
 try: yield s
 finally: s.close()
class Register(BaseModel): email: str; name: str; password: str
class Login(BaseModel): email: str; password: str
class ProfileUpdate(BaseModel): name: str
@app.get("/health")
def health(): return {"status":"healthy","service":SERVICE}
@app.post("/register",status_code=201)
def register(data:Register, s=Depends(db)):
 if s.query(User).filter_by(email=data.email.lower()).first(): raise HTTPException(409,"Email already registered")
 if len(data.password)<8: raise HTTPException(400,"Password must be at least 8 characters")
 u=User(email=data.email.lower(),name=data.name,password_hash=pwd.hash(data.password)); s.add(u); s.commit(); s.refresh(u)
 return {"id":u.id,"email":u.email,"name":u.name}
@app.post("/login")
def login(data:Login,s=Depends(db)):
 u=s.query(User).filter_by(email=data.email.lower()).first()
 if not u or not pwd.verify(data.password,u.password_hash): raise HTTPException(401,"Invalid credentials")
 token=jwt.encode({"sub":str(u.id),"exp":datetime.now(timezone.utc)+timedelta(hours=12)},SECRET,algorithm=ALG)
 return {"access_token":token,"token_type":"bearer"}
def current_user(token=Depends(oauth),s=Depends(db)):
 try: uid=int(jwt.decode(token,SECRET,algorithms=[ALG])["sub"])
 except (JWTError,ValueError,KeyError): raise HTTPException(401,"Invalid or expired token")
 u=s.get(User,uid)
 if not u: raise HTTPException(401,"User not found")
 return u
@app.get("/profile")
def profile(u=Depends(current_user)): return {"id":u.id,"email":u.email,"name":u.name}
@app.put("/profile")
def update_profile(data:ProfileUpdate,u=Depends(current_user),s=Depends(db)):
 u.name=data.name; s.commit(); return {"id":u.id,"email":u.email,"name":u.name}
