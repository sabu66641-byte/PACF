# PACF Security Assurance Gates

**Status:** CI workflows and Python negative/fuzz targets are committed. Native sanitizer execution is pending the first native C/C++ project.

PACF is a cross-platform trust boundary. Security assurance is therefore a release gate, not a periodic best-effort checklist.

## Gate 1 — Security regression / negative testing

Workflow: `.github/workflows/security-assurance.yml`

Every pull request and push to `main` runs the unit and negative regression suite on Python 3.11, 3.12, and 3.13. Tests are required to prove rejection paths as well as accepted requests.

Current negative cases include:
- low-privilege requests for operations outside the granted capability set;
- unknown, privileged, and malformed action identifiers;
- commands that arrive outside the required validation/authorization sequence;
- missing/invalid authentication or authorization ahead of later policy branches;
- exact payload maximum and maximum-plus-one;
- NUL and control-character fields;
- pointer-like foreign objects rejected before attribute access or dereference;
- invalid policy-context types and malformed allow-list values;
- malformed URLs and audit metadata.

The suite also runs with Python development diagnostics, the debug allocator, and faulthandler. These checks do not equal native ASan/UBSan/TSan instrumentation.

**Rule:** an expected denial must occur before dispatch or side effects. A failed test blocks the workflow.

## Gate 2 — Coverage-guided fuzzing

Workflow: `.github/workflows/nightly-fuzz.yml`

PACF Guard is Python, so the current fuzzer is **Atheris**, a Python coverage-guided engine built on libFuzzer. It targets three bounded, side-effect-free surfaces:

1. Defense request/context construction and policy evaluation.
2. URL and destination-policy parsing.
3. Audit-event and attribution metadata validation.

Seed corpora are committed next to each target. Pull requests run short fuzz smoke tests; the nightly workflow runs each target for 55 minutes (2 hours 45 minutes total), with per-input timeouts, 8 KiB input caps, and a 2 GiB process RSS limit. Crashes and reproductions are uploaded as workflow artifacts.

Fuzzing does not execute against real hardware, production devices, external services, or third-party endpoints.

When native code is introduced, expose isolated parser/ABI targets to libFuzzer or AFL++. Rust components should use cargo-fuzz. Python fuzzing is not a substitute for instrumented native fuzzing.

## Gate 3 — Static analysis, sanitizers, and supply-chain assurance

### SAST

- GitHub CodeQL uses the supported v4 action and the security-extended query suite for Python.
- Bandit runs as a blocking Python security-lint check.

### Native sanitizers

Workflow: `.github/workflows/native-sanitizers.yml`

The repository currently has no native C/C++ project. The workflow reports this as pending and activates automatically when `runtime/native/CMakeLists.txt` exists:

- ASan + UBSan in a debug build;
- TSan in a separate debug build;
- all registered CTest cases run under the selected sanitizer.

ASan/UBSan and TSan use separate builds. A workflow that has no native sources is not counted as sanitizer coverage.

### Dependency and SBOM checks

- `pip-audit` scans the isolated runtime environment and fails on known vulnerabilities or collection errors.
- CycloneDX generates a reproducible SBOM from the actual installed runtime environment.
- Dependabot checks GitHub Actions and Python dependency updates weekly.

### Reproducible build and signature

Workflow: `.github/workflows/reproducible-build-sign.yml`

The pure-Python wheel is built twice from clean build directories with a pinned setuptools backend and fixed `SOURCE_DATE_EPOCH`; the two wheel files must be byte-identical. The runtime SBOM and SHA-256 manifest are generated alongside the wheel.

For trusted main-branch and tag builds, Sigstore keyless signing uses GitHub's OIDC identity. Pull-request builds are checked for reproducibility but are not signed. Signature bundles are retained with the artifacts.

This is an initial same-runner reproducibility gate. A stronger release process should later compare independent builders and verify signatures/provenance before installation.

## Scope and limits

- The Python tests validate only the Python reference surfaces.
- No native pointer, ABI, DMA, driver, or OS permission behavior is validated until native adapters and host integrations exist.
- CodeQL, Bandit, and dependency scans reduce risk; they do not prove the system is vulnerability-free.
- SBOMs describe components; they do not prove those components are safe.
- Sigstore proves artifact identity/provenance against its stated workflow identity; it does not prove that the source code is correct.
- A nightly fuzz run is bounded exploration, not proof that every possible input is safe.

All gates are required to pass for changes that affect the boundary, security policy, adapters, or packaging.
