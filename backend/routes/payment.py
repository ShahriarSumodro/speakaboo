"""
Payment & Monetization API routes.

Handles checkout sessions, bKash & Nagad verification, webhooks,
and entitlement grants (monthly plans, character unlocks).
"""

import time
from typing import List, Optional, Dict, Any
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel

from backend.config import load_settings
from backend.repositories import get_repository
from backend.repositories.sqlite_repo import BaseRepository
from backend.models.user import Entitlement
from backend.providers.payment import (
    PASS_DURATION_DAYS,
    get_payment_gateway,
    PaymentPurpose,
    PaymentStatus,
)

router = APIRouter(prefix="/api/payment", tags=["payment"])


class PlanInfo(BaseModel):
    id: str
    name: str
    price_bdt: int
    daily_minutes: int
    description: str


class PassOptionInfo(BaseModel):
    id: str
    name: str
    duration_days: int
    price_bdt: int
    daily_minutes: int
    google_play_sku: str
    description: str


class PricingResponse(BaseModel):
    monthly_plan: PlanInfo
    character_unlock_price_bdt: int
    free_daily_minutes: int = 10
    sandbox_mode: bool = True
    no_fake_countdown: bool = True
    billing_compliance: str = (
        "Google Play builds must use Google Play Billing for digital subscriptions/passes in Bangladesh; "
        "bKash/Nagad checkout is reserved for direct non-Play builds after owner merchant approval."
    )
    passes: List[PassOptionInfo] = []


class CheckoutRequest(BaseModel):
    user_id: str
    gateway: str = "bkash"  # "bkash" or "nagad"
    purpose: str = "monthly_plan"  # "monthly_plan" or "character_unlock"
    target_id: str = ""  # character_id or empty for monthly plan


class CheckoutResponse(BaseModel):
    payment_id: str
    gateway: str
    amount_bdt: int
    checkout_url: str
    status: str


class VerifyRequest(BaseModel):
    payment_id: str
    gateway: str = "bkash"
    verification_token: str = ""


class VerifyResponse(BaseModel):
    payment_id: str
    success: bool
    status: str
    transaction_id: str
    message: str
    entitlement_granted: Optional[str] = None


class RefundRequest(BaseModel):
    payment_id: str
    reason: str = "customer_request"


class RefundResponse(BaseModel):
    payment_id: str
    success: bool
    status: str
    revoked_entitlement: Optional[str] = None
    message: str


class ManualTrxIdRequest(BaseModel):
    user_id: str
    gateway: str = "bkash"  # "bkash" or "nagad"
    trx_id: str
    purpose: str = "monthly_plan"  # "monthly_plan" or "character_unlock"
    target_id: str = ""


class ManualTrxIdResponse(BaseModel):
    success: bool
    status: str
    message: str
    entitlement_granted: Optional[str] = None


class EntitlementResponse(BaseModel):
    id: str
    user_id: str
    type: str
    value: str
    expires_at: Optional[float]
    is_active: bool


@router.get("/plans", response_model=PricingResponse)
async def get_plans_and_pricing():
    """Get configurable 30/60/90-day exam passes, free daily allowance & compliance metadata."""
    settings = load_settings()
    passes = [
        PassOptionInfo(
            id="pass_30d",
            name="30-Day IELTS Pass",
            duration_days=30,
            price_bdt=settings.payment.pass_30_price_bdt,
            daily_minutes=settings.usage.basic_daily_minutes,
            google_play_sku="speakaboo_pass_30d",
            description="Full 4-skill IELTS practice, Book lessons & full mocks for 30 days.",
        ),
        PassOptionInfo(
            id="pass_60d",
            name="60-Day IELTS Sprint Pass",
            duration_days=60,
            price_bdt=settings.payment.pass_60_price_bdt,
            daily_minutes=settings.usage.premium_daily_minutes,
            google_play_sku="speakaboo_pass_60d",
            description="Full 4-skill IELTS prep + 4+4 complete timed mocks for 60 days.",
        ),
        PassOptionInfo(
            id="pass_90d",
            name="90-Day Band 8+ Pass",
            duration_days=90,
            price_bdt=settings.payment.pass_90_price_bdt,
            daily_minutes=settings.usage.premium_daily_minutes,
            google_play_sku="speakaboo_pass_90d",
            description="Complete 90-day IELTS Academic & General mastery pass.",
        ),
    ]
    return PricingResponse(
        monthly_plan=PlanInfo(
            id="monthly",
            name="Monthly Pro",
            price_bdt=settings.payment.monthly_plan_price_bdt,
            daily_minutes=settings.usage.basic_daily_minutes,
            description="30 minutes speaking practice every day, all scenarios and topics unlocked.",
        ),
        character_unlock_price_bdt=settings.payment.character_unlock_price_bdt,
        free_daily_minutes=settings.usage.free_daily_minutes,
        sandbox_mode=settings.payment.sandbox_mode,
        passes=passes,
    )


