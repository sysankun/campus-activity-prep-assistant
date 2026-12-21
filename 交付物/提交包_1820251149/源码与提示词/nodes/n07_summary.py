def main(args: dict) -> dict:
    import json

    raw = args.get("review_raw")
    if not isinstance(raw, str):
        raise ValueError("review_raw必须引用审核模型的raw_output")
    text = raw.strip()
    if text.startswith("```"):
        lines = text.splitlines()
        if len(lines) < 3 or lines[0].strip() not in ("```", "```json") or lines[-1].strip() != "```":
            raise ValueError("审核输出代码围栏不完整")
        text = "\n".join(lines[1:-1])
    try:
        review = json.loads(text)
    except ValueError:
        raise ValueError("审核没有返回合法JSON")
    if not isinstance(review, dict) or set(review) != {"verdict", "notes"}:
        raise ValueError("Review必须且只能含verdict和notes")
    if review["verdict"] not in ["通过", "需修改", "需补充"]:
        raise ValueError("审核结论只能是通过、需修改、需补充")
    if not isinstance(review["notes"], list) or not 1 <= len(review["notes"]) <= 4:
        raise ValueError("审核说明必须为1到4项")
    for note in review["notes"]:
        if not isinstance(note, str) or not 1 <= len(note) <= 150:
            raise ValueError("审核说明必须为1到150字")

    c = json.loads(args["context_json"])
    r, a, p, checks = c["request"], c["analysis"], c["plan"], c["checks"]
    missing = []
    for item in a["missing_info"] + checks["required_missing_info"]:
        if item not in missing:
            missing.append(item)
    if checks["issues"]:
        verdict = "需修改"
    elif missing:
        verdict = "需补充"
    else:
        verdict = review["verdict"]
    notice = "场地、价格与规则均为虚构教学数据；通过仅表示当前教学约束检查通过，不代表真实预约、采购或学校审批完成。"
    c["review"], c["missing_info"], c["verdict"], c["notice"] = review, missing, verdict, notice
    c["role_outputs"] = [
        {"agent": "analysis", "output": a},
        {"agent": "planning", "output": p},
        {"agent": "review", "output": review}
    ]

    def cell(value):
        return str(value).replace("|", "／").replace("\r", " ").replace("\n", " ")

    def money(cents):
        sign = "-" if cents < 0 else ""
        cents = abs(cents)
        return sign + str(cents // 100) + "." + str(cents % 100).zfill(2)

    venue = checks["venue"]
    venue_text = venue["id"] + " " + venue["name"] if venue else "无有效场地，方案不可通过"
    lines = [
        "# " + cell(r["name"]),
        "", "**最终结论：" + verdict + "**",
        "", "## 需求摘要", cell(a["summary"]),
        "活动类型：" + cell(a["activity_type"]),
        "", "## 场地与预算", "场地：" + venue_text,
        "预算：" + money(r["budget_cents"]) + " 元",
        "固定清单总费用：" + money(checks["total_cost_cents"]) + " 元",
        "预算余额：" + money(checks["remaining_cents"]) + " 元",
        "", "| 物资 | 数量 | 单价（元） | 小计（元） |", "|---|---:|---:|---:|"
    ]
    for row in checks["material_bill"]:
        lines.append("| " + row["name"] + " | " + str(row["quantity"]) + row["unit"] + " | " + money(row["unit_price_cents"]) + " | " + money(row["subtotal_cents"]) + " |")
    if venue:
        lines.append("")
        lines.append("场地费用：" + money(venue["fee_cents"]) + " 元")
    else:
        lines.append("")
        lines.append("注意：没有有效场地时，总费用只是必需物资小计，不表示活动可举办。")
    lines += ["", "## 活动流程", "| 环节 | 分钟 |", "|---|---:|"]
    for row in p["agenda"]:
        lines.append("| " + cell(row["title"]) + " | " + str(row["minutes"]) + " |")
    lines.append("")
    lines.append("合计：" + str(checks["agenda_minutes"]) + " 分钟")
    lines += ["", "## 筹备分工", "| 任务 | 负责人 | 交付物 |", "|---|---|---|"]
    for row in p["tasks"]:
        lines.append("| " + cell(row["title"]) + " | " + cell(row["owner"]) + " | " + cell(row["deliverable"]) + " |")
    lines += ["", "## 策划说明"] + ["- " + cell(x) for x in p["notes"]]
    lines += ["", "## 程序检查"] + (["- " + cell(x) for x in checks["issues"]] or ["- 未发现程序规则问题"])
    lines += ["", "## 待补充信息"] + (["- " + cell(x) for x in missing] or ["- 无"])
    lines += ["", "## 模型审核", "模型意见：" + review["verdict"]] + ["- " + cell(x) for x in review["notes"]]
    lines += ["", "## 使用说明", notice]
    rendered = []
    for line in lines:
        rendered.append(line)
        if line.startswith("#"):
            rendered.append("")
    return {
        "report": "\n".join(rendered),
        "result_json": json.dumps(c, ensure_ascii=False),
        "verdict": verdict
    }