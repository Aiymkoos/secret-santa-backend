from datetime import date
from typing import Literal

from pydantic import BaseModel, EmailStr, Field, HttpUrl, model_validator

Language = Literal["kk", "ru", "en"]


class RegisterIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    name: str = Field(min_length=1, max_length=100)
    language: Language = "ru"


class LoginIn(BaseModel):
    email: EmailStr
    password: str = Field(max_length=128)


class TelegramIn(BaseModel):
    # то, что отдаёт Telegram Login Widget
    id: int
    first_name: str = Field(max_length=100)
    last_name: str | None = None
    username: str | None = None
    photo_url: str | None = None
    auth_date: int
    hash: str


class ProfileIn(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    avatar_url: HttpUrl | None = None
    language: Language | None = None


class DeleteAccountIn(BaseModel):
    password: str | None = None


class GroupIn(BaseModel):
    title: str = Field(min_length=1, max_length=150)
    budget: int = Field(ge=0, le=100_000_000)
    currency: str = Field(default="KZT", pattern=r"^[A-Z]{3}$")
    draw_date: date
    gift_date: date

    @model_validator(mode="after")
    def check_dates(self):
        if self.gift_date < self.draw_date:
            raise ValueError("Дата вручения не может быть раньше жеребьёвки")
        return self


class JoinIn(BaseModel):
    code: str = Field(min_length=1, max_length=32)


class MemberProfileIn(BaseModel):
    sizes: str | None = Field(default=None, max_length=300)
    interests: str | None = Field(default=None, max_length=500)


class WishIn(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    comment: str | None = Field(default=None, max_length=2000)
    link: HttpUrl | None = None
    is_anti_wish: bool = False


class ExclusionIn(BaseModel):
    giver_id: int
    receiver_id: int
    mutual: bool = True


class MessageIn(BaseModel):
    text: str = Field(min_length=1, max_length=4000)


class StatusIn(BaseModel):
    kind: Literal["bought", "received"]
    value: bool
