#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""一人公司验证器 CLI。

用法：
    python3 run.py 跨境电商          # 输入你的生意（关键词模糊匹配）
    python3 run.py --list            # 看支持的业务类型
    python3 run.py saas --hours 40   # 你一周只想干 40 小时
    python3 run.py 奶茶店 --json     # 机器可读输出
"""
import argparse
import json
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from src.blueprints import BLUEPRINTS, find
from src.engine import check, FOUNDER_HOURS


def bar(pct, width=20):
    n = round(pct / 100 * width)
    return "█" * n + "░" * (width - n)


def show(result):
    r = result
    print(f"\n{'='*66}")
    print(f"  🏢 {r['business']} —— {r['desc']}")
    print(f"{'='*66}\n")
    print(f"  这门生意的正常配置：{r['headcount_equivalent']} 个全职人头 / 每周 {r['total_hours']:.0f} 小时\n")
    print(f"  {'岗位':<14}{'AI 暴露度':<12}{'定位':<10}{'周工时':>6}{'AI接管后剩':>9}")
    print(f"  {'-'*58}")
    for role in r["roles"]:
        print(f"  {role['role']:<14}{role['exposure_pct']:>5.1f} {bar(role['exposure_pct'], 10)}  "
              f"{role['tier']:<9}{role['hours']:>5.0f}h{role['residual_hours']:>8.1f}h")
    print(f"  {'-'*58}")
    print(f"  {'合计':<14}{'':<12}{'':<10}{r['total_hours']:>5.0f}h{r['residual_hours']:>8.1f}h\n")
    print(f"  ⚡ AI 杠杆：{r['leverage']} 倍"
          f"（{r['total_hours']:.0f} 小时的活压缩到 {r['residual_hours']:.0f} 小时）")
    print(f"  🧑 你的可用工时：{r['founder_hours']}h / 周   → 负载率 {r['load_ratio']:.0%}\n")
    print(f"  {r['verdict_emoji']} 判定：{r['verdict']}\n")
    must_do = [x for x in r["roles"] if x["tier"] == "真人必须干"]
    if must_do:
        print("  🤚 AI 接不走、只能你自己上的活：")
        for x in must_do:
            print(f"     - {x['role']}（{x['hours']:.0f}h/周）")
        print()
    print(f"  数据：{r['data_source']}")
    print(f"  暴露度=岗位内容与大模型能力的重合度，不是失业判决书；折算系数见 src/engine.py\n")


def main():
    ap = argparse.ArgumentParser(description="一人公司验证器：你那个点子，一个人 + AI 到底扛不扛得住")
    ap.add_argument("query", nargs="*", help="你的生意，如：跨境电商 / saas / 奶茶店")
    ap.add_argument("--list", action="store_true", help="列出全部业务类型")
    ap.add_argument("--hours", type=float, default=FOUNDER_HOURS, help="你每周可投入的工时（默认 50）")
    ap.add_argument("--scale", type=float, default=1.0, help="业务量缩放（0.5=小打小闹，2=上量）")
    ap.add_argument("--json", action="store_true", help="输出 JSON")
    args = ap.parse_args()

    if args.list or not args.query:
        print("\n支持的业务类型（也可以直接输入关键词模糊匹配）：\n")
        for bp in BLUEPRINTS:
            print(f"  {bp['key']:<14} {bp['name']:<18} {bp['desc']}")
        print("\n用法示例：python3 run.py 跨境电商\n")
        return

    query = " ".join(args.query)
    hits = find(query)
    if not hits:
        sys.exit(f"没匹配到业务类型：{query}\n运行 python3 run.py --list 查看支持的类型")
    if len(hits) > 1 and not args.json:
        print(f"\n匹配到 {len(hits)} 种业务，全部给你算一遍：")

    results = [check(bp, founder_hours=args.hours, scale=args.scale) for bp in hits]
    if args.json:
        print(json.dumps(results if len(results) > 1 else results[0],
                         ensure_ascii=False, indent=2))
    else:
        for r in results:
            show(r)


if __name__ == "__main__":
    main()
