# Goks Product Roadmap

Last updated: 2026-12-28

Tracking issue: [#33 — Finish Goks QA integration and remaining upgrades](https://github.com/DorisTech-alt/WorkspaceGoks/issues/33)

This roadmap is the working plan, not a release promise. Status refers to the actual GitHub target branch; work merged into the QA branch is not yet shipped on `main`.

## Current integration gate

### QA is integrated into main — release verification next

The QA integration branch is merged into `main`. The remaining gate is release verification on the resulting main commit.

1. **Model Store / Ollama overview** — [PR #32](https://github.com/DorisTech-alt/WorkspaceGoks/pull/32) merged into `qa/workspacegoks-completion` and now included on `main`.
2. **QA-to-main completion** — [PR #16](https://github.com/DorisTech-alt/WorkspaceGoks/pull/16) merged into `main` at commit `74ab642` after all required checks passed on head `423433a` (Python/browser, Windows installer, Android API 26 and 35 install/launch, APK, Flutter, and the Studio/chat site smoke). The QA branch and `main` had unrelated histories; `main` was merged into QA (`423433a`) to resolve the conflict while keeping all QA content.
3. **Release verification** — verify the main commit `74ab642` build artifacts, Windows install/launch, and Android install/launch on API 26 and API 35. Run smoke tests for chat, providers/tools, image/video generation, Learning Academy, Model Store and Visual Studio. Live image/video provider generation still requires a configured provider and real credentials; it is not covered by CI.

## Completed on main after QA integration

- [PR #45](https://github.com/DorisTech-alt/WorkspaceGoks/pull/45) — **Visual Studio easy start and template editing.** Added the first-open start panel with quick actions, a searchable/category template gallery and starter projects; inline canvas text editing with sanitized rich-text edits, cancel/save, undo and a template properties panel (reset, choose, duplicate, delete); Birthday invitation and Wedding invitation templates (31 approved templates total); shared anchor reset; starter projects now open the code editor and live preview automatically. Merged at `ca9b9c8` after all seven required checks passed on exact head `57e55bb`: Quality checks (python-and-browser, Flutter starter analysis and widget tests, Android compatibility build, Android 26 and Android 35 install/launch), Android companion APK and Windows installer. Local evidence: 221 unit tests, markup audit, `node --check`, site/chat smoke, manual Chromium VDS checks across all 31 templates and 1440/768/375 layouts. Evidence recorded on [issue #33](https://github.com/DorisTech-alt/WorkspaceGoks/issues/33#issuecomment-8146099363).
- [PR #47](https://github.com/DorisTech-alt/WorkspaceGoks/pull/47) — **Learning Academy course workspace redesign.** Rebuilt “Learn a Language” as a structured course workspace with a category-grouped catalog, course and lesson search, sticky curriculum outline with per-module progress, lesson metadata, course/module progress summaries, course materials (lesson notes, course pack, formula sheet), copyable worked examples, assessed project cards with success criteria and persisted project evidence, previous/next lesson navigation, and persisted last course/lesson. Preserved quiz feedback, editors and approvals/safety boundaries, with responsive and dark-theme layout improvements. Merged at `984aae9` after all seven required checks passed on exact head `5b7f159`: Quality checks (python-and-browser, Flutter starter analysis and widget tests, Android compatibility build, Android 26 and Android 35 install/launch), Android companion APK and Windows installer. Local evidence: 222 unit tests, `node --check static/learning-academy.js`, markup audit (365 ids, 89 form controls, 0 missing image alt labels, 7 inline scripts), and Chromium functional/responsive QA at 1440/768/390. Evidence recorded on [issue #33](https://github.com/DorisTech-alt/WorkspaceGoks/issues/33#issuecomment-8161127816).

## Next — safety and release readiness

- **Python sandbox security review:** verify Docker daemon isolation, reviewed image provenance, immutable base and final image digest pins, network denial, non-root/read-only execution, process and resource limits, timeout cleanup, rate limiting, hostile-code cases, and Windows/Linux behaviour. Do not broadly enable learner code execution until this review passes.
- **Windows release signing:** configure the real publisher certificate and signing workflow; verify signed installer metadata and signature. Keep private keys, certificates and signing secrets out of Git.
- **Model Store reliability:** test Ollama empty, populated, unreachable and partially unavailable states; confirm installed model/GGUF disk totals, safe cleanup, pause/resume and recovery after restart. Preserve exact-name deletion and app-owned path safeguards.

## Planned — learning and creator workflows

- **Learning Academy:** finish interactive exercises, quizzes, practical projects and advanced data-science / machine-learning courses. Keep explanations in simple English while teaching the correct industry terms. Verify that Python practice gives clear setup guidance and never silently runs learner code in the main application process.
- **Visual Studio:** continue professional, uncluttered UI/UX improvements; deepen vector/free-form editing, design-system token binding, reusable component workflows and framework exports. Keep multi-page editing, responsive breakpoints, HTML/CSS/JS source editing, preview, undo/redo and project export stable.
- **Design Library and export:** evaluate React/TypeScript, Tailwind, Godot, Blender, generated test suites, screenshot capture, Git-ready bundles and APK/build-report exports. Treat each as planned until a real generated project is built and validated.
- **Media generation:** end-to-end test configured hosted and local image/video providers, async job polling, secure media URLs, saved outputs and clear provider errors. A normal text-only model is not itself an image or video generator.
- **Chat and provider UX:** regression-test paste, copy/share for messages and full conversations, retry, history persistence, tool-call compatibility across providers, readable search failures, responsive layouts, Help/Settings CSS isolation, Android navigation and light/dark theme.
- **Governance and recovery:** keep versioned rules, research evidence, project preflight, checkpoints, post-change validation and rollback limits clear. Add remote recovery only through safe, provider-specific actions; local ZIP checkpoints cannot reverse arbitrary remote changes.

## Completed in the QA integration branch

These pull requests were merged into `qa/workspacegoks-completion`; they are not independently proof of a merge to `main`. Their inclusion in the main release is gated by PR #16.

- [PR #23](https://github.com/DorisTech-alt/WorkspaceGoks/pull/23) — isolated Python practice, reviewed learning image setup, and expanded Data Science / Machine Learning course material. The dedicated sandbox security review remains outstanding.
- [PR #24](https://github.com/DorisTech-alt/WorkspaceGoks/pull/24) — image/video generation adapters, safer media URL handling, clearer search/provider errors, and editable multi-file starter projects including `Birthday.html`, `Birthday.css`, and `Birthday.js`.
- [PR #26](https://github.com/DorisTech-alt/WorkspaceGoks/pull/26) — multi-page responsive Visual Studio projects and Flutter/Dart starter. PR #25 was superseded by #26 and is closed; do not re-open or duplicate it.

## Working rules

- Use a feature branch or the QA integration branch for implementation; do not push feature work directly to `main`.
- Check the exact PR head and latest workflow run before every merge. A green run from an earlier commit does not validate a newer head.
- Required checks for integration include Python/browser, Windows installer, Android API 26 and 35, APK, and Flutter/container checks when affected.
- Fix failures and rerun affected checks. Do not call a build, test, install or launch successful unless it actually ran and passed.
- Keep runtime data, user files, local models, API keys, certificates and signing secrets out of source commits.
- Update this roadmap and issue #33 with PR/test/release evidence as each item is completed.