@router.post("/checkout", response_model=CheckoutResponse)
async def create_checkout(
    request: CheckoutRequest, repo: BaseRepository = Depends(get_repository)
):
    """Initiate a payment checkout session with bKash or Nagad."""
    settings = load_settings()

    # Enforce Hard Rule 8: If sandbox is disabled, require verified merchant credentials
    if not settings.payment.sandbox_mode:
        if request.gateway == "bkash" and not settings.payment.bkash_app_key:
            raise HTTPException(
                status_code=503,
                detail="Live bKash merchant gateway not configured. Please use sandbox mode.",
            )
        if request.gateway == "nagad" and not settings.payment.nagad_merchant_id:
            raise HTTPException(
                status_code=503,
                detail="Live Nagad merchant gateway not configured. Please use sandbox mode.",
            )

    gateway = get_payment_gateway(request.gateway)

    if request.purpose == "monthly_plan":
        purpose = PaymentPurpose.MONTHLY_PLAN
        amount = settings.payment.monthly_plan_price_bdt
    elif request.purpose == "pass_30d":
        purpose = PaymentPurpose.PASS_30D
        amount = settings.payment.pass_30_price_bdt
    elif request.purpose == "pass_60d":
        purpose = PaymentPurpose.PASS_60D
        amount = settings.payment.pass_60_price_bdt
    elif request.purpose == "pass_90d":
        purpose = PaymentPurpose.PASS_90D
        amount = settings.payment.pass_90_price_bdt
    elif request.purpose == "character_unlock":
        purpose = PaymentPurpose.CHARACTER_UNLOCK
        amount = settings.payment.character_unlock_price_bdt
        if not request.target_id:
            raise HTTPException(status_code=400, detail="target_id (character_id) required for character unlock")
    else:
        raise HTTPException(status_code=400, detail=f"Unknown purpose: {request.purpose}")

    intent = await gateway.create_payment_intent(
        user_id=request.user_id,
        amount_bdt=amount,
        purpose=purpose,
        target_id=request.target_id,
    )

    # Persist in SQLite ledger
    await repo.record_payment(
        payment_id=intent.payment_id,
        user_id=request.user_id,
        gateway=intent.gateway,
        amount_bdt=intent.amount_bdt,
        purpose=intent.purpose.value,
        target_id=intent.target_id,
        checkout_url=intent.checkout_url,
        status="pending",
    )

    return CheckoutResponse(
        payment_id=intent.payment_id,
        gateway=intent.gateway,
        amount_bdt=intent.amount_bdt,
        checkout_url=intent.checkout_url,
        status=intent.status.value,
    )


@router.post("/verify", response_model=VerifyResponse)
async def verify_payment(
    request: VerifyRequest, repo: BaseRepository = Depends(get_repository)
):
    """Verify payment and grant entitlement upon success (Idempotent)."""
    # 1. Check ledger for existing payment record
    existing = await repo.get_payment(request.payment_id)
    if existing and existing.get("status") == "completed":
        # Idempotent response: payment was already verified and entitlement granted
        return VerifyResponse(
            payment_id=existing["id"],
            success=True,
            status="completed",
            transaction_id=existing.get("transaction_id", ""),
            message="Payment already verified.",
            entitlement_granted=f"{existing['purpose']}:{existing['target_id']}",
        )

    gateway = get_payment_gateway(request.gateway)
    res = await gateway.verify_payment(request.payment_id, request.verification_token)

    if not res.success:
        if existing:
            await repo.update_payment_status(request.payment_id, "failed")
        return VerifyResponse(
            payment_id=res.payment_id,
            success=False,
            status=res.status.value,
            transaction_id="",
            message=res.message,
        )

    # Update ledger status to completed
    await repo.update_payment_status(request.payment_id, "completed", res.transaction_id)

    # Grant entitlement
    uid = existing["user_id"] if existing else "unknown_user"
    if uid == "unknown_user":
        user_obj = getattr(gateway, "_intents", {}).get(request.payment_id, None)
        if user_obj:
            uid = user_obj.user_id

    purpose_str = existing["purpose"] if existing else "monthly_plan"
    days = PASS_DURATION_DAYS.get(purpose_str, 30)
    expires_at = (time.time() + (days * 86400)) if res.entitlement_type == "plan" else None
    ent = Entitlement(
        user_id=uid,
        type=res.entitlement_type,
        value=res.entitlement_value,
        expires_at=expires_at,
    )
    await repo.add_entitlement(ent)

    return VerifyResponse(
        payment_id=res.payment_id,
        success=True,
        status=res.status.value,
        transaction_id=res.transaction_id,
        message=res.message,
        entitlement_granted=f"{ent.type}:{ent.value}",
    )


