"""Crux の Python 側。

Lean 版と同じ比較を `fractions` で計算する比較実装（baseline）、
Critical k* の探索（kstar）、Z3 による比較実装（z3_check）を持つ。
技術ゲート（設計書 §8）での比較相手と、符号一致の回帰テストを兼ねる。
"""
