from datetime import datetime
from typing import Any

from pydantic import BaseModel, EmailStr, Field


class TravelPlanRequest(BaseModel):
    """User input for generating a Japan rail-focused travel plan."""

    user_input: str = Field(..., description="用户自然语言描述（中文/日文均可）")
    lang: str | None = Field(None, description="可选语言标记，例如 'ja'")


class DayPlan(BaseModel):
    day_index: int = Field(..., description="第几天，从 1 开始")
    base_city: str = Field(..., description="当天的驻留/主要活动城市")
    summary: str = Field(..., description="当天亮点概述")
    train_segments: list[str] = Field(default_factory=list, description="电车移动描述列表")
    morning: list[str] = Field(default_factory=list, description="上午活动")
    afternoon: list[str] = Field(default_factory=list, description="下午活动")
    evening: list[str] = Field(default_factory=list, description="晚上活动")


class TravelPlanResponse(BaseModel):
    days: list[DayPlan] = Field(default_factory=list, description="行程列表")
    estimated_total_cost_yen: int | None = Field(None, description="预估总费用（日元）")
    notes: str | None = Field(None, description="附加说明")
    rail_pass_advice: dict | None = Field(
        None,
        description="铁路通票与交通费用建议：recommended_pass_name, estimated_transport_cost_without_pass, estimated_pass_price, comment",
    )

    model_config = {
        "json_schema_extra": {
            "example": {
                "days": [
                    {
                        "day_index": 1,
                        "base_city": "东京",
                        "summary": "东京都心轻松打卡，傍晚前往镰仓海岸线。",
                        "train_segments": ["乘坐JR横须贺线：东京 → 镰仓（约1小时）"],
                        "morning": ["浅草寺与晴空塔周边散步"],
                        "afternoon": ["表参道咖啡与代官山书店"],
                        "evening": ["傍晚抵达镰仓，江之电沿线看海"],
                    }
                ],
                "estimated_total_cost_yen": 48000,
                "notes": "可考虑 Tokyo Wide Pass；车站附近入住，减少换乘成本。",
                "rail_pass_advice": {
                    "recommended_pass_name": "JR Tokyo Wide Pass",
                    "estimated_transport_cost_without_pass": 32000,
                    "estimated_pass_price": 15000,
                    "comment": "东京近郊 3 日以内，可用 Wide Pass 覆盖主要移动。",
                },
            }
        }
    }


class RegenerateDayRequest(BaseModel):
    """Request to regenerate a specific day with user instruction."""

    trip_json: dict = Field(..., description="现有行程 JSON（符合 TravelPlanResponse）")
    day_index: int = Field(..., ge=1, description="需要调整的 day_index（1-based）")
    user_instruction: str = Field(..., description="对该日的调整要求")


# Auth & Trip schemas
class UserBase(BaseModel):
    email: EmailStr


class UserCreate(UserBase):
    password: str = Field(min_length=6, max_length=64)


class UserLogin(UserBase):
    password: str


class UserOut(UserBase):
    id: int
    created_at: datetime


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class TokenData(BaseModel):
    email: EmailStr | None = None


class TripCreate(BaseModel):
    title: str | None = Field(default=None, max_length=200)
    origin: str | None = None
    destinations: str | None = None
    total_cost_yen: int | None = None
    trip_json: dict[str, Any]


class TripOut(BaseModel):
    id: int
    share_id: str
    title: str
    origin: str | None
    destinations: str | None
    total_cost_yen: int | None
    trip_json: dict[str, Any]
    created_at: datetime
    updated_at: datetime
