import LeanVerify.Transitions
namespace LeanVerify
def qmoosa_pqsWithinQuota (st : NodeGuardState) : Prop :=
  st.spent <= qmoosa_pqsQuotaCap
end LeanVerify
