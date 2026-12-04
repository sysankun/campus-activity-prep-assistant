def main(args: dict) -> dict:
    import json

    status = args.get("status")
    if isinstance(status, bool) or not isinstance(status, int) or status not in [0, 10]:
        raise ValueError("活动资料尚未完成收集或确认，本次不生成方案；请查看提问器的缺失提示，重新补充完整需求")

    r = {}
    for key, label, high in [("name", "活动名称", 40), ("purpose", "活动目标", 500)]:
        value = args.get(key)
        if not isinstance(value, str) or not 1 <= len(value.strip()) <= high:
            raise ValueError("请补充或修正" + label + "；不能为空，且不能超过" + str(high) + "字")
        r[key] = value.strip()

    for key, label, low, high in [("participants", "参与人数", 1, 1000), ("duration_minutes", "活动时长（分钟）", 60, 240)]:
        value = args.get(key)
        if isinstance(value, bool) or not isinstance(value, int) or not low <= value <= high:
            raise ValueError("请提供" + label + "，必须为" + str(low) + "到" + str(high) + "之间的整数")
        r[key] = value

    money = args.get("budget_yuan")
    if not isinstance(money, str) or not money.strip():
        raise ValueError("请补充预算；输入以元为单位的数字，例如500或500.50")
    parts = money.strip().split(".")
    if len(parts) > 2 or not parts[0] or not all(c in "0123456789" for c in parts[0]) or len(parts[0]) > 5:
        raise ValueError("预算必须是0到10000元之间的明确金额，例如500或500.50")
    fraction = parts[1] if len(parts) == 2 else ""
    if len(parts) == 2 and (not 1 <= len(fraction) <= 2 or not all(c in "0123456789" for c in fraction)):
        raise ValueError("预算最多保留两位小数，例如500.50；请勿输入约数或金额区间")
    cents = int(parts[0]) * 100 + int((fraction + "00")[:2])
    if not 0 <= cents <= 1000000:
        raise ValueError("预算必须在0到10000元之间")
    r["budget_cents"] = cents

    people = args.get("organizers_text")
    if not isinstance(people, str) or not people.strip():
        raise ValueError("请补充筹备人员姓名，多个姓名用逗号分隔")
    for sep in ["，", "、", ";", "；", "\n", "\r", "|"]:
        people = people.replace(sep, ",")
    names = [x.strip() for x in people.split(",")]
    if not 1 <= len(names) <= 10 or any(not 1 <= len(x) <= 12 for x in names):
        raise ValueError("请提供1到10位筹备人员的姓名，每位1到12字；逗号之间不能留空")
    if len(set(names)) != len(names):
        raise ValueError("筹备人员姓名重复，请确认后重新提供")
    r["organizers"] = names

    return {"request_json": json.dumps(r, ensure_ascii=False)}