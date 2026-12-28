#!/usr/bin/env python3
"""合成工单数据生成器（固定种子，纯虚构，不含任何真实业务数据）。

用法：python3 scripts/gen_seed.py
输出：02_input/data/tickets.json、02_starter/data/tickets.json、
      03_reference/data/tickets.json、04_verifier/hidden/tickets_ref.json
四份内容逐字节一致（同一随机种子 + 同一序列化参数）。
"""
import json
import os
import random

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SEED = 20261228
N = 64

STATUSEQ = ["open", "in_progress", "resolved", "closed"]
PRIORITY = ["p0", "p1", "p2"]
ASSIGNEES = ["客服一组", "客服二组", "运维值班", "售后支持", "交付中心"]
TAGS = ["账单", "登录", "导出", "报表", "权限", "网络", "硬件", "安装"]
SOURCES = ["web-form", "call-center", "email-in", "api-import"]
VERBS = ["无法打开", "显示异常", "加载缓慢", "提交失败", "重复提示", "数据缺失", "无法保存", "跳转错误"]
OBJECTS = ["工单列表页", "详情抽屉", "导出按钮", "统计卡片", "筛选条件", "附件预览", "搜索框", "分页控件"]


def build():
    rnd = random.Random(SEED)
    rows = []
    for i in range(N):
        idx = 1001 + i
        n_notes = rnd.choice([1, 1, 2, 2, 3])
        n_att = rnd.choice([0, 1, 2, 3])
        notes = []
        for k in range(n_notes):
            notes.append({
                "author": rnd.choice(ASSIGNEES),
                "at": "2026-11-%02dT%02d:%02d:00Z" % (rnd.randint(1, 28), rnd.randint(8, 20), rnd.randint(0, 59)),
                "text": "内部跟进口径：%s%s，已按第 %d 轮回访确认现象。" % (rnd.choice(VERBS), rnd.choice(OBJECTS), k + 1),
            })
        atts = []
        for k in range(n_att):
            atts.append("附件-%d-%d.%s" % (idx, k + 1, rnd.choice(["png", "log", "csv", "pdf"])))
        rows.append({
            "id": "T-%d" % idx,
            "title": "%s%s（合成样例 %d）" % (rnd.choice(VERBS), rnd.choice(OBJECTS), i + 1),
            "status": STATUSEQ[i % 4],
            "priority": rnd.choice(PRIORITY),
            "assignee": rnd.choice(ASSIGNEES),
            "tags": sorted(rnd.sample(TAGS, rnd.choice([1, 2, 2, 3]))),
            "summary": "客户反馈：%s%s，期望在端上稳定复现并给出结论。" % (rnd.choice(VERBS), rnd.choice(OBJECTS)),
            "notes": notes,
            "attachments": atts,
            "audit": {
                "created_by": rnd.choice(ASSIGNEES),
                "updated_at": "2026-11-%02dT%02d:%02d:00Z" % (rnd.randint(1, 28), rnd.randint(8, 20), rnd.randint(0, 59)),
                "source": rnd.choice(SOURCES),
                "flags": sorted(rnd.sample(["全量脱敏", "合成数据", "可复现", "无凭证"], 2)),
            },
        })
    return {"schema_version": "1.0", "unit": "synthetic-ticket", "rows": rows}


def main():
    data = build()
    text = json.dumps(data, ensure_ascii=False, indent=1, sort_keys=True) + "\n"
    targets = [
        "02_input/data/tickets.json",
        "02_starter/data/tickets.json",
        "03_reference/data/tickets.json",
        "04_verifier/hidden/tickets_ref.json",
    ]
    for rel in targets:
        p = os.path.join(ROOT, rel)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w", encoding="utf-8") as fh:
            fh.write(text)
    print("gen_seed: wrote %d rows x %d files, %d bytes each" % (len(data["rows"]), len(targets), len(text.encode("utf-8"))))


if __name__ == "__main__":
    main()
