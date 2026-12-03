# PACF Shared Protocol

This package defines the versioned, platform-neutral contracts shared by the Compute, Intelligence, Trust, and Causal Foundations plus the Integration layer. Existing v1.0 wire-level CoreId values remain unchanged for compatibility; repository folder names do not redefine wire identifiers.

## Initial schema surface

- `MessageEnvelope`: message identity, correlation, source Core, message type, schema version, timestamp, payload digest.
- `CommandRequest`: operation, resource, Compute Contract fingerprint, input digest, and a scoped permission-token reference.
- `PermissionTokenRef`: opaque reference to host-issued authority. It deliberately contains no bearer secret and does not itself prove authenticity.
- `ExecutionResult`: stable status, contract identity, output digest, elapsed time, and reason code.
- `TelemetryEvent`: bounded, payload-free execution metrics for later AIC feature extraction.
- `RiskAssessment`: bounded score, confidence, freshness window, model identity, and evidence references.

## Versioned wire format

`encode_record()` and `decode_record()` provide a strict UTF-8 JSON representation for every shared record type. The wire envelope carries `schema_version`, a closed `record_type` discriminator, and a typed `payload`. Encoding is deterministic (sorted keys and compact separators); decoding reconstructs validated dataclasses.

The decoder rejects unknown schema versions, unknown record types, missing or extra fields, duplicate JSON keys, non-finite numbers, malformed UTF-8, excessive nesting, and records larger than 1 MiB. New fields therefore require an explicit schema-version change rather than silently changing existing message meaning.

`ProtocolOffer` and `negotiate()` select the highest exact common schema version, intersect record types and optional capabilities, and choose the lower wire-size limit. They never infer compatibility from a matching major version alone. The published [JSON Schema](schema/pacf-protocol-1.0.schema.json) and [conformance vectors](conformance/v1.0/records.jsonl) are language-neutral artifacts for future C++, Rust, and other implementations. CI currently verifies Python implementation parity with those artifacts; it does not yet run non-Python client implementations.

Example:

```python
from pacf_protocol import decode_record, encode_record

wire_bytes = encode_record(command)
validated_command = decode_record(wire_bytes)
```

The codec validates serialization shape and field constraints only. It does not authenticate the sender, sign messages, verify a payload digest against an external payload, or provide confidentiality.

## Trust boundaries

The protocol is a schema, not an authentication system. A permission-token reference is not a credential. Trust Foundation/host adapters must independently verify token issuer, signature, audience, scope, expiry, revocation, and caller binding. Compute Foundation must never infer authorization from fields supplied by an untrusted caller. AIC outputs and telemetry are untrusted inputs.

The Intelligence Foundation / AIC risk score is advisory. It cannot grant authority or override deterministic SC checks. High-risk, stale, low-confidence, or unavailable assessments can cause a temporary review hold, not a privileged action.

## Telemetry minimization

Events contain aggregate measurements and identifiers needed for correlation. They do not contain source payloads, raw user content, credentials, or raw process identity. Unknown hardware metrics remain unknown rather than being fabricated. The in-memory sink rejects capacity overflow instead of silently dropping old events. `SQLiteTelemetrySink` adds append-only local persistence, unique event IDs, byte/event limits, and sequence-cursor reads. The SQLite database is not an authenticated audit log: retention, access control, encryption, backups, signed export, and remote delivery remain host/deployment responsibilities.

The stable v1.0 `TelemetryEvent` fields are intentionally not expanded in-place. Additional counters and cost components can be introduced under a negotiated future schema version; this avoids silently breaking native or remote clients that already consume v1.0.

## Versioning

The initial schema version is `1.0`. Unknown versions are rejected by the strict wire decoder. Exact-version compatibility negotiation, JSON Schema, and cross-language wire vectors are now present. Protobuf/code generation and non-Python conformance executors remain future extensions.

## Development

Install the shared interface protocol before the four foundation packages from the repository root:

```bash
python -m pip install --no-deps -e interface/protocol
python -m pip install --no-deps -e compute
python -m pip install --no-deps -e intelligence
python -m pip install --no-deps -e trust
python -m pip install --no-deps -e causal
```
