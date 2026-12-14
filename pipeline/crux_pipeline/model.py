"""比較クレームのデータモデル（Lean の Crux.Core.Types と対応させる）。"""

from __future__ import annotations

from dataclasses import dataclass, field
from fractions import Fraction


@dataclass(frozen=True)
class FactorKey:
    """係数の同一性。A と B の共有判定はこのキーの一致で行う。"""

    source_id: str
    version: str
    geography: str


@dataclass(frozen=True)
class Convention:
    """計上規約。違えば比較できない。"""

    gwp_horizon: int
    allocation: str
    biogenic: str


@dataclass(frozen=True)
class Factor:
    """対数正規分布で表した係数。幾何平均 gmean と幾何標準偏差 gsd（>= 1）。

    gmean は負でもよい（土壌への炭素貯留のように換算係数が負の項）。その場合は
    絶対値が対数正規に従うとみなし、区間の上下を入れ替える。
    """

    gmean: Fraction
    gsd: Fraction

    def __post_init__(self) -> None:
        if self.gsd < 1:
            raise ValueError("gsd must be >= 1")


@dataclass
class System:
    """機能単位と計上規約を持つ製品系。活動量は機能単位あたり（v0.1 は確定値）。"""

    fu: str
    cv: Convention
    uses: dict[FactorKey, Fraction] = field(default_factory=dict)
    holes: dict[str, Fraction] = field(default_factory=dict)


@dataclass
class Claim:
    """クレーム「A の排出は B より少ない」。機能単位と規約が違えば作れない。"""

    a: System
    b: System
    # 穴の係数の下限。指定がなければ 0（これ自体が明示仮定として依存一覧に載る）
    hole_lower: dict[str, Fraction] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if self.a.fu != self.b.fu:
            raise ValueError(f"functional unit mismatch: {self.a.fu!r} vs {self.b.fu!r}")
        if self.a.cv != self.b.cv:
            raise ValueError(f"convention mismatch: {self.a.cv} vs {self.b.cv}")

    def delta_uses(self) -> dict[FactorKey, Fraction]:
        """係数ごとの活動量差 x_A − x_B（原則3：差分を係数ごとにくくり出す）。"""
        keys = set(self.a.uses) | set(self.b.uses)
        return {
            k: self.a.uses.get(k, Fraction(0)) - self.b.uses.get(k, Fraction(0))
            for k in keys
        }

    def delta_holes(self) -> dict[str, Fraction]:
        """穴ごとの活動量差 x_A − x_B（原則4）。"""
        keys = set(self.a.holes) | set(self.b.holes)
        return {
            h: self.a.holes.get(h, Fraction(0)) - self.b.holes.get(h, Fraction(0))
            for h in keys
        }
