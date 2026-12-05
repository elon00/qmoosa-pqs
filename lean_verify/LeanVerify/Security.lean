import LeanVerify.Invariants
namespace LeanVerify
theorem qmoosa_pqs_paused_fail_closed (st : NodeGuardState) (n c : Nat) (sig : Bool)
    (hP : st.paused = true) : qmoosa_pqsExecute st n c sig = none := by
  simp [qmoosa_pqsExecute, hP]

theorem qmoosa_pqs_bad_sig_fail_closed (st : NodeGuardState) (n c : Nat) :
    qmoosa_pqsExecute st n c false = none := by
  simp [qmoosa_pqsExecute]

theorem qmoosa_pqs_replay_rejected (st : NodeGuardState) (n c : Nat) (sig : Bool)
    (hSeen : st.usedNonces.contains n = true) : qmoosa_pqsExecute st n c sig = none := by
  unfold qmoosa_pqsExecute
  rw [hSeen]
  simp
end LeanVerify
