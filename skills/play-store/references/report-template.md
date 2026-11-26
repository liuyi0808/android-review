# Play Store Release Audit Report Template

Deliver `play-store-audit-report.md` with the seven level-two headings below in this order. Use a single contiguous Markdown table for each table. Escape literal pipes in cells as `\|`. Write `None` when sections 2, 3, 4 or 7 have no entries. Always include the device summary in section 5 and write `None` if there are no passed checks. Deduplicate and sort findings by severity before numbering them.

```markdown
# [App Name] Google Play Release Audit Report

## 1. Release Verdict

- **Release Verdict**: <Release Blocked, Needs Confirmation, or Ready to Submit>
- **Finding Counts**: BLOCKER: 0 | WARNING: 0 | INFO: 0 | NEEDS_CONFIRMATION: 0
- **Audit Scope**: <audit date, package, version and version code, build variant and evidence, target countries, devices, screens and Console areas actually checked>
- **Privacy Policy**: Production · <production source read, version or access date>

## 2. Findings

### 2.1 [BLOCKER] <Specific issue>

- **Evidence**: [Source Code] <actual behavior, evidence locator, `actual_request_key` and gap>
- **Policy**: Google Play User Data · In-App Prominent Disclosure · <applicable duty and why it applies>
- **How to Fix**: <change location and action>
- **Remediation Outcome**: Pending Remediation · <current result or missing evidence>

## 3. Data Collection Comparison

<Summarize dialog entry points, languages, resources or observed screens, the production text version, sections matching the categories and evidence coverage.>

| Category | Field and Identifier | In-App Dialog | Production Privacy Policy | Result and References |
| --- | --- | --- | --- | --- |
| SMS History | **<Field meaning>** (`<actual_request_key>`) | Missing · <checked text or locator> | Needs Confirmation · <missing evidence> | 2.1 BLOCKER |
| <Category> | **<Field meaning>** (`<actual_request_key>`) | ✅ | ✅ | Covered |

## 4. Upcoming Requirements

| Requirement | Scope | Effective Date | Evidence | Preparation |
| --- | --- | --- | --- | --- |

## 5. Passed Checks

- **Device Tests**: <count> passed · <Debug variant and version, device/API and scenarios run, failed or not executed. If none ran, enter 0 and explain why.>

| ID | Check | Scope | Passing Evidence |
| --- | --- | --- | --- |
| 5.1 | <One specific check> | <build variant, device scenario or Console scope> | [Packaged Artifact] <location and actual result> |

## 6. Release Checklist

| Check | Status | References | Notes |
| --- | --- | --- | --- |
| Submission Target API | <status> | <IDs or —> | <scope and evidence result> |
| App Bundle and Signing | <status> | <IDs or —> | <scope and evidence result> |
| Release Version Code | <status> | <IDs or —> | <scope and evidence result> |
| 16 KB Page Compatibility | <status> | <IDs or —> | <scope and evidence result> |
| Play Billing | <status> | <IDs or —> | <scope and evidence result> |
| Loan-Prohibited Permissions | <status> | <IDs or —> | <scope and evidence result> |
| SMS and Call Log Permission Approval | <status> | <IDs or —> | <scope and evidence result> |
| SMS Content Handling | <status> | <IDs or —> | <scope and evidence result> |
| Installed-App Visibility | <status> | <IDs or —> | <scope and evidence result> |
| Location Permissions | <status> | <IDs or —> | <scope and evidence result> |
| Photo and Storage Access | <status> | <IDs or —> | <scope and evidence result> |
| Foreground Service Types | <status> | <IDs or —> | <scope and evidence result> |
| Full-Screen Intents | <status> | <IDs or —> | <scope and evidence result> |
| Accessibility and Device Abuse | <status> | <IDs or —> | <scope and evidence result> |
| Device Identifier Use and Linkage | <status> | <IDs or —> | <scope and evidence result> |
| Public Exposure of Financial and Government ID Data | <status> | <IDs or —> | <scope and evidence result> |
| Third-Party SDK Data Handling | <status> | <IDs or —> | <scope and evidence result> |
| In-App Privacy Disclosure | <status> | <IDs or —> | <scope and evidence result> |
| Consent and Permission Timing | <status> | <IDs or —> | <scope and evidence result> |
| Privacy Policy Content and Access | <status> | <IDs or —> | <scope and evidence result> |
| Account Deletion | <status> | <IDs or —> | <scope and evidence result> |
| Finance Category and Published Loan Terms | <status> | <IDs or —> | <scope and evidence result> |
| Actual Loan Offers and Repayment Terms | <status> | <IDs or —> | <scope and evidence result> |
| Debt Collection | <status> | <IDs or —> | <scope and evidence result> |
| Store Listing Assets and Metadata | <status> | <IDs or —> | <scope and evidence result> |
| Reviewer and User Flow Consistency | <status> | <IDs or —> | <scope and evidence result> |
| Intellectual Property | <status> | <IDs or —> | <scope and evidence result> |
| Restricted Content | <status> | <IDs or —> | <scope and evidence result> |
| Organization Account Type | <status> | <IDs or —> | <scope and evidence result> |
| Organization Identity Verification | <status> | <IDs or —> | <scope and evidence result> |
| Package Registration | <status> | <IDs or —> | <scope and evidence result> |
| Distribution Countries | <status> | <IDs or —> | <scope and evidence result> |
| Operating Licenses | <status> | <IDs or —> | <scope and evidence result> |
| Financial Features Declaration | <status> | <IDs or —> | <scope and evidence result> |
| Data Safety Declaration | <status> | <IDs or —> | <scope and evidence result> |
| IARC Content Rating | <status> | <IDs or —> | <scope and evidence result> |
| Reviewer Access | <status> | <IDs or —> | <scope and evidence result> |
| Trader Status Declaration | <status> | <IDs or —> | <scope and evidence result> |
| Memory Thresholds | <status> | <IDs or —> | <scope and evidence result> |
| DEX Optimization | <status> | <IDs or —> | <scope and evidence result> |
| Zero-Tap Sign-In Restoration | <status> | <IDs or —> | <scope and evidence result> |
| Foldable Readiness | <status> | <IDs or —> | <scope and evidence result> |

## 7. Public Sources

- [Google Play User Data](https://support.google.com/googleplay/android-developer/answer/10144311) · Verified <YYYY-MM-DD> · <official clause, heading, table row or FAQ checked>
- [<Other public source name>](https://example.com/source)
```

