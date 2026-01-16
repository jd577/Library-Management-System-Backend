from pydantic import BaseModel, Field, ConfigDict
from datetime import datetime
from typing import Optional, List
import enum   

class SectionEnum(str, enum.Enum):
    FICTION = "Fiction"
    SCIENCE = "Science"
    HISTORY = "History"

class AuthorBase(BaseModel):
    name: str
    nationality: Optional[str] = None

class AuthorCreate(AuthorBase):
    pass

class AuthorUpdate(BaseModel):
    name: Optional[str] = None
    nationality: Optional[str] = None

class AuthorResponse(AuthorBase):
    id: int
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)

class BookBase(BaseModel):
    isbn: str = Field(..., min_length=10, max_length=13)
    title: str
    section_id: int
    total_copies: int = 1

class BookCreate(BookBase):
    author_ids: List[int] = []

class BookUpdate(BaseModel):
    title: Optional[str] = None
    section_id: Optional[int] = None
    total_copies: Optional[int] = None
    author_ids: Optional[List[int]] = None

class BookResponse(BookBase):
    id: int
    available_copies: int
    created_at: datetime
    authors: List[AuthorResponse] = []
    model_config = ConfigDict(from_attributes=True)

class SectionBase(BaseModel):
    name: SectionEnum

class SectionCreate(SectionBase):
    pass

class SectionUpdate(BaseModel):
    name: Optional[SectionEnum] = None

class SectionResponse(SectionBase):
    id: int
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)

class UserCreate(BaseModel):
    username:str
    password:str
    email:str
class Token(BaseModel):
    access_token:str
    token_type:str
