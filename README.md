# Android Review

Expert-level Android code review across six domains: architecture, Compose UI, Kotlin quality, performance, security, and Google Play compliance with integrated privacy verification. Each skill runs a structured audit, searches for anti-patterns, and produces actionable findings with severity ratings.

Works with both **Claude Code** (as a plugin) and **Codex CLI** (as skills). The `skills/` directory is the single source of truth for both — see [AGENTS.md](AGENTS.md) for the agent-facing guide.

Built for Android teams writing Kotlin and Jetpack Compose.

## Skills

| Skill | What it audits | Output prefix |
|-------|---------------|---------------|
| **architecture** | Clean Architecture layers, MVVM/MVI, Hilt DI, modularization, error handling | `[ARCH-*]` |
| **compose-ui** | State management, side effects, navigation, Material 3 theming, accessibility | `[COMPOSE-*]` |
| **kotlin-quality** | Coroutines, Flow, null safety, type design, collections & functional patterns | `[KT-*]` |
| **performance** | Startup time, recomposition waste, memory leaks, ANR, battery drain | `[PERF-*]` |
| **play-store** | Build config, permissions, Data Safety, financial app declarations, spyware policy | `[GP-*]` |
| **security-audit** | OWASP MASVS v2.0 — storage, crypto, auth, network, platform, code, resilience, privacy | Severity-based |

Each skill uses progressive disclosure: a concise SKILL.md drives the review process, with detailed reference files loaded only when the audit reaches that topic.

## Installation

### Claude Code

```bash
claude plugin marketplace add liuyi0808/android-review
claude plugin install android-review
```

Verify by starting a new Claude Code session. The six skills should appear in the available skills list.

Update with:

```bash
claude plugin marketplace update android-review
claude plugin update android-review
```

### Codex CLI

```bash
codex plugin marketplace add https://github.com/liuyi0808/android-review
codex plugin add android-review@android-review
```

Restart Codex CLI and confirm the six skills appear in its available-skills list.

Alternatively, point Codex at the repo directly via the root [AGENTS.md](AGENTS.md), which documents when each skill applies.

## Usage

Skills are invoked automatically when Claude Code detects a matching context, or you can trigger them directly:

```
Review the architecture of this project
```

```
Run a security audit on the authentication module
```

```
Check this app for Play Store compliance
```

```
Audit Compose UI code in the feature/home module
```

```
Run a performance audit — cold start is over 1 second
```

```
Run a privacy compliance audit on this loan app
```

### What a review looks like

Each skill produces structured findings:

```
[ARCH-LAYER-001] severity: HIGH
location: data/repository/UserRepositoryImpl.kt:42
issue: Domain layer imports Android framework class (android.content.Context)
fix: Inject an interface that wraps Context-dependent operations
```

```
[PERF-STARTUP-003] impact: CRITICAL
location: MyApplication.kt:18
issue: Synchronous database init in Application.onCreate blocks cold start
fix: Move to background thread or use App Startup lazy initialization
```

```
[GP-PRIVACY-002] status: BLOCKER
location: AndroidManifest.xml
issue: READ_CONTACTS permission declared but not listed in Data Safety form
fix: Either remove the permission or update the Data Safety declaration
```

## Structure

```
android-review/
├── AGENTS.md                    # Agent-facing guide (Codex CLI + generic agents)
├── .claude-plugin/
│   ├── plugin.json              # Claude Code plugin metadata
│   └── marketplace.json         # Claude Code marketplace registration
├── .github/
│   └── workflows/
│       └── release.yml          # Auto-create GitHub Release on tag push
├── scripts/
│   └── release.sh               # Version bump + tag + push
├── skills/                      # Single source of truth for both platforms
│   ├── architecture/
│   │   ├── SKILL.md             # Clean Architecture, MVVM/MVI, Hilt DI
│   │   └── references/          # 6 detailed reference docs
│   ├── compose-ui/
│   │   ├── SKILL.md             # Jetpack Compose, Material 3
│   │   └── references/          # 5 detailed reference docs
│   ├── kotlin-quality/
│   │   ├── SKILL.md             # Coroutines, Flow, null safety, types, collections
│   │   └── references/          # 5 detailed reference docs
│   ├── performance/
│   │   └── SKILL.md             # 7-category performance audit
│   ├── play-store/
│   │   ├── SKILL.md             # Google Play compliance and upcoming requirements
│   │   ├── scripts/             # Audit entry point, evidence parser, and regression tests
│   │   └── references/          # 14 audit references and the unified report template
│   └── security-audit/
│       ├── SKILL.md             # OWASP MASVS v2.0 audit
│       └── references/          # 8 detailed reference docs
├── RELEASE-NOTES.md
├── LICENSE
└── README.md
```

