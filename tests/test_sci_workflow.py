import pytest

from ssi_core.interfaces import BaseHumanAuthority
from ssi_core.ledger import ClaimLedger
from ssi_core.models import ClaimNode, CustodyState, HumanAuthorization
from adapters.sci_workbench.validators import (
    ConservationOfEnergyConstraint,
    SymPyIdentityValidator,
)


class TestOnlyHumanAuthority(BaseHumanAuthority):
    """Deterministic test double; not a production identity provider."""

    def authorize(self, *, action, subject, actor_id, context):
        return HumanAuthorization(
            actor_id=actor_id,
            action=action,
            subject_id=subject.claim_id,
            decision_id=f"test-decision:{action}:{subject.claim_id}",
            authority_ref="test-only-authority",
            issued_at="2026-01-01T00:00:00Z",
        )


def setup_sci_ledger() -> ClaimLedger:
    ledger = ClaimLedger(human_authority=TestOnlyHumanAuthority())
    ledger.register_constraint(ConservationOfEnergyConstraint())
    ledger.register_validator(SymPyIdentityValidator())
    return ledger


def test_full_promotion_and_cascade_rollback():
    ledger = setup_sci_ledger()

    c1 = ClaimNode(
        claim_id="C-01",
        statement="Kinetic energy expansion identity holds for non-relativistic regime.",
        metadata={"lhs": "(m * v**2) / 2", "rhs": "0.5 * m * v**2"},
    )
    ledger.submit_proposal(c1)
    ledger.evaluate_constraints("C-01")
    ledger.link_sources("C-01", ["arXiv:2401.0001"])
    ledger.run_validator("C-01", "V-SYMPY-ALGEBRA")
    assert c1.custody_state == CustodyState.Q4_VALIDATED

    c2 = ClaimNode(
        claim_id="C-02",
        statement="Work-energy theorem corollary for thruster calibration.",
        hard_premises=["C-01"],
        metadata={"lhs": "m*a*d", "rhs": "m*d*a"},
    )
    ledger.submit_proposal(c2)
    ledger.evaluate_constraints("C-02")
    ledger.link_sources("C-02", ["LabLog-88"])
    ledger.run_validator("C-02", "V-SYMPY-ALGEBRA")
    ledger.authorize_action("C-02", approver_id="test-human-001")
    assert c2.custody_state == CustodyState.Q5_ACTION_QUALIFIED

    affected = ledger.revoke_and_rollback("C-01", reason="Experimental calibration flaw found.")
    assert "C-02" in affected
    assert c2.custody_state == CustodyState.Q1_TAINTED


def test_quarantine_branch_isolation_and_merge():
    ledger = setup_sci_ledger()
    anomaly = ClaimNode(
        claim_id="C-99",
        statement="Effective cavity vacuum resonance exhibits apparent local energy surplus.",
        metadata={
            "violates_energy_conservation": True,
            "lhs": "(E_in + delta_vac) - E_in",
            "rhs": "delta_vac",
        },
    )
    ledger.submit_proposal(anomaly)
    ledger.evaluate_constraints("C-99", anomaly_signal=True)

    assert anomaly.branch == "quarantine/c-99"
    assert anomaly.custody_state == CustodyState.Q_QUARANTINE

    ledger.run_validator("C-99", "V-SYMPY-ALGEBRA")
    with pytest.raises(PermissionError):
        ledger.authorize_action("C-99", approver_id="test-human-001")

    ledger.merge_quarantine("C-99", approver_id="test-human-001")
    assert anomaly.branch == "main"
    assert anomaly.custody_state == CustodyState.Q4_VALIDATED
