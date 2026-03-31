from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field


class GenerateRequest(BaseModel):
    prompt: str = Field(min_length=3, max_length=600)
    negative_prompt: str = Field(default="", max_length=600)

    style: str = Field(default="Circuit Collage", max_length=60)
    palette: str = Field(default="Neon", max_length=40)
    materials: list[str] = Field(default_factory=list, max_length=20)

    width: int = Field(default=768, ge=256, le=1024)
    height: int = Field(default=768, ge=256, le=1024)
    seed: int = Field(default=0, ge=0, le=2_147_483_647)

    provider: str = Field(default="offline", max_length=40)

    # Optional monetization inputs (if user has an agency code)
    agency_code: str | None = Field(default=None, max_length=64)
    user_email: str | None = Field(default=None, max_length=200)
    stripe_connected_account_id: str | None = Field(default=None, max_length=60)



class GenerateResponse(BaseModel):
    id: int
    created_at: datetime
    prompt: str
    negative_prompt: str
    style: str
    palette: str
    materials: list[str]
    width: int
    height: int
    seed: int
    provider: str
    image_url: str
    thumb_url: str

    # Optional: if monetization inputs were provided, redemption is created
    redemption_id: int | None = None
    redemption_status: str | None = None
    reward_cents: int | None = None
    payout_provider: str | None = None


class GenerationListItem(BaseModel):
    id: int
    created_at: datetime
    prompt: str
    style: str
    palette: str
    width: int
    height: int
    provider: str
    thumb_url: str


class RedemptionItem(BaseModel):
    id: int
    created_at: datetime
    agency_code: str
    generation_id: int | None
    status: str
    reward_cents: int
    payout_provider: str
    payout_provider_ref: str | None = None


class RedemptionListResponse(BaseModel):
    items: list[RedemptionItem]


class AgencyLookupResponse(BaseModel):
    code: str
    name: str
    reward_cents: int
    payout_provider: str
    is_active: bool


class GenerationDetail(GenerateResponse):
    pass

