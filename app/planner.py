"""
Rule-based MVP for parsing user input and generating a Japan rail-focused itinerary.
This is intentionally simple so you can later swap in LLM-backed parsing & richer rules.
"""
from __future__ import annotations

import re
from datetime import datetime
from typing import List, Tuple

from app.schemas import DayPlan, Itinerary, TrainSegment, TripRequest

# Simple keyword maps for destinations and onsen-friendly spots
CITY_KEYWORDS = {
    "东京": "东京",
    "大阪": "大阪",
    "京都": "京都",
    "奈良": "奈良",
    "神户": "神户",
    "横滨": "横滨",
    "札幌": "札幌",
    "北海道": "北海道",
    "仙台": "仙台",
    "金泽": "金泽",
    "名古屋": "名古屋",
    "富士": "富士山",
    "富士山": "富士山",
    "箱根": "箱根",
    "草津": "草津",
    "有马": "有马温泉",
    "别府": "别府",
    "日光": "日光",
    "镰仓": "镰仓",
    "江之岛": "江之岛",
    "川越": "川越",
    "小樽": "小樽",
    "函馆": "函馆",
    "富山": "富山",
    "高山": "高山",
}

TOKYO_SHORT_TRIPS = {"东京", "日光", "箱根", "镰仓", "川越", "江之岛", "横滨"}
ONSEN_DEFAULT = ["箱根", "草津", "有马温泉"]
REGION_PRESETS = {
    "关西": ["大阪", "京都", "奈良"],
    "京阪神": ["大阪", "京都", "神户"],
    "东京圈": ["东京", "镰仓", "箱根"],
    "首都圈": ["东京", "镰仓", "箱根"],
    "北陆": ["金泽", "富山"],
    "中部": ["名古屋", "高山"],
    "北海道": ["札幌", "小樽"],
}


def parse_user_input_to_request(user_input: str, use_llm: bool = False) -> TripRequest:
    """
    Crude keyword-based parser for Chinese travel requests.
    Falls back to sensible defaults when info is missing.
    If use_llm=True and环境具备 OPENAI_API_KEY，则尝试调用 LLM 解析；失败时回退规则。
    """
    if use_llm:
        try:
            return _parse_with_llm(user_input)
        except Exception as llm_err:
            # Fallback to rules while surfacing the error for logging if needed
            print(f"[parse_user_input_to_request] LLM 解析失败，使用规则回退: {llm_err}")

    text = user_input or ""
    origin = "东京"
    destinations: List[str] = []
    preferences: List[str] = []
    budget_yen = 150_000
    days = 3
    rail_pass = None

    # detect origin
    origin_match = re.search(r"从([\u4e00-\u9fa5A-Za-z]+)", text)
    if origin_match:
        origin_candidate = origin_match.group(1)
        mapped = CITY_KEYWORDS.get(origin_candidate, origin_candidate)
        origin = mapped

    # detect destinations
    for key, city in CITY_KEYWORDS.items():
        if key in text and city not in destinations and city != origin:
            destinations.append(city)

    # detect regions -> preset destinations
    for region, preset in REGION_PRESETS.items():
        if region in text and not destinations:
            destinations = preset.copy()
            break

    # preferences
    if "温泉" in text:
        preferences.append("温泉")
    if "不太赶" in text or "慢" in text:
        preferences.append("不太赶")
    if "少换酒店" in text:
        preferences.append("少换酒店")
    if "美食" in text or "吃" in text:
        preferences.append("美食")

    # budget
    budget_match = re.search(r"预算[^\d]*(\d+(?:\.\d+)?)\s*(万)?", text)
    if budget_match:
        number = float(budget_match.group(1))
        budget_yen = int(number * 10000) if budget_match.group(2) else int(number)

    # days
    days_match = re.search(r"(\d+)\s*天", text)
    if days_match:
        days = int(days_match.group(1))
        if days <= 0:
            days = 3

    # rail pass hint
    if "pass" in text.lower():
        rail_pass = "JR Pass (user mentioned)"

    if not destinations:
        # fallback: use Tokyo short loop as default theme trip
        destinations = ["东京", "镰仓", "箱根"]
    # ensure origin present at start if not already in destinations
    if origin not in destinations:
        destinations.insert(0, origin)

    return TripRequest(
        origin=origin,
        destinations=destinations,
        days=days,
        budget_yen=budget_yen,
        preferences=preferences,
        rail_pass=rail_pass,
    )


