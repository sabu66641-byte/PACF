# Essence Gate and Precision Intelligence

**Status:** specification draft; not implemented.

## Purpose

Provide only the information and numerical precision needed to satisfy a task's explicit output contract, without silently weakening correctness.

## Task classes

- **Exact:** reference semantics must be preserved.
- **Bounded approximation:** a declared error metric and maximum bound are permitted.
- **Provisional:** early results may be exposed only as explicitly non-authoritative.
- **Advisory:** output informs a consumer but cannot mutate authoritative state.

The task owner defines the class. PACF must not infer permission to approximate from workload pressure.

## Essence Gate

The gate selects the minimum valid representation, resolution, or subset for a consumer. It records what was omitted, why the omission is allowed, and how the result can be verified or refined.

Examples of candidate dimensions include numeric precision, spatial/temporal resolution, relevant data ranges, and intermediate-result retention. These are research directions, not universal safe transformations.

## Precision contract

Every approximate path declares:

- reference semantics,
- error metric and bound,
- measurement method,
- allowed accumulation/propagation,
- validity window,
- fallback threshold,
- whether provisional publication is allowed.

For exact tasks, any precision reduction that changes defined semantics is disallowed.

## Safety rules

- Never downgrade exactness silently.
- No approximation for authoritative state unless a separately reviewed task contract permits it.
- If the error metric cannot be evaluated, use exact execution.
- If error exceeds or may exceed the bound, refine or recompute.
- Preserve provenance so a result can be traced to its source inputs and precision policy.

## Validation criteria

Compare outputs with a trusted reference, test worst-case inputs and accumulated error, and measure the complete resource cost. A smaller representation is not a success if it breaks the task contract.
