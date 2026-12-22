# Lessan AI — Production Readiness Tracker

**Target:** Production-quality desktop assistant, Windows-first while preserving Kali/Linux support.  
**Implementation branch:** `desktop/production-readiness`  
**Merge strategy:** All production-readiness work is developed and tested on this single branch. Do not create one branch per work item. Once the full release gate is satisfied, open one consolidated pull request into `main` for review and merge.

## Working rules

For every item:
1. Inspect the current implementation and its callers before editing.
2. Define the security impact, compatibility impact, and acceptance tests.
3. Make the smallest coherent change; preserve existing working behavior.
4. Add or update automated tests in the same change.
5. Run relevant tests and inspect CI results.
6. Update this tracker and the relevant documentation only after evidence supports the status.

A checkbox is marked complete only when the implementation, tests, review, and documentation criteria are met. A code change or a successful commit alone does not qualify.

## Master plan

| # | Work item | Status | Completion evidence |
|---:|---|---|---|
| 01 | Full codebase and runtime audit | In progress | Static audit report committed; runtime path and test baseline still need verification. |
| 02 | Architecture and module-boundary consolidation | Not started | Documented runtime boundaries; no duplicate active paths for the same feature. |
| 03 | Central configuration and schema migration | Not started | Validated settings, safe defaults, versioned migration tests. |
| 04 | Dependency and OS compatibility management | Not started | Reproducible supported dependency sets for Windows 11 and Kali/Linux. |
| 05 | Platform-backed API credential storage | Not started | Windows/Linux secret-store integration and migration/recovery tests. |
| 06 | Central permission and authorization framework | Not started | All privileged tools use one policy and explicit approval path. |
| 07 | Safe command execution | Not started | No unrestricted model-controlled shell path; adversarial command tests pass. |
| 08 | File-system access and path safety | Not started | Traversal, symlink, protected-path, and workspace boundary tests pass. |
| 09 | Security audit logging | Not started | Sensitive actions and decisions are auditable without logging secrets. |
| 10 | Unified model-provider architecture | Not started | Active UI and runtime use the supported provider abstraction. |
| 11 | Task-aware model routing | Not started | Capability, cost, latency, and preference routing covered by tests. |
| 12 | Provider reliability and failover | Not started | Timeouts, bounded retries, health checks, circuit breaking and fallback tested. |
| 13 | Context and response management | Not started | Token budgets, context trimming, structured output and cancellation tested. |
| 14 | Agent orchestration | Not started | Agent lifecycle, conflicts, failures and cancellation handled predictably. |
| 15 | Tool and plugin framework | Not started | Schemas, validation, permission checks, lifecycle and error handling standardized. |
| 16 | Cross-platform desktop automation | Not started | Windows and Linux adapters tested; dangerous actions require approval. |
| 17 | Browser and research automation | Not started | Safe browsing, downloads, navigation and external-content handling tested. |
| 18 | Persistent memory and data controls | In progress | OS-vault encryption, memory deletion/retention APIs and desktop Settings controls added; export, backup/restore, key rotation, UI tests and full recovery verification remain. |
| 19 | Voice experience | Not started | Device selection, interruption, errors and cross-platform audio tested. |
| 20 | Vision and multimodal processing | Not started | Supported image/document inputs, provider selection and failure handling tested. |
| 21 | Professional desktop UI | Not started | Main workflows, settings, accessibility and error states verified. |
| 22 | Lifecycle and performance | In progress | Interrupted-session recovery added; startup, shutdown, crash-injection and UI responsiveness tests remain. |
| 23 | Automated quality and security testing | Not started | Required Linux/Windows CI, regression, security and packaging checks pass. |
| 24 | Windows installer and upgrade path | Not started | Clean install, first run, upgrade, repair and uninstall verified. |
| 25 | Production release and maintenance | Not started | Versioned release, provenance, diagnostics, docs and vulnerability process ready. |

## Release gates

- No known unresolved critical/high-severity security issues.
- All AI-triggered system actions pass through the permission boundary.
- Provider execution has bounded timeouts and reliable error/fallback behavior.
- Desktop UI remains responsive during network and long-running work.
- Memory and credentials have safe storage, recovery, export/deletion controls.
- Required Linux and Windows CI checks pass.
- Clean Windows installation, upgrade and uninstall are verified.
- Existing Kali/Linux workflows have regression coverage.
- User-facing documentation and release notes are complete.

## Current baseline

See [AUDIT_REPORT_DESKTOP_READINESS.md](AUDIT_REPORT_DESKTOP_READINESS.md) for the evidence-based static audit and priority findings. The audit is not a runtime penetration test. The latest historical CI run inspected during the audit was older than GitHub's rerun window; its job logs were unavailable, so the exact failure cause was not established.