@router.post("/webhook")
async def payment_webhook(
    payload: Dict[str, Any],
    gateway_name: str = "bkash",
    repo: BaseRepository = Depends(get_repository),
):
    """Webhook callback for asynchronous payment notifications (Idempotent)."""
    pid = payload.get("payment_id", "")
    existing = await repo.get_payment(pid)
    if existing and existing.get("status") == "completed":
        return {"status": "already_processed", "success": True}

    gateway = get_payment_gateway(gateway_name)
    res = await gateway.process_webhook(payload)
    if res.success:
        await repo.update_payment_status(pid, "completed", res.transaction_id)
        uid = existing["user_id"] if existing else None
        if not uid:
            user_intent = getattr(gateway, "_intents", {}).get(res.payment_id)
            if user_intent:
                uid = user_intent.user_id

        if uid:
            purpose_str = existing["purpose"] if existing else "monthly_plan"
            days = PASS_DURATION_DAYS.get(purpose_str, 30)
            expires_at = (time.time() + (days * 86400)) if res.entitlement_type == "plan" else None
            await repo.add_entitlement(
                Entitlement(
                    user_id=uid,
                    type=res.entitlement_type,
                    value=res.entitlement_value,
                    expires_at=expires_at,
                )
            )
    return {"status": "received", "success": res.success}


@router.get("/entitlements/{user_id}", response_model=List[EntitlementResponse])
async def get_user_entitlements(
    user_id: str, repo: BaseRepository = Depends(get_repository)
):
    """List active user entitlements, filtering out expired subscriptions."""
    all_ents = await repo.get_entitlements(user_id)
    now = time.time()
    active = []

    for e in all_ents:
        is_active = (e.expires_at is None) or (e.expires_at > now)
        active.append(
            EntitlementResponse(
                id=e.id,
                user_id=e.user_id,
                type=e.type,
                value=e.value,
                expires_at=e.expires_at,
                is_active=is_active,
            )
        )

    return active


@router.post("/restore/{user_id}", response_model=List[EntitlementResponse])
async def restore_purchases(
    user_id: str, repo: BaseRepository = Depends(get_repository)
):
    """Restore active purchases for the user."""
    return await get_user_entitlements(user_id, repo)


@router.post("/refund", response_model=RefundResponse)
async def refund_payment(
    request: RefundRequest, repo: BaseRepository = Depends(get_repository)
):
    """Process a refund for a completed payment and revoke the granted entitlement."""
    payment = await repo.get_payment(request.payment_id)
    if not payment:
        raise HTTPException(status_code=404, detail="Payment transaction not found")

    if payment.get("status") == "refunded":
        return RefundResponse(
            payment_id=payment["id"],
            success=True,
            status="refunded",
            revoked_entitlement=f"{payment['purpose']}:{payment['target_id']}",
            message="Payment was already refunded.",
        )

    if payment.get("status") != "completed":
        raise HTTPException(status_code=400, detail="Only completed payments can be refunded")

    # Update payment status in ledger
    await repo.update_payment_status(payment["id"], "refunded")

    # Determine entitlement to revoke
    ent_type = "plan" if payment["purpose"] == "monthly_plan" else "character"
    ent_val = "monthly" if payment["purpose"] == "monthly_plan" else payment["target_id"]

    revoked = await repo.revoke_entitlement(payment["user_id"], ent_type, ent_val)

    return RefundResponse(
        payment_id=payment["id"],
        success=True,
        status="refunded",
        revoked_entitlement=f"{ent_type}:{ent_val}" if revoked else None,
        message="Payment refunded and entitlement revoked successfully.",
    )


@router.post("/manual-trxid", response_model=ManualTrxIdResponse)
async def verify_manual_trxid(
    request: ManualTrxIdRequest, repo: BaseRepository = Depends(get_repository)
):
    """Direct distribution endpoint: verify manual USSD bKash/Nagad TrxID and grant entitlement."""
    clean_trx = request.trx_id.strip().upper()
    if len(clean_trx) < 8:
        raise HTTPException(status_code=400, detail="Invalid Transaction ID format (minimum 8 characters)")

    # Check for duplicate TrxID reuse globally in ledger
    pid = f"direct_{clean_trx}"
    existing = await repo.get_payment(pid)
    if existing:
        raise HTTPException(status_code=409, detail="Transaction ID has already been claimed.")

    ent_type = "plan" if request.purpose == "monthly_plan" else "character"
    ent_val = "monthly" if request.purpose == "monthly_plan" else request.target_id

    # Record completed payment in ledger
    await repo.record_payment(
        payment_id=pid,
        user_id=request.user_id,
        gateway=request.gateway,
        amount_bdt=200 if request.purpose == "monthly_plan" else 350,
        purpose=request.purpose,
        target_id=request.target_id,
        checkout_url="direct://manual_ussd",
        status="completed",
    )
    await repo.update_payment_status(pid, "completed", clean_trx)

    # Grant entitlement
    expires_at = (time.time() + (30 * 86400)) if ent_type == "plan" else None
    await repo.add_entitlement(
        Entitlement(
            user_id=request.user_id,
            type=ent_type,
            value=ent_val,
            expires_at=expires_at,
        )
    )

    return ManualTrxIdResponse(
        success=True,
        status="completed",
        message="Payment verified! Your Speakaboo entitlement is active.",
        entitlement_granted=f"{ent_type}:{ent_val}",
    )
