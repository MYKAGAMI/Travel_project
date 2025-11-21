import json
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlmodel import Session, select

from app.core.security import decode_token
from app.db.session import get_session
from app.models.trip import Trip, generate_share_id
from app.models.user import User
from app.models.schemas import TripCreate, TripOut
from app.routes.auth import get_current_user

router = APIRouter(prefix="/trips", tags=["trips"])
me_router = APIRouter(prefix="/me", tags=["trips"])


def _get_optional_user(request: Request, session: Session) -> Optional[User]:
    auth = request.headers.get("Authorization")
    if not auth or not auth.lower().startswith("bearer "):
        return None
    token = auth.split(" ", 1)[1]
    try:
        payload = decode_token(token)
        email = payload.get("sub")
        if not email:
            return None
    except Exception:
        return None
    return session.exec(select(User).where(User.email == email)).first()


@router.post("", response_model=TripOut)
def create_trip(payload: TripCreate, request: Request, session: Session = Depends(get_session)):
    user = _get_optional_user(request, session)
    trip = Trip(
        user_id=user.id if user else None,
        title=payload.title or "未命名プラン",
        origin=payload.origin or _infer_origin(payload.trip_json),
        destinations=payload.destinations or _infer_destinations(payload.trip_json),
        total_cost_yen=payload.total_cost_yen or _infer_cost(payload.trip_json),
        trip_json=payload.trip_json,
        share_id=_generate_unique_share_id(session),
    )
    session.add(trip)
    session.commit()
    session.refresh(trip)
    return trip


@router.get("/{share_id}", response_model=TripOut)
def get_trip_by_share_id(share_id: str, session: Session = Depends(get_session)):
    trip = session.exec(select(Trip).where(Trip.share_id == share_id)).first()
    if not trip:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="旅程が見つかりません")
    return trip


@me_router.get("/trips", response_model=list[TripOut])
def list_my_trips(current_user: User = Depends(get_current_user), session: Session = Depends(get_session)):
    trips = session.exec(select(Trip).where(Trip.user_id == current_user.id).order_by(Trip.created_at.desc())).all()
    return trips


def _generate_unique_share_id(session: Session) -> str:
    for _ in range(5):
        candidate = generate_share_id()
        exists = session.exec(select(Trip).where(Trip.share_id == candidate)).first()
        if not exists:
            return candidate
    raise RuntimeError("无法生成唯一的分享 ID")


def _infer_origin(trip_json: dict) -> Optional[str]:
    try:
        days = trip_json.get("days") or []
        if days:
            first = days[0]
            return first.get("base_city")
    except Exception:
        return None
    return None


def _infer_destinations(trip_json: dict) -> Optional[str]:
    try:
        days = trip_json.get("days") or []
        cities = {d.get("base_city") for d in days if d.get("base_city")}
        if cities:
            return ",".join(cities)
    except Exception:
        return None
    return None


def _infer_cost(trip_json: dict) -> Optional[int]:
    try:
        return trip_json.get("estimated_total_cost_yen")
    except Exception:
        return None
