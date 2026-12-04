def main(args: dict) -> dict:
    import json

    def parse_model(raw):
        if not isinstance(raw, str):
            raise ValueError("analysis_raw必须引用模型的文本输出raw_output")
        text = raw.strip()
        if text.startswith("```"):
            lines = text.splitlines()
            if len(lines) < 3 or lines[0].strip() not in ("```", "```json") or lines[-1].strip() != "```":
                raise ValueError("需求分析输出代码围栏不完整")
            text = "\n".join(lines[1:-1])
        try:
            return json.loads(text)
        except ValueError:
            raise ValueError("需求分析没有返回合法JSON，请核对提示词和完整输出")

    r = json.loads(args["request_json"])
    a = parse_model(args.get("analysis_raw"))
    if not isinstance(a, dict) or set(a) != {"activity_type", "summary", "missing_info"}:
        raise ValueError("Analysis字段必须为activity_type、summary、missing_info")
    if a["activity_type"] not in ["学习交流", "社团活动", "文体活动", "其他"]:
        raise ValueError("Analysis活动类型不符合约定")
    if not isinstance(a["summary"], str) or not 1 <= len(a["summary"]) <= 100:
        raise ValueError("Analysis摘要必须为1到100字")
    if not isinstance(a["missing_info"], list) or len(a["missing_info"]) > 3:
        raise ValueError("Analysis缺失信息必须为最多3项的数组")
    for item in a["missing_info"]:
        if not isinstance(item, str) or not 1 <= len(item) <= 150:
            raise ValueError("Analysis缺失信息必须是简短文字")

    venues = [
        {"id": "V01", "name": "教学样例研讨室", "capacity": 40, "fee_cents": 0},
        {"id": "V02", "name": "教学样例活动室", "capacity": 80, "fee_cents": 10000},
        {"id": "V03", "name": "教学样例报告厅", "capacity": 150, "fee_cents": 20000}
    ]
    eligible = [v for v in venues if v["capacity"] >= r["participants"]]
    eligible = sorted(eligible, key=lambda v: (v["fee_cents"], v["id"]))
    venue = eligible[0] if eligible else None
    bill = [
        {"id": "M01", "name": "饮用水", "unit": "瓶", "unit_price_cents": 200,
         "quantity": r["participants"], "subtotal_cents": 200 * r["participants"]},
        {"id": "M02", "name": "活动指示牌", "unit": "套", "unit_price_cents": 2000,
         "quantity": 1, "subtotal_cents": 2000}
    ]
    middle = r["duration_minutes"] - 20
    share = middle // 3
    t = {
        "venues": venues,
        "recommended_venue_id": venue["id"] if venue else None,
        "material_bill": bill,
        "minimum_cost_cents": sum(x["subtotal_cents"] for x in bill) + (venue["fee_cents"] if venue else 0),
        "time_slots": [10, share, share, middle - 2 * share, 10],
        "rules": [
            "场地先满足容量，再选费用最低者，同价按ID排序；没有合适场地时为null。",
            "每人一瓶饮用水，每场一套指示牌，不得删减或编造价格、赞助、折扣。",
            "议程固定五项，分钟数依次使用time_slots。",
            "任务依次固定为场地确认、物资准备、通知报名、现场执行。",
            "负责人按organizers名单依次循环使用。",
            "资源和报价均为虚构教学数据；没有场地时金额只是物资小计。"
        ]
    }
    context = {"request": r, "analysis": a, "tools": t}
    text = json.dumps(context, ensure_ascii=False)
    return {"context_json": text, "planning_input": text}