## Report Language and Validation

- Write the delivered report in the language requested by the user. If the user does not specify a language, use the language of the audit request. Keep quoted app and policy text in its original language. Preserve finding IDs, severity codes, technical identifiers, evidence locators, dates and source URLs.
- Use the English schema shown above for the strict validation input, including the fixed headings, labels, table headers and status values. Audit prose can already use the requested language. Save the working reference coverage table in a temporary Markdown file and run `python3 -B scripts/validate_report.py --compact --coverage <working-coverage-path> <schema-report-path>` from the skill directory.
- Translate the user-facing headings, labels and status descriptions after strict validation when the requested language calls for it. Reopen the localized report and check that the findings, field rows, release checklist decisions, references, verification records, totals and verdict match the validated report. Deliver one report in the selected language. Keep any additional validation input as a temporary working file.

## Evidence and Remediation

- Start each finding with `Evidence` and `Policy`. Follow confirmed issues with `How to Fix` and `Remediation Outcome`. Follow pending findings with `Evidence Needed`. Keep each line concise. Write `Policy` as `Section 7 source name · applicable requirement` and separate multiple source names with a comma and a space. Include the rule, declaration status or deadline that affects the decision. For `BLOCKER`, `WARNING` and `INFO`, add ` · Verified YYYY-MM-DD · <official clause, heading, table row or FAQ checked>` in §7 to each official source cited by that finding. Use the date the official text was read and identify the relevant provisions. If the required official text cannot be verified, record the attempt, missing clause and decision criteria under `NEEDS_CONFIRMATION`.
- Label evidence as `[Source Code]`, `[Packaged Artifact]`, `[Debug Device Test]`, `[Public Page]`, `[Play Console]`, `[Backend]`, `[SDK Documentation]` or `[Evidence Collection Record]`. Locate it with a project-relative path, filename and line, resource key, section number, or Console path containing `→`. Put code and file locators in backticks. Describe the observed facts directly in the report. Source can establish reachable behavior. Use production or backend evidence for production transmission or state. Document any unsuccessful evidence collection attempt and its result.
- For `BLOCKER` and `WARNING`, use `How to Fix` to specify the modification and its location. Use backticked code or resource locators, section numbers or interface paths with `→`. Pair each action with its location. For restricted data, verify purpose and eligibility before recommending removal, narrower access or disclosure. For `NEEDS_CONFIRMATION`, describe the missing material and decision criteria in `Evidence Needed`. For `INFO`, record the evidence and relevant scope.
- State the audited version in section 1. Format `Remediation Outcome` as `status · details`. Use `Pending Remediation` if no outcome is available and `Remediation Needs Confirmation` if a change is reported but evidence is insufficient. Use `Partially Remediated` or `Remediated` when verified and state the evidence type, location, version or scope, and observed change. For partial remediation, identify the remaining gap. Exclude `Remediated` findings from open counts and record verified passing evidence in section 5.

