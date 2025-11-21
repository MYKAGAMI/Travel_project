import asyncio
import json
import logging
from typing import Any

from fastapi import APIRouter, HTTPException

from app.config import get_settings
from app.models.schemas import DayPlan, RegenerateDayRequest, TravelPlanRequest, TravelPlanResponse
from app.services.openai_client import chat_travel_planner
from app.services.rail_pass_advisor import advise_rail_pass

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/travel", tags=["travel"])


@router.post("/plan", response_model=TravelPlanResponse, summary="生成日本电车旅行计划")
async def plan_travel(payload: TravelPlanRequest) -> TravelPlanResponse:
    """
    接收用户自然语言需求，只使用 LLM 生成结构化行程 JSON。
    超时时间 30 秒，失败直接返回错误，不回退本地规则。
    """
    prompt = (
        "你是一名熟悉日本、以电车为主的旅行规划助手。"
        "根据用户输入输出一个 JSON，字段包括："
        "days(List[DayPlan])，estimated_total_cost_yen(int，可选)，notes(str，可选)。"
        "DayPlan 结构：day_index,int; base_city,str; summary,str; "
        "train_segments,List[str]; morning,List[str]; afternoon,List[str]; evening,List[str]。"
        "仅输出 JSON。用户输入：\n"
        f"{payload.user_input}"
    )
    settings = get_settings()
    if not settings.deepseek_api_key:
        raise HTTPException(status_code=503, detail="未配置 DEEPSEEK_API_KEY，请检查 .env")

    try:
        raw = await asyncio.wait_for(chat_travel_planner(prompt), timeout=30)
    except asyncio.TimeoutError:
        raise HTTPException(status_code=504, detail="LLM 请求超时，请稍后重试（>30s）")
    except Exception as exc:  # noqa: BLE001
        logger.error("LLM 调用失败: %s", exc)
        raise HTTPException(status_code=502, detail=f"LLM 调用失败: {exc}")

    try:
        data: Any = json.loads(raw)
        logger.info("LLM output parsed, sample: %s", str(raw)[:200])
        # Augment with rail pass advice
        try:
            data["rail_pass_advice"] = advise_rail_pass(data)
        except Exception as _adv_err:  # noqa: F841
            logger.warning("Rail pass advice failed, continue without: %s", _adv_err)
        return TravelPlanResponse(**data)
    except Exception as exc:  # noqa: BLE001
        logger.error("解析 LLM 输出失败: %s | raw: %s", exc, str(raw)[:200])
        raise HTTPException(status_code=400, detail=f"无法解析模型输出: {exc}")


@router.post("/regenerate_day", response_model=TravelPlanResponse, summary="指定日行程微调再生成")
async def regenerate_day(payload: RegenerateDayRequest) -> TravelPlanResponse:
    """只重写指定 day_index 的内容，其他天保持不变。"""
    trip = payload.trip_json
    days = trip.get("days") or []
    if payload.day_index < 1 or payload.day_index > len(days):
        raise HTTPException(status_code=400, detail="day_index 超出范围")

    prompt = (
        "你是日本电车旅行规划助手。保持整体行程不变，仅重写指定的一天（day_index）。"
        "返回 JSON，其中字段：day_index, base_city, summary, train_segments(list[str]), morning(list[str]), afternoon(list[str]), evening(list[str])。"
        "保持语言与原有行程一致。不要返回多余文本。"
        f"\n现有行程 JSON:\n{json.dumps(trip, ensure_ascii=False)}"
        f"\n需要重写的 day_index: {payload.day_index}"
        f"\n用户调整要求: {payload.user_instruction}"
    )

    settings = get_settings()
    if not settings.deepseek_api_key:
        raise HTTPException(status_code=503, detail="未配置 DEEPSEEK_API_KEY，请检查 .env")

    try:
        raw = await asyncio.wait_for(chat_travel_planner(prompt), timeout=30)
    except asyncio.TimeoutError:
        raise HTTPException(status_code=504, detail="LLM 请求超时，请稍后重试（>30s）")
    except Exception as exc:  # noqa: BLE001
        logger.error("LLM 调用失败: %s", exc)
        raise HTTPException(status_code=502, detail=f"LLM 调用失败: {exc}")

    try:
        new_day_data: Any = json.loads(raw)
        new_day = DayPlan(**new_day_data)
    except Exception as exc:  # noqa: BLE001
        logger.error("解析 LLM 输出失败: %s | raw: %s", exc, str(raw)[:200])
        raise HTTPException(status_code=400, detail=f"无法解析模型输出: {exc}")

    days[payload.day_index - 1] = new_day.model_dump()
    trip["days"] = days
    if "estimated_total_cost_yen" not in trip:
        trip["estimated_total_cost_yen"] = None
    if "notes" not in trip:
        trip["notes"] = None
    try:
        trip["rail_pass_advice"] = advise_rail_pass(trip)
    except Exception as _adv_err:  # noqa: F841
        logger.warning("Rail pass advice failed during regenerate: %s", _adv_err)
    return TravelPlanResponse(**trip)
