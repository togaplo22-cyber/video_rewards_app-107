
import os
from fastapi import FastAPI, HTTPException, Form
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import create_engine, Column, Integer, String, Boolean
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from passlib.context import CryptContext

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/static", StaticFiles(directory="frontend"), name="static")

@app.get("/", response_class=FileResponse)
def serve_index():
    return FileResponse(os.path.join("frontend", "dashboard.html"))

@app.get("/admin", response_class=FileResponse)
def serve_admin():
    return FileResponse(os.path.join("frontend", "admin.html"))

Base = declarative_base()
engine = create_engine("sqlite:///./earntowatch.db")
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True)
    hashed_password = Column(String)
    referral_code = Column(String, nullable=True)
    is_admin = Column(Boolean, default=False)

Base.metadata.create_all(bind=engine)

def create_admin():
    db = SessionLocal()
    admin_email = "admin@earntowatch.com"
    existing_admin = db.query(User).filter_by(email=admin_email).first()
    if not existing_admin:
        admin_user = User(
            email=admin_email,
            hashed_password=pwd_context.hash("Password1515"),
            is_admin=True
        )
        db.add(admin_user)
        db.commit()
    db.close()

create_admin()

@app.post("/auth/register")
def register(email: str = Form(...), password: str = Form(...), referral_code: str = Form(None)):
    db = SessionLocal()
    existing_user = db.query(User).filter_by(email=email).first()
    if existing_user:
        db.close()
        raise HTTPException(status_code=400, detail="Email already registered")
    user = User(
        email=email,
        hashed_password=pwd_context.hash(password),
        referral_code=referral_code
    )
    db.add(user)
    db.commit()
    db.close()
    return {"message": "User registered successfully"}

@app.post("/auth/login")
def login(email: str = Form(...), password: str = Form(...)):
    db = SessionLocal()
    user = db.query(User).filter_by(email=email).first()
    if not user or not pwd_context.verify(password, user.hashed_password):
        db.close()
        raise HTTPException(status_code=401, detail="Invalid credentials")
    db.close()
    return {"message": "Login successful", "is_admin": user.is_admin}
