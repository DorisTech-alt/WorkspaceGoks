# Goks — Continuation Instructions for OpenAI / Coding Agents

Use this file when resuming work on Goks. The product name is **Goks** (not Cerebrum).

## Repository and current state

- Repository: https://github.com/DorisTech-alt/WorkspaceGoks
- Default branch: `main`
- QA integration branch: `qa/workspacegoks-completion`
- Canonical task tracker: [Issue #33](https://github.com/DorisTech-alt/WorkspaceGoks/issues/33)
- Roadmap: [ROADMAP.md](../ROADMAP.md)

As of 2026-12-26:
- PR #23 (Python Learning Academy runner) is merged into QA.
- PR #24 (image/video generation and Visual Studio starter projects) is merged into QA.
- PR #26 (multi-page responsive Visual Studio and Flutter starter) is merged into QA.
- PR #25 is superseded by PR #26 and is closed.
- PR #32 (Model Store / Ollama storage overview) is open against QA.
- PR #16 (QA completion integration) is open against main.
- Do not confuse a QA-branch merge with a main-branch merge or a released build.

## Required order of work

1. Inspect PR #32, its current head SHA, changed files and latest Actions runs. Run/inspect Python/browser, Windows installer, Android API 26/35 and APK checks for that exact head. Fix failures and rerun. Merge into QA only when required checks are green.
2. Refresh PR #16 from the updated QA branch. Confirm it contains PRs #23, #24, #26 and #32. Inspect its changed files and current head SHA. Re-run the full affected workflow set against this exact head.
3. Merge PR #16 into main only after all required checks pass. If a required workflow is pending, failed, missing, or tied to an older SHA, do not merge.
4. Verify main after merge, then verify real Windows installer build/install/launch and Android APK install/launch on API 26 and API 35. Smoke-test core product paths.
5. Continue the remaining roadmap items in small, reviewable slices. Update ROADMAP.md and Issue #33 after each slice.

## Critical implementation and safety instructions

- Python learner code must run only inside the approved isolated runner. Never add a fallback that executes learner code in the Goks server/main process. Keep network disabled, use non-root, read-only and bounded execution, and clean up timed-out processes/workspaces.
- Before broad Python runner release, complete a dedicated security review covering Docker daemon access, image provenance, immutable digest pinning for base and final images, hostile-code escape attempts, resource/process limits, rate limits, cleanup, and Windows/Linux behaviour.
- Never enable code execution when the reviewed image is missing or its digest is not pinned. Show a clear setup message instead.
- Keep API keys, user/runtime data, local model files, signing certificates and private keys out of Git. Use environment variables or secure OS storage.
- Media URLs must retain the existing HTTPS / exact-loopback validation. Do not weaken host validation or trust arbitrary provider polling URLs. Async polling must remain constrained to the configured provider origin.
- Storefront and form templates are demo front ends until a secure backend is implemented; do not represent demo checkout, RSVP, newsletter or contact forms as production services.
- Preserve model cleanup protections: exact installed model names, app-owned storage boundaries, and no automatic deletion of paused/failed downloads.
- Keep governance/recovery claims honest: local checkpoints do not reverse arbitrary remote GitHub/GitLab, deployment, database or other provider-side effects.

## Product and UX requirements

- Use the name Goks consistently.
- Keep the interface professional, compact and not crowded. Put long explanations in the Guide; use simple English and introduce the correct technical term alongside it.
- Keep dark mode and light mode, with saved preference and sensible first-launch system-theme behaviour.
- Preserve Android-specific responsive navigation and test both supported Android API levels.
- Maintain editable multi-file projects (separate HTML, CSS and JavaScript), multi-page projects, responsive previews, safe live preview and ZIP handoff to VS Code.
- Verify copy/paste, message and chat copy/share, history persistence, retry, provider tool-call compatibility and readable search/provider errors.
- Image and video generation require configured image/video services; do not imply that a text-only chat model can generate media by itself.
- Keep the Design Library's image source, licence and attribution metadata with exported projects.

## Definition of done

A task is done only when:
1. Its implementation exists on the intended branch.
2. Relevant automated tests and platform builds ran against the exact commit and passed.
3. Relevant UI behaviour was checked at the required screen sizes/platforms.
4. Security and data-handling limits are documented.
5. The PR is merged to the intended branch and its evidence is linked from ROADMAP.md and Issue #33.

If a test cannot run in the available environment, state that plainly and leave the item pending. Never fabricate a pass, screenshot, build artifact or release.
