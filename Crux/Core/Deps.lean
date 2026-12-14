import Lean

/-!
# Crux.Core.Deps

証明が実際に使った仮定を列挙する（設計書 §5「使用仮定の抽出」）。

* `#deps 定理名`：定理の型にある仮定（命題の束縛）のうち、証明項が参照しているものと
  参照していないものを表示する。
* `crux_min tac`：仮定を1つずつ外して `tac` が通るかを試し、不要な仮定を外してから
  `tac` で閉じる。貪欲法なので、得られるのは極小（どれも外せない）な集合で、最小とは限らない。

`#deps` が見るのは「証明項が参照した仮定」で、「証明に必要だった仮定」ではない。
タクティクが不要な仮定まで参照することがあるので、必要な仮定だけを残したいときは
`crux_min` で証明する。
-/

open Lean Meta Elab Command Tactic

namespace Crux.Deps

/-- 定理 `n` の命題の仮定を、証明項が参照するもの・しないものに分ける。 -/
def usedHyps (n : Name) : MetaM (Array Name × Array Name) := do
  let info ← getConstInfo n
  let some v := info.value? (allowOpaque := true)
    | throwError "{n} は値（証明）を持たない"
  forallTelescope info.type fun xs _ => do
    let body := v.beta xs
    let mut used := #[]
    let mut unused := #[]
    for x in xs do
      let decl ← x.fvarId!.getDecl
      if ← isProp decl.type then
        if body.containsFVar x.fvarId! then
          used := used.push decl.userName
        else
          unused := unused.push decl.userName
    return (used, unused)

/-- `#deps n`：定理 `n` の証明が参照する仮定と、参照しない仮定を表示する。 -/
elab "#deps " id:ident : command => do
  let n ← liftCoreM <| realizeGlobalConstNoOverloadWithInfo id
  let (used, unused) ← liftTermElabM <| usedHyps n
  logInfo m!"{n}\n  使用した仮定: {used.toList}\n  使用しなかった仮定: {unused.toList}"

/-- `crux_min tac`：不要な命題の仮定を外してから `tac` で閉じる。 -/
elab "crux_min " tac:tacticSeq : tactic => do
  let hyps ← withMainContext do
    let mut out := #[]
    for decl in ← getLCtx do
      if !decl.isImplementationDetail && (← isProp decl.type) then
        out := out.push decl.fvarId
    return out
  for h in hyps do
    let saved ← saveState
    let ok ← try
        liftMetaTactic fun g => do return [← g.clear h]
        -- 外した状態で tac が閉じられるかを試す（結果は捨てる）
        let probe ← saveState
        evalTactic tac
        let closed := (← getUnsolvedGoals).isEmpty
        probe.restore
        pure closed
      catch _ => pure false
    if !ok then saved.restore
  evalTactic tac

end Crux.Deps
