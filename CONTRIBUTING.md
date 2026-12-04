# Contributing to IKEA Speaker Sendspin Bridge

The fork focuses on pairing IKEA Bluetooth speakers and keeping them available to a Sendspin server. See the [README](README.md) for installation and the [shared presets](src/sendspin_bridge/config/speaker-delay-presets.json) for model-specific delay measurements.

## Running locally

Use Python 3.13, Node.js 22, and the uv version pinned in [pyproject.toml](pyproject.toml). A physical playback test needs a Linux host with BlueZ, audio services, and a Bluetooth adapter. Demo mode runs without a speaker.

```bash
uv sync --locked --extra dev
npm --prefix ui ci
```

The development UI proxies API calls to the local demo process. Run these commands in separate terminals.

```bash
DEMO_MODE=true uv run python -m sendspin_bridge
npm --prefix ui run dev
```

## Tests

```bash
uv run python -m pytest -q
npm --prefix ui test
npm --prefix ui run build
```

### Test-Driven Development (TDD)

Use **red/green TDD** for new features and bug fixes:

1. **Red** — Write the test first. Confirm it fails.
2. **Green** — Write the minimal code to make the test pass.
3. **Refactor** — Clean up while keeping tests green.

When fixing a bug, first write a test that reproduces it (red), then fix (green).

**Do not** modify existing tests to make them pass — fix the implementation instead. If a test is genuinely wrong, explain why in the commit message.

### Linting

```bash
uv run ruff check .             # Fast Python linter
uv run ruff format --check .    # Code formatting check
uv run mypy --config-file pyproject.toml src/sendspin_bridge/

# CI also enforces these (driven by uv-pre-commit hooks):
uv lock --check                 # uv.lock matches pyproject.toml
uv export --no-hashes --no-dev --no-emit-project --output-file requirements.txt
                                # requirements.txt regenerates cleanly

# One-time pre-commit setup:
uv tool install pre-commit
pre-commit install
```

For a hardware smoke test, open the add-on through Home Assistant Ingress, scan and pair a speaker, play a Sendspin stream, and check volume, saved settings and idle connection behavior.

## Add-on packaging

[The add-on directory](speaker-bridge/) contains the Supervisor manifest, Dockerfile and self-contained runtime archive. The image uses the pinned upstream audio runtime and overlays the fork's Python application, startup script and built UI. Supervisor builds from this directory.

When packaged inputs change, use Docker with Buildx and run the following from the repository root.

```bash
python3 scripts/build_speaker_addon_bundle.py
python3 scripts/build_speaker_addon_bundle.py --check
```

## Runtime Architecture Touchpoints

Keep the current runtime layering in mind when making code or docs changes:

- `entrypoint.sh` prepares D-Bus/audio, translates Home Assistant add-on options, and then `exec`s `python -m sendspin_bridge`.
- `sendspin_bridge.__main__` is the thin runtime entrypoint; bridge-wide startup sequencing lives in the bridge orchestrator.
- `BridgeOrchestrator` owns runtime bootstrap, channel-aware port defaults, lifecycle publication, web startup, Music Assistant bootstrap, and long-running task assembly.
- `SendspinClient` still owns one speaker lifecycle, but focused subprocess concerns live in `services.subprocess_command`, `services.subprocess_ipc`, `services.subprocess_stderr`, and `services.subprocess_stop`.
- The IPC daemon and bridge daemon run one isolated Sendspin client per speaker. aiosendspin 9 owns Noise transport, persistent identity, and optional pairing; the bridge decodes FLAC to PCM and routes GStreamer through an explicit `pulsesink device=<sink name>`.
- Sendspin PIN pairing is optional and off by default (`SENDSPIN_PAIRING=false`); unpaired access does not disable Noise encryption.
- `state.py` plus the newer lifecycle/read-side services publish startup progress, snapshots, update info, onboarding guidance, recovery guidance, operator guidance, and SSE payloads to the UI/API.
- Treat `/api/diagnostics`, `/api/bridge/telemetry`, `/api/hooks`, `/api/onboarding/assistant`, `/api/recovery/assistant`, and `/api/operator/guidance` as operator-facing contracts when updating docs, support flows, or dashboard UI.
- `DEMO_MODE=true` swaps the hardware/runtime layers for deterministic mocks; use it when you need repeatable screenshot states or to exercise guidance/diagnostics flows without Bluetooth hardware.

