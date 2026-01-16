from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Enum as SQLEnum, Table,Boolean
from sqlalchemy.orm import relationship, declarative_base
from datetime import datetime
import enum

Base = declarative_base()

class SectionEnum(str, enum.Enum):
    FICTION = "Fiction"
    SCIENCE = "Science"
    HISTORY = "History"

book_authors = Table(
    "book_authors",
    Base.metadata,
    Column("book_id", Integer, ForeignKey("books.id", ondelete="CASCADE"), primary_key=True),
    Column("author_id", Integer, ForeignKey("authors.id", ondelete="CASCADE"), primary_key=True),
)

class Author(Base):
    __tablename__ = "authors"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    nationality = Column(String(50))
    created_at = Column(DateTime, default=datetime.utcnow)
    books = relationship("Book", secondary=book_authors, back_populates="authors")

class Book(Base):
    __tablename__ = "books"
    id = Column(Integer, primary_key=True, index=True)
    isbn = Column(String(13), unique=True, nullable=False)
    title = Column(String(200), nullable=False)
    section_id = Column(Integer, ForeignKey("sections.id"))
    total_copies = Column(Integer, default=1)
    available_copies = Column(Integer, default=1)
    created_at = Column(DateTime, default=datetime.utcnow)
    authors = relationship("Author", secondary=book_authors, back_populates="books")
    section = relationship("Section", back_populates="books")

class Section(Base):
    __tablename__ = "sections"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(SQLEnum(SectionEnum), unique=True, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    books = relationship("Book", back_populates="section")
    
class User(Base):
    __tablename__="users"
    id=Column(Integer, primary_key=True, index=True)
    username=Column(String,unique=True,nullable=False)
    password=Column(String,nullable=False)
    current_token = Column(String, nullable=True)
    email=Column(String, nullable=False)
    otp=Column(String, nullable=True)
    otp_expiry=Column(DateTime, nullable=True)
    is_verified=Column(Boolean, default=False )
    



