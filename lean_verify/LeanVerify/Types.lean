-- Grounded in qmoosa-pqs (agent/agent.py, agent/agentic_orchestrator.py, agent/telemetry.py, agent/__init__.py)
namespace LeanVerify
def qmoosa_pqsQuotaCap : Nat := 10000
def qmoosa_pqsEpochUnit : Nat := 100000
inductive QmoosaPqsStatus where
  | verified | missingSignature | replayRejected | quotaExceeded
  deriving Repr, DecidableEq
end LeanVerify