---

## Changelog Discipline

`CHANGELOG.md` is read by users and parsed by `scripts/release_notes.py`. The format is [Keep a Changelog 1.1.0](https://keepachangelog.com/en/1.1.0/),
with a small set of project-specific guardrails enforced by
`scripts/lint_changelog.py` (rules **R1–R10** below). The linter runs as
a pre-commit hook and as a CI step in `_lint.yml`.

**Forward-only**: stylistic rules (R5–R8) check only the `[Unreleased]`
block. Historical entries are grandfathered.

### When you add a changelog entry

1. Open `CHANGELOG.md` and place your bullet under `## [Unreleased]`.
2. Use one of the canonical category headings (R5):

   ```markdown
   ## [Unreleased]

   ### Added
   - …

   ### Changed
   - …

   ### Deprecated
   - …

   ### Removed
   - …

   ### Fixed
   - …

   ### Security
   - …
   ```

   Delete the categories you don't use.

3. Run the linter locally (or just commit — the pre-commit hook does
   the same):

   ```bash
   uv run python scripts/lint_changelog.py CHANGELOG.md
   ```

4. On release, move the entries into a dated `## [X.Y.Z] - YYYY-MM-DD`
   section and update the compare-links footer (R10).

### Rules (R1 – R10)

Each rule below tells you the **rule** (imperative), **why**
(rationale + what breaks otherwise), a **counterexample** (what NOT to
write), and the **lint check** that enforces it. Rule IDs match the
linter output; AI agents working in this repo should treat them as
falsifiable invariants and self-correct before committing.

#### R1 — Header references Keep a Changelog 1.1.0

**Rule.** The file header must link to
`https://keepachangelog.com/en/1.1.0/`.

**Why.** The release-notes tool and linter are aligned with KaC 1.1.0 vocabulary
(Added / Changed / Deprecated / Removed / Fixed / Security). An
older link signals an older format and confuses downstream readers.

**Counterexample.** Linking to `1.0.0`.

**Lint check.** `R1`.

#### R2 — Heading shape

**Rule.** Every release heading matches one of these forms:

```markdown
## [Unreleased]
## [X.Y.Z] - YYYY-MM-DD
## [X.Y.Z-rc.N] - YYYY-MM-DD
## [X.Y.Z-beta.N] - YYYY-MM-DD
## [X.Y.Z] - YYYY-MM-DD [YANKED]
```

The bracket token is exactly `Unreleased` or `X.Y.Z[-(rc|beta).N]`.

**Why.** The release-notes parser relies on this shape. Free-form bracket
content such as `## [hotfix-2026-04]` is not recognized.

**Counterexample.** `## [v2.66] - 2026-04-29` (leading `v`,
non-semver).

**Lint check.** `R2`.

#### R3 — `[Unreleased]` carries no date

**Rule.** The `## [Unreleased]` line must not have a date suffix.

**Why.** "Unreleased" is, by definition, undated. A date there means
either the section was already released (and should be renamed) or
the date was copy-pasted by mistake.

**Counterexample.** `## [Unreleased] - 2026-04-29`.

**Lint check.** `R3`.

#### R4 — Released sections carry an ISO 8601 date

**Rule.** Every `## [X.Y.Z…]` section has ` - YYYY-MM-DD` after the
bracket.

**Why.** Users and downstream tooling rely on the date for ordering
and for "what shipped when". A dateless release section reads as
"unfinished".

**Counterexample.** `## [2.66.0]` (no date).

**Lint check.** `R4`.

#### R5 — Bare category headings

**Rule.** Under `[Unreleased]`, every `### …` is one of the bare
canonical categories: `### Added`, `### Changed`, `### Deprecated`,
`### Removed`, `### Fixed`, `### Security`. Nothing else after the
word — no em-dash subtitle, no narrative phrase, no synonym.

**Why.** `scripts/release_notes.py:_iter_section_categories` parses
the entire `### …` line as the category name. A heading like
`### Fixed — Group ID overflow` becomes a category named
`"Fixed — Group ID overflow"`, which doesn't match the canonical set
in `release_notes.py:152`. The result: bullets land at the bottom of
GitHub release notes out of order, separate from real `Fixed` entries.
This was a live regression visible in v2.65.0-rc.x release pages.

Synonyms (`### Improved`, `### Refactored`, `### Tests`,
`### Performance`, `### Notes`, `### Internal`, `### Polish`,
`### Cleanup`) are explicitly forbidden — they fragment release
notes and dilute the canonical taxonomy. If a bullet doesn't fit
Added/Changed/Deprecated/Removed/Fixed/Security, it probably
belongs in the commit message, not the changelog.

**Counterexample.**

```markdown
### Fixed — Group ID no longer overflows the device card
- …

### Improved
- Made things faster.

### Code-review polish
- Tidied helper.
```

**Correct.**

```markdown
### Fixed
- Group ID no longer overflows the device card.

### Changed
- Faster path X (cite measured improvement).
```

**Lint check.** `R5`.

#### R6 — Categories follow canonical KaC order

**Rule.** Under one section, categories appear in canonical order:
**Added, Changed, Deprecated, Removed, Fixed, Security**. Skipping is
fine; reordering is not.

**Why.** Predictable order helps readers scan a release. KaC 1.1.0
spec mandates this ordering, and the linter aligns with the spec.

**Counterexample.**

```markdown
### Fixed
- …

### Added         ← out of order; Added must come first
- …
```

**Lint check.** `R6`.

#### R7 — No private code identifiers in bullets

**Rule.** Under `[Unreleased]`, bullets must not name internal Python
identifiers or file paths. Specifically:

- Python-style private functions (`_underscore_foo`).
- Internal dotted symbols (`ClassName.method`,
  `module.private_helper`).
- File paths (`services/foo.py`, `path/bar.yml`).

**Allowed:**

- Public uppercase config keys (`SENDSPIN_PORT`, `BT_CHURN_THRESHOLD`).
- User-facing files referenced **inside backticks** (e.g.
  `` `pyproject.toml` `` for "edit your `pyproject.toml`").
- URLs and markdown link targets (the linter strips them before
  scanning).

**Why.** Internal symbols rot through refactors. A 2024 changelog
entry that says "fixed `services/old_path.py:_private_helper`" is
useless to a 2026 reader looking at a renamed codebase, and the
information was always more useful in the commit message anyway.
Describe what changed from the **user's** point of view.

**Counterexample.**

```markdown
### Fixed
- `services/ha_publisher.py:_publish_full_state` now mirrors the
  legacy availability topic.
```

**Correct.**

```markdown
### Fixed
- HA dashboards no longer hold a stale availability state for
  devices that subscribed via a pre-2.65 cache.
```

**Lint check.** `R7`.

#### R8 — No process-noise headings

**Rule.** Headings under `[Unreleased]` must not describe the
**process** of the change. Forbidden patterns:

- `Code-review polish`, `Polish`, `Cleanup`
- `Copilot review on PR #N`, `Round 2 fixes`, `Second-round review`
- `Follow-ups on rc.X`, `Internal`, `Tests`

**Why.** A changelog entry exists to tell the user what changed in
their world, not to log the workflow that produced it. "Round 2
review fixes from PR #218" tells the reader nothing actionable. If a
review surfaced a real user-facing bug, file it under `### Fixed`
with a description of the bug. The PR / round metadata lives in
`git log`.

**Counterexample.** `### Fixed — Copilot review on PR #218`.

**Correct.** `### Fixed` + bullet that names the user-visible fix.

**Lint check.** `R8`.

#### R9 — No orphan prose under a section

**Rule.** Between `## [...]` and the first `### Category`, only blank
lines are allowed under `[Unreleased]`. No stand-alone paragraphs, no
bare bullets.

**Why.** `scripts/release_notes.py:_iter_section_categories` only
starts collecting bullets after the first `### Category` heading;
any prose above it is silently dropped. So a "this release adds X"
intro paragraph at the top of a section never appears in the GitHub
release body that users actually read.

**Counterexample.**

```markdown
## [Unreleased]

This release ships the new HA integration with one-click MQTT setup.

### Added
- …
```

**Correct.** Move the intro into a bullet under `### Added` (or
elsewhere), or put it inside a category section.

**Lint check.** `R9`.

#### R10 — Compare-links footer is present

**Rule.** The file ends with at least one `[X.Y.Z]:` link reference
to a GitHub compare URL.

**Why.** Without compare-links, `## [X.Y.Z]` headings are not
clickable on GitHub; readers cannot jump from "what changed" to "the
diff". Run `scripts/lint_changelog.py CHANGELOG.md --fix-footer` to
regenerate the footer from `git tag`.

**Counterexample.** Empty file end.

**Lint check.** `R10`.

### Tooling cheat-sheet

```bash
# Check
uv run python scripts/lint_changelog.py CHANGELOG.md

# Auto-fix the compare-links footer
uv run python scripts/lint_changelog.py CHANGELOG.md --fix-footer

# Mechanical fold of rc.1…rc.N into stable releases (one-off)
uv run python scripts/lint_changelog.py CHANGELOG.md --consolidate-rc

# Dry-run any auto-fix (show diff size, don't write)
uv run python scripts/lint_changelog.py CHANGELOG.md --fix-footer --dry-run
```

---

## Translations

The web interface is translated through JSON files in `ui/src/i18n/locales/`: English is the source, Russian must be complete, and German, Spanish, French, Italian, Japanese, Korean, Turkish and Simplified Chinese are maintained with the community on hosted Weblate. Missing keys fall back to English per key. Fix a translation in its file or on Weblate, add a language by copying `en.json`, then run `npm run check:locales` in `ui/`. Details, the Weblate component settings, plural/tone rules and the Home Assistant language rule: [docs/translations.md](docs/translations.md).

## Branching Strategy

- `main` — stable, always releasable
- Feature branches — branch off `main`, name them `feat/<description>` or `fix/<description>`
- Submit a pull request against `main` when ready

---

## Reporting Bugs & Requesting Features

We use **GitHub Issues** for actionable bug reports and feature requests, and **GitHub Discussions** for questions, ideas, and community help.

### Issues (bugs & features)

Open a new issue using one of the structured templates:

| Template | When to use |
|----------|-------------|
| [🐛 Bug Report](https://github.com/trudenboy/sendspin-bt-bridge/issues/new?template=bug_report.yml) | Something is broken — reproducible unexpected behavior |
| [🔊 Bluetooth & Audio](https://github.com/trudenboy/sendspin-bt-bridge/issues/new?template=bluetooth_audio.yml) | BT pairing failures, no sound, disconnects, codec issues |
| [💡 Feature Request](https://github.com/trudenboy/sendspin-bt-bridge/issues/new?template=feature_request.yml) | Suggest a new feature or enhancement |

**Tips for good bug reports:**
- Prefer the web UI **Submit bug report** flow when possible; it downloads masked diagnostics and pre-fills the GitHub issue body from the current diagnostics and recovery state.
- Include your deployment method (Docker / HA Addon / Proxmox LXC / OpenWrt LXC)
- Paste log output: `docker logs sendspin-client --tail 100` or `journalctl -u sendspin-client`
- For BT/audio issues: include `bluetoothctl info <MAC>` and `pactl list sinks short` output
- Mention your host OS, audio system (PipeWire/PulseAudio), and BT adapter model

### Discussions (questions & ideas)

For questions, setup help, and early-stage ideas — use [GitHub Discussions](https://github.com/trudenboy/sendspin-bt-bridge/discussions):

| Category | When to use |
|----------|-------------|
| 🙏 Q&A | General usage questions and troubleshooting |
| 🔊 Bluetooth & Audio | Speaker compatibility, audio routing, codec questions |
| 🏗️ Deployment | Help with Docker, HA Addon, Proxmox LXC, OpenWrt setup |
| 💡 Ideas | Early-stage feature ideas and brainstorming |
| 🛠️ Show and Tell | Share your setup, config, or creative use case |

---

## Attribution

This project originated from [loryanstrant/Sendspin-client](https://github.com/loryanstrant/Sendspin-client)
and has since grown into a fully independent project. Credit to loryanstrant for the original concept.

When contributing:
- Credit the [Music Assistant](https://www.music-assistant.io/) team for the Sendspin protocol and CLI


---

## Release workflow

- Update `VERSION` and the version in `speaker-bridge/config.yaml` together.
- Move release entries from `[Unreleased]` to the new version in `CHANGELOG.md`.
- Rebuild and verify the runtime archive. Commit it with the release inputs.
- The [image workflow](.github/workflows/speaker-image.yml) validates the archive and publishes the matching image for AMD64 and ARM64.
