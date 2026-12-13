"""校园活动筹备助手 —— 离线主流程。

流程（对应手册 N00→N08）：
    需求单 → N01 需求校验 → N02 需求分析 → N03 资源计算 → N04 活动策划
           → N05 方案检查 → N06 可行性审核 → N07 结果汇总 → 报告

代码节点直接调用 nodes/ 下的程序；N02/N04/N06 由 roles.py 的离线替身按提示词规则产出。
运行：python main.py   （用例见 data/，生成的报告写入 outputs/）
"""

import json
import os

from node_loader import ROOT, load
import roles

N01 = load("n01_validate.py")
N03 = load("n03_resource.py")
N05 = load("n05_check.py")
N07 = load("n07_summary.py")
E02 = load("e02_convert.py")


def _tail(a1: dict) -> dict:
    an = roles.analysis(a1["analysis_input"])
    a3 = N03({
        "request_json": a1["request_json"],
        "analysis_raw": json.dumps(an, ensure_ascii=False),
    })
    plan = roles.planning(a3["planning_input"])
    a5 = N05({
        "context_json": a3["context_json"],
        "plan_raw": json.dumps(plan, ensure_ascii=False),
    })
    rv = roles.review(a5["review_input"])
    return N07({
        "context_json": a5["context_json"],
        "review_raw": json.dumps(rv, ensure_ascii=False),
    })


def run_workflow(req: dict) -> dict:
    """基础版：输入六字段需求单，输出报告、结论与程序核对结果。"""
    a1 = N01({"query": json.dumps(req, ensure_ascii=False)})
    a7 = _tail(a1)
    result = json.loads(a7["result_json"])
    checks = result["checks"]
    return {
        "report": a7["report"],
        "verdict": a7["verdict"],
        "result": result,
        "venue": checks["venue"]["id"] if checks["venue"] else None,
        "total_cents": checks["total_cost_cents"],
        "remaining_cents": checks["remaining_cents"],
        "slots": result["tools"]["time_slots"],
        "owners": [x["owner"] for x in result["plan"]["tasks"]],
        "issues": checks["issues"],
    }


def run_extended(args: dict) -> dict:
    """拓展版入口：E02 把提问器收集结果转成需求单，再接原流程。"""
    e = E02(args)
    a1 = N01({"query": e["request_json"]})
    a7 = _tail(a1)
    return {"request_json": e["request_json"], "verdict": a7["verdict"], "report": a7["report"]}


def _read_json(rel: str) -> dict:
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return json.load(f)


def main() -> int:
    cases = _read_json("data/cases.json")
    extended = _read_json("data/extended_cases.json")
    outdir = os.path.join(ROOT, "outputs")
    os.makedirs(outdir, exist_ok=True)

    summary, failures = [], 0

    print("=" * 70)
    print("基础版用例（手册 13.3 / 13.4）")
    print("=" * 70)
    for cid, case in cases.items():
        res = run_workflow(case["request"])
        exp = case["expect"]
        ok = all(res[k] == v for k, v in exp.items())
        failures += 0 if ok else 1
        with open(os.path.join(outdir, cid + ".md"), "w", encoding="utf-8") as f:
            f.write("# " + case["label"] + "\n\n")
            f.write(res["report"])
        summary.append({
            "id": cid, "label": case["label"], "ok": ok,
            "venue": res["venue"], "total_cents": res["total_cents"],
            "remaining_cents": res["remaining_cents"], "slots": res["slots"],
            "owners": res["owners"], "verdict": res["verdict"], "issues": res["issues"],
        })
        print(("[PASS] " if ok else "[FAIL] ") + case["label"])
        print("  场地=%s 总费用=%d分 余额=%d分 结论=%s" % (
            res["venue"], res["total_cents"], res["remaining_cents"], res["verdict"]))

    print("\n" + "=" * 70)
    print("拓展版 E02 转换用例")
    print("=" * 70)
    ext_summary = []
    for eid, case in extended.items():
        try:
            res = run_extended(case["args"])
            converted = json.loads(res["request_json"])
            ok = not case["expect_error"]
            if ok:
                ok = converted["budget_cents"] == case["expect_budget_cents"]
                ok = ok and len(converted["organizers"]) == case["expect_organizers"]
            ext_summary.append({"id": eid, "label": case["label"], "ok": ok,
                                "verdict": res["verdict"], "converted": converted})
            print(("[PASS] " if ok else "[FAIL] ") + case["label"])
        except ValueError as ex:
            ok = case["expect_error"]
            failures += 0 if ok else 1
            ext_summary.append({"id": eid, "label": case["label"], "ok": ok, "error": str(ex)})
            print(("[PASS] " if ok else "[FAIL] ") + case["label"] + " -> " + str(ex))

    with open(os.path.join(outdir, "summary.json"), "w", encoding="utf-8") as f:
        json.dump({"basic": summary, "extended": ext_summary}, f, ensure_ascii=False, indent=2)

    print("\n失败项：" + str(failures))
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())