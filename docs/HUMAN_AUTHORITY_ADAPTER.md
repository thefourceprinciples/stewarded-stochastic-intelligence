# Human Authority Adapter Boundary

**Status:** Implementation boundary; production adapter not supplied by this repository change  
**Applies to:** Q5 action authorization and quarantine-to-main merge

## Problem addressed

Previously, `ClaimLedger.authorize_action(claim_id, human_approver)` accepted an arbitrary caller-supplied string and recorded it as the human approver. The ledger did not authenticate that identity or verify that the actor held authority for the requested action. `merge_quarantine` had the same limitation.

A string naming a person is not proof of identity, authorization, independence, or scope.

## Fail-closed behavior

The ledger now requires a configured `BaseHumanAuthority` adapter for:

- `AUTHORIZE_Q5_ACTION`
- `MERGE_QUARANTINE_TO_MAIN`

When no adapter is configured, the operation raises `PermissionError` and leaves the claim state unchanged. The returned `HumanAuthorization` record must match the requested actor, action and claim and include a decision identifier, authority reference and issue time.

The event history stores the decision reference and scope binding so that the action can be audited.

## Trusted computing base

This interface is a boundary, not a complete identity system. The deployment must supply and govern the adapter. A production adapter must independently:

1. Authenticate the human through a trusted identity mechanism.
2. Check current authority, action scope and subject scope.
3. Check expiry and revocation.
4. Enforce applicable separation-of-duty and conflict-of-interest rules.
5. Return a decision reference that can be independently inspected.
6. Fail closed when identity, authority, policy or revocation state is unavailable.

The adapter and its trust roots are part of the trusted computing base. The `HumanAuthorization` dataclass is audit metadata, not a self-authenticating credential. A test double that returns this dataclass does not establish production authorization.

## Compatibility

This changes the ledger constructor to accept an optional authority adapter and changes the Q5/merge keyword from `human_approver` to `approver_id`. Callers that attempt authority-bearing transitions must configure a trusted adapter. Existing workflows that do not request those transitions remain usable.

No production identity provider, credential registry, web endpoint, key-management system or institutional governance policy is added here.

## Security limitation

The adapter interface cannot by itself prove that a deployment has configured a trustworthy implementation. Production deployment must review the concrete adapter, its identity source, trust roots, policy, revocation behavior and operational controls before enabling Q5 or quarantine merge.
