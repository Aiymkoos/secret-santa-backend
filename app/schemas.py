import re
from datetime import date
from typing import Literal

from pydantic import BaseModel, EmailStr, Field, HttpUrl, field_validator, model_validator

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


class TelegramMiniAppIn(BaseModel):
    init_data: str = Field(min_length=1, max_length=8192)


AVATAR_DATA = re.compile(r"^data:image/(jpeg|png|webp);base64,[A-Za-z0-9+/=]+$")


class ProfileIn(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    avatar_url: str | None = Field(default=None, max_length=300_000)
    language: Language | None = None

    @field_validator("avatar_url")
    @classmethod
    def check_avatar(cls, value):
        """Ссылка https или сжатое фото, загруженное из приложения."""
        if not value:
            return None
        if AVATAR_DATA.match(value):
            return value
        if len(value) <= 2048 and value.startswith("https://"):
            return str(HttpUrl(value))
        raise ValueError("avatar_invalid")


class DeleteAccountIn(BaseModel):
    password: str | None = None


class GroupIn(BaseModel):
    title: str = Field(min_length=1, max_length=150)
    description: str = Field(default="", max_length=1000)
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


class DeliveryIn(BaseModel):
    city: str = Field(min_length=1, max_length=150)
    point: str = Field(default="", max_length=500)
    phone: str = Field(default="", max_length=50)
    comment: str = Field(default="", max_length=1000)


class SendGiftIn(BaseModel):
    track: str = Field(default="", max_length=100)


class LinkPreviewIn(BaseModel):
    url: str = Field(min_length=8, max_length=2048)


class NotificationPreferencesIn(BaseModel):
    draw: bool = True
    chat: bool = True
    status: bool = True
    reminder: bool = True


class RemindIn(BaseModel):
    member_id: int | None = None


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


class PoolCreateIn(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    target_amount: int = Field(gt=0, le=100_000_000)
    helper_ids: list[int] = Field(min_length=1, max_length=50)

    @model_validator(mode="after")
    def unique_helpers(self):
        if len(set(self.helper_ids)) != len(self.helper_ids):
            raise ValueError("Участники складчины не должны повторяться")
        return self


class ContributionIn(BaseModel):
    amount: int = Field(ge=0, le=100_000_000)
    paid: bool = False

    @model_validator(mode="after")
    def paid_amount(self):
        if self.paid and not self.amount:
            raise ValueError("Для отметки взноса укажите сумму")
        return self


class PoolStatusIn(BaseModel):
    status: Literal["closed", "cancelled"]
