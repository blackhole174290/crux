"""小麦（有機 vs 慣行）の比較データを Crux の比較実装で判定する。"""

import argparse
import json
import sys
from fractions import Fraction
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from crux_pipeline.baseline import check, hole_budget  # noqa: E402
from crux_pipeline.kstar import critical_k, failure_bound, rational_bounds  # noqa: E402
from crux_pipeline.model import Claim, Convention, Factor, FactorKey, System  # noqa: E402

ap = argparse.ArgumentParser(description=__doc__)
ap.add_argument("claim", help="solve.py が書き出した比較データ（JSON）")
D = json.load(open(ap.parse_args().claim))
CV = Convention(100, "agribalyse-default", "zeroZero")
FU = "1 kg soft wheat grain, animal feed, at farm gate"
fr = lambda x: Fraction(x).limit_denominator(10**12)  # noqa: E731

KEYS = {k: FactorKey(f"agb32core:{k}", "3.2-core", "FR") for k in D["factors"]}
FACTORS = {KEYS[k]: Factor(fr(v["q"]), fr(v["gsd"])) for k, v in D["factors"].items()}


def system(uses, holes):
    return System(FU, CV, {KEYS[k]: fr(x) for k, x in uses.items()}, {h: fr(x) for h, x in holes.items()})


ORG = system(D["uses_a"], D["holes_a"])
CONV = system(D["uses_b"], D["holes_b"])
NAMES = {h: v[0] for h, v in D["hole_names"].items()}
UNITS = {h: v[1] for h, v in D["hole_names"].items()}


def point(sys_):
    return sum(float(FACTORS[k].gmean * x) for k, x in sys_.uses.items())


def report(title, a, b):
    claim = Claim(a, b)
    print(f"\n=== {title} ===")
    for k in (0.0, 2.0):
        bo = rational_bounds(FACTORS, k, outward=True)
        r = check(claim, bo)
        hb = hole_budget(claim, bo)
        status = "成立" if r.holds else ("穴のため証明不能" if r.threatening_holes else "不成立")
        print(f"k={k}: {status}  相殺={len(r.cancelled)} 使用境界={len(r.used_bounds)} "
              f"脅かす穴={len(r.threatening_holes)}  余裕(穴を0とおく)={float(hb.margin):+.4f} kgCO2e/kg")
        if k == 2.0 and r.used_bounds:
            print(f"   非成立確率の上界（条件付き、k=2）: {failure_bound(len(r.used_bounds), 2.0):.2f}")
    bo = rational_bounds(FACTORS, 0.0, outward=True)
    hb = hole_budget(claim, bo)
    if hb.margin > 0 and hb.delta:
        print("  脅かす穴（A が多く使う量の大きい順、その穴だけで反転する係数）:")
        for h, d in sorted(hb.delta.items(), key=lambda kv: -float(kv[1]))[:12]:
            print(f"   {NAMES[h][:70]:70s} Δx={float(d):.4g} {UNITS[h]}/kg → 係数 < {float(hb.threshold[h]):.4g} kgCO2e/{UNITS[h]}")
    # 範囲内（穴を0とおいた）部分の頑健さ
    no_holes = Claim(System(FU, CV, a.uses, {}), System(FU, CV, b.uses, {}))
    ks = critical_k(no_holes, FACTORS)
    print(f"  範囲内だけの Critical k*: ({ks.k_lo:.3f}, {ks.k_hi}]  {ks.note}")


print(f"範囲内の点推定: 有機 {point(ORG):.4f} / 慣行 {point(CONV):.4f} kgCO2e/kg")
print(f"係数 {len(FACTORS)}、共有（相殺候補） {len(set(ORG.uses) & set(CONV.uses))}、三角分布（区間扱い外） {len(D['triangles'])}")
report("主張1：有機 < 慣行", ORG, CONV)
report("主張2：慣行 < 有機", CONV, ORG)
