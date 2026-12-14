"""Core 内のサプライチェーンを Brightway（bw2calc）で解き、Crux の比較データを作る。

- 技術行列：Core 内に供給元があるつながりだけ。供給元がない投入は「穴」として集計する。
- 係数キー：(プロセス, 排出の入出力ID)。値＝排出量（プロセス1回分）× EF 3.1 Climate change の係数。
- 活動量：出荷 1 kg を作るときのスケーリング量（bw2calc の supply_array）。
"""

import csv
import json
import sys
from collections import defaultdict
from pathlib import Path

import bw2calc as bc
import bw_processing as bwp
import numpy as np

import argparse

ap = argparse.ArgumentParser(description=__doc__)
ap.add_argument("--graph", required=True, help="export_graph.py の書き出し先")
ap.add_argument("--out", required=True, help="比較データ（JSON）の書き出し先（リポジトリの外に置く）")
ap.add_argument("--a", type=int, default=6780716, help="主張の A 側のプロセスID（既定：有機小麦・飼料用）")
ap.add_argument("--b", type=int, default=6780184, help="主張の B 側のプロセスID（既定：慣行小麦・全国平均・飼料用）")
ARGS = ap.parse_args()
G, OUT = Path(ARGS.graph), Path(ARGS.out)
OUT.mkdir(parents=True, exist_ok=True)
ORG, CONV = ARGS.a, ARGS.b


def tsv(name):
    return csv.DictReader(open(G / f"{name}.tsv"), delimiter="\t")


units = {int(r["ID"]): (float(r["CF"]), r["UG"], r["NAME"]) for r in tsv("units")}
flows = {int(r["ID"]): (r["NAME"], r["FTYPE"]) for r in tsv("flows")}
cf = {int(r["FID"]): float(r["VALUE"]) for r in tsv("cf")}
procs = {}
for r in tsv("procs"):
    procs[int(r["ID"])] = dict(name=r["NAME"], rfid=int(r["RFID"]), ramt=float(r["RAMT"]),
                               runit=int(r["RUNIT"]), rinp=r["RINP"] == "1")
providers = defaultdict(list)
for pid, p in procs.items():
    providers[p["rfid"]].append(pid)

log = defaultdict(int)


def to_unit(amt, frm, to):
    if frm == to:
        return amt
    cf1, ug1, _ = units[frm]
    cf2, ug2, _ = units[to]
    if ug1 != ug2:
        raise ValueError
    return amt * cf1 / cf2


tech_by_owner = defaultdict(list)
for r in tsv("tech"):
    tech_by_owner[int(r["OWNER"])].append(r)
bio_by_owner = defaultdict(list)
for r in tsv("bio"):
    bio_by_owner[int(r["OWNER"])].append(r)

# 比較対象から辿れるプロセスだけを集める
seen, stack = set(), [CONV, ORG]
edges = []  # (provider, consumer, amount in provider's ref unit, sign)
holes = defaultdict(list)  # owner -> [(fid, amt, unit)]
while stack:
    p = stack.pop()
    if p in seen:
        continue
    seen.add(p)
    P = procs[p]
    for e in tech_by_owner[p]:
        fid, inp, amt = int(e["FID"]), e["INP"] == "1", float(e["AMT"])
        if fid == P["rfid"] and inp == P["rinp"] and e["EID"] and False:
            continue
        if fid == P["rfid"] and inp == P["rinp"]:
            continue  # 参照出力そのもの
        avoided = e["AVOIDED"] in ("1", "true")
        cands = providers.get(fid, [])
        defp = int(e["DEFPROV"]) if e["DEFPROV"] and e["DEFPROV"] != "0" else None
        q = defp if defp in cands else (cands[0] if len(cands) == 1 else None)
        if len(cands) > 1 and q is None:
            log["ambiguous_provider"] += 1
            q = cands[0]
        if q is None:
            holes[p].append((fid, amt if inp else -amt, int(e["UNIT"])))
            log["hole_exchanges"] += 1
            continue
        try:
            a = to_unit(amt, int(e["UNIT"]), procs[q]["runit"])
        except ValueError:
            log["unit_group_mismatch"] += 1
            holes[p].append((fid, amt if inp else -amt, int(e["UNIT"])))
            continue
        # 製品：投入は消費（負）。廃棄物：出力は処理の需要（負）。回避製品：出力だが消費の逆（正）
        is_waste = flows[fid][1] == "WASTE_FLOW"
        if avoided:
            sign = +1
            log["avoided"] += 1
        elif is_waste:
            sign = -1 if not inp else +1
        else:
            sign = -1 if inp else +1
            if not inp:
                log["coproduct_output"] += 1
        edges.append((q, p, a, sign))
        stack.append(q)