## Skill Details

### architecture

Reviews Android app structure against Clean Architecture standards.

**Checks:**
- Three-layer dependency rule (Presentation -> Domain -> Data, never reversed)
- One ViewModel per screen with immutable UiState
- Single-purpose UseCases with `operator fun invoke`
- Repository pattern with separate DTO/Entity/Domain Model mappers
- Hilt scoping (`@Binds` vs `@Provides`, correct `@InstallIn`)
- Module boundaries and circular dependency detection
- Error handling via `Result<T>` with domain exception mapping

### compose-ui

Reviews Jetpack Compose code against Material 3 best practices.

**Checks:**
- State hoisting and `collectAsStateWithLifecycle` usage
- Side effect correctness (LaunchedEffect keys, DisposableEffect cleanup)
- Type-safe navigation (Navigation Compose 2.8+)
- Theming compliance (no hardcoded colors, dark theme, dynamic colors)
- Accessibility (content descriptions, 48dp touch targets, 4.5:1 contrast)
- Animation API selection and reduced-motion support
- Composable function signature conventions

### kotlin-quality

Reviews Kotlin code for idiomatic patterns, safety, and correctness across five categories.

**Checks:**
- Coroutines: no `GlobalScope`, structured concurrency, exception handling, Dispatcher matching
- Flow: lifecycle-aware collection, `MutableStateFlow` encapsulation, `catch`/`flowOn` positioning
- Null safety: no unjustified `!!`, `lateinit` restrictions, safe casts, flattened null chains
- Type design: exhaustive sealed `when`, `value class` wrappers, immutable `data class`, no `Pair` in API
- Collections: no side effects in `map`, immutable public collections, `asSequence()` for large chains

### performance

Runs a 3-phase audit: triage applicable categories, parallel anti-pattern scan, structured report.

**Categories and thresholds:**

| Metric | Target | Critical |
|--------|--------|----------|
| Cold start | < 500 ms | > 1000 ms |
| Warm start | < 300 ms | > 600 ms |
| ANR rate | < 0.47% | > 1% |
| Crash rate | < 1.09% | > 2% |

**Scans for:** heavy `Application.onCreate`, unstable Compose parameters, Context leaks in singletons, `SharedPreferences.commit()` on main thread, missing Paging 3, absent baseline profiles, AlarmManager misuse.

### play-store

Comprehensive pre-submission audit covering 18+ Google Play policy areas, with a focus on personal loan apps. Enforcement dates and scope are tracked per requirement.

**Key deadlines tracked:**

| Deadline | Policy |
|----------|--------|
| May 28, 2025 | Photo/Video permissions full compliance; line of credit → Personal Loan policy |
| January 2026 | Age Signals API and Accessibility API autonomous action |
| March 4, 2026 | Updated Developer Program Policies full enforcement |
| August 31, 2026 | Mobile submissions target API 36+ and applicable Play Billing submissions use version 8+ |
| November 1, 2026 | General 2026 target API and Play Billing extensions ended |
| January 27, 2027 | Contacts and Location minimum scope, geofencing FGS removal, `READ_CALL_LOG` phone account verification removal, eligibility-based subscription disclosures |
| At account creation | New Play developer accounts must declare trader status immediately |
| February 1, 2027 | Trader status declaration deadline for existing Play developer accounts |
| February 1, 2027 | 16 KB memory page compatibility required to release applicable updates |
| February 2027 | Play Vitals memory and DEX optimization requirements for in-scope apps and games |
| April 14, 2027 | AppFunctions policy, when the app exposes functions |
| April 2027 | Foldable Tier 3 for standard app submissions and updates, plus dedicated foldable screenshots for new apps, updates and store listing edits |
| April 2027 | Zero-tap sign-in restoration for in-scope apps with sign-in; regulatory exemptions require a Play Console request |
| August 25, 2027 | Local network (target API 37+) and manage contacts (target API 38+) |

**Default loan audit scope** is Africa and Latin America. Verify the Play Console Organization account, Financial Features Declaration and requirements in each actual distribution country. Kenya and Nigeria have specific Play documentation checks. Apply the applicable local requirements in each Latin American market. Personal developer account production-access criteria are out of scope.

**Loan-first verdicts:** Verify the product category and submitted merged manifest before enforcing the loan permission bans. SMS/Call Log use, Accessibility, and other restricted capabilities require runtime and declaration evidence as applicable. Use source matches in `audit.sh` as review leads for Google Play policy findings. Base verdicts on applicable official rules and their effective dates.

Run the automated checks with Bash and Python 3 (standard library):

