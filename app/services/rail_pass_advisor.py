"""
Simple rule-based rail pass and transport cost advisor.
Given a travel plan JSON (dict), returns recommended pass info and rough costs.
"""
from __future__ import annotations

from typing import Any, Iterable

DEFAULT_PASS = {
    "recommended_pass_name": "個別きっぷ（パス不要）",
    "estimated_transport_cost_without_pass": None,
    "estimated_pass_price": None,
    "comment": "移動が少ないため個別購入で十分です。",
}


TOKYO_NEAR = {"东京", "横滨", "镰仓", "江之岛", "川越", "箱根", "日光"}
KANSai_CORE = {"大阪", "京都", "奈良", "神户", "和歌山"}
EAST_CORE = {"东京", "仙台", "札幌", "函馆", "青森", "盛冈", "秋田"}
WEST_CORE = {"大阪", "京都", "神户", "广岛", "冈山", "博多"}


def advise_rail_pass(plan: dict[str, Any]) -> dict[str, Any]:
    days = plan.get("days") or []
    unique_cities = _collect_cities(days)
    trip_days = len(days)
    cost_no_pass = _estimate_transport_cost(days)

    # Rule 1: Tokyo near, short stay
    if trip_days <= 3 and unique_cities and unique_cities.issubset(TOKYO_NEAR):
        return {
            "recommended_pass_name": "JR Tokyo Wide Pass",
            "estimated_transport_cost_without_pass": cost_no_pass,
            "estimated_pass_price": 15000,
            "comment": "東京近郊3日以内なら、Wide Passで新幹線/特急の往復もカバーしやすいです。",
        }

    # Rule 2: multi-region east
    if unique_cities & EAST_CORE and not unique_cities & WEST_CORE:
        return {
            "recommended_pass_name": "JR東日本パス（例）",
            "estimated_transport_cost_without_pass": cost_no_pass,
            "estimated_pass_price": 33000,
            "comment": "関東〜東北エリアが中心ならJR東日本系パスが有利です。",
        }

    # Rule 3: kansai private rail focus
    if unique_cities and unique_cities.issubset(KANSai_CORE):
        return {
            "recommended_pass_name": "関西私鉄フリーパス（例：関西スルッとパス/近鉄・阪急系）",
            "estimated_transport_cost_without_pass": cost_no_pass,
            "estimated_pass_price": 5200,
            "comment": "関西圏の私鉄が中心なら私鉄系フリーパスがお得です。",
        }

    # Rule 4: west region JR
    if unique_cities & WEST_CORE and not unique_cities & EAST_CORE:
        return {
            "recommended_pass_name": "JR西日本エリアパス（例）",
            "estimated_transport_cost_without_pass": cost_no_pass,
            "estimated_pass_price": 25000,
            "comment": "関西〜山陽エリアの長距離移動が多いならJR西日本系パスを検討。",
        }

    # Rule 5: nationwide long hops
    if {"东京", "大阪"} & unique_cities or len(unique_cities) >= 4:
        return {
            "recommended_pass_name": "Japan Rail Pass（全国版）",
            "estimated_transport_cost_without_pass": cost_no_pass,
            "estimated_pass_price": 50000,
            "comment": "広域に新幹線で移動する行程なので、全国版パスで元を取りやすいです。",
        }

    # fallback
    return {
        "recommended_pass_name": DEFAULT_PASS["recommended_pass_name"],
        "estimated_transport_cost_without_pass": cost_no_pass,
        "estimated_pass_price": None,
        "comment": "移動距離は中程度。個別に購入しつつ、各社の1日乗車券も検討してください。",
    }


def _collect_cities(days: Iterable[dict]) -> set[str]:
    cities: set[str] = set()
    for d in days:
        city = d.get("base_city")
        if city:
            cities.add(city)
    return cities


def _estimate_transport_cost(days: list[dict]) -> int:
    """
    Rough estimation: local transit per day + intercity segments weighted by keywords.
    """
    cost = len(days) * 1500  # local per-day
    for d in days:
        segments = d.get("train_segments") or []
        for seg in segments:
            seg_text = seg if isinstance(seg, str) else str(seg)
            if "新幹線" in seg_text:
                cost += 12000
            elif "特急" in seg_text:
                cost += 8000
            else:
                cost += 4000
    return cost
