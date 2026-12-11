from typing import Optional
from sqlmodel import SQLModel, Field


class User(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    username: str = Field(unique=True)
    name: str
    bio: str = ""
    password_hash: str
    role: str = "user"


class Post(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    author: str
    text: str
    expires: Optional[float] = None


class Like(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    post_id: int
    username: str


class SignupData(SQLModel):
    name: str
    username: str
    password: str


class LoginData(SQLModel):
    username: str
    password: str


class PostData(SQLModel):
    text: str
    hours: int = 24


class ProfileData(SQLModel):
    name: str
    bio: str
