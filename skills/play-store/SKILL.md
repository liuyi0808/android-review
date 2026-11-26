---
name: play-store
description: Google Play submission and compliance audit for personal loan apps targeting Africa and Latin America. Covers organization account verification, market-specific licensing, loan restrictions, permissions, mandatory three-way privacy verification (collection, in-app disclosure, and privacy policy), reviewer access, and general Play publishing requirements.
---

# Google Play Compliance & Launch Checklist

Default scope: **personal loan apps distributed in Africa and Latin America**. Apply global Play rules and assess country-specific rules for each actual target country. Expand geographic scope only when the user explicitly requests it. An app's package-wide Data Safety declaration still covers all applicable versions distributed on Play.

**Policy baseline**: October 29, 2026 policy announcement and November 18, 2026 adaptive quality announcement. Determine each rule’s enforcement date from the official Policy Deadlines or the applicable official release guidance.

### Loan-first decision order

1. Identify the product category and exact countries using Play Console distribution settings, the listing, actual flows and Financial Features Declaration. Record the submitted variant, effective target SDK, and artifact evidence. If the country list is unknown, flag the market assessment as `NEEDS_CONFIRMATION` and continue evaluating global requirements. See `financial-declaration.md` §4.4.
2. Apply the Financial Services prohibitions first (see `permissions.md` §3.1.4). A confirmed, effective loan-banned permission is a `BLOCKER` without a declaration path. A source-only hit, unknown category or unresolved manifest removal is not conclusive.
3. For other restricted permissions, map the runtime flow and data destinations to the actual core use and Play Console declaration. Determine whether alternatives are required or sufficient. Assess restrictions on purpose and data handling separately, even if a permission declaration is approved.
4. For each dated rule record `Effective` or `Upcoming` and its enforcement date. Use the planned submission date if supplied, otherwise the audit date. Upcoming-only issues go in a separate readiness section, not present violations. A currently effective loan, User Data, or Deceptive Behavior violation is still reported under that rule.
5. Check new feature-specific rules (AppFunctions, local network, contact management, eligibility-based subscriptions) only when relevant. Record missing Console/backend or artifact evidence as `NEEDS_CONFIRMATION`; never treat a keyword hit or a clean scan as proof of a verdict.
6. Verify the loan app's **Organization** developer account and identity in Play Console (`deployment.md` §§15.1–15.2). Confirmed ownership by a Personal account is a `BLOCKER` for the covered loan app. Missing account evidence is `NEEDS_CONFIRMATION`. Personal developer account production-access criteria are out of scope. Assess app registration, trader status, reviewer access, memory, DEX optimization and zero-tap restoration separately.

## Execution Contract (MUST read before starting)

Read the **14 policy and audit references** and the [unified report template](references/report-template.md) for every full audit.
"Progressive disclosure" does NOT mean "skip files you think you know" — it means load each file before you make a claim against it, then cite the specific section.

### The Six Rules

1. **All 14 references MUST be loaded.** If a reference does not apply to the target app, the auditor MUST explicitly mark it "Not Applicable" with a one-line reason in the working reference coverage table. Silent skipping is forbidden.

