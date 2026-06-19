import os
import shutil
from typing import Optional
from datetime import datetime, timedelta, timezone

from fastapi import FastAPI, Request, Form, Depends, Response, File, UploadFile
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles

import jwt
import bcrypt
from sqlalchemy import create_engine, String, select, Float
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker, Session

# ---------------------------------------------------------
# 1. DATABASE CONFIGURATION & MODELS (SQLAlchemy 2.0 style)
# ---------------------------------------------------------
DATABASE_URL = "sqlite:///./hospital.db"
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

class Base(DeclarativeBase):
    pass

class Appointment(Base):
    __tablename__ = "appointments"
    
    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    patient_name: Mapped[str] = mapped_column(String(100))
    email: Mapped[str] = mapped_column(String(100))
    phone: Mapped[str] = mapped_column(String(20))
    doctor: Mapped[str] = mapped_column(String(100))
    appointment_date: Mapped[str] = mapped_column(String(20))
    appointment_time: Mapped[str] = mapped_column(String(20))

# Create database tables
Base.metadata.create_all(bind=engine)

# Dependency to get a DB session per request
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# ---------------------------------------------------------
# 2. FASTAPI APP INITIALIZATION
# ---------------------------------------------------------
app = FastAPI()

# Setup templates directory
templates = Jinja2Templates(directory="templates")

# Ensure an upload directory exists for handling file streams
UPLOAD_DIR = "uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)

# JWT Secret Configuration Examples (For Authentication flows)
SECRET_KEY = "your-super-secret-key"
ALGORITHM = "HS256"

# ---------------------------------------------------------
# 3. ROUTES & ENDPOINTS
# ---------------------------------------------------------

# Route to serve the booking homepage
@app.get("/", response_class=HTMLResponse)
async def read_root(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})


# Route to handle form data submission from your HTML form
@app.post("/book-appointment")
async def book_appointment(
    request: Request,
    patient_name: str = Form(...),
    email: str = Form(...),
    phone: str = Form(...),
    doctor: str = Form(...),
    appointment_date: str = Form(...),
    appointment_time: str = Form(...),
    db: Session = Depends(get_db)
):
    # Map the incoming data to our SQLAlchemy Object
    new_appointment = Appointment(
        patient_name=patient_name,
        email=email,
        phone=phone,
        doctor=doctor,
        appointment_date=appointment_date,
        appointment_time=appointment_time
    )
    
    # Save into SQLite DB via session context
    db.add(new_appointment)
    db.commit()
    db.refresh(new_appointment)
    
    # Return a basic styled response or direct back home
    return HTMLResponse(
        content=f"""
        <html>
            <body style="font-family: Arial, sans-serif; text-align: center; margin-top: 50px;">
                <h2 style="color: #023e8a;">Appointment Booked Successfully!</h2>
                <p>Thank you <strong>{patient_name}</strong>, you have an appointment reserved with {doctor}.</p>
                <a href="/" style="color: #0077b6; text-decoration: none; font-weight: bold;">Go Back Home</a>
            </body>
        </html>
        """
    )


# Optional Example demonstrating how to leverage File Upload imports
@app.post("/upload-document/")
async def upload_document(file: UploadFile = File(...)):
    file_path = os.path.join(UPLOAD_DIR, file.filename)
    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
    return {"filename": file.filename, "status": "saved"}