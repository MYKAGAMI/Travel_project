from app.planner import generate_itinerary, parse_user_input_to_request


def test_parse_user_input_extracts_core_fields():
    text = "从东京出发去大阪京都泡温泉玩5天，预算15万，不太赶"
    req = parse_user_input_to_request(text)

    assert req.origin == "东京"
    assert "大阪" in req.destinations
    assert req.days == 5
    assert req.budget_yen >= 150000
    assert "温泉" in req.preferences
    assert "不太赶" in req.preferences


def test_generate_itinerary_matches_days_and_moves_first_day():
    text = "从东京去大阪和京都玩5天，预算15万日元，喜欢温泉"
    req = parse_user_input_to_request(text)
    itinerary = generate_itinerary(req)

    assert len(itinerary.days) == 5
    assert itinerary.days[0].train_segments, "第一天应包含从出发地到首站的移动"
    assert itinerary.estimated_total_cost_yen > 0
