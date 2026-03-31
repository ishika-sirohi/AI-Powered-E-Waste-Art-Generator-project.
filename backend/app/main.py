from __future__ import annotations

import os
import secrets
from datetime import datetime
from io import BytesIO
from pathlib import Path

from fastapi import FastAPI, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from PIL import Image
from PIL import ImageDraw, ImageFont
from sqlmodel import select

from app.db import init_db, session_scope
from app.generator.base import GenerationInput
from app.generator.service import GeneratorService
from app.models import Agency, Generation, Redemption, UserProfile
from app.schemas import (
    AgencyLookupResponse,
    GenerateRequest,
    GenerateResponse,
    GenerationDetail,
    GenerationListItem,
    RedemptionItem,
    RedemptionListResponse,
)
from app.payout.service import attempt_payout
from app.settings import settings


app = FastAPI(title=settings.app_name)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

generator_service = GeneratorService()


def _media_root() -> Path:
    return Path(settings.media_dir)


def _ensure_media_dirs() -> None:
    (_media_root() / "images").mkdir(parents=True, exist_ok=True)
    (_media_root() / "thumbs").mkdir(parents=True, exist_ok=True)


def _apply_watermark(png_bytes: bytes, watermark_text: str) -> bytes:
    # Adds a subtle “RECYCLE CODE” watermark to the generated artwork.
    # Agencies can use this to verify that the user shared an artwork tied to their code.
    img = Image.open(BytesIO(png_bytes)).convert("RGBA")
    draw = ImageDraw.Draw(img, "RGBA")

    try:
        font_size = max(16, int(img.width * 0.035))
        font = ImageFont.truetype("arial.ttf", size=font_size)
    except Exception:
        font = ImageFont.load_default()

    label = f"RECYCLE CODE: {watermark_text}"

    try:
        bbox = draw.textbbox((0, 0), label, font=font)
        text_w = bbox[2] - bbox[0]
        text_h = bbox[3] - bbox[1]
    except Exception:
        text_w, text_h = draw.textsize(label, font=font)

    pad = 14
    # Bottom-left badge
    x0 = pad
    y0 = img.height - text_h - pad * 2
    x1 = x0 + text_w + pad * 2
    y1 = y0 + text_h + pad

    draw.rounded_rectangle([x0, y0, x1, y1], radius=14, fill=(0, 0, 0, 140), outline=(0, 255, 200, 160), width=2)
    draw.text((x0 + pad, y0 + pad // 2), label, fill=(0, 255, 200, 220), font=font)

    out = BytesIO()
    img.convert("RGB").save(out, format="PNG", optimize=True)
    return out.getvalue()


def _save_png_and_thumb(png_bytes: bytes, watermark_text: str | None = None) -> tuple[str, str]:
    _ensure_media_dirs()
    token = secrets.token_hex(10)
    image_rel = f"images/{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}_{token}.png"
    thumb_rel = f"thumbs/{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}_{token}.png"

    image_path = _media_root() / image_rel
    thumb_path = _media_root() / thumb_rel

    image_path.parent.mkdir(parents=True, exist_ok=True)
    thumb_path.parent.mkdir(parents=True, exist_ok=True)

    final_bytes = _apply_watermark(png_bytes, watermark_text) if watermark_text else png_bytes
    image_path.write_bytes(final_bytes)

    img = Image.open(BytesIO(final_bytes)).convert("RGB")
    img.thumbnail((420, 420))
    img.save(thumb_path, format="PNG", optimize=True)

    return str(image_path.as_posix()), str(thumb_path.as_posix())


def _public_url_for(path_posix: str) -> str:
    # Serve via /media/<subpath>
    rel = Path(path_posix).as_posix().split("media/", 1)[-1] if "media/" in path_posix else Path(path_posix).name
    return f"/media/{rel}"


@app.on_event("startup")
def _startup():
    os.makedirs(os.path.dirname(settings.sqlite_path), exist_ok=True)
    os.makedirs(settings.media_dir, exist_ok=True)
    init_db()

    # Seed demo agencies if the DB is empty (helps evaluation/demo immediately).
    with session_scope() as session:
        first_agency = session.exec(select(Agency).limit(1)).first()
        if first_agency is None:
            session.add(
                Agency(
                    code="DEMO-PAYPAL",
                    name="Demo Recycling Agency (PayPal)",
                    reward_cents=200,
                    payout_provider="paypal",
                    is_active=True,
                )
            )
            session.add(
                Agency(
                    code="DEMO-STRIPE",
                    name="Demo Recycling Agency (Stripe)",
                    reward_cents=250,
                    payout_provider="stripe",
                    is_active=True,
                )
            )
            session.commit()


@app.get("/health")
def health():
    return {"ok": True, "app": settings.app_name}


@app.get("/meta")
def meta():
    return {
        "providers": generator_service.supported_providers(),
        "styles": [
            "Circuit Collage",
            "Cyberpunk Scrap",
            "Retro PCB Poster",
            "Industrial Minimal",
            "Neo-Noir Hardware",
        ],
        "palettes": ["Neon", "Copper Rust", "Monochrome Noir", "Bio-Green"],
        "materials": [
            "Motherboard",
            "Copper wires",
            "Capacitors",
            "Resistors",
            "IC chips",
            "Keyboard keys",
            "Old phone parts",
            "LEDs",
            "Screws & bolts",
        ],
    }


@app.post("/generate", response_model=GenerateResponse)
def generate(req: GenerateRequest):
    inp = GenerationInput(
        prompt=req.prompt.strip(),
        negative_prompt=req.negative_prompt.strip(),
        style=req.style.strip(),
        palette=req.palette.strip(),
        materials=[m.strip() for m in req.materials if m.strip()],
        width=req.width,
        height=req.height,
        seed=req.seed,
    )

    provider, out = generator_service.generate(req.provider, inp)
    if out.mime_type != "image/png":
        raise HTTPException(status_code=500, detail="Generator must return PNG for now.")

    agency_code = (req.agency_code or "").strip().upper()
    user_email = (req.user_email or "").strip().lower()

    image_path, thumb_path = _save_png_and_thumb(
        out.image_bytes,
        watermark_text=agency_code if agency_code and user_email else None,
    )

    redemption_id: int | None = None
    redemption_status: str | None = None
    reward_cents: int | None = None
    payout_provider: str | None = None

    with session_scope() as session:
        row = Generation(
            prompt=inp.prompt,
            negative_prompt=inp.negative_prompt,
            style=inp.style,
            palette=inp.palette,
            materials=",".join(inp.materials),
            width=inp.width,
            height=inp.height,
            seed=req.seed,
            provider=provider,
            image_path=image_path,
            thumb_path=thumb_path,
        )
        session.add(row)
        session.flush()  # get row.id for Redemption FK

        # If the user provided monetization inputs, create a pending redemption record.
        if agency_code and user_email:
            agency = session.exec(select(Agency).where(Agency.code == agency_code)).first()
            if agency is not None and agency.is_active:
                user = session.exec(select(UserProfile).where(UserProfile.email == user_email)).first()
                if user is None:
                    user = UserProfile(email=user_email)
                    session.add(user)
                if req.stripe_connected_account_id:
                    user.stripe_connected_account_id = req.stripe_connected_account_id.strip()
                user.paypal_email = user.paypal_email or user_email

                redemption = Redemption(
                    agency_code=agency.code,
                    user_email=user_email,
                    generation_id=row.id,
                    status="pending",
                    reward_cents=agency.reward_cents,
                    payout_provider=agency.payout_provider,
                )
                session.add(redemption)
                session.flush()

                redemption_id = redemption.id
                redemption_status = redemption.status
                reward_cents = redemption.reward_cents
                payout_provider = redemption.payout_provider

        session.commit()
        session.refresh(row)

        return GenerateResponse(
            id=row.id,  # type: ignore[arg-type]
            created_at=row.created_at,
            prompt=row.prompt,
            negative_prompt=row.negative_prompt,
            style=row.style,
            palette=row.palette,
            materials=[m for m in row.materials.split(",") if m],
            width=row.width,
            height=row.height,
            seed=row.seed,
            provider=row.provider,
            image_url=_public_url_for(row.image_path),
            thumb_url=_public_url_for(row.thumb_path),
            redemption_id=redemption_id,
            redemption_status=redemption_status,
            reward_cents=reward_cents,
            payout_provider=payout_provider,
        )


@app.get("/generations", response_model=list[GenerationListItem])
def list_generations(limit: int = 30, offset: int = 0):
    limit = max(1, min(200, limit))
    offset = max(0, offset)
    with session_scope() as session:
        rows = session.exec(select(Generation).order_by(Generation.created_at.desc()).offset(offset).limit(limit)).all()
        return [
            GenerationListItem(
                id=r.id,  # type: ignore[arg-type]
                created_at=r.created_at,
                prompt=r.prompt,
                style=r.style,
                palette=r.palette,
                width=r.width,
                height=r.height,
                provider=r.provider,
                thumb_url=_public_url_for(r.thumb_path),
            )
            for r in rows
        ]


@app.get("/generations/{generation_id}", response_model=GenerationDetail)
def get_generation(generation_id: int):
    with session_scope() as session:
        row = session.get(Generation, generation_id)
        if row is None:
            raise HTTPException(status_code=404, detail="Not found")
        return GenerationDetail(
            id=row.id,  # type: ignore[arg-type]
            created_at=row.created_at,
            prompt=row.prompt,
            negative_prompt=row.negative_prompt,
            style=row.style,
            palette=row.palette,
            materials=[m for m in row.materials.split(",") if m],
            width=row.width,
            height=row.height,
            seed=row.seed,
            provider=row.provider,
            image_url=_public_url_for(row.image_path),
            thumb_url=_public_url_for(row.thumb_path),
        )


@app.get("/media/{subpath:path}")
def media(subpath: str):
    base = _media_root()
    full = (base / subpath).resolve()
    if base.resolve() not in full.parents and base.resolve() != full:
        raise HTTPException(status_code=400, detail="Invalid path")
    if not full.exists():
        raise HTTPException(status_code=404, detail="Not found")
    return FileResponse(full)


@app.get("/agency/{agency_code}", response_model=AgencyLookupResponse)
def agency_lookup(agency_code: str):
    agency_code_norm = agency_code.strip().upper()
    with session_scope() as session:
        agency = session.exec(select(Agency).where(Agency.code == agency_code_norm)).first()
        if agency is None:
            raise HTTPException(status_code=404, detail="Agency code not found")
        return AgencyLookupResponse(
            code=agency.code,
            name=agency.name,
            reward_cents=agency.reward_cents,
            payout_provider=agency.payout_provider,
            is_active=agency.is_active,
        )


@app.get("/redemptions", response_model=RedemptionListResponse)
def list_redemptions(email: str, limit: int = 50):
    email_norm = email.strip().lower()
    limit = max(1, min(200, limit))
    with session_scope() as session:
        rows = (
            session.exec(
                select(Redemption)
                .where(Redemption.user_email == email_norm)
                .order_by(Redemption.created_at.desc())
                .limit(limit)
            )
            .all()
        )
        items: list[RedemptionItem] = []
        for r in rows:
            items.append(
                RedemptionItem(
                    id=r.id,  # type: ignore[arg-type]
                    created_at=r.created_at,
                    agency_code=r.agency_code,
                    generation_id=r.generation_id,
                    status=r.status,
                    reward_cents=r.reward_cents,
                    payout_provider=r.payout_provider,
                    payout_provider_ref=r.payout_provider_ref,
                )
            )
        return RedemptionListResponse(items=items)


def _require_agency_admin(x_agency_token: str | None):
    if not x_agency_token or x_agency_token != settings.agency_admin_token:
        raise HTTPException(status_code=401, detail="Unauthorized")


@app.post("/agency/redemptions/{redemption_id}/approve")
def approve_redemption(redemption_id: int, x_agency_token: str | None = Header(default=None, alias="X-Agency-Token")):
    _require_agency_admin(x_agency_token)
    with session_scope() as session:
        redemption = session.get(Redemption, redemption_id)
        if redemption is None:
            raise HTTPException(status_code=404, detail="Redemption not found")

        agency = session.exec(select(Agency).where(Agency.code == redemption.agency_code)).first()
        if agency is None:
            raise HTTPException(status_code=400, detail="Agency not found for redemption")

        user = session.exec(select(UserProfile).where(UserProfile.email == redemption.user_email)).first()

        # Idempotency: if already approved/failed, don't retry payout.
        if redemption.status not in ("pending",):
            return {"id": redemption_id, "status": redemption.status}

        result = attempt_payout(agency=agency, redemption=redemption, user_profile=user)

        if result.status in ("payout_initiated", "transfer_initiated"):
            redemption.status = "approved"
        else:
            redemption.status = "payout_failed"

        redemption.payout_status = result.status
        redemption.payout_provider_ref = result.payout_ref
        session.add(redemption)
        session.commit()
        session.refresh(redemption)

        return {"id": redemption.id, "status": redemption.status, "payout_status": redemption.payout_status, "payout_ref": redemption.payout_provider_ref}


@app.post("/agency/redemptions/{redemption_id}/reject")
def reject_redemption(redemption_id: int, x_agency_token: str | None = Header(default=None, alias="X-Agency-Token")):
    _require_agency_admin(x_agency_token)
    with session_scope() as session:
        redemption = session.get(Redemption, redemption_id)
        if redemption is None:
            raise HTTPException(status_code=404, detail="Redemption not found")
        redemption.status = "rejected"
        session.add(redemption)
        session.commit()
        session.refresh(redemption)
        return {"id": redemption.id, "status": redemption.status}

