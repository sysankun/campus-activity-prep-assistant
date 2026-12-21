def main(args: dict) -> dict:
    import json

    def parse_model(raw):
        if not isinstance(raw, str):
            raise ValueError("plan_raw必须引用策划模型的raw_output")
        text = raw.strip()
        if text.startswith("```"):
            lines = text.splitlines()
            if len(lines) < 3 or lines[0].strip() not in ("```", "```json") or lines[-1].strip() != "```":
                raise ValueError("策划输出代码围栏不完整")
            text = "\n".join(lines[1:-1])
        try:
            return json.loads(text)
        except ValueError:
            raise ValueError("策划没有返回合法JSON，请核对提示词和输出长度")

    c = json.loads(args["context_json"])
    r, a, t = c["request"], c["analysis"], c["tools"]
    p = parse_model(args.get("plan_raw"))
    if not isinstance(p, dict) or set(p) != {"venue_id", "agenda", "tasks", "notes"}:
        raise ValueError("Plan字段必须为venue_id、agenda、tasks、notes")
    if p["venue_id"] is not None and not isinstance(p["venue_id"], str):
        raise ValueError("场地ID必须是文字或null")
    for field in ["agenda", "tasks"]:
        if not isinstance(p[field], list) or len(p[field]) > 20:
            raise ValueError(field + "必须是最多20项的数组")
    for item in p["agenda"]:
        if not isinstance(item, dict) or set(item) != {"title", "minutes"}:
            raise ValueError("每项议程必须且只能含title和minutes")
        if not isinstance(item["title"], str) or not 1 <= len(item["title"]) <= 40:
            raise ValueError("议程标题必须为1到40字")
        if isinstance(item["minutes"], bool) or not isinstance(item["minutes"], int):
            raise ValueError("议程分钟数必须是整数")
    for item in p["tasks"]:
        if not isinstance(item, dict) or set(item) != {"title", "owner", "deliverable"}:
            raise ValueError("每项任务必须且只能含title、owner、deliverable")
        for key in ["title", "owner", "deliverable"]:
            if not isinstance(item[key], str) or not 1 <= len(item[key].strip()) <= 150:
                raise ValueError("任务名称、负责人、交付物必须是简短非空文字")
    if not isinstance(p["notes"], list) or not 1 <= len(p["notes"]) <= 3:
        raise ValueError("Plan.notes必须为1到3项")
    for note in p["notes"]:
        if not isinstance(note, str) or not 1 <= len(note) <= 150:
            raise ValueError("策划说明必须为1到150字")

    issues = []
    venue = next((v for v in t["venues"] if v["id"] == p["venue_id"]), None)
    if t["recommended_venue_id"] is None:
        issues.append("当前教学资源没有容量满足人数的场地")
    if p["venue_id"] is not None and venue is None:
        issues.append("方案使用了不存在的场地")
    if venue is not None and venue["capacity"] < r["participants"]:
        issues.append("所选场地容量不足")
    if p["venue_id"] != t["recommended_venue_id"]:
        issues.append("未使用程序推荐的场地")
    total = sum(x["subtotal_cents"] for x in t["material_bill"]) + (venue["fee_cents"] if venue else 0)
    if total > r["budget_cents"]:
        issues.append("预算不足，固定清单费用超过预算")
    times = [item["minutes"] for item in p["agenda"]]
    if len(times) != 5:
        issues.append("活动流程必须为五个环节")
    if times != t["time_slots"]:
        issues.append("未使用统一时间片")
    if sum(times) != r["duration_minutes"]:
        issues.append("活动流程总时长与输入不一致")
    titles = ["场地确认", "物资准备", "通知报名", "现场执行"]
    if [item["title"] for item in p["tasks"]] != titles:
        issues.append("筹备任务必须按顺序包含规定的四项")
    for i, item in enumerate(p["tasks"]):
        if item["owner"] != r["organizers"][i % len(r["organizers"])]:
            issues.append("任务负责人未按筹备名单依次循环分配")
            break
    checks = {
        "venue": venue,
        "material_bill": t["material_bill"],
        "total_cost_cents": total,
        "remaining_cents": r["budget_cents"] - total,
        "agenda_minutes": sum(times),
        "issues": issues,
        "required_missing_info": [] if r["purpose"] else ["请补充活动目标"]
    }
    c["plan"], c["checks"] = p, checks
    review_input = {"request": r, "analysis": a, "plan": p, "checks": checks}
    return {
        "context_json": json.dumps(c, ensure_ascii=False),
        "review_input": json.dumps(review_input, ensure_ascii=False)
    }