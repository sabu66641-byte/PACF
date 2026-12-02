# PACF Anomaly Detection and Health Intelligence

**Status:** architecture specification; detectors are not implemented.

## 1. Objective

Detect deviations that may indicate faults, overload, data corruption, invalid state transitions, or changing workload behavior. Detection produces evidence and a severity assessment; it does not itself prove malicious activity and must not grant or revoke authority except through predefined deterministic safety gates.

## 2. Detection layers

### Layer A — Deterministic invariant checks

Always-on, low-cost checks for:
- invalid task/result state transitions,
- stale or mismatched epochs and dependency versions,
- integrity/signature failures,
- impossible resource counters or violated hard limits,
- unauthorized capability requests,
- duplicate authoritative publication,
- corrupted or schema-invalid checkpoints.

These checks have explicit outcomes and should not rely on a learned threshold. A hard integrity or authorization failure triggers the predefined fence/deny path immediately.

### Layer B — Lightweight temporal statistics

Use task-class and hardware-context-aware baselines. Candidate algorithms:

- **EWMA:** detect sustained shifts while smoothing short-lived noise.
- **CUSUM:** detect small persistent changes in latency, error rate, queue depth, resource pressure, or transfer cost.
- **Rolling median + MAD:** robustly estimate central tendency and spread when telemetry contains outliers.
- **Rate/ratio guards:** detect sudden growth in retries, timeouts, memory use, replication lag, or failed validations.

Thresholds must be calibrated on representative workloads, include hysteresis, and avoid oscillating between healthy/degraded states.

### Layer C — Multivariate/advanced detectors

Optional, demand-loaded analysis may use methods such as Isolation Forest or other validated multivariate anomaly models for offline analysis or low-priority monitoring. These are not required by the minimal core and must never replace deterministic invariant checks.

## 3. Contextual baselines

A baseline should be segmented by relevant non-sensitive context such as task class, execution backend, workload size band, and hardware capability class. Mixing unrelated workloads causes false alarms. Baseline updates are rate-limited and use only verified healthy intervals; suspected or incident intervals are excluded from automatic baseline learning.

Model or threshold drift must be visible and versioned. Retain a simple fixed-threshold fallback.

## 4. Signal model

A detection event should include:
- event ID and timestamp/monotonic sequence,
- detector and ruleset version,
- task class and non-sensitive execution context,
- observed metric and baseline/window,
- severity and confidence/uncertainty,
- related task epoch/component ID,
- recommended predefined response class,
- provenance and integrity status.

Do not include raw inputs, credentials, private payloads, or unnecessary user identifiers. Redact and bound logs.

## 5. Response levels

- **OBSERVE:** record a low-confidence or low-impact deviation.
- **ALERT:** notify the health controller/operator when thresholds or multiple signals justify attention.
- **CONTAIN:** fence a component for deterministic invariant/integrity violations, or corroborated high-severity fault signals.
- **RECOVER:** request the fixed self-healing workflow; the detector cannot choose arbitrary artifacts or commands.
- **MANUAL_HOLD:** stop automated recovery when evidence is ambiguous, repeated, or high impact.

Anomaly scores alone cannot authorize data deletion, privilege changes, trust-root replacement, key rotation, or release promotion.

## 6. False positives and adversarial behavior

Use hysteresis, corroborating signals, per-class calibration, and rate-limited state transitions. Test noisy workloads, abrupt legitimate workload changes, sensor failure, clock skew, telemetry loss, threshold manipulation, and baseline poisoning attempts.

Do not train a baseline on data from an unverified component or an active incident. A missing metric is "unknown", not zero or healthy.

## 7. Lightweight-core policy

The minimal core should implement invariant checks and a compact statistical set (for example, EWMA/CUSUM plus rolling robust summaries). Advanced models are optional modules or offline analysis tools. Bound sample windows, feature count, update frequency, and memory. Monitoring cost itself is measured; idle mode does not poll continuously without a declared need.

## 8. Validation criteria

For each detector, publish:
- precision/recall or false-positive/false-negative rates on labeled scenarios,
- detection delay,
- behavior under workload drift,
- resource/energy overhead,
- response correctness,
- failure behavior when telemetry or detector code is unavailable.

A detector is not production-ready based on a plausible anomaly score alone.
