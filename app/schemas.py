from typing import List, Optional

from pydantic import BaseModel, Field


class PlanTripRequest(BaseModel):
    user_input: str = Field(..., description="用户输入的旅行需求，使用中文自然语言描述")
    use_llm: bool = Field(True, description="是否尝试使用 LLM 解析输入，失败则回退规则")


class TripRequest(BaseModel):
    origin: Optional[str] = Field(None, description="出发城市或车站，例如：东京站")
    destinations: List[str] = Field(..., description="目的地城市或地区列表，按优先顺序排列")
    start_date: Optional[str] = Field(None, description="行程起始日期，格式 YYYY-MM-DD，可选")
    end_date: Optional[str] = Field(None, description="行程结束日期，格式 YYYY-MM-DD，可选")
    days: Optional[int] = Field(None, description="行程天数，如果未提供 start/end，可以用此字段")
    budget_yen: Optional[int] = Field(None, description="预算上限（日元）")
    preferences: List[str] = Field(default_factory=list, description="偏好，如 温泉、美食、不太赶、少换酒店")
    rail_pass: Optional[str] = Field(None, description="考虑的铁路通票类型，例如 JR East Pass")


class TrainSegment(BaseModel):
    depart_station: str = Field(..., description="出发站/城市")
    arrive_station: str = Field(..., description="到达站/城市")
    line_name: str = Field(..., description="线路名称，例如 北陆新干线")
    approx_time: str = Field(..., description="大致所需时间，例如 '约 2.5 小时'")


class DayPlan(BaseModel):
    day_index: int = Field(..., description="第几天，从 1 开始")
    base_city: str = Field(..., description="当天落脚/主要活动的城市")
    morning: List[str] = Field(default_factory=list, description="上午活动列表")
    afternoon: List[str] = Field(default_factory=list, description="下午活动列表")
    evening: List[str] = Field(default_factory=list, description="晚上活动列表")
    train_segments: List[TrainSegment] = Field(default_factory=list, description="当天的电车移动段")
    summary: Optional[str] = Field(None, description="当天亮点的简要描述")


class Itinerary(BaseModel):
    days: List[DayPlan]
    estimated_total_cost_yen: int
    notes: str = ""


# 示例 JSON，便于 quick-start / 调试
EXAMPLE_TRIP_REQUEST: TripRequest = TripRequest(
    origin="东京",
    destinations=["金泽", "大阪", "京都"],
    start_date="2024-04-01",
    end_date="2024-04-06",
    preferences=["不太赶", "美食"],
    budget_yen=180_000,
    rail_pass="JR Pass Nationwide",
)

EXAMPLE_ITINERARY = Itinerary(
    days=[
        DayPlan(
            day_index=1,
            base_city="金泽",
            morning=["抵达后金泽城公园散步"],
            afternoon=["东茶屋街逛小店与金箔点心"],
            evening=["近江町市场海鲜晚餐"],
            train_segments=[
                TrainSegment(
                    depart_station="东京",
                    arrive_station="金泽",
                    line_name="JR 北陆新干线",
                    approx_time="约 2.5 小时",
                )
            ],
            summary="搭乘北陆新干线前往金泽，初探城下町与海味。",
        ),
        DayPlan(
            day_index=2,
            base_city="大阪",
            morning=["兼六园晨间散步"],
            afternoon=["乘坐雷鸟号前往大阪"],
            evening=["道顿堀美食与夜景"],
            train_segments=[
                TrainSegment(
                    depart_station="金泽",
                    arrive_station="大阪",
                    line_name="JR 特急雷鸟号",
                    approx_time="约 2.7 小时",
                )
            ],
            summary="雷鸟号南下关西，夜逛道顿堀吃遍小吃。",
        ),
    ],
    estimated_total_cost_yen=165000,
    notes="建议预留 30 分钟换乘缓冲，住宿紧邻主要车站更省时。",
)
