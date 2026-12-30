import pytest

from ssi_core.interfaces import BaseHumanAuthority
from ssi_core.models import HumanAuthorization


class DeterministicTestAuthority(BaseHumanAuthority):
    """Test-only adapter; it does not authenticate real people."""

    def authorize(self, *, action, subject, actor_id, context):
        return HumanAuthorization(
            actor_id=actor_id,
            action=action,
            subject_id=subject.claim_id,
            decision_id=f"test:{action}:{subject.claim_id}",
            authority_ref="test-fixture-authority",
            issued_at="2026-01-01T00:00:00Z",
        )


@pytest.fixture
def test_human_authority():
    return DeterministicTestAuthority()