## SMS and Call Log Permissions Declarations

- Use the applicable official SMS and Call Log permission policy. Use `NEEDS_CONFIRMATION` when approval, purpose or scope remains unverified. Use `Evidence Needed` to name the declaration and purpose records required.
- Use `BLOCKER` when a required declaration is verified as missing, rejected or outside the approved scope, or when the verified use is explicitly prohibited. For declaration gaps, give `[Play Console]` evidence identifying the app and permission. For prohibited use, state what the rule explicitly prohibits and why it applies. Examples in an exception table do not establish a prohibition.
- When actual use matches the approved scope, record the verified check in section 5. Evaluate sharing of non-financial or personal SMS separately under Spyware and evaluate disclosure separately under User Data.

## Field Verification and Deduplication

- Check the privacy policy and in-app prominent disclosure independently for applicability and coverage. Describe the gap affecting each finding and retain field-level details in section 3. Use `BLOCKER` for a confirmed violation of an applicable official duty. Use `NEEDS_CONFIRMATION` when scope or a material fact is missing. Missing declaration or approval evidence affects only the decision that depends on it.
- For disclosures referenced from section 3, format `Policy` as `source name · In-App Prominent Disclosure · applicable requirement` or `source name · Privacy Policy · applicable requirement`. When the finding covers both, use `In-App Prominent Disclosure, Privacy Policy` and explain each duty. In `Evidence`, use the field's backticked identifier from the table, or the backticked field meaning if there is no technical key. Cite the relevant duties separately for approval, consent timing and identifier linkage.
- Use one five-column table for App and SDK fields, including covered, missing and pending entries. Write ``Field meaning (`actual_key`)``, one distinct collected value per row. Use a comma and a space between separately backticked equivalent keys. Keep fields such as first installation time, last update time, brand, manufacturer, contact name and contact number in separate rows. Qualify generic keys with the request path or model. When a key is unavailable, write `No Technical Key: reason`, `SDK Key Undisclosed: identifiable field`, or `Needs Confirmation: missing evidence` in parentheses. Consider timing, purposes and recipients in each scenario. Put the decisive evidence in the relevant finding or passed check. Describe shared text and disclosure locations above the table.
- Write only `✅` in a covered dialog or policy cell. Otherwise use `Generic · observed fact`, `Missing · observed fact`, `Needs Confirmation · missing evidence` or `Not Applicable · scope reason`. Preserve the wording checked, resource name, chapter or other evidence locator. Verify first launch and separate scenarios independently. Keep the two statuses when one side has a gap and the other lacks evidence.
- Use the category column for the actual type of data. `Missing` and `Generic` describe the comparison. When applicability remains unresolved, refer to the appropriate `2.N Needs Confirmation` finding.
- Prefer the production text. If unavailable, use `Test Fallback ·` in the summary and record the unavailable production entry point, the failure, the test source and date, and `Production Needs Confirmation 2.N` for the follow-up. If neither text is available, use `Unavailable ·` and document the attempts, gap and follow-up. Keep the production cells marked `Needs Confirmation` and document provisional test comparisons where relevant. If confirmed inapplicable, use `Not Applicable ·` and give the reason. List public URLs in section 7.
- Use `2.N BLOCKER`, `2.N WARNING`, `2.N Needs Confirmation`, `Covered` or `Not Applicable` in the last column. Write `Not Applicable` if both sides are inapplicable, and `Covered` if one side is covered and the other is inapplicable. For a gap or unresolved result, the main reference must match the same field and affected disclosure side. Prefer the confirmed disclosure finding. After a period and a space, optionally add a secondary finding ID and its actual severity, such as `2.5 Needs Confirmation` for the other side or `2.7 INFO` for an independent identifier observation. Separate multiple references with `. ` and cite each finding once per row. Group findings for the same collection behavior and remediation scope. Keep authentication, manual application entry, emergency contacts, loan confirmation and device reporting separate when the check or fix differs. Use the last-column references to trace affected fields. Decide permission approval, purpose and consent timing under their own duties.

