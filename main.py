from fastapi import FastAPI, HTTPException, Depends, Header
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from typing import List
from fastapi.responses import JSONResponse
from fastapi.security import OAuth2PasswordRequestForm
import jwt
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime, timedelta
import random

from models import Base, Book, Author, Section, User
from schemas import (
    BookCreate, BookResponse, BookUpdate,
    AuthorCreate, AuthorResponse, AuthorUpdate,
    SectionCreate, SectionResponse, SectionUpdate,
    UserCreate, Token
)
from auth import (
    hash_password,
    verify_password,
    create_access_token,
    SECRET_KEY,
    SMTP_SERVER,
    SMTP_PORT,
    SMTP_USERNAME,
    SMTP_PASSWORD
)
from utils import printError 

DATABASE_URL = "sqlite:///./library.db"
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(bind=engine)

Base.metadata.create_all(bind=engine)
app = FastAPI(title="Library Management System")

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@app.post("/register/")
def register(info: UserCreate, db: Session = Depends(get_db)): 
    existing_user = db.query(User).filter(User.username == info.username).first()
    if existing_user:
        raise HTTPException(status_code=400, detail="Username already taken")

    otp_code = str(random.randint(100000, 999999))
    expiry = datetime.now() + timedelta(minutes=5)

    try:
        new_user = User(
            username=info.username,
            password=hash_password(info.password),
            email=info.email,
            otp=otp_code,
            otp_expiry=expiry,
            is_verified=False
        )
        db.add(new_user)
        db.commit()
    except Exception as db_error:
        db.rollback()
        print(f"Database error: {db_error}")
        raise HTTPException(status_code=500, detail="Could not save user to database")

    try:
        msg = MIMEMultipart()
        msg['From'] = SMTP_USERNAME
        msg['To'] = info.email
        msg['Subject'] = "Your 6 digit OTP"
        body = f"Hello {info.username},\n\nYour OTP is {otp_code}. It will expire in 5 minutes."
        msg.attach(MIMEText(body, 'plain'))

        server = smtplib.SMTP(SMTP_SERVER, SMTP_PORT)
        server.starttls()
        server.login(SMTP_USERNAME, SMTP_PASSWORD)
        server.send_message(msg)
        server.quit()
    except Exception as smtp_error:
        print(f"SMTP error: {smtp_error}") 

    return {"message": "User Created. Please Check your email for 6 digit OTP"}

@app.post("/verify/")
def verify_email(username: str, otp: str, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.username == username).first()

    if not user:
        raise HTTPException(status_code=400, detail="User not found")
    
    if datetime.now() > user.otp_expiry:
        raise HTTPException(status_code=400, detail="OTP expired. Please use /resend-otp/")
        
    if user.otp != otp:
        raise HTTPException(status_code=400, detail="Invalid OTP")
    
    user.is_verified = True
    user.otp = None
    db.commit()

    return {"message": "Email verified Successfully"}

@app.post("/resend-otp/")
def resend_otp(username: str, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.username == username).first()

    if not user:
        raise HTTPException(status_code=400, detail="User not found")
    
    new_code = str(random.randint(100000, 999999))
    user.otp = new_code
    user.otp_expiry = datetime.now() + timedelta(minutes=5)
    db.commit()

    try:
        msg = MIMEMultipart()
        msg['From'] = SMTP_USERNAME
        msg['To'] = user.email
        msg['Subject'] = "Your new Verification Code"
        msg.attach(MIMEText(f"Your new OTP is {new_code}", 'plain'))

        server = smtplib.SMTP(SMTP_SERVER, SMTP_PORT)
        server.starttls()
        server.login(SMTP_USERNAME, SMTP_PASSWORD)
        server.send_message(msg)
        server.quit()
    except Exception as e:
        return {"error": str(e)}
    
    return {"message": "New OTP Sent Successfully"}

@app.post("/login/", response_model=Token)
def login(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = db.query(User).filter(User.username == form_data.username).first()
    if not user or not verify_password(form_data.password, user.password):
        raise HTTPException(status_code=400, detail="Invalid Username or Password")
    
    if not user.is_verified:
        raise HTTPException(status_code=400, detail="Please verify your email first")
        
    access_token = create_access_token(data={"sub": user.username})
    return {"access_token": access_token, "token_type": "bearer"}

@app.post("/authors/", response_model=AuthorResponse)
def create_author(info: AuthorCreate, db: Session = Depends(get_db), token: str = Header(...)):
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=["HS256"])
        username = payload.get("sub")
        user = db.query(User).filter(User.username == username).first()
        if not user:
            raise HTTPException(status_code=401, detail="User not found")
    except jwt.PyJWTError:
        raise HTTPException(status_code=401, detail="Token is invalid")
        
    try:
        new_author = Author(name=info.name, nationality=info.nationality)
        db.add(new_author)
        db.commit()
        db.refresh(new_author)
        return new_author
    except Exception as e:
        db.rollback()
        printError(e)
        return JSONResponse(status_code=500, content="An Error Occurred")

@app.get("/authors/", response_model=List[AuthorResponse])
def list_authors(db: Session = Depends(get_db)):
    return db.query(Author).all()

@app.post("/sections/", response_model=SectionResponse)
def create_section(info: SectionCreate, db: Session = Depends(get_db), token: str = Header(...)):
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=["HS256"])
        username = payload.get("sub")
        user = db.query(User).filter(User.username == username).first()
        if not user:
            raise HTTPException(status_code=401, detail="User not found")
    except jwt.PyJWTError:
        raise HTTPException(status_code=401, detail="Token is invalid")
        
    try:
        new_section = Section(name=info.name)
        db.add(new_section)
        db.commit()
        db.refresh(new_section)
        return new_section
    except Exception as e:
        db.rollback()
        printError(e)
        return JSONResponse(status_code=500, content="An Error Occurred")

@app.get("/sections/", response_model=List[SectionResponse])
def list_sections(db: Session = Depends(get_db)):
    return db.query(Section).all()

@app.post("/books/", response_model=BookResponse)
def create_book(info: BookCreate, db: Session = Depends(get_db), token: str = Header(...)):
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=["HS256"])
        username = payload.get("sub")
        user = db.query(User).filter(User.username == username).first()
        if not user:
            raise HTTPException(status_code=401, detail="User not found")
    except jwt.PyJWTError:
        raise HTTPException(status_code=401, detail="Token is invalid")
        
    try:
        new_book = Book(
            isbn=info.isbn,
            title=info.title,
            section_id=info.section_id,
            total_copies=info.total_copies,
            available_copies=info.total_copies
        )
        db.add(new_book)
        db.commit()
        db.refresh(new_book) 
            
        if info.author_ids:
            found_authors = db.query(Author).filter(Author.id.in_(info.author_ids)).all()
            new_book.authors = found_authors
            db.commit()
            db.refresh(new_book)
        return new_book
    except Exception as e:
        db.rollback()
        printError(e)
        return JSONResponse(status_code=500, content="An Error Occurred")

@app.get("/books/", response_model=List[BookResponse])
def list_books(db: Session = Depends(get_db)):
    return db.query(Book).all()

@app.delete("/books/{book_id}")
def delete_book(book_id: int, db: Session = Depends(get_db), token: str = Header(...)):
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=["HS256"])
        username = payload.get("sub")
        user = db.query(User).filter(User.username == username).first()
        if not user:
            raise HTTPException(status_code=401)
    except:
        raise HTTPException(status_code=401)
        
    book = db.query(Book).get(book_id)
    if not book:
        raise HTTPException(status_code=404, detail="Book not found")
    db.delete(book)
    db.commit()
    return {"message": "Book Deleted"}