```bash
bash skills/play-store/scripts/audit.sh /path/to/android-project
bash skills/play-store/scripts/audit.sh /path/to/android-project --manifest /path/to/merged/AndroidManifest.xml
```

Use `--manifest` with the merged or packaged text XML for the submitted mobile variant. The scanner reports `BLOCKER` for a resolved `targetSdkVersion` below 36 and `NEEDS_CONFIRMATION` when the effective value is unavailable. The default source scan lists explicit permission removals separately and leaves variant manifest merging for follow-up. Credential, URL query, and foreground-service code evidence report file and line only. Verify whether a URL carries sensitive data and whether the service reached by a foreground call has the correct type in the merged manifest. Credential-like literals, signing password candidates, and `FLAG_SECURE` clearing calls require further review. Exit `0` means no automated blockers, `1` means at least one automated blocker, and `2` means an argument or evidence read error.

Provide `--runtime-dependencies /path/to/gradle-report.txt` with the submitted variant’s Gradle runtime dependency report to help identify attribution SDKs and investigate their data handling.

Findings use `BLOCKER`, `WARNING`, and `INFO`. `NEEDS_CONFIRMATION` identifies an item that requires additional evidence. The automated scan is one input to the full compliance verdict.

**Three-way privacy verification** is part of the release audit. Trace actual App and SDK collection, check the displayed disclosure, and read the production privacy policy. If production text is unavailable, compare against the test policy and record the production evidence still needed. Google Play checks reuse the same evidence. Assess the applicable Google Play requirements for the privacy policy and prominent in-app disclosure independently. Use `BLOCKER` for confirmed violations of applicable requirements and `NEEDS_CONFIRMATION` when applicability or a material fact is unresolved. Group findings by collection flow, disclosure scope, and remediation. Keep one row for each collected field with both disclosure results.

The unified `play-store-audit-report.md` presents confirmed findings with evidence, applicable policy, remediation and the recorded outcome. Its five-column field comparison table uses `✅` for covered disclosure and plain-text finding numbers. Public sources appear together at the end so the report can be imported into Feishu. Number findings after deduplication. Give each passed check its own evidence ID and cite those IDs or finding numbers in the working reference table and release checklist. Section 6 lists each required decision, its evidence scope and remaining verification. Section 5 summarizes the device scope, scenarios that could not be verified and the number of passed Debug checks. The count matches the `[Debug Device Test]` evidence rows. Each other passed check identifies its own scope and evidence. Deliver the report in the language requested by the user. Use the [English validation schema](skills/play-store/references/report-template.md#report-language-and-validation) and temporary reference coverage table with `python3 -B skills/play-store/scripts/validate_report.py --compact --coverage <working-coverage-path> <schema-report-path>`. Check any localized deliverable against the validated report.

### security-audit

Audits against all 8 OWASP MASVS v2.0 categories with CWE references.

**Categories (51 checklist items):**
- **STORAGE** — EncryptedSharedPreferences, no plaintext secrets, backup restrictions
- **CRYPTO** — AES-256-GCM via Keystore, no hardcoded keys, unique IVs
- **AUTH** — Biometric CryptoObject, short-lived tokens, session invalidation
- **NETWORK** — Certificate pinning, no TrustManager bypass, TLS 1.2+
- **PLATFORM** — Exported component permissions, PendingIntent immutability, WebView hardening
- **CODE** — R8 enabled, log guards, no debug artifacts in release
- **RESILIENCE** — Root/debugger/tamper detection, Play Integrity API
- **PRIVACY** — Data minimization, granular consent, GDPR/CCPA deletion

## Releasing

Versions follow [semver](https://semver.org/). The `plugin.json` version, git tag, and GitHub Release are kept in sync.

**To release a new version:**

Update `RELEASE-NOTES.md`, then run the scanner regression suite before committing the release changes.

```bash
bash skills/play-store/scripts/tests/audit-policy.sh
./scripts/release.sh 2.0.0
```

This will:
1. Validate you are on `main` with a clean working tree
2. Update the version in `plugin.json` and `marketplace.json` and commit any version changes
3. Tag the version and push
4. GitHub Actions automatically creates a Release from the tag

See [RELEASE-NOTES.md](RELEASE-NOTES.md) for the full changelog.

## Requirements

- Claude Code CLI **or** Codex CLI
- An Android project using Kotlin and Jetpack Compose
- Bash and Python 3 for the optional Play Store scanner and its regression suite

## Contributing

1. Fork the repository
2. Create a feature branch
3. Submit a pull request

Skill files live under `skills/<skill-name>/`. Each skill has a `SKILL.md` that drives the review and a `references/` directory for detailed guidance.

## License

MIT
