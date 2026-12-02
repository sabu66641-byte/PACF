# PACF Native Boundary Runtime — sanitizer requirements

**Status:** no native C/C++ runtime is present yet.

PACF's current executable reference package is Python. Python regression tests cannot detect all native memory errors, invalid pointer use, undefined behavior, or data races. Therefore every future C/C++ host adapter or boundary component must be tested with native sanitizers before it can be merged.

## Required test profiles

- **ASan + UBSan:** AddressSanitizer and UndefinedBehaviorSanitizer in a debug build. Leak detection and fail-fast behavior must be enabled where the platform supports them.
- **TSan:** ThreadSanitizer in a separate build. TSan must not be combined with ASan in the same executable.
- **Fuzzing:** expose narrow, side-effect-free parsers and request-envelope decoders to libFuzzer/AFL++ targets. Never fuzz production hardware or external services.
- **Negative boundary tests:** include pointer validity, integer overflow, buffer lengths, alignment, ABI mismatch, ownership/lifetime, malformed call order, and least-privilege rejection tests.

## CI activation contract

The native sanitizer workflow activates when this directory contains a root `CMakeLists.txt`. The root CMake project must:

1. Define all native libraries and test executables.
2. Enable CTest and register deterministic tests with `add_test`.
3. Build the same test targets under both sanitizer profiles.
4. Avoid silently excluding the boundary/adapter sources from sanitizer builds.

Until a native project exists, the native CI job reports **pending/skipped**, not passed. Do not claim ASan/UBSan/TSan coverage for Python-only code.

For Rust components, add a separate `cargo-fuzz` target and sanitizer-compatible CI rather than treating Python fuzzing as equivalent.
