from abc import ABC, abstractmethod
from typing import Any, Dict, Tuple
from .models import ClaimNode, HumanAuthorization


class BaseConstraint(ABC):
    constraint_id: str

    @abstractmethod
    def check(self, claim: ClaimNode) -> Tuple[bool, str]:
        """Returns (passed, reason)."""


class BaseValidator(ABC):
    validator_id: str

    @abstractmethod
    def validate(self, claim: ClaimNode) -> Tuple[bool, str]:
        """Runs deterministic or empirical validation. Returns (passed, proof_summary)."""


class BaseHumanAuthority(ABC):
    """Trusted integration boundary for human authorization.

    Implementations must authenticate the human actor and verify that the
    requested action is within the actor's current authority and scope. They
    must also enforce expiry, revocation and applicable conflict-of-interest
    or reviewer-separation rules. A caller-supplied actor string is not proof.
    """

    @abstractmethod
    def authorize(
        self,
        *,
        action: str,
        subject: ClaimNode,
        actor_id: str,
        context: Dict[str, Any],
    ) -> HumanAuthorization:
        """Return a verified decision record or raise PermissionError.

        The returned record is audit metadata, not a cryptographic credential.
        The configured adapter and its trust roots are part of the trusted
        computing base and must be governed outside the claim payload.
        """
