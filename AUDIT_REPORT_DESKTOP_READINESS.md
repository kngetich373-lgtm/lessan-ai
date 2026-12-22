# Lessan AI — Desktop Production Readiness Audit

**Audit date:** 2026-12-22  
**Repository:** kngetich373-lgtm/lessan-ai  
**Reviewed baseline:** main at f62fc7cf9aed6a3e2c5028b8ceef198962686b1e  
**Working branch:** desktop/production-readiness (initially points to the same commit as main)  
**Scope:** Static source, repository structure, documentation, CI metadata, and open pull-request review. This is not a runtime penetration test or a completed Windows compatibility test.

## Executive summary

Lessan AI has substantial reusable foundations: a multi-provider gateway, model routing, dependency injection, kernel lifecycle, agents, workflows, memory abstractions, a PyQt6 desktop UI, and a permission-aware automation subsystem. The right path is incremental consolidation, not a rewrite.

The current executable path is not yet equivalent to the newer architecture. The primary entry point still imports the legacy Gemini Live implementation and legacy UI; the model settings and provider execution path use a separate JSON configuration and direct HTTP calls. Some security-aware automation exists, but the primary command tool still launches raw shell commands without going through that permission framework. These are the most important integration and safety gaps.

**Recommendation:** Do not package or advertise the current baseline as a production-ready Windows desktop release yet. First consolidate the runtime entry point and enforce a single permission boundary for all system actions, then repair credential storage and establish reliable cross-platform CI.

## Repository baseline

