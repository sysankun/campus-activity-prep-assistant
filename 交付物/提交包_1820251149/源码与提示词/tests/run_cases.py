"""离线断言自测：核对代码节点与手册 13.3/13.4 预期一致。

真实平台证据（模型调用详情、画布与导出文件）不在本脚本覆盖范围内。
运行：python tests/run_cases.py
"""

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from node_loader import ROOT, load
import main

n01 = load("n01_validate.py")

BASE = {
    "name": "班级学习经验分享会",
    "purpose": "让同学交流学习方法，分享有效的时间管理经验，每个小组展示一个可实践的方法。",
    "participants": 30,
    "duration_minutes": 120,
    "budget_cents": 50000,
    "organizers": ["李明", "王芳", "张伟", "陈晨", "刘洋", "赵宁"],
}


def check_basic():
    with open(os.path.join(ROOT, "data", "cases.json"), encoding="utf-8") as f:
        cases = json.load(f)
    results, failures = [], 0
    for cid, case in cases.items():
        res = main.run_workflow(case["request"])
        exp = case["expect"]
        ok = all(res[k] == v for k, v in exp.items())
        failures += 0 if ok else 1
        results.append({"id": cid, "label": case["label"], "ok": ok,
                        "venue": res["venue"], "total_cents": res["total_cents"],
                        "remaining_cents": res["remaining_cents"], "slots": res["slots"],
                        "owners": res["owners"], "verdict": res["verdict"],
                        "issues": res["issues"]})
        print(("[PASS] " if ok else "[FAIL] ") + case["label"])
        print("  场地=%s 总费用=%d分 余额=%d分 结论=%s 时间片=%s" % (
            res["venue"], res["total_cents"], res["remaining_cents"], res["verdict"], res["slots"]))
    return results, failures


def check_n01_reverse():
    failures = 0
    bad_cases = [
        ("非JSON文本", "测试"),
        ("字段缺失", json.dumps({"name": "x"}, ensure_ascii=False)),
        ("人数越界", json.dumps(dict(BASE, participants=0), ensure_ascii=False)),
        ("筹备人员重名", json.dumps(dict(BASE, organizers=["李明", "李明"]), ensure_ascii=False)),
    ]
    for label, bad in bad_cases:
        try:
            n01({"query": bad})
            print("[FAIL] " + label + " 竟然通过")
            failures += 1
        except ValueError as e:
            print("[PASS] " + label + " -> " + str(e))
    return failures


def main_run():
    print("=" * 68)
    print("基础版断言")
    print("=" * 68)
    results, f1 = check_basic()
    print("\n" + "=" * 68)
    print("N01 反向检查")
    print("=" * 68)
    f2 = check_n01_reverse()
    failures = f1 + f2
    with open(os.path.join(ROOT, "tests", "results.json"), "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    print("\n失败项：" + str(failures))
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main_run())