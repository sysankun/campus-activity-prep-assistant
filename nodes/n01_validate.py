def main(args: dict) -> dict:
    import json

    raw = args.get("query", "")
    if not isinstance(raw, str) or not raw.strip():
        raise ValueError("请在query中粘贴完整的JSON活动需求单")
    try:
        r = json.loads(raw)
    except ValueError:
        raise ValueError("需求单不是合法JSON，请检查双引号、逗号和括号")
    fields = {"name", "purpose", "participants", "duration_minutes", "budget_cents", "organizers"}
    if not isinstance(r, dict) or set(r) != fields:
        raise ValueError("需求单必须且只能包含手册规定的六个字段")
    for key, low, high in [("name", 1, 40), ("purpose", 0, 500)]:
        if not isinstance(r[key], str):
            raise ValueError(key + "必须是文字")
        r[key] = r[key].strip()
        if not low <= len(r[key]) <= high:
            raise ValueError(key + "长度不符合要求")
    for key, low, high in [("participants", 1, 1000), ("duration_minutes", 60, 240), ("budget_cents", 0, 1000000)]:
        if isinstance(r[key], bool) or not isinstance(r[key], int) or not low <= r[key] <= high:
            raise ValueError(key + "必须是规定范围内的整数")
    people = r["organizers"]
    if not isinstance(people, list) or not 1 <= len(people) <= 10:
        raise ValueError("筹备人员必须是1到10人的数组")
    clean = []
    for person in people:
        if not isinstance(person, str) or not 1 <= len(person.strip()) <= 12:
            raise ValueError("每位筹备人员姓名必须为1到12字")
        clean.append(person.strip())
    if len(set(clean)) != len(clean):
        raise ValueError("筹备人员不能重名")
    r["organizers"] = clean
    return {
        "request_json": json.dumps(r, ensure_ascii=False),
        "analysis_input": json.dumps({"request": r}, ensure_ascii=False)
    }