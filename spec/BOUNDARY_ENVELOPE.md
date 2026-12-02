# PACF Boundary Request Envelope

**Status:** interface contract draft. This specification defines the fields and trust semantics before a stable wire format is frozen.

## Design rule

The request envelope carries an application's *requested operation and data*. It does not carry trusted identity, privilege, or a permission grant. Those are established by the host integration.

## Required logical fields

| Field | Purpose | Trust source |
|---|---|---|
| `envelope_version` | Request schema/version | Parsed and checked by PACF |
| `request_id` | Bounded correlation identifier | Untrusted input; normalized by PACF |
| `application_ref` | Claimed application identity for routing/diagnostics | Untrusted claim until verified by host |
| `operation_id` | Typed operation identifier | Must exist in PACF's registered operation table |
| `target_resource_ref` | Opaque resource reference | Resolved and ownership-checked by host adapter |
| `input_descriptor` | Size, encoding, schema, version, digest, and data reference | Validated before any dispatch |
| `deadline` | Deadline/expiry constraint | Parsed and clamped by PACF/host policy |
| `resource_budget` | Requested compute, memory, transfer, concurrency limits | Treated as an upper request, then clamped to host policy |
| `result_contract` | Expected schema, authority level, freshness, and error contract | Versioned PACF contract |
| `trace_parent` | Optional causal event reference | Validated against the audit lineage |

## Out-of-band trusted evidence

The host adapter supplies an authenticated principal context, capability set, and process/session binding. The application cannot supply or override these values in the envelope.

Trusted evidence must be bound to the actual caller and scoped to the current request. A capability grant should name the operation, target resource, permitted scope, expiry/epoch, and issuer. Stale, revoked, missing, or ambiguous evidence is denied.

## Forbidden envelope fields

The wire envelope must not accept as authority:
- `is_admin`, `root`, `trusted`, `authenticated`, or `authorized` booleans;
- raw shell commands, scripts, or arbitrary method names;
- raw process pointers, kernel pointers, DMA addresses, or unvalidated device handles;
- caller-selected adapter implementation names;
- caller-selected trust roots, signing keys, or policy versions.

Such values may appear only in internal trusted adapter state when their provenance and ownership are independently verified.

## Validation and dispatch order

1. enforce byte and nesting limits;
2. decode and validate the envelope version;
3. reject malformed/control-character and duplicate-field cases;
4. validate operation identifier and resource reference syntax;
5. obtain host-verified caller identity;
6. authorize exact operation/resource/scope;
7. validate ownership, ABI version, state transitions, and resource budget;
8. route through the registered adapter;
9. validate output and publish only the result contract permits.

No side effects occur before identity, capability, schema, and resource validation complete.

## Error model

Use stable categories such as `MALFORMED_REQUEST`, `UNSUPPORTED_VERSION`, `AUTHENTICATION_REQUIRED`, `CAPABILITY_DENIED`, `RESOURCE_NOT_OWNED`, `LIMIT_EXCEEDED`, `INVALID_STATE_TRANSITION`, `ADAPTER_UNAVAILABLE`, and `INVALID_ADAPTER_RESPONSE`.

Do not return secret values, raw kernel/device state, or internal credentials in errors. Include only bounded correlation metadata in the audit trace.
