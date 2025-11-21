from datetime import datetime
from secrets import token_urlsafe

from sqlalchemy import Column, ForeignKey, JSON
from sqlmodel import Field, SQLModel, UniqueConstraint


def generate_share_id() -> str:
    return f"tt_{token_urlsafe(6)}"


class Trip(SQLModel, table=True):
    __tablename__ = "trips"
    __table_args__ = (UniqueConstraint("share_id"),)

    id: int | None = Field(default=None, primary_key=True)
    user_id: int | None = Field(default=None, foreign_key="users.id")
    title: str = Field(default="未命名プラン")
    share_id: str = Field(default_factory=generate_share_id, index=True)
    origin: str | None = None
    destinations: str | None = None
    total_cost_yen: int | None = None
    trip_json: dict = Field(sa_column=Column(JSON))
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
