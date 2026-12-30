import pytest

from ssi_core.interfaces import BaseHumanAuthority
from ssi_core.ledger import ClaimLedger
from ssi_core.models import ClaimNode, CustodyState, HumanAuthorization


class GrantingTestAuthority(BaseHumanAuthority):
    """Test double only; it does not authenticate real people."""

    def authorize(self, *, action, subject, actor_id, context):
        return HumanAuthorization(
            actor_id=actor_id,
            action=action,
            subject_id=subject.claim_id,
            decision_id=f"test:{action}:{subject.claim_id}",
            authority_ref="test-fixture-authority",
            issued_at="2026-01-01T00:00:00Z",
        )


class MismatchedActorAuthority(BaseHumanAuthority):
    def authorize(self, *, action, subject, actor_id, context):
        return HumanAuthorization(
            actor_id="different-actor",
            action=action,
            subject_id=subject.claim_id,
            decision_id="test:mismatched-actor",
            authority_ref="test-fixture-authority",
            issued_at="2026-01-01T00:00:00Z",
        )


def q4_claim() -> ClaimNode:
    return ClaimNode(
        claim_id="claim-001",
        statement="A test claim",
        custody_state=CustodyState.Q4_VALIDATED,
    )


def test_q5_fails_closed_without_authority_adapter():
    ledger = ClaimLedger()
    claim = q4_claim()
    ledger.nodes[claim.claim_id] = claim

    with pytest.raises(PermissionError, match="No trusted human-authority adapter"):
        ledger.authorize_action(claim.claim_id, approver_id="person-001")

    assert claim.custody_state == CustodyState.Q4_VALIDATED
    assert claim.history == []


def test_q5_rejects_authority_record_for_different_actor():
    ledger = ClaimLedger(human_authority=MismatchedActorAuthority())
    claim = q4_claim()
    ledger.nodes[claim.claim_id] = claim

    with pytest.raises(PermissionError, match="actor does not match"):
        ledger.authorize_action(claim.claim_id, approver_id="person-001")

    assert claim.custody_state == CustodyState.Q4_VALIDATED
    assert claim.history == []


def test_q5_records_external_authorization_reference():
    ledger = ClaimLedger(human_authority=GrantingTestAuthority())
    claim = q4_claim()
    ledger.nodes[claim.claim_id] = claim

    ledger.authorize_action(claim.claim_id, approver_id="person-001")

    assert claim.custody_state == CustodyState.Q5_ACTION_QUALIFIED
    event = claim.history[-1]
    assert event.event_type == "ACTION_AUTHORIZED_Q5"
    assert event.actor == "person-001"
    assert event.details["decision_id"] == "test:AUTHORIZE_Q5_ACTION:claim-001"
    assert event.details["authority_ref"] == "test-fixture-authority"


def test_quarantine_merge_fails_closed_without_authority_adapter():
    ledger = ClaimLedger()
    claim = ClaimNode(
        claim_id="claim-quarantine",
        statement="A quarantined test claim",
        branch="quarantine/claim-quarantine",
        custody_state=CustodyState.Q_QUARANTINE,
        validator_proofs=[{"validator": "test-validator", "proof": "synthetic"}],
    )
    ledger.nodes[claim.claim_id] = claim

    with pytest.raises(PermissionError, match="No trusted human-authority adapter"):
        ledger.merge_quarantine(claim.claim_id, approver_id="person-001")

    assert claim.branch == "quarantine/claim-quarantine"
    assert claim.custody_state == CustodyState.Q_QUARANTINE
    assert claim.history == []