idx = {p: i for i, p in enumerate(sorted(seen))}
rows, cols, vals = [], [], []
for p in seen:
    rows.append(idx[p]); cols.append(idx[p]); vals.append(procs[p]["ramt"])
for q, p, a, sign in edges:
    rows.append(idx[q]); cols.append(idx[p]); vals.append(sign * a)
n = len(idx)
print(f"processes reachable: {n}, edges: {len(edges)}, log: {dict(log)}")

dp = bwp.create_datapackage()
dp.add_persistent_vector(matrix="technosphere_matrix", name="tech",
                         indices_array=np.array(list(zip(rows, cols)), dtype=bwp.INDICES_DTYPE),
                         data_array=np.array(vals, dtype=float), flip_array=np.zeros(len(vals), dtype=bool))
# 需要と供給の計算に要るので、ダミーの生物圏（1行）を置く
dp.add_persistent_vector(matrix="biosphere_matrix", name="bio",
                         indices_array=np.array([(10**9, 0)], dtype=bwp.INDICES_DTYPE),
                         data_array=np.array([0.0]))


def supply_for(pid):
    # 需要：出荷 1 kg（参照単位へ換算）
    P = procs[pid]
    kg_unit = next(u for u, (c, ug, nm) in units.items() if nm == "kg" and ug == units[P["runit"]][1])
    demand_amt = to_unit(1.0, kg_unit, P["runit"])
    lca = bc.LCA({idx[pid]: demand_amt}, data_objs=[dp])
    lca.lci()
    s = lca.supply_array
    return {p: float(s[lca.dicts.activity[idx[p]]]) for p in seen}


s_conv, s_org = supply_for(CONV), supply_for(ORG)

# 係数キーと活動量
factors, uses = {}, {"a": {}, "b": {}}
triangles, elem_inputs = 0, 0
for p in seen:
    for e in bio_by_owner[p]:
        c = cf.get(int(e["FID"]), 0.0)
        if c == 0.0:
            continue
        sign = 1.0
        if e["INP"] == "1":
            elem_inputs += 1
            sign = -1.0
        key = f"{p}:{e['EID']}"
        gsd = float(e["P2"]) if e["DT"] == "1" and e["P2"] else 1.0
        triangles += e["DT"] == "3"
        factors[key] = {"q": sign * float(e["AMT"]) * c, "gsd": gsd, "process": procs[p]["name"],
                        "flow": flows[int(e["FID"])][0], "dt": e["DT"]}
        for tag, s in (("a", s_org), ("b", s_conv)):
            if abs(s[p]) > 1e-15:
                uses[tag][key] = s[p]

# 穴の活動量（出荷 1 kg あたり、フローごとに単位をそろえる）
def hole_totals(s):
    tot, unit_of = defaultdict(float), {}
    for p, lst in holes.items():
        for fid, amt, u in lst:
            if abs(s.get(p, 0.0)) < 1e-15:
                continue
            base = unit_of.setdefault(fid, u)
            try:
                a = to_unit(amt, u, base)
            except ValueError:
                log["hole_unit_mismatch"] += 1
                continue
            tot[str(fid)] += s[p] * a
    return dict(tot), {str(f): [flows[f][0], units[u][2]] for f, u in unit_of.items()}

h_org, n1 = hole_totals(s_org)
h_conv, n2 = hole_totals(s_conv)
data = {"claim": "organic vs conventional soft wheat grain, animal feed, at farm gate, per 1 kg",
        "method": "EF 3.1 Method (adapted) / Climate change", "scope": "Agribalyse 3.2 Core, full Core supply chain via bw2calc",
        "factors": factors, "uses_a": uses["a"], "uses_b": uses["b"], "holes_a": h_org, "holes_b": h_conv,
        "hole_names": {**n1, **n2}, "triangles": [k for k, v in factors.items() if v["dt"] == "3"]}
(OUT / "wheat_claim.json").write_text(json.dumps(data, ensure_ascii=False))
pt = lambda u: sum(factors[k]["q"] * x for k, x in u.items())  # noqa: E731
shared = set(uses["a"]) & set(uses["b"])
print(f"factors={len(factors)} shared={len(shared)} triangles={triangles} elementary inputs with CF={elem_inputs}")
print(f"holes: organic {len(h_org)} flows, conventional {len(h_conv)} flows; log={dict(log)}")
print(f"point estimate (Core supply chain): organic={pt(uses['a']):.4f} conventional={pt(uses['b']):.4f} kgCO2e/kg")
