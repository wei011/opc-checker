# -*- coding: utf-8 -*-
"""判定引擎：一门生意的岗位清单 × AIOE 暴露度 → 一人公司可行性。

诚实声明（和 README 一致）：
- AIOE 量的是「岗位工作内容与大模型能力的重合度」，不是「AI 明天就把这活干了」。
  我们用它回答的问题是：**这摊活里，有多大比例能被 AI 接走大头？**
- 折算系数（暴露度 → 残余人时比例）是本项目的建模假设，参数全部明示，
  你可以在下面改成自己的版本重跑。
"""
import gzip
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data", "occupations.json.gz")

# 暴露度百分位 → (角色定位, 残余人时比例, 说明)
# 残余比例含义：AI 接管后，这个岗位还需要人花原工时的百分之多少。
TIERS = [
    (80, "AI 主力", 0.15, "AI 干活，你只做审核和拍板"),
    (60, "AI 副驾", 0.40, "AI 出初稿 / 打下手，人负责关键环节"),
    (40, "AI 辅助", 0.70, "AI 提效但替不了手，大头还是人干"),
    (0,  "真人必须干", 1.00, "身体 / 现场 / 人际的活，AI 接不走"),
]

FOUNDER_HOURS = 50  # 一个创始人一周可持续投入的工时（可用 --hours 覆盖）

_CACHE = {}


def _load():
    if "occ" not in _CACHE:
        with gzip.open(DATA, "rt", encoding="utf-8") as f:
            d = json.load(f)
        _CACHE["occ"] = {o["soc"]: o for o in d["occupations"]}
        _CACHE["meta"] = d["meta"]
    return _CACHE["occ"], _CACHE["meta"]


def tier_of(exposure_pct):
    for floor, name, residual, note in TIERS:
        if exposure_pct >= floor:
            return name, residual, note
    return TIERS[-1][1:]


def check(blueprint, founder_hours=FOUNDER_HOURS, scale=1.0):
    """核心判定。返回 dict，CLI 和 Web 共用。"""
    occ, meta = _load()
    roles = []
    total = residual_total = 0.0
    for spec in blueprint["roles"]:
        name, soc, hours = spec[0], spec[1], spec[2]
        onsite = len(spec) > 3 and spec[3]
        o = occ.get(soc)
        if o is None:
            raise KeyError(f"SOC {soc} 不在 AIOE 数据集中")
        hours = hours * scale
        exp = o["exposure_pct"]
        if onsite:
            # 现场岗：必须本人到场/出镜，语言暴露度再高也接不走
            tier, residual_ratio, note = "真人必须干", 1.0, "必须本人到场 / 出镜，AI 替不了"
        else:
            tier, residual_ratio, note = tier_of(exp)
        residual = hours * residual_ratio
        total += hours
        residual_total += residual
        roles.append({
            "role": name, "soc": soc,
            "occupation_en": o["en"], "occupation_zh": o.get("zh") or o["en"],
            "exposure_pct": exp, "tier": tier, "note": note, "onsite": onsite,
            "hours": round(hours, 1),
            "residual_hours": round(residual, 1),
            "ai_hours": round(hours - residual, 1),
        })

    leverage = total / residual_total if residual_total else float("inf")
    load_ratio = residual_total / founder_hours

    if load_ratio <= 0.8:
        verdict, emoji = "能开：一个人 + AI 扛得住", "✅"
    elif load_ratio <= 1.2:
        verdict, emoji = "勉强：能开，但你会活得像整个部门", "⚠️"
    else:
        verdict, emoji = "别硬来：这不是一人公司，是一人监狱", "❌"

    return {
        "business": blueprint["name"],
        "key": blueprint["key"],
        "desc": blueprint["desc"],
        "roles": sorted(roles, key=lambda r: -r["exposure_pct"]),
        "total_hours": round(total, 1),
        "residual_hours": round(residual_total, 1),
        "founder_hours": founder_hours,
        "load_ratio": round(load_ratio, 2),
        "leverage": round(leverage, 1),
        "headcount_equivalent": round(total / 40, 1),  # 换算成全职人头
        "verdict": verdict,
        "verdict_emoji": emoji,
        "data_source": meta["dataset"],
    }
