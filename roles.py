"""离线替身模型：按三个角色的提示词规则给出合规 JSON，只用于本地验证代码节点。

真实平台上 N02/N04/N06 是大模型节点，各执行一次；这里的替身不调用任何外部模型，
产出的结构化结果只用于核对 N01/N03/N05/N07 的程序逻辑，不能当作平台模型输出证据。
"""

import json


def analysis(payload: dict) -> dict:
    """N02_需求分析：从 request 提炼类型、摘要与缺失信息。"""
    req = json.loads(payload)["request"]
    purpose = req["purpose"].strip()
    if purpose:
        summary = purpose[:100]
        missing = []
    else:
        summary = "筹备" + req["name"] + "，用户尚未说明活动目标。"
        missing = ["请补充活动目标"]
    return {"activity_type": "学习交流", "summary": summary[:100], "missing_info": missing}


def planning(payload: dict) -> dict:
    """N04_活动策划：场地/时间片/负责人严格沿用程序结果，只补环节名与交付物。"""
    c = json.loads(payload)
    r, t = c["request"], c["tools"]
    slots = t["time_slots"]
    total = t["minimum_cost_cents"]
    titles = ["签到开场", "方法分享", "小组展示", "交流讨论", "总结收尾"]
    agenda = [{"title": titles[i], "minutes": slots[i]} for i in range(5)]
    names = r["organizers"]
    deliverables = ["场地与设备确认清单", "饮用水与指示牌清点表", "报名通知与名单", "现场分工与执行记录"]
    tasks = []
    for i, title in enumerate(["场地确认", "物资准备", "通知报名", "现场执行"]):
        tasks.append({"title": title, "owner": names[i % len(names)], "deliverable": deliverables[i]})
    notes = []
    if t["recommended_venue_id"] is None:
        notes.append("当前教学资源没有容量满足人数的场地，需缩小规模或更换资源。")
    if total > r["budget_cents"]:
        notes.append("预算不足，固定清单费用已超过预算，需要追加预算或压缩物资。")
    if not r["purpose"].strip():
        notes.append("活动目标尚未填写，需要补充后再确认方案。")
    if not notes:
        notes.append("按程序提供的场地与统一时间片编排，物资清单不做删减。")
    return {"venue_id": t["recommended_venue_id"], "agenda": agenda, "tasks": tasks, "notes": notes[:3]}


def review(payload: dict) -> dict:
    """N06_可行性审核：先看程序问题，再看缺失信息，最后才给模型意见。"""
    c = json.loads(payload)
    issues = c["checks"]["issues"]
    missing = c["analysis"]["missing_info"] or c["checks"]["required_missing_info"]
    if issues:
        return {"verdict": "需修改", "notes": ["程序检查发现：" + issues[0], "其余结构符合规定。"]}
    if missing:
        return {"verdict": "需补充", "notes": ["缺少活动目标，方案未回应目标，需补充后再审核。"]}
    return {"verdict": "通过", "notes": ["场地、费用、时间片与分工均与程序一致。", "流程环节回应了活动目标。"]}