- The repository contains roughly 400 tracked tree entries across core runtime, gateway, model router, agents, automation, actions, memory, UI, packaging, documentation, and tests.
- The active entry point is `main.py`; it imports `lessan_ui.LessanUI`, `google.genai`, `sounddevice`, and a large collection of legacy action modules.
- The repository also contains a newer modular `ui/` tree and newer core gateway/kernel/orchestrator layers.
- The CI workflow currently runs on `ubuntu-latest` with Python 3.11 only.
- The latest visible Actions run on the reviewed baseline (run #51, commit f62fc7c) failed. The last ten listed runs (#42–#51) also show failures. The GitHub job-log endpoint returned HTTP 410 during this audit, so the exact failure in run #51 is **not confirmed**.
- Two draft pull requests remain open and unmerged: PR #1 (live model discovery) and PR #2 (provider lifecycle stabilization). Their work must be reviewed and integrated deliberately; it is not part of the reviewed main commit.
- The working branch was created from the same SHA as main. No application code was changed during this audit.

## Findings

Severity is provisional and reflects the potential impact if the affected path is used in normal application operation.

### P0 — Production blocker: legacy command execution bypasses the permission framework

**Evidence:** `main.py` dispatches the `cmd_control` tool directly to `actions.cmd_control.cmd_control`. That module executes commands through `/bin/bash -lc` using `subprocess.run` or `Popen`, including detached/background execution. The newer `automation/command_executor.py` has a `PermissionManager` review and confirmation flow, but the legacy command path does not call it.

**Impact:** A model-selected command can reach the operating-system shell without the newer policy checks, confirmation tokens, workspace restrictions, and audit events. The presence of a secure executor elsewhere in the repository does not protect this active path.

**Required work:** Route all command execution through one OS-aware command service. Default to argument-list execution without a shell; require explicit approval for privileged, destructive, network-changing, and persistence-changing operations. Keep a narrowly scoped compatibility adapter for existing actions and add adversarial tests for shell metacharacters, command chaining, path escape, and denied commands.

### P0 — Production blocker: primary UI/runtime does not use the unified model architecture

**Evidence:** `main.py` directly imports Google GenAI and `LessanUI`; it defines a fixed Gemini Live model and loads the Gemini key from `config/api_keys.json`. The separate `config/model_runtime.py` reads imported models/providers from that same JSON file and calls providers directly with `requests.post`. Newer gateway and model-router packages exist, but the primary runtime is not consistently composed through them.

**Impact:** Provider settings, selected models, text completion, voice, and fallback behavior can disagree. Fixes in the newer gateway may not affect the user's normal application path.

**Required work:** Map every current user-facing feature to its runtime implementation, then introduce one application composition/bootstrap boundary. Migrate feature-by-feature with regression tests; retain the existing Gemini Live path until an equivalent replacement is verified.

### P1 — Credentials are still stored in plaintext in the active settings path

**Evidence:** `lessan_ui.py` reads and writes `config/api_keys.json` directly as JSON. It attempts `os.chmod(..., 0o600)`, which is not a portable Windows credential-protection mechanism. `config/model_runtime.py` reads provider API keys from the same JSON records. `.gitignore` helps prevent accidental commits but does not protect local files or backups.

**Impact:** A local account compromise, backup exposure, or accidental file disclosure can expose provider credentials.

**Required work:** Integrate a platform credential backend (Windows Credential Manager/DPAPI-backed storage on Windows and an appropriate secret service/keyring on Linux). Migrate existing JSON credentials safely, verify migration, then remove plaintext copies only after successful verification. Never log keys.

### P1 — Existing secure-storage implementation needs hardening and integration proof

**Evidence:** `core/gateway/services/secure_storage.py` stores a generated Fernet key in a separate `.gateway_key` file beside the encrypted credential file. The class uses filesystem permissions but does not use an OS credential vault. Writes are direct rather than atomic, and read/write errors are broadly swallowed. The active UI and selected-model runtime still use `api_keys.json`.

**Impact:** The service does not currently provide the Windows-native credential protection required for the desktop target; corrupted data may be silently treated as empty, risking credential loss. Its presence alone does not establish that the active application uses it.

**Required work:** Replace or wrap this implementation with OS-backed storage, atomic writes, explicit corruption errors/recovery, locking, and tests for migration, permissions, restart, deletion, and recovery. Verify every credential read/write path uses the approved service.

### P1 — Windows compatibility is not established

**Evidence:** `actions/cmd_control.py` hardcodes `/bin/bash`, bash command flags, and Linux terminal launchers such as kitty and x-terminal-emulator. The active `main.py` imports Linux-sensitive and audio dependencies at module import time. `requirements.txt` is a single unpinned dependency list; some Windows-specific packages have markers, but there is no Windows-specific dependency set or Windows CI job. The repository tree contains no Windows installer/build configuration.

**Impact:** A Windows install can fail during dependency installation or startup, and command/desktop actions are not reliably portable.

**Required work:** Define supported Windows 11 and Kali/Linux environments; isolate OS integrations behind interfaces; split optional/platform dependencies; add a Windows CI matrix; then build and test a signed or verifiably checksummed Windows installer.

### P1 — CI is not a release gate yet

**Evidence:** The only workflow, `.github/workflows/tests.yml`, runs on Ubuntu with Python 3.11. It installs system packages and all requirements, then runs `pytest -m "not live"`. The latest ten visible runs (#42–#51) are failed. The latest job logs were unavailable from GitHub (HTTP 410), so the current failure cause remains undetermined. The workflow does not test Windows, multiple Python versions, packaging, or dependency/security checks.

**Impact:** The repository currently lacks evidence that the baseline is green, and CI cannot detect Windows-only regressions.

**Required work:** Reproduce and diagnose the current failing baseline; split CI into deterministic test stages; add Windows and Linux jobs, supported Python versions, packaging smoke tests, and dependency/security scanning. Require checks before merging.

### P1 — The modular UI scaffold is incomplete while the legacy UI remains active

**Evidence:** `ui/main_window.py` constructs `SystemStatsPanel`, `ChatPanel`, `AstralCorePanel`, `PluginPanel`, `WorkspacePanel`, and `AgentPanel`, but the file does not import or define those classes. The `ui/components` tree does not contain the referenced panel implementations. The active `main.py` instead imports `LessanUI` from `lessan_ui.py`.

**Impact:** The modular UI cannot currently be assumed to be a runnable replacement. Attempting to switch entry points without filling the missing components would break startup.

**Required work:** Keep the current UI as the compatibility baseline. Build and test the modular shell in small slices, and switch the entry point only after feature parity and startup tests pass.

### P2 — UI network operations run synchronously

**Evidence:** `SettingsDialog._discover_models` calls the synchronous `discover_models` function from a button handler. The HTTP calls have 15–20 second timeouts.

**Impact:** Provider discovery can block the Qt UI thread and make the application appear frozen during slow or unavailable network services.

**Required work:** Move provider discovery and other network/disk-heavy operations to Qt worker threads or an async service, with cancellation, progress, bounded timeouts, and safe UI-thread result delivery.

### P2 — Memory is persisted as plaintext JSON with weak recovery guarantees

**Evidence:** `memory/memory_manager.py` and `memory/conversation_memory.py` write long-term facts and conversation turns to JSON files under the project/application directory. Writes are direct and do not use atomic replacement or a versioned migration/backup strategy. Load failures return empty memory after printing an error.

**Impact:** User conversation data is exposed to anyone with local file access, and corruption or interrupted writes may cause apparent data loss.

**Required work:** Move user data to a platform-appropriate per-user data directory, document retention, provide export/delete/backup/restore, use atomic writes and schema migrations, and offer encryption at rest where appropriate.

### P2 — Dependency and packaging reproducibility is weak

**Evidence:** `requirements.txt` does not pin versions or define tested optional extras. `setup.py` installs all dependencies and then downloads Playwright browsers in the same setup step. The repository includes Debian packaging but no Windows build/installer workflow. The README refers to a `LICENSE` file, but no `LICENSE` file appears in the reviewed repository tree.

**Impact:** Fresh installations may resolve different dependency versions, fail on platform-specific wheels, or install large optional components unnecessarily. Licensing is also unclear from the repository snapshot.

**Required work:** Introduce a reproducible dependency strategy with platform/feature extras, test clean installs in CI, separate browser installation from core setup, add Windows packaging, and resolve the repository's license declaration.

### P2 — Repository and release controls need strengthening

**Evidence:** GitHub reports the working branch as unprotected. The reviewed commit is reported as unsigned. Both provider-related PRs are still draft/open.

**Impact:** There is no enforced branch-level check gate or signature policy visible in the reviewed branch metadata.

**Required work:** Configure branch protection/rulesets with required CI checks and review requirements. Decide on commit/tag signing and release provenance. Review the two draft PRs against the current baseline before merging or closing them.

## Existing strengths to preserve

- The newer automation subsystem already has workspace-aware file permissions, command review, confirmation tokens, timeouts, output caps, and execution history. The main problem is incomplete adoption by legacy tools.
- The gateway and model-router layers provide reusable provider abstractions, health checks, discovery, and fallback foundations.
- Kernel, DI, event bus, scheduler, agent, workflow, and memory abstractions should be reused where they are demonstrably wired and tested.
- The current Gemini Live voice and PyQt6 experience should remain available during migration until replacements pass regression checks.
- Existing Kali/Debian packaging and scripts should be preserved while Windows support is added.

## Recommended engineering order

1. Establish a reproducible test baseline and diagnose the current CI failure.
2. Trace and close the command-execution permission bypass across all tool entry points.
3. Consolidate application bootstrap and model/provider runtime without removing Gemini Live.
4. Replace active plaintext credential handling with platform credential storage.
5. Add Windows/Linux dependency and CI matrices; resolve platform-specific startup failures.
6. Stabilize the desktop UI and move blocking work off the UI thread.
7. Harden memory persistence, privacy controls, backups, and recovery.
8. Complete packaging, installer, upgrade/uninstall, signing, and release documentation.

## Audit completion criteria

This static audit is a baseline, not proof of runtime safety. Point 01 is ready to be marked complete only after the failing CI baseline is reproduced or otherwise explained, the primary entry-point and tool-call paths are traced end-to-end, and a testable risk register is accepted. No application implementation changes are included in this report.
