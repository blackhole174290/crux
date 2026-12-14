"""Agribalyse 3.2 Core 全体から、行列計算に要る表だけを書き出す。

- procs：各プロセスの参照出力（フロー・量・単位・入出力の向き）
- units：単位と換算係数
- tech ：製品・廃棄物フローの入出力（技術行列用）
- bio  ：EF 3.1 Climate change に換算係数があるフローの入出力（排出用）
- flows：フロー名と種別
"""

import argparse
import subprocess
from pathlib import Path

HERE = Path(__file__).parent
CLIMATE = 356360

Q = {
    "procs": """SELECT P.ID, P.NAME, E.F_FLOW AS RFID, E.RESULTING_AMOUNT_VALUE AS RAMT, E.F_UNIT AS RUNIT,
 E.IS_INPUT AS RINP FROM TBL_PROCESSES P JOIN TBL_EXCHANGES E ON E.ID=P.F_QUANTITATIVE_REFERENCE""",
    "units": "SELECT ID, NAME, CONVERSION_FACTOR AS CF, F_UNIT_GROUP AS UG FROM TBL_UNITS",
    "flows": "SELECT ID, NAME, FLOW_TYPE AS FTYPE FROM TBL_FLOWS",
    "tech": """SELECT E.ID AS EID, E.F_OWNER AS OWNER, E.F_FLOW AS FID, E.IS_INPUT AS INP,
 E.RESULTING_AMOUNT_VALUE AS AMT, E.F_UNIT AS UNIT, E.AVOIDED_PRODUCT AS AVOIDED, E.F_DEFAULT_PROVIDER AS DEFPROV
 FROM TBL_EXCHANGES E JOIN TBL_FLOWS F ON E.F_FLOW=F.ID WHERE F.FLOW_TYPE <> 'ELEMENTARY_FLOW'""",
    "bio": f"""SELECT E.ID AS EID, E.F_OWNER AS OWNER, E.F_FLOW AS FID, E.IS_INPUT AS INP,
 E.RESULTING_AMOUNT_VALUE AS AMT, E.F_UNIT AS UNIT, E.DISTRIBUTION_TYPE AS DT,
 E.PARAMETER1_VALUE AS P1, E.PARAMETER2_VALUE AS P2, E.PARAMETER3_VALUE AS P3
 FROM TBL_EXCHANGES E WHERE E.F_FLOW IN
 (SELECT F_FLOW FROM TBL_IMPACT_FACTORS WHERE F_IMPACT_CATEGORY={CLIMATE})""",
    "cf": f"""SELECT I.F_FLOW AS FID, I.VALUE, I.F_UNIT AS UNIT FROM TBL_IMPACT_FACTORS I
 WHERE I.F_IMPACT_CATEGORY={CLIMATE}""",
}

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--db", required=True, help="zolca を展開した Derby データベースのディレクトリ")
    ap.add_argument("--jars", required=True, help="derby・derbyshared・derbytools 10.17.1.0 の jar があるディレクトリ")
    ap.add_argument("--out", required=True, help="書き出し先（リポジトリの外に置く）")
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    cp = ":".join(str(Path(a.jars) / f"{n}-10.17.1.0.jar") for n in ("derby", "derbyshared", "derbytools"))
    qfile = out / "queries.sql"
    qfile.write_text("".join(f"### {k}\n{v}\n" for k, v in Q.items()))
    subprocess.run(["java", "-Xmx3g", "-cp", cp, str(HERE / "M.java"), a.db, str(qfile), str(out)], check=True)