def _parse_with_llm(user_input: str) -> TripRequest:
    """
    使用 OpenAI Chat Completions 将自然语言转成 TripRequest。
    需要环境变量 OPENAI_API_KEY，未安装 openai 时会抛出 ImportError。
    """
    import json
    import os

    from openai import OpenAI

    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        raise RuntimeError("OPENAI_API_KEY 未设置")

    client = OpenAI(api_key=api_key)
    prompt = (
        "请将用户的出行需求提取为 TripRequest JSON。字段："
        "origin(可选)、destinations[按优先顺序]、start_date/end_date 或 days、"
        "budget_yen(整数，可缺省)、preferences(字符串列表)、rail_pass(可选)。"
        "仅输出 JSON，不要多余文本。无法解析的字段留空或省略。"
    )
    resp = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "system", "content": prompt},
            {"role": "user", "content": user_input},
        ],
        response_format={"type": "json_object"},
        temperature=0.2,
    )

    content = resp.choices[0].message.content
    data = json.loads(content)
    return TripRequest(**data)


def generate_itinerary(request: TripRequest) -> Itinerary:
    """
    Minimal rule-based itinerary generator focusing on Japan rail travel.
    """
    days_count = _resolve_days(request)
    origin = request.origin or "东京"
    destinations = request.destinations or ["东京"]

    if "温泉" in request.preferences:
        for candidate in ONSEN_DEFAULT:
            if candidate not in destinations:
                destinations.insert(1 if len(destinations) > 1 else 0, candidate)
                break

    relaxed = "不太赶" in request.preferences
    all_day_plans: List[DayPlan] = []
    intercity_cost = 0
    current_city = origin

    for day_index in range(1, days_count + 1):
        target_city = destinations[min(day_index - 1, len(destinations) - 1)]
        train_segments: List[TrainSegment] = []

        if current_city != target_city:
            line_name, approx_time = _pick_line(current_city, target_city)
            train_segments.append(
                TrainSegment(
                    depart_station=current_city,
                    arrive_station=target_city,
                    line_name=line_name,
                    approx_time=approx_time,
                )
            )
            intercity_cost += _estimate_intercity_cost(line_name, approx_time)
            current_city = target_city

        morning, afternoon, evening = _build_daily_activities(
            city=target_city,
            relaxed=relaxed,
        )

        day_plan = DayPlan(
            day_index=day_index,
            base_city=target_city,
            morning=morning,
            afternoon=afternoon,
            evening=evening,
            train_segments=train_segments,
            summary=_make_summary(target_city, train_segments),
        )
        all_day_plans.append(day_plan)

    total_cost = _estimate_total_cost(days_count, intercity_cost, request.preferences)
    notes = _build_notes(request, destinations, total_cost, intercity_cost)

    return Itinerary(
        days=all_day_plans,
        estimated_total_cost_yen=total_cost,
        notes=notes,
    )


def _resolve_days(request: TripRequest) -> int:
    if request.days and request.days > 0:
        return request.days
    if request.start_date and request.end_date:
        try:
            start = datetime.fromisoformat(request.start_date).date()
            end = datetime.fromisoformat(request.end_date).date()
            delta = (end - start).days + 1
            return max(delta, 1)
        except Exception:
            pass
    return 3


def _pick_line(depart: str, arrive: str) -> Tuple[str, str]:
    pair = {depart, arrive}
    if {"东京", "大阪"} == pair or {"东京", "京都"} == pair:
        return "JR 东海道新干线", "约 2.5 小时"
    if {"东京", "金泽"} == pair:
        return "JR 北陆新干线", "约 2.5 小时"
    if {"东京", "仙台"} == pair:
        return "JR 东北新干线", "约 1.5 小时"
    if {"大阪", "京都"} == pair or {"大阪", "神户"} == pair:
        return "JR/私铁（阪急・阪神）", "约 30-60 分钟"
    if {"东京", "箱根"} == pair:
        return "小田急/箱根登山线", "约 1.5 小时"
    if {"东京", "日光"} == pair:
        return "JR/东武线", "约 2 小时"
    return "JR/私铁列车", "约 1-3 小时"


