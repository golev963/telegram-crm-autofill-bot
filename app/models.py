from datetime import datetime
from typing import Optional
from pydantic import BaseModel, field_validator
import re


class LeadCreate(BaseModel):
    full_name: str
    phone: str
    tg_username: str

    @field_validator("full_name")
    @classmethod
    def validate_full_name(cls, v: str) -> str:
        v = v.strip()
        if len(v) < 2:
            raise ValueError("Имя слишком короткое (минимум 2 символа)")
        if len(v) > 100:
            raise ValueError("Имя слишком длинное (максимум 100 символов)")
        return v

    @field_validator("phone")
    @classmethod
    def validate_phone(cls, v: str) -> str:
        digits = re.sub(r"\D", "", v)
        if len(digits) < 10 or len(digits) > 15:
            raise ValueError("Неверный формат телефона (10–15 цифр)")
        return v.strip()

    @field_validator("tg_username")
    @classmethod
    def validate_tg_username(cls, v: str) -> str:
        v = v.strip().lstrip("@")
        if len(v) < 3:
            raise ValueError("Username слишком короткий")
        return v


class LeadInDB(LeadCreate):
    id: int
    created_at: datetime
    status: str          # pending | success | failed
    error_text: Optional[str] = None


class FillResult(BaseModel):
    ok: bool
    error_text: Optional[str] = None
