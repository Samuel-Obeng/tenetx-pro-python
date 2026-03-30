"""User profile and notification models."""

from __future__ import annotations

from pydantic import BaseModel


class UserProfile(BaseModel):
    ip: str | None = None
    email: str | None = None
    username: str | None = None
    first_name: str | None = None
    last_name: str | None = None
    image: str | None = None
    phone_number: str | None = None
    address1: str | None = None
    address2: str | None = None
    city: str | None = None
    state: str | None = None
    zip_code: str | None = None
    country: str | None = None
    company_name: str | None = None
    lang: str | None = None
    enable: int | None = None
    confirmed: int | None = None
    mbi_tab_id: int | None = None
    mbi_portfolioNumber: str | None = None


class Notification(BaseModel):
    subject: str
    message: str
    created: str
