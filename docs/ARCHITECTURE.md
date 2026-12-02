# PACF Architecture

PACF has two related but unequal-purpose core areas:

- **Compute Core — primary:** computation contracts, necessity analysis, causal impact, data locality, heterogeneous placement, precision, temporal validity, execution, verification, and bounded adaptation.
- **Security Core — supporting foundation:** host-backed identity and capability validation, boundary mediation, integrity, provenance, audit, and verified recovery.

The host OS/runtime remains authoritative for process identity, memory isolation, user permissions, privileged operations, and device access. Compute Core chooses among authorized computational plans; it cannot grant itself authority.

\`\`\`text
Application / workload
        |
        v
Security Core: bounded request + host-backed authority checks
        |
        v
COMPUTE CORE (primary)
  contract -> CNF -> causal impact -> plan/locality/precision
           -> execution -> verify/refine -> publish
        |
        v
Security Core: adapter + result assurance + audit
        |
        v
Host OS / runtime / device interfaces
\`\`\`

This is a logical architecture, not a claim that all stages or physical adapters have been implemented. See [core/README.md](../core/README.md) for the computation design and [security/README.md](../security/README.md) for the supporting trust boundary.
