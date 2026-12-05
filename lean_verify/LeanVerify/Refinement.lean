import LeanVerify.Correctness
namespace LeanVerify
def qmoosa_pqsInitNode : NodeGuardState := { paused := false, spent := 0, usedNonces := [] }
example : (qmoosa_pqsExecute qmoosa_pqsInitNode 101 5 true).isSome = true := by decide
example : qmoosa_pqsExecute qmoosa_pqsInitNode 101 5 false = none := by decide
example : qmoosa_pqsExecute { qmoosa_pqsInitNode with usedNonces := [101] } 101 5 true = none := by decide
end LeanVerify
