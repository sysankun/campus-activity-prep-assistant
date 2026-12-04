"""本地离线自测：按手册顺序串起 4 个代码节点，用「确定性模型替身」代替 N02/N04/N06。

用途：在没有平台的情况下核对代码节点的业务逻辑是否给出手册 13.3/13.4 的数值。
注意：这不是平台证据。真实验收必须在 AgentArts 上点「试运行」，看三个模型的调用详情。
"""

import importlib.util
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load(node_file):
    path = os.path.join(ROOT, "nodes", node_file)
    spec = importlib.util.spec_from_file_location(node_file[:-3], path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.main


n01 = load("n01_validate.py")
n03 = load("n03_resource.py")
n05 = load("n05_check.py")
n07 = load("n07_summary.py")
e02 = load("e02_convert.py")


# ---------- 模型替身（只为验证代码节点，规则与提示词一致） ----------
def model_analysis(payload):
    req = json.loads(payload)["request"]
    purpose = req["purpose"].strip()
    if purpose:
        summary = purpose[:100]
        missing = []
    else:
        summary = "筹备" + req["name"] + "，用户尚未说明活动目标。"
        missing = ["请补充活动目标"]
    return {"activity_type": "学习交流", "summary": summary[:100], "missing_info": missing}


def model_planning(payload):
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


def model_review(payload):
    c = json.loads(payload)
    issues = c["checks"]["issues"]
    missing = c["analysis"]["missing_info"] or c["checks"]["required_missing_info"]
    if issues:
        return {"verdict": "需修改", "notes": ["程序检查发现：" + issues[0], "其余结构符合规定。"]}
    if missing:
        return {"verdict": "需补充", "notes": ["缺少活动目标，方案未回应目标，需补充后再审核。"]}
    return {"verdict": "通过", "notes": ["场地、费用、时间片与分工均与程序一致。", "流程环节回应了活动目标。"]}


def run_pipeline(request_obj):
    q = json.dumps(request_obj, ensure_ascii=False)
    a1 = n01({"query": q})
    analysis = model_analysis(a1["analysis_input"])
    a3 = n03({"request_json": a1["request_json"], "analysis_raw": json.dumps(analysis, ensure_ascii=False)})
    plan = model_planning(a3["planning_input"])
    a5 = n05({"context_json": a3["context_json"], "plan_raw": json.dumps(plan, ensure_ascii=False)})
    review = model_review(a5["review_input"])
    a7 = n07({"context_json": a5["context_json"], "review_raw": json.dumps(review, ensure_ascii=False)})
    result = json.loads(a7["result_json"])
    checks = result["checks"]
    return {
        "venue": checks["venue"]["id"] if checks["venue"] else None,
        "total_cents": checks["total_cost_cents"],
        "remaining_cents": checks["remaining_cents"],
        "slots": result["tools"]["time_slots"],
        "verdict": a7["verdict"],
        "issues": checks["issues"],
        "report": a7["report"],
        "owners": [x["owner"] for x in result["plan"]["tasks"]],
    }


BASE = {
    "name": "班级学习经验分享会",
    "purpose": "让同学交流学习方法，分享有效的时间管理经验，每个小组展示一个可实践的方法。",
    "participants": 30,
    "duration_minutes": 120,
    "budget_cents": 50000,
    "organizers": ["李明", "王芳", "张伟", "陈晨", "刘洋", "赵宁"],
}


def with_field(**kw):
    r = dict(BASE)
    r.update(kw)
    return r


CASES = [
    ("T01 标准", with_field(), {"venue": "V01", "total_cents": 8000, "remaining_cents": 42000, "verdict": "通过"}),
    ("T02 预算不足", with_field(budget_cents=5000), {"venue": "V01", "total_cents": 8000, "remaining_cents": -3000, "verdict": "需修改"}),
    ("T03 容量不足", with_field(participants=200, budget_cents=200000), {"venue": None, "total_cents": 42000, "remaining_cents": 158000, "verdict": "需修改"}),
    ("T04 需要更大场地", with_field(participants=60), {"venue": "V02", "total_cents": 24000, "remaining_cents": 26000, "verdict": "通过"}),
    ("T05 目标缺失", with_field(purpose=""), {"venue": "V01", "total_cents": 8000, "remaining_cents": 42000, "verdict": "需补充"}),
    ("T06 自定义读书会", {
        "name": "社团读书交流会",
        "purpose": "围绕一本共同阅读的书交流观点，让每个小组展示一条阅读收获。",
        "participants": 45,
        "duration_minutes": 90,
        "budget_cents": 30000,
        "organizers": ["同学甲", "同学乙"],
    }, {"venue": "V02", "total_cents": 21000, "remaining_cents": 9000, "verdict": "通过"}),
]


def main():
    failures = 0
    out = []
    print("=" * 68)
    print("基础版 13.3 / 13.4 用例")
    print("=" * 68)
    for name, req, exp in CASES:
        got = run_pipeline(req)
        ok = all(got[k] == v for k, v in exp.items())
        if name.startswith("T06"):
            ok = ok and got["slots"] == [10, 23, 23, 24, 10] and got["owners"] == ["同学甲", "同学乙", "同学甲", "同学乙"]
        else:
            ok = ok and got["slots"] == [10, 33, 33, 34, 10]
        failures += 0 if ok else 1
        print(("\n[PASS] " if ok else "\n[FAIL] ") + name)
        print("  场地=%s 总费用=%d分 余额=%d分 结论=%s" % (got["venue"], got["total_cents"], got["remaining_cents"], got["verdict"]))
        print("  时间片=%s 负责人=%s" % (got["slots"], ",".join(got["owners"])))
        if got["issues"]:
            print("  程序问题：" + "；".join(got["issues"]))
        out.append({"case": name, "ok": ok, "result": {k: got[k] for k in ("venue", "total_cents", "remaining_cents", "slots", "verdict", "issues", "owners")}})

    print("\n" + "=" * 68)
    print("N01 反向检查")
    print("=" * 68)
    for label, bad in [("非JSON文本", "测试"), ("字段缺失", json.dumps({"name": "x"}, ensure_ascii=False)),
                       ("人数越界", json.dumps(with_field(participants=0), ensure_ascii=False)),
                       ("筹备人员重名", json.dumps(with_field(organizers=["李明", "李明"]), ensure_ascii=False))]:
        try:
            n01({"query": bad})
            print("[FAIL] %s 竟然通过" % label)
            failures += 1
        except ValueError as e:
            print("[PASS] %s -> %s" % (label, e))

    print("\n" + "=" * 68)
    print("E02 拓展版转换")
    print("=" * 68)
    good = {"status": 10, "name": "班级学习经验分享会",
            "purpose": "交流学习方法并分享时间管理经验，每组展示一个可实践的方法。",
            "participants": 30, "duration_minutes": 120, "budget_yuan": "500",
            "organizers_text": "李明,王芳,张伟,陈晨,刘洋,赵宁"}
    rj = json.loads(e02(good)["request_json"])
    ok = rj["budget_cents"] == 50000 and rj["participants"] == 30 and len(rj["organizers"]) == 6
    print(("[PASS] " if ok else "[FAIL] ") + "E02 标准输入 -> budget_cents=%d,organizers=%d" % (rj["budget_cents"], len(rj["organizers"])))
    failures += 0 if ok else 1

    for label, patch in [("status=101 未收齐", {"status": 101}),
                         ("预算带区间", {"budget_yuan": "500到800"}),
                         ("预算小数三位", {"budget_yuan": "500.555"}),
                         ("姓名重复", {"organizers_text": "李明,李明"}),
                         ("人数超范围", {"participants": 2000})]:
        args = dict(good)
        args.update(patch)
        try:
            e02(args)
            print("[FAIL] " + label + " 竟然通过")
            failures += 1
        except ValueError as e:
            print("[PASS] " + label + " -> " + str(e))

    with open(os.path.join(ROOT, "tests", "results.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)

    print("\n" + "-" * 68)
    print("失败项：" + str(failures))
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())