## Numbering and Delivery

- Each section 5 row represents a distinct check with an expected outcome verified by evidence. Use `[Debug Device Test]` for device rows and include the scenario, observed assertion and test record locator. Count each distinct assertion once, including when repeated or checked on multiple devices. The device summary count must match the number of `[Debug Device Test]` rows. Summarize applicable scenarios that failed, stopped or were not run and cite an associated section 2 finding where applicable.
- Scope each pass to what the source, packaged artifact, public page or Console can establish. Put data collection steps such as scanner runs, file reads, dependency listings and report validation in the audit scope. Reserve section 5 for verified results.
- Order findings by `BLOCKER`, `WARNING`, `INFO`, `NEEDS_CONFIRMATION`, then number them from `2.1`. Number passed checks from `5.1` and provide the check, scope and evidence for each. Use complete IDs separated by commas in the working reference table and section 6.
- Complete every named section 6 row. Add a row after the required checks for any additional applicable requirement surfaced by the reference review. Use `Passed`, `Warning`, `Blocked`, `Needs Confirmation`, `Not Applicable` or `Not Yet Effective`. Cite each open finding in the checklist once or wherever it determines a separate check. Keep the complete finding in section 2. The notes state the checked scope and result or the specific evidence still needed. For `Not Applicable` or `Not Yet Effective`, use `—` in References and state the verified scope or enforcement date in Notes. Record upcoming gaps in section 4.
- For public personal loan submissions, assess the submission target API, bundle and signing, version code, loan-prohibited permissions, privacy policy, published loan terms, store listing, organization account and identity, distribution countries, Financial Features and Data Safety declarations, and IARC rating. These checks apply to every submission in this audit scope. Record `Needs Confirmation` when the required evidence is unavailable, including when there is no submission artifact yet.
- Review the account-level `Trader Status Declaration` regardless of distribution countries. Use the account creation date and section 15.4 of `deployment.md` to determine the deadline. Record app-level confirmation separately in the same check when the account is a trader.
- A `Passed` decision cites a same-named section 5 check. Use `[Play Console]` evidence for Console-only checks, including exports or screenshots that reproduce the actual record. For target API, signing, version code, 16 KB and the loan-prohibited permissions, prefix the section 5 scope with `Submission · ` and identify the intended release evidence. Record Debug-only observations under their actual scope and keep the submission check pending where evidence is unavailable. When multiple issues affect one check, use the highest status in this order: `Blocked`, `Needs Confirmation`, `Warning`, `Passed`.
- Use plain-text IDs, fields, ✅ and locators so the whole report can be imported into Feishu. Keep each required public HTTPS source once in section 7. Include evidence and remediation in the report itself, independent of prior reports, attachments, temporary logs, local absolute paths or HTML anchors.
- Count deduplicated open section 2 findings. Use `Release Blocked` when a `BLOCKER` remains. Otherwise use `Needs Confirmation` if any `NEEDS_CONFIRMATION` remains. Before delivery, reopen the report and check every distinct collected value and both disclosure decisions against code and SDK evidence. Verify the cited wording and remediation location. Follow the [report language and validation rules](#report-language-and-validation) before delivery.