2. **Collect evidence once per submission.** Use the evidence ownership in [Audit Execution](#audit-execution). The lead auditor merges evidence before making final decisions. Use parallel workers only when authorized and available. The same workflow works in one context.

3. **Cite the applicable rule and evidence.** Every finding requires applicable official policy text and the evidence for its application. Apply the [finding format](#finding-format) to each.

4. **Validate audit coverage before delivery.** Complete the [working reference coverage table](#working-reference-coverage-table) for all 14 references and record each independent decision in the report’s section 6. Verify both before delivery.

5. **Read the policy, not just the announcement.** Load the relevant local reference and verify the current official requirement, including linked enforcement dates, tables, FAQs or exceptions that affect the decision. Record scope, effective date, required action, evidence and enforcement consequence. An item labeled a reminder can still carry an account or publishing requirement. Record the date and the official clause, heading, table row or FAQ checked with the source in §7. When official text required for a decision is unavailable, use `NEEDS_CONFIRMATION` and record the attempted source and missing clause. Continue checks with independently verified policy evidence. When the official source omits an exact date or action, record the remaining Console evidence needed.

6. **Judge outcome against policy.** For each finding, use the applicable rule and verified facts.

   - **Declaration evidence**: Use `NEEDS_CONFIRMATION` for the specific conclusion that depends on unavailable declaration, approval or approved scope. Decide independently verifiable duties on their own evidence. For example, unknown `READ_SMS` approval scope is `NEEDS_CONFIRMATION`, while a confirmed violation of the applicable in-app prominent disclosure duty is a separate `BLOCKER`. For financial SMS, apply `permissions.md` §3.1.1 and `spyware-policy.md` §11.4. Financial SMS can qualify for an exception. Verify the app's approved scope for the actual use, including credit assessment or underwriting where relevant. Report verified prohibited sharing of personal or non-financial SMS separately under Spyware.

   - **Outcome and remediation**: Use the `Policy` line for the applicable official requirement. Use `How to Fix` for implementation suggestions such as sender allow-lists, keyword filters and specific APIs. A code pattern is a lead. Verify the reachable behavior and the applicable obligation before making a finding.

### Three-way privacy verification (mandatory within the release audit)

1. **Trace what the submitted build actually collects.** Start from request bodies and all model fields, then trace uploads, identifier and permission reads, local collection, first launch, and SDK initialization and configuration. Read the build configuration, effective manifest when available, and the actual dialog implementation and localized resources. Follow values through wrappers, serializers, maps, and transformations back to their collection paths. Record the actual serialized request key, SDK field name or local identifier alongside the human-readable field meaning. Include SDK collection that bypasses app API requests. Treat scanner hits, permissions and SDK presence as leads until verified. When comparable ordinary-user and review-account flows appear to differ, trace both. A keyword list is a starting point, never a field inventory.
2. **Build one shared field inventory.** Use the submitted build, actual field meaning and applicable disclosure scope to identify a field. Preserve every materially different collection path and its code or verified SDK evidence, trigger, purpose, recipients, and downstream lending or debt-collection use when applicable. Distinct SMS and Call Log fields each get an entry. An App and SDK reading the same device model contribute two paths to one field entry. Keep uncertain paths pending, with the evidence needed to verify them. Use this inventory for Google Play Data Safety, permission, consent and data-handling review.
   For App or SDK identifiers and fingerprint signals, verify scope, persistence, reset behavior, purpose and downstream linkage using [Device identifier review](references/data-privacy.md#542-device-identifier-review) before assigning the disclosure risk category.
3. **Check the actually displayed dialog first.** Verify the applicable app flow, text, locales and display timing, including remote or conditional content when in use. For each confirmed field, record the exact relevant text or the verified gap with the entry point, locale and resource or observed screen. Assess paths independently if they use different disclosures. Record actual differences and unresolved sides on the field row. Apply the official duties in step 5.
4. **Read the production privacy policy first.** After code and dialog review, resolve the production policy sources from the submission materials, production app links or configuration, and the Play Console URL when available. Read the linked pages or supplied production document directly. If the app and Console use different production URLs, check both. If production text is unavailable, read the test or Debug policy and use it for a provisional field-by-field comparison and the §7 content checks. Record the attempted production URL and result, the source environment actually reviewed and its version or access date. Keep production verification pending for a test fallback. When neither environment yields text, mark the policy side pending and continue the audit. Report confirmed findings and the release verdict using the available evidence.
5. **Compare both ways and group by disclosure scope.** Keep one row per actual value. Check the Privacy Policy and Prominent Disclosure & Consent duties independently under `data-privacy.md` §7.2.1. Check what the policy and app disclosure actually communicate and how it compares with data handled in each flow. Group differences by collection and remediation. A confirmed violation is a `BLOCKER`. When an applicable obligation or material handling fact is unresolved, use `NEEDS_CONFIRMATION` with the missing evidence. A field name missing from one text or a sensitive data category alone does not determine severity. Check consent timing, permissions, prohibited handling and Data Safety separately. For field-table references, follow the template’s disclosure scope and evidence identifier format.

## Audit Execution

Agree on the product, build, target markets and available evidence. Collect the following evidence in one pass and reuse it across checks. The lead auditor owns the field inventory and reads the reference for any task they take on directly. When delegating, give each worker its references and evidence scope, request evidence and unnumbered findings, and combine the results before completing disclosure comparisons.

| Scope | Reference files | Evidence to share |
|-------|-----------------|-------------------|
| A — Build and permissions | `build-and-signing.md`, `permissions.md`, `code-audit.md` | Effective artifact, permissions, SDK dependencies and source locations |
| B — Collection and financial requirements | `financial-declaration.md`, `data-privacy.md`, `loan-harassment.md` | Field paths, SDK data and recipients, Data Safety, eligibility, loan terms and market evidence |
| C — Disclosure and behavior | `spyware-policy.md`, `consent-flow.md`, `deceptive-behavior.md` | Actual dialog, user consent and startup order, evidence of the data actually sent, reviewer flow |
| D — Device abuse, IP and restricted content | `device-abuse.md`, `intellectual-property.md`, `restricted-content.md` | Observed behavior and user-facing content |
| E — Listing and deployment | `store-listing.md`, `deployment.md` | Submitted store assets, organization and trader status, reviewer access and technical quality |

When available, run `scripts/audit.sh` with the submitted variant's manifest and runtime dependency evidence, and share its output across scopes. Trace source hits to actual behavior. For runtime UI observations, use the documented test flow and the `android-maestro-e2e` skill when available. Use only Debug on a device or emulator, preserve existing app data, and use test data and authorized sandbox flows for any step that would send data or initiate business. Record the exact build, each device assertion and observed result, and the scenarios that failed, stopped or could not run. Keep artifact, device, Console, backend and policy evidence gaps visible.

## Assemble the release report

Use the report language requested by the user. If none is specified, use the language of the audit request. Follow the [report language and validation rules](references/report-template.md#report-language-and-validation).

1. Reconcile the shared field inventory, verified dialog and the policy source actually read. Record fields whose disclosure matches within the checked evidence scope, including provisional matches against the test policy. Use `NEEDS_CONFIRMATION` for missing evidence required for a decision. If a field already has a confirmed disclosure gap, keep its pending side within that same finding. Record an independent unresolved release requirement once as `NEEDS_CONFIRMATION`. Other applicable checks proceed while confirmation is outstanding.
2. Consolidate findings by actual affected field or behavior, requirement and remediation. A repeated finding from several checks or with several code locations gets one record with all its evidence. Distinct requirements with independent issues, such as unknown SMS approval and confirmed prohibited personal SMS sharing, remain distinct. Cite shared evidence without restating the findings. Retain all policy references for a single issue that satisfies several citations.
3. Apply the [finding format](#finding-format) and [unified report template](references/report-template.md). Put the verdict first, then number deduplicated findings in severity order. Include one five-column field comparison table in §3 for covered, missing and pending fields. Each distinct collected value gets its own row and two disclosure decisions. Merge only equivalent keys or paths for the same value. Use `✅` on covered sides and plain-text finding numbers for confirmed gaps or missing evidence. Keep §2 findings concise using the template’s grouped lines. Use field references in §3 to locate affected rows. Include evidence in the report itself. Put deduplicated public source links in §7 and use plain-text names, field keys, chapter numbers and code locators elsewhere so the document can be imported into Feishu. Do not use local path links, raw URLs in the body, attachment dependencies, or HTML anchors. Use the template’s evidence, policy, remediation and outcome lines for confirmed issues. In §5, summarize the device scope and count verified Debug assertions, and record each passed check with its actual scope and evidence. Use the findings and verified passes for the release checklist.
4. Write one `play-store-audit-report.md` in the current working directory or the user's requested location. Reopen the saved report. Check that its headings and findings are numbered consecutively, each logical issue appears once, every collected field is represented, and the summary totals and checklist agree with the findings. Trace each conclusion and fix back to its cited field, evidence type and location. Run the template’s strict validation command against the report with English schema labels and correct all errors. Reopen any localized deliverable and compare it with the validated report before delivery. Verify the actual official text and evidence during review.

## Finding format

Follow the required labels and evidence types in the [report template](references/report-template.md). Each confirmed issue has an owner, exact edit location, concrete action and evidence-based remediation outcome. Use the template status for any missing outcome evidence. Each pending finding identifies the owner, the missing evidence and how it will decide the result. Use source evidence for reachable code behavior and verify production transmission or Console state with evidence from those environments. Cite disclosure quotes and exact locations. Redact personal records, credentials and private message bodies.

- **Official policy finding:** Give the official source name and the applicable rule on the policy line. Put the observed mismatch on the evidence line. Include the declaration channel, confirmed status or deadline only where it affects the verdict. Use the change line for any implementation suggestion. For privacy findings, explain which disclosure obligation was breached or still needs evidence, and use §3 for field-level details.

| Status | Meaning |
|--------|---------|
| `BLOCKER` | Confirmed violation of an applicable effective official requirement. |
| `WARNING` | Verified non-blocking issue supported by applicable official guidance. |
| `INFO` | Verified informational finding. |
| `NEEDS_CONFIRMATION` | Evidence required to decide an applicable check, listed outside confirmed issue totals. |

---

## Reference File Index (all 14 must be loaded for a full audit)

Read all 14 audit references to assess scope. Mark a reference as "Not Applicable" in the working reference coverage table with a verified reason when its requirements do not apply.

| # | Reference File | Evidence Scope | Sections | Scope |
|---|---------------|----------------|----------|-------|
| 1 | [references/build-and-signing.md](references/build-and-signing.md) | A | 1-2 | Effective target API, submitted AAB, billing, 16 KB compatibility, R8, signing, log guards |
| 2 | [references/permissions.md](references/permissions.md) | A | 3 | Manifest permissions, SMS/Call Log, QUERY_ALL_PACKAGES, photo/video, location (incl. location button), FGS types, alarms, Contacts Permissions (Contact Picker) |
| 3 | [references/financial-declaration.md](references/financial-declaration.md) | B | 4 | Play Console Financial Features Declaration, loan app requirements, country-specific rules |
| 4 | [references/data-privacy.md](references/data-privacy.md) | B | 5-7 | Data Safety form, SDK data audit, account deletion, privacy policy |
| 5 | [references/store-listing.md](references/store-listing.md) | E | 8-9 | Store listing assets, metadata quality, content rating, IARC |
| 6 | [references/deceptive-behavior.md](references/deceptive-behavior.md) | C | 10 | Misleading claims, system UI mimicry, undisclosed data collection, disclosure-vs-reality gap, hidden functionality, ads |
| 7 | [references/spyware-policy.md](references/spyware-policy.md) | C | 11 | Spyware 4 categories — inadequate notice, covert transmission, unrelated collection, SMS exfiltration |
| 8 | [references/device-abuse.md](references/device-abuse.md) | D | 12 | Device settings modification, accessibility abuse, app interference, network abuse |
| 9 | [references/consent-flow.md](references/consent-flow.md) | C | 13 | End-to-end consent flow audit, permission denial handling, disclosure content requirements |
| 10 | [references/loan-harassment.md](references/loan-harassment.md) | B | 14 | Loan app harassment, predatory lending, prohibited data for credit scoring |
| 11 | [references/deployment.md](references/deployment.md) | E | 15-17 | Developer verification, trader status, testing tracks, and technical quality requirements |
| 12 | [references/code-audit.md](references/code-audit.md) | A | 18 | Grep/code audit commands — manifest, code, build config, spyware, device abuse, harassment |
| 13 | [references/intellectual-property.md](references/intellectual-property.md) | D | IP | Trademark, copyright, counterfeit, financial-app brand-misuse risks |
| 14 | [references/restricted-content.md](references/restricted-content.md) | D | RC | Restricted content categories applicable to all apps; loan-app surfaces (strings, notifications, support scripts) |

---

## Working reference coverage table

Fill this table in a temporary Markdown file for the `--coverage` check. Deliver the single audit report with the detailed section 6 checklist. Include all 14 references in the listed order. Cite actual findings (`2.N`) and passed checks (`5.N`), separated by commas.

```markdown
| No. | Reference | Coverage Status | References | Notes |
| --- | --- | --- | --- | --- |
| 1 | build-and-signing.md | <Coverage Status> | <References> | <Explanation> |
| 2 | permissions.md | <Coverage Status> | <References> | <Explanation> |
| 3 | financial-declaration.md | <Coverage Status> | <References> | <Explanation> |
| 4 | data-privacy.md | <Coverage Status> | <References> | <Explanation> |
| 5 | store-listing.md | <Coverage Status> | <References> | <Explanation> |
| 6 | deceptive-behavior.md | <Coverage Status> | <References> | <Explanation> |
| 7 | spyware-policy.md | <Coverage Status> | <References> | <Explanation> |
| 8 | device-abuse.md | <Coverage Status> | <References> | <Explanation> |
| 9 | consent-flow.md | <Coverage Status> | <References> | <Explanation> |
| 10 | loan-harassment.md | <Coverage Status> | <References> | <Explanation> |
| 11 | deployment.md | <Coverage Status> | <References> | <Explanation> |
| 12 | code-audit.md | <Coverage Status> | <References> | <Explanation> |
| 13 | intellectual-property.md | <Coverage Status> | <References> | <Explanation> |
| 14 | restricted-content.md | <Coverage Status> | <References> | <Explanation> |
```

- `Reviewed` references applicable passed checks or findings. Use the linked record for the complete result.
- `Not Applicable` uses `—` for the reference and explains the verified scope in the notes.
- `Incomplete` explains the gap and references a `NEEDS_CONFIRMATION` finding. Keep any confirmed blocker in the release verdict.

Use [report section 6](references/report-template.md) for individual decisions. For market-dependent checks, state the outcome and evidence for each target country. Record applicable enforcement dates and the missing evidence for each pending decision. Check reviewer instructions and gated paths where test access is provided. Check foldable runtime and Console screenshots where applicable.
---

## 19. Launch Day Checklist (Audit Reference)

Use this checklist to verify coverage. Render the final checklist using the report template and derive its status cells from the findings and evidence. Use the named checks in the report template and link shared findings by ID.

```markdown
## Pre-Submit
- [ ] Confirm the mobile submission's effective `targetSdkVersion >= 36`. API 35 or lower is a `BLOCKER` (§1.1).
- [ ] AAB format (not APK)
- [ ] For submissions using Play Billing, verify the resolved library version against the applicable deadline (§1.3)
- [ ] Check the submitted bundle for 16 KB compatibility, including packaged SDK native libraries, and record readiness for the February 1, 2027 update block (§1.5)
- [ ] Where the DEX optimization rule applies, verify all three Play Console metrics against §17.4.2
- [ ] Submitted version code is unused, above the version it replaces and at most 2,100,000,000 (§1.4)
- [ ] If code is obfuscated, check the mapping file for crash deobfuscation
- [ ] SMS/Call Log permissions: either removed, or Permissions Declaration Form submitted with exception approval
- [ ] Personal loan apps: no prohibited permissions (contacts, photos, phone numbers, fine location)
- [ ] For covered loan apps, verify the eight banned permissions against the submitted variant. A picker, location-button flag, or Console declaration does not waive these bans.
- [ ] Where allowed and applicable, check Contact Picker, minimum location scope, the location button flag in the effective manifest and the precise-location declaration, and the actual purpose of location FGS (January 27, 2027; permissions.md §§3.4, 3.6, 3.9).
- [ ] When present, check all-files access (including SDK/partner purpose), and Accessibility approval, designation and disclosure; record readiness for AppFunctions, LAN access and contact management (permissions.md §§3.11–3.13).
- [ ] All foreground services have declared types

## Play Console
- [ ] App is owned by a verified Organization developer account (§§15.1–15.2)
- [ ] App signing configured (Play App Signing)
- [ ] Verify the account-level trader declaration against its deadline in §15.4. For traders, also verify app-level confirmation, self-certification and terms links.
- [ ] Verify the submitted store listing's icon, required phone screenshots and descriptions (store-listing.md §§8.1–8.3)
- [ ] Check the title, icon and developer name for store performance or ranking claims (store-listing.md §8.4)
- [ ] Verify dedicated foldable screenshots for applicable new app submissions, updates and store listing edits from April 2027 (store-listing.md §8.1.1)
- [ ] Financial Features Declaration completed for applicable tracks, even when there are no financial features (§4.1)
- [ ] Content rating questionnaire completed
- [ ] Data Safety covers applicable versions of this package distributed on Play and their actual SDK data flows (§5.2)
- [ ] Privacy policy URL active and linked
- [ ] If account creation is supported, verify in-app and web deletion requests plus server and applicable service-provider handling (§6)
- [ ] Contact email configured
- [ ] Pricing & distribution set (free/paid, target countries, in-app purchases declared)
- [ ] All Permissions Declaration Forms submitted

## Financial App Specific
- [ ] App category = "Finance"
- [ ] Personal loan terms in app description (APR, repayment, representative cost); apply the separate EWA disclosure checklist where relevant (§4.5.1)
- [ ] Confirm exact African and Latin American target countries, lender/facilitator role, applicable licences and Console evidence (§4.4)
- [ ] No personal loan requires full repayment in 60 days or less from issuance, unless a documented exception applies
- [ ] No access to photos/contacts for lending decisions — applies to loan apps, accessory loan/credit apps (calculators, guides), and EWA apps (SMS governed by Section 3.1 exception policy)
- [ ] EWA apps: verify earned-wage scope, repayment conditions, all fees and a representative total-cost example (§4.5.1)

## Spyware & Privacy (Section 11)
- [ ] Prominent disclosure and affirmative consent precede the covered data access or collection, including collection by SDKs
- [ ] Declining or dismissing the prompt leaves consent withheld and prevents processing that requires it
- [ ] Trace SDK data handling against the same disclosure and consent obligations as app code
- [ ] No non-financial or personal SMS history exfiltrated or shared (loan/budgeting apps)
- [ ] Complete the mandatory three-way disclosure verification and derive its checklist status from the issue and field coverage records.
- [ ] No data collection unrelated to app functionality
- [ ] For background data handling, apply User Data, Spyware and any feature-specific disclosure or notification requirement to the observed behavior

## Deceptive Behavior (Section 10)
- [ ] No system UI mimicry
- [ ] No hidden functionality or remote code execution
- [ ] Use the three-way evidence for any independent Deceptive Behavior determination under §10.
- [ ] No behavior changes based on undisclosed server flags
- [ ] Reviewer and production-user loan flows compared for equivalent eligible accounts, locales and product conditions (§10.5).

## Device Abuse (Section 12)
- [ ] No device settings modification
- [ ] No accessibility service abuse; verify applicable Console approval and any required disclosure and consent
- [ ] Distinguish prohibited autonomous behavior from deterministic rules; verify any accessibility-tool exemption and its core assistive purpose (§12.2)
- [ ] No app interference or preventing uninstallation
- [ ] App respects FLAG_SECURE set by other apps (no screen capture of secure content)

## Loan App Harassment (Section 14)
- [ ] No contact access for debt collection
- [ ] No automated messages to user's contacts
- [ ] No threatening/shaming language
- [ ] Prohibited data NOT used for credit scoring

## Consent Flow (Section 13)
- [ ] Consent → Permission → Collection order verified
- [ ] Each permission denial handled gracefully
- [ ] Loading indicator during data uploads
- [ ] Third-party data sharing disclosed

## Policy
- [ ] No deceptive behavior
- [ ] Permissions minimal and justified
- [ ] If account creation is supported, verify accessible deletion paths and associated data handling (§6)
- [ ] Privacy policy matches Data Safety declarations
- [ ] No trademark / copyright / counterfeit issues (IP section) — no unauthorized bank, lender, or regulator logos
- [ ] No restricted content in strings, notifications, or store listing (RC section) — especially no harassing / shaming language in collection notifications

## Testing
- [ ] Internal testing track verified
- [ ] Check the testing track actually used for this release
- [ ] For restricted flows, replay Play Console App access instructions with reusable test credentials (§16.3)
- [ ] Verify foldable Tier 3 with device or emulator evidence for applicable new app submissions and updates from April 2027 (deployment.md §17.5)
- [ ] Pre-launch report reviewed (no critical issues)
- [ ] Tested on Pixel devices
- [ ] No crashes or ANRs above threshold
- [ ] Check Play Vitals memory and the intended bundle's DEX metrics against §17.4; record upcoming gaps, not just R8 flags
- [ ] Where applicable, verify zero-tap sign-in restoration or check Console exemption evidence (§17.4.3)

## Submit
- [ ] Release notes written (what's new)
- [ ] Monitoring dashboards ready
- [ ] Review response team alerted
```

---

## 20. Common Rejection Reasons & Fixes

**How to use this table**: It is a quick reference for the most common compliance paths — NOT a finding template. When drafting an actual finding, use the finding format above and per Rule 6 separate the `Fix` content below into:

- `Required by policy:` — only the outcome-level requirement grounded in the cited text (e.g., the Personal Loans ban on `READ_CONTACTS`).
- `Suggested implementation:` — any specific mechanism listed below (e.g., "switch to Photo Picker", "use Geofence API", "delete the manifest entry") — prefixed "non-policy, auditor's suggestion only".

The `Fix` column may bundle both for brevity; the finding format keeps these fields distinct.

| Rejection | Root Cause | Fix | Priority |
|-----------|-----------|-----|----------|
| Deceptive behavior | Metadata doesn't match functionality | Align descriptions with actual features | BLOCKER |
| Data Safety mismatch | SDK collects data not declared | Audit all SDKs, update Data Safety form | BLOCKER |
| Privacy policy missing/broken | No policy URL or returns 404 | Host policy and link in Console + app | BLOCKER |
| Financial declaration missing | Required by the distribution track and confirmed incomplete in Play Console | Submit the Financial Features Declaration, including a no-features response when appropriate | BLOCKER |
| Incorrect developer account type | Play Console confirms a covered loan app is owned by a Personal account | Publish from an eligible verified Organization account | BLOCKER |
| Loan-banned permission | `READ_CONTACTS`, `ACCESS_FINE_LOCATION` or another listed permission confirmed in the submitted manifest of a covered loan app | Remove the prohibited permission; no general declaration can waive it | BLOCKER |
| SMS/Call Log eligibility | Permission found, but use case or Play Console approval is not verified | Trace actual use and obtain the applicable eligibility and declaration evidence | NEEDS_CONFIRMATION |
| Over-permissioning | Unnecessary permissions | Remove unused permissions from manifest | BLOCKER |
| Account deletion unmet | Confirmed missing required in-app or web request path, or verified failure to delete covered data | Enable requests and delete associated data subject to disclosed legitimate retention | BLOCKER |
| Minimum functionality | The submitted app has only limited functionality or content under the policy | Provide a functioning, meaningful in-app experience | BLOCKER when confirmed |
| Spyware - no consent | Covered data access or collection occurs before required user consent | Gate the affected access or collection on affirmative consent | BLOCKER |
| Spyware - SMS exfiltration | Non-financial or personal SMS history exfiltrated or shared | Stop transmitting non-financial/personal SMS (HOW is the developer's choice — see spyware-policy.md §11.4 two-gate model) | BLOCKER |
| Spyware - covert transmission | SDK transmits covered data before required user consent | Gate the affected transmission on affirmative consent | BLOCKER |
| Consent decline ineffective | Declining or dismissing grants consent or starts processing that requires consent | Preserve the denied state and prevent the covered processing | BLOCKER |
| Required disclosure gap | Evidence confirms a disclosure required by the applicable Google Play policy is missing or incomplete | Correct the affected disclosure | BLOCKER |
| Loan harassment | Contact data used for debt collection | Stop using contact data for collection/harassment (policy outcome); removing READ_CONTACTS is one common implementation | BLOCKER |
| Short-term personal loan | Actual offer requires full repayment in 60 days or less from issuance without a verified exception | Remove the ineligible offer | BLOCKER |
| Hidden loan fees | Required fees omitted from the actual user-facing disclosures | Disclose all required fees | BLOCKER |
| Executable code downloads | Evidence confirms the app or an SDK downloads executable code from outside Google Play | Remove the prohibited download | BLOCKER |
| Possible dynamic code loading | A loader call is found and the code or its source remains unverified | Trace the loader inputs and apply Device and Network Abuse | NEEDS_CONFIRMATION |
| General contacts/location minimum scope | Target API 37+ broad contacts or one-time/infrequent precise location; check the precise-location declaration separately for effective `ACCESS_FINE_LOCATION` | Verify picker or location button suitability, actual use and declaration where required; apply the loan ban separately | Apply the January 27, 2027 date and declaration/evidence gates |
| Geofencing via foreground service | Service actually implements the geofence; January 27, 2027 rule applies | Remove the geofencing FGS use; assess permissions separately | Assess confirmed service behavior |
| Missing FGS type | An actual foreground service in the submitted variant lacks its required valid type on target API 34+ | Declare the valid type and verify the associated Play Console declaration | BLOCKER when confirmed |
| Trademark / copyright infringement | Unauthorized bank, lender, or regulator logo in icon, screenshots, or store listing | Replace with owned or licensed assets; remove brand references | BLOCKER |
| Counterfeit / impersonation | App mimics an established bank or lender | Rebrand so the app does not cause source confusion | BLOCKER |
| Harassing language in strings | Threatening / shaming copy in collection notifications | Rewrite to neutral, factual language | BLOCKER |

---

## 21. Key Policy Deadlines (2025-2027)

| Date | Requirement | Impact |
|------|------------|--------|
| May 28, 2025 | Photo/Video permissions full compliance | App removal if non-compliant |
| May 28, 2025 | Line of credit apps must comply with Personal Loan policy | BLOCKER |
| January 1, 2026 | Age Signals API data use restriction (announced Nov 19, 2025) | Policy enforcement |
| January 28, 2026 | Accessibility API: autonomous action prohibition enforced | Policy enforcement |
| August 31, 2026 | Mobile submissions target API 36+ and applicable Play Billing submissions use version 8+ | Submission requirements |
| November 1, 2026 | General 2026 target API and Play Billing extensions ended | No longer rely on the extensions |
| January 27, 2027 | Contacts and Location minimum scope, geofencing FGS removal, `READ_CALL_LOG` phone account verification removal, ongoing eligibility-based subscription disclosures | Policy enforcement |
| At account creation | New Play developer accounts must declare trader status immediately (§15.4) | Required at onboarding |
| February 1, 2027 | Trader status declaration deadline for existing Play developer accounts | Possible update blocks or global app removal |
| February 1, 2027 | 16 KB memory page compatibility for applicable app updates | Incompatible updates cannot be released |
| February 2027 | Memory and DEX quality requirements for in-scope apps and games | May affect visibility and publishing capabilities |
| April 14, 2027 | AppFunctions API policy | Policy enforcement |
| April 2027 | Foldable Tier 3 for standard apps and dedicated foldable screenshots for applicable submissions and listing edits | Tier 3 can block publication or updates and affect visibility. Screenshots are required for applicable submissions. |
| April 2027 | Zero-tap sign-in restoration for in-scope mobile/tablet apps with sign-in | May affect visibility and publishing capabilities; verify any exemption |
| August 25, 2027 | Local network (target API 37+) and manage contacts (target API 38+) | Policy enforcement |

---

## References

- [Policy Announcement: October 29, 2026](https://support.google.com/googleplay/android-developer/answer/18100766)
- [Trader Status Declaration](https://support.google.com/googleplay/android-developer/answer/17594752)
- [Play Console Technical Quality Requirements](https://support.google.com/googleplay/android-developer/answer/17492799)
- [Google Play Adaptive Quality Standards (November 18, 2026)](https://developer.android.com/blog/posts/google-play-adaptive-quality-standards)
- [Upcoming Sensitive Permissions and APIs](https://support.google.com/googleplay/android-developer/answer/16909972)
- [Policy Announcement: July 15, 2026](https://support.google.com/googleplay/android-developer/answer/17134731?hl=en)
- [Google Play Developer Policy Center](https://play.google/developer-content-policy/)
- [Policy Deadlines](https://support.google.com/googleplay/android-developer/table/12921780?hl=en)
- [Policy Announcements](https://support.google.com/googleplay/android-developer/announcements/13412212?hl=en)
- [Financial Features Declaration](https://support.google.com/googleplay/android-developer/answer/13849271?hl=en) (may redirect — see Financial Services Policy for current guidance)
- [Financial Services Policy](https://support.google.com/googleplay/android-developer/answer/9876821?hl=en)
- [Permissions and APIs that Access Sensitive Information](https://support.google.com/googleplay/android-developer/answer/16585319?hl=en)
- [SMS/Call Log Permission Policy](https://support.google.com/googleplay/android-developer/answer/10208820?hl=en)
- [Permissions and APIs that Access Sensitive Information (Updated)](https://support.google.com/googleplay/android-developer/answer/16558241?hl=en)
- [QUERY_ALL_PACKAGES Permission Policy](https://support.google.com/googleplay/android-developer/answer/10158779?hl=en)
- [Photo and Video Permissions Policy](https://support.google.com/googleplay/android-developer/answer/14115180?hl=en)
- [Foreground Service Requirements](https://support.google.com/googleplay/android-developer/answer/13392821?hl=en)
- [Account Deletion Requirements](https://support.google.com/googleplay/android-developer/answer/13327111?hl=en)
- [Data Safety Form Guide](https://support.google.com/googleplay/android-developer/answer/10787469?hl=en)
- [Android Developer - Foreground Service Types](https://developer.android.com/develop/background-work/services/fgs/service-types)
- [Policy Announcement: April 10, 2025](https://support.google.com/googleplay/android-developer/answer/15899442?hl=en)
- [Policy Announcement: July 17, 2024](https://support.google.com/googleplay/android-developer/answer/14993590?hl=en)
- [Policy Announcement: July 10, 2025](https://support.google.com/googleplay/android-developer/answer/16296680?hl=en)
- [Policy Announcement: April 15, 2026](https://support.google.com/googleplay/android-developer/answer/16926792?hl=en)
- [Understanding restricted permissions with minimum scope alternatives](https://support.google.com/googleplay/android-developer/answer/16935362?hl=en)
- [Contact Picker: Privacy-First Contact Sharing — Android Developers Blog](https://android-developers.googleblog.com/2026/03/contact-picker-privacy-first-contact.html)
- [Redefining Location Privacy — Android Developers Blog](https://android-developers.googleblog.com/2026/03/location-privacy.html)
- [Android Developer - Default Handlers](https://developer.android.com/guide/topics/permissions/default-handlers)
- [Spyware Policy](https://support.google.com/googleplay/android-developer/answer/9888380?hl=en#spyware)
- [Understanding Spyware Policy](https://support.google.com/googleplay/android-developer/answer/14745000?hl=en)
- [Deceptive Behavior Policy](https://support.google.com/googleplay/android-developer/answer/16680223?hl=en)
- [Device and Network Abuse Policy](https://support.google.com/googleplay/android-developer/answer/16559646?hl=en)
- [User Data Policy](https://support.google.com/googleplay/android-developer/answer/10144311?hl=en)
- [Prominent Disclosure Requirements](https://support.google.com/googleplay/android-developer/answer/11150561?hl=en)
- [Personal Loans Policy](https://support.google.com/googleplay/android-developer/answer/9876821?hl=en#personal-loans)
- [Stalkerware Policy](https://support.google.com/googleplay/android-developer/answer/10065570?hl=en)
- [Intellectual Property Policy](https://support.google.com/googleplay/android-developer/answer/9888072?hl=en)
- [Google Play Restricted Content](https://support.google.com/googleplay/android-developer/topic/9877466?hl=en)

---

*For OWASP-level code security audit, see the `security-audit` skill.*