def _build_daily_activities(city: str, relaxed: bool) -> Tuple[List[str], List[str], List[str]]:
    ideas = {
        "东京": [
            "浅草寺与隅田川畔散步",
            "银座/表参道逛街与咖啡",
            "涩谷/新宿夜景与居酒屋",
        ],
        "大阪": [
            "大阪城公园晨跑",
            "心斋桥・道顿堀美食巡礼",
            "梅田空中庭园眺望夜景",
        ],
        "京都": [
            "清水寺/二年坂漫步",
            "鸭川河畔与祇园花见小路",
            "伏见稻荷或岚山竹林",
        ],
        "金泽": [
            "兼六园晨间散步",
            "东茶屋街体验和风小店",
            "近江町市场海鲜晚餐",
        ],
        "箱根": [
            "登山电车与箱根神社",
            "芦之湖海盗船观景",
            "傍晚温泉旅馆放松",
        ],
        "日光": [
            "东照宫与杉木道",
            "华严瀑布与中禅寺湖",
            "返回池袋/浅草方向",
        ],
        "镰仓": [
            "鹤冈八幡宫与小町通",
            "江之电沿线海景拍照",
            "江之岛晚餐与灯塔夜景",
        ],
    }

    city_ideas = ideas.get(
        city,
        [
            f"{city} 市区漫步与咖啡",
            f"{city} 代表性美术馆/市场体验",
            f"{city} 夜间美食或夜景散步",
        ],
    )

    morning = [city_ideas[0]]
    afternoon = [city_ideas[1]] if len(city_ideas) > 1 else []
    evening = [city_ideas[2]] if len(city_ideas) > 2 else []

    if relaxed:
        # keep two core activities and leave room for slow travel
        if evening:
            evening = ["留白：慢节奏自由活动或咖啡时间"]
    return morning, afternoon, evening


def _estimate_intercity_cost(line_name: str, approx_time: str) -> int:
    if "新干线" in line_name:
        return 12000
    if "特急" in line_name:
        return 9000
    if "60" in approx_time or "1-" in approx_time:
        return 6000
    return 8000


def _estimate_total_cost(days: int, intercity_cost: int, preferences: List[str]) -> int:
    daily_transit = 1000 * days
    lodging = 8000 * days  # 粗略按天计算
    food_sightseeing = (6000 if "不太赶" in preferences else 7000) * days
    return intercity_cost + daily_transit + lodging + food_sightseeing


def _build_notes(request: TripRequest, destinations: List[str], total_cost: int, intercity_cost: int) -> str:
    notes_parts = [
        f"粗略费用估算：电车跨城约 {intercity_cost} 日元；每日市内交通+餐饮+住宿打包计算，总计约 {total_cost} 日元。",
        "建议每次换乘预留 20-30 分钟缓冲，住宿尽量靠近主要车站。",
    ]
    if set(destinations).issubset(TOKYO_SHORT_TRIPS):
        notes_parts.append(
            "行程主要在东京及近郊，可考虑 JR Tokyo Wide Pass 或私铁一日券（约 1 万日元左右），在主要 JR 车站绿色窗口可购买。"
        )
    if request.rail_pass:
        notes_parts.append(f"用户提到通票偏好：{request.rail_pass}。")
    if "少换酒店" in request.preferences:
        notes_parts.append("偏好少换酒店，可选择一城多日，使用当天往返的近郊线路。")
    return " ".join(notes_parts)


def _make_summary(city: str, segments: List[TrainSegment]) -> str:
    if segments:
        seg = segments[0]
        return f"{seg.line_name} 前往 {city}，沿途欣赏车窗风景，抵达后慢游城市。"
    return f"在 {city} 小憩与探索，感受当地节奏。"


# TODO: 调用 OpenAI API 提高解析准确度
# 伪代码示意：
#   from openai import OpenAI
#   client = OpenAI()
#   completion = client.chat.completions.create(
#       model="gpt-4.1-mini",
#       messages=[
#           {"role": "system", "content": "将用户旅行描述转成 TripRequest JSON"},
#           {"role": "user", "content": user_input},
#       ]
#   )
#   parsed_request = TripRequest(**json.loads(completion.choices[0].message.content))
