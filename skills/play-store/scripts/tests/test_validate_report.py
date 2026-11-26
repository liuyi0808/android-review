"""Exercise the report gate with complete and incomplete audit artifacts."""

from collections import Counter
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

SCRIPTS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SCRIPTS))
from validate_report import (ALWAYS_APPLICABLE_RELEASE_CHECKS, CRITICAL_CHECKS, REFERENCES,
                             RELEASE_CHECKS, SECTIONS, validate_report)


PRODUCTION = 'Production · Production Privacy Policy text verified.'
FIELD_HEADER = ('| Category | Field and Identifier | In-App Dialog | Production Privacy Policy | Result and References |\n'
                '| --- | --- | --- | --- | --- |')
PUBLIC_SOURCES = {
    'Production Privacy Policy': 'https://example.com/privacy',
    'Play Policy': 'https://support.google.com/googleplay/android-developer/answer/10144311',
    'Google Play SMS Permissions Policy': 'https://support.google.com/googleplay/android-developer/answer/10208820?hl=en',
    'Spyware': 'https://support.google.com/googleplay/android-developer/answer/14745000',
}
USER_DATA_LINK = f'- [Play Policy]({PUBLIC_SOURCES["Play Policy"]})'
USER_DATA_VERIFICATION = ' · Verified 2026-12-01 · Prominent Disclosure & Consent Requirement, Privacy Policy'
PASS_ROW = '| 5.1.1 | Effective SDK | Current Debug APK | [Packaged Artifact] `debug-manifest.xml` confirms API 36 |'
REMEDIATION = '''- **Owner**: Android
- **Change Location**: First-launch `dialog_summary` and production policy section 4
- **Remediation**: Disclose the purpose and recipients for each retained field.
- **Retest**: Reconcile sandbox requests, dialog screenshots and the production text.
- **Remediation Status**: Pending Remediation
- **Remediation Version**: com.example.audit 42 (Debug)'''
PENDING = '''### 2.2 [NEEDS_CONFIRMATION] Production text needs confirmation

- **Attribution**: Internal Requirement
- **Basis**: Three-way verification rules
- **Evidence**: [Evidence Collection Record] `policy-fetch.log` reports a production endpoint timeout.
- **Owner**: Compliance
- **Evidence Needed**: Production privacy policy URL and text.
- **Decision Criteria**: Compare the production text with the collected fields.'''
GOOGLE_FIELDS = '''- **Official Sources**: Play Policy
- **Policy Requirement**: Apply the verified requirement.
- **Declaration Channel**: Not Applicable
- **Declaration Status**: Not Applicable
- **Deadline**: Before the applicable submission'''


SMS_POLICY = 'Google Play SMS Permissions Policy'
SMS_CONSOLE_EVIDENCE = '[Play Console] `permission-review.pdf` shows approval for transaction verification only.'


def sms_permission_finding(status='NEEDS_CONFIRMATION', declaration='Needs Confirmation',
                           approval_evidence='', source=SMS_POLICY, reference='permissions.md §3.1.1'):
    action = ('''- **Owner**: Compliance
- **Evidence Needed**: Google Play approval and permitted purposes.
- **Decision Criteria**: Compare the approval with actual SMS use and downstream purposes.''') if status == 'NEEDS_CONFIRMATION' else REMEDIATION
    return f'''### 2.1 [{status}] Financial SMS history used for credit assessment and underwriting

- **Attribution**: Google Play
- **Basis**: {reference}
- **Official Sources**: {source}
- **Policy Requirement**: Verify eligibility and approval scope for the actual use.
- **Evidence**: [Packaged Artifact] `debug-manifest.xml` declares READ_SMS. Source shows an upload path, and the production policy states credit assessment and underwriting.
- **Declaration Channel**: Play Console → App content → Permissions Declaration
- **Declaration Status**: {declaration}
- **Deadline**: Before the applicable submission
{action}
{approval_evidence}'''


def field(meaning='Read status', key='`read_flag`', dialog='Missing · First-launch `dialog_summary` does not identify this field.',
          policy='Needs Confirmation · Production section unavailable.', group='SMS History', result='2.1 BLOCKER'):
    return f'| {group} | **{meaning}** ({key}) | {dialog} | {policy} | {result} |'


def disclosure(number, title, scope, count, severity='BLOCKER'):
    return f'''### 2.{number} [{severity}] {title}

- **Attribution**: Internal Requirement
- **Basis**: Three-way verification rules
- **Evidence**: [Source Code] `MessageCollector` reads the verified fields.
{REMEDIATION}
- **Disclosure Scope**: {scope}
- **Field Evidence**: See section 3 ({count} rows).
- **Official Sources**: Play Policy
- **Privacy Policy Verdict**: Needs Confirmation · Retrieve the production policy and compare the actual data types and scope.
- **In-App Disclosure Verdict**: Needs Confirmation · Verify the scope of collection and whether the dialog's category accurately describes it.'''


def report(*findings, policy=PRODUCTION, fields=(), passes=PASS_ROW):
    table = '\n'.join((FIELD_HEADER, *fields)) if fields else 'None'
    sources = '\n'.join(f'- [{name}]({url})' for name, url in PUBLIC_SOURCES.items())
    open_findings = [item for item in findings if '- **Remediation Status**: Closed After Retest' not in item
                     and '- **Remediation Outcome**: Remediated · ' not in item]
    statuses = Counter(item.split('[', 1)[1].split(']', 1)[0] for item in open_findings)
    counts = ' | '.join(f'{status}: {statuses[status]}'
                        for status in ('BLOCKER', 'WARNING', 'INFO', 'NEEDS_CONFIRMATION'))
    verdict = 'Release Blocked' if statuses['BLOCKER'] else 'Needs Confirmation' if statuses['NEEDS_CONFIRMATION'] else 'Ready to Submit'
    finding_refs = [item.split()[1] for item in open_findings]
    if statuses['BLOCKER']:
        privacy_status = f'Blocked | {", ".join(finding_refs)}'
    elif statuses['NEEDS_CONFIRMATION']:
        privacy_status = f'Needs Confirmation | {", ".join(finding_refs)}'
    elif statuses['WARNING']:
        privacy_status = f'Warning | {", ".join(finding_refs)}'
    else:
        privacy_status = 'Not Applicable | This fixture collects no data'
    build_status = 'Passed | 5.1.1' if passes else 'Not Applicable | This fixture has no submission artifact'
    coverage = ['| 1 | build-and-signing.md | Reviewed | 5.1.1 | Debug |' if passes else
                '| 1 | build-and-signing.md | Not Applicable | — | No submission artifact |']
    for index, name in enumerate(REFERENCES[1:], 2):
        if index == 4 and finding_refs:
            coverage.append(f'| {index} | {name} | Reviewed | {", ".join(finding_refs)} | Relevant privacy fields |')
        else:
            coverage.append(f'| {index} | {name} | Not Applicable | — | No corresponding behavior in this fixture |')
    critical = '\n'.join(f'| {name} | {reference} | Not Applicable | — | This synthetic fixture does not exercise the check |'
                         for name, reference in CRITICAL_CHECKS)
    pass_table = f'| ID | Check | Scope | Passing Evidence |\n| --- | --- | --- | --- |\n{passes}' if passes else 'None'
    return f'''# Fixture Google Play Release Audit Report

## 1. Release Verdict

- **Release Verdict**: {verdict}
- **Finding Counts**: {counts}
- **Audit Scope**: Debug emulator and synthetic test materials
- **Privacy Policy**: {policy}

## 2. Findings

{chr(10).join(findings) if findings else 'None'}

## 3. Data Collection Comparison

{table}

## 4. Upcoming Requirements

None

## 5. Audit Coverage and Evidence

### 5.1 Passed Checks

{pass_table}

### 5.2 Audit Coverage and Outstanding Evidence

| No. | Reference | Coverage Status | References | Notes |
| --- | --- | --- | --- | --- |
{chr(10).join(coverage)}

| Check | Reference | Status | References | Notes |
| --- | --- | --- | --- | --- |
{critical}

## 6. Release Checklist

| Audit Area | Status | References or Reason |
| --- | --- | --- |
| Build and Target API | {build_status} |
| Permissions and Actual Data Use | Not Applicable | No relevant collection permissions |
| Privacy Verification and Consent | {privacy_status} |
| Organization, Licensing and Console Declarations | Not Applicable | Fixture has not been published |
| Store Listing and Reviewer Access | Not Applicable | Fixture has no store listing |
| Other Applicable Checks | Not Applicable | Fixture has no relevant business activity |

## 7. Public Sources

{sources}
'''


def current_layout(legacy_report, *, mark_missing_release_evidence=True):
    beginning, _, chapter_five = legacy_report.partition('## 5. Audit Coverage and Evidence\n\n### 5.1 Passed Checks')
    passes, _, remaining = chapter_five.partition('### 5.2 Audit Coverage and Outstanding Evidence\n')
    coverage, tail = remaining.split('## 6. Release Checklist', 1)
    device_count = passes.count('[Debug Device Test] ')
    scope = 'Debug 42, API 36, first launch' if device_count else 'Fixture did not run on a device'
    summary = f'\n\n- **Device Tests**: {device_count} passed · {scope}'
    coverage = coverage.split('| Check | Reference |', 1)[0]
    legacy_status = re.search(r'^\| Privacy Verification and Consent \| (.+?) \|$', tail, re.M)[1]
    if mark_missing_release_evidence:
        before, _, findings = beginning.partition('## 2. Findings\n\n')
        pending_id = f'2.{len(re.findall(r"^### 2[.]", findings, re.M)) + 1}'
        finding = (f'### {pending_id} [NEEDS_CONFIRMATION] Public submission evidence missing\n\n'
                   '- **Evidence**: [Evidence Collection Record] `sandbox.log` contains no public submission evidence.\n'
                   '- **Policy**: Play Policy · Verify the submission checks against their applicable requirements.\n'
                   '- **Evidence Needed**: Obtain the intended artifact, account and public submission records.\n\n')
        recorded = re.search(r'NEEDS_CONFIRMATION: (\d+)', before)
        before = before.replace(recorded[0], f'NEEDS_CONFIRMATION: {int(recorded[1]) + 1}', 1)
        before = before.replace('**Release Verdict**: Ready to Submit', '**Release Verdict**: Needs Confirmation', 1)
        findings = findings.removeprefix('None\n\n')
        beginning = before + '## 2. Findings\n\n' + findings.replace('## 3.', finding + '## 3.', 1)
    checklist = ['| Check | Status | References | Notes |', '| --- | --- | --- | --- |']
    for check in RELEASE_CHECKS:
        if check == 'In-App Privacy Disclosure' and not legacy_status.startswith('Not Applicable'):
            checklist.append(f'| {check} | {legacy_status} | Finding scopes in this fixture |')
        elif mark_missing_release_evidence and (check in ALWAYS_APPLICABLE_RELEASE_CHECKS or check == 'Trader Status Declaration'):
            checklist.append(f'| {check} | Needs Confirmation | {pending_id} | Fixture lacks release evidence |')
        else:
            checklist.append(f'| {check} | Not Applicable | — | Outside the scope of this synthetic fixture |')
    if PASS_ROW in passes:
        checklist.append('| Effective SDK | Passed | 5.1.1 | Debug APK check in this fixture |')
    _, _, sources = tail.partition('## 7. Public Sources')
    text = (beginning + '## 5. Passed Checks' + summary + passes
            + '## 6. Release Checklist\n\n' + '\n'.join(checklist) + '\n\n## 7. Public Sources' + sources)
    text = text.replace(USER_DATA_LINK, USER_DATA_LINK + USER_DATA_VERIFICATION)
    return tuple(re.sub(r'\b5\.1\.(\d+)\b', r'5.\1', part) for part in (text, coverage))


class ReportValidationTest(unittest.TestCase):
    def setUp(self):
        self.messages = disclosure(1, 'Message disclosure gap', 'Messages', 2)
        self.rows = (field(), field('Message direction', '`msg_type`'))
        self.complete = report(self.messages, fields=self.rows)

    def assert_rejected(self, text, message):
        self.assertIn(message, '\n'.join(validate_report(text)))

    def test_complete_disclosure_finding_with_one_pending_side(self):
        self.assertEqual(validate_report(self.complete), [])

    def test_empty_findings_fields_and_passes_are_valid_with_scope_records(self):
        self.assertEqual(validate_report(report(passes='')), [])

    def test_separate_scope_and_independent_pending_obligation(self):
        inventory = disclosure(2, 'Inventory disclosure gap', 'Inventory', 1)
        row = field('Installation status', '`install_flag`', group='Installed Apps', result='2.2 BLOCKER')
        pending = PENDING.replace('2.2', '2.3')
        self.assertEqual(validate_report(report(self.messages, inventory, pending, fields=(*self.rows, row))), [])

    def test_duplicate_scope_with_different_titles(self):
        second = disclosure(2, 'Different title', 'Messages', 1)
        row = field('Sent time', '`sent_at`', result='2.2 BLOCKER')
        data = report(self.messages, second, fields=(*self.rows, row))
        self.assert_rejected(data, '2.2 shares a disclosure scope with 2.1')

    def test_duplicate_key_with_an_alias(self):
        row = field('Message read flag', dialog='✅', policy='✅', result='Covered')
        self.assert_rejected(report(self.messages, fields=(*self.rows, row)), 'repeats disclosure field')

    def test_same_wire_name_with_different_semantics_across_groups(self):
        second = disclosure(2, 'App category disclosure gap', 'Install inventory', 1)
        row = field('App category', '`msg_type`', group='Installed Apps', result='2.2 BLOCKER')
        self.assertEqual(validate_report(report(self.messages, second, fields=(*self.rows, row))), [])

    def test_multiple_paths_and_wire_names_can_share_a_row(self):
        row = field('Device model', '`device_model`, `hardware_model`', '✅', '✅', 'Device', 'Covered')
        self.assertEqual(validate_report(report(fields=(row,))), [])

    def test_multiple_distinct_values_cannot_use_one_label_or_unstructured_aliases(self):
        combined = field('Screen width, screen height', '`width`, `height`', '✅', '✅', 'Device', 'Covered')
        self.assert_rejected(report(fields=(combined,)), 'must describe one field')
        mixed = field('Device model', '`device_model`, another field `hardware_model`', '✅', '✅', 'Device', 'Covered')
        self.assert_rejected(report(fields=(mixed,)), 'Write each equivalent key in backticks')

    def test_sdk_field_without_a_public_key_is_allowed(self):
        row = field('SDK AttributionField', 'SDK Key Undisclosed: Install source', group='Attribution', result='2.1 WARNING')
        finding = disclosure(1, 'Missing SDK disclosure', 'Attribution', 1, severity='WARNING')
        self.assertEqual(validate_report(report(finding, fields=(row,))), [])

    def test_disclosure_scope_and_table_are_both_required(self):
        self.assert_rejected(self.complete.replace('- **Disclosure Scope**: Messages\n', ''), 'needs one disclosure scope')
        self.assert_rejected(report(self.messages), 'field evidence count must match')
        self.assert_rejected(self.complete.replace('2 rows', '1 row'), 'field evidence count must match')

    def test_disclosure_results_and_identifiers_are_required(self):
        self.assert_rejected(self.complete.replace('Missing · First-launch `dialog_summary` does not identify this field.', 'Missing'), 'dialog result')
        self.assert_rejected(self.complete.replace('`read_flag`', 'read_flag'), 'requires an identifier')
        self.assert_rejected(self.complete.replace('2.1 BLOCKER |', '2.8 BLOCKER |'), 'confirmed disclosure gap')

    def test_confirmed_gaps_cannot_be_hidden_in_field_table(self):
        row = field(result='Covered')
        self.assert_rejected(report(fields=(row,)), 'must reference its confirmed disclosure gap')

    def test_pending_only_field_refs_and_passes(self):
        row = field(dialog='✅', result='2.2 Needs Confirmation')
        pending = report(self.messages, PENDING, fields=(field('Policy text pending', '`pending_sms`', '✅', result='2.2 Needs Confirmation'), *self.rows))
        self.assertEqual(validate_report(pending), [])
        self.assert_rejected(report(fields=(row,)), 'requires a pending finding reference')
        self.assert_rejected(report(fields=(field(dialog='✅', policy='✅'),)), 'requires a Covered result')

    def test_links_only_appear_in_unique_public_source_list(self):
        for value in ('[Field](/Users/jack/work)', '[2.1](#issue)', 'https://example.com/path', '<a id="issue">',
                      '`/private/tmp/debug.log`', '[✅](./artifact.md)', '[run]: ./old.md'):
            with self.subTest(value=value):
                self.assert_rejected(self.complete.replace('text verified.', f'text verified.\n\n{value}'), 'Use plain text')
        self.assert_rejected(self.complete + '\n- [Duplicate](https://example.com/privacy)\n', 'repeats source')
        self.assert_rejected(self.complete + '\n- [Local evidence](file:///tmp/run)\n', 'only named public HTTPS sources')

    def test_evidence_and_concrete_action_labels_are_required(self):
        incomplete = self.complete.replace(REMEDIATION, '').replace('[Source Code] `MessageCollector`', 'The project')
        for message in ('typed evidence with a locator', 'requires Owner', 'requires Change Location',
                        'requires Remediation', 'requires Retest'):
            with self.subTest(message=message):
                self.assert_rejected(incomplete, message)

    def test_generic_edit_location_is_rejected(self):
        vague = self.complete.replace('First-launch `dialog_summary` and production policy section 4', 'Relevant code and copy')
        self.assert_rejected(vague, 'specific change locator')

    def test_disclosure_table_belongs_only_in_section_three(self):
        duplicated = self.complete.replace('## 3. ', f'{FIELD_HEADER}\n{self.rows[0]}\n\n## 3. ')
        self.assert_rejected(duplicated, 'belongs only in section 3')

    def test_google_finding_requires_policy_and_declaration_labels(self):
        body = self.messages.split('- **Disclosure Scope**', 1)[0].replace('Internal Requirement', 'Google Play')
        self.assert_rejected(report(body), 'official policy source names')
        self.assert_rejected(report(body), 'requires Declaration Status')
        self.assertEqual(validate_report(report(f'{body}\n\n{GOOGLE_FIELDS}')), [])
        unknown = GOOGLE_FIELDS.replace('Play Policy', 'Unlisted rule')
        self.assert_rejected(report(f'{body}\n\n{unknown}'), 'official policy source names')

    def test_previous_compact_disclosure_remains_readable(self):
        finding = """### 2.1 [BLOCKER] Missing SMS disclosure

- **Decision**: Internal Requirement | **Basis**: data-privacy.md §7.2.1 | **Official Sources**: Play Policy | **Privacy Policy Verdict**: Needs Confirmation · Production text unavailable. | **In-App Disclosure Verdict**: Needs Confirmation · Verify the loan flow.
- **Evidence**: [Source Code] `MessageCollector` reads the SMS status. | **Disclosure Scope**: Historical SMS
- **Remediation**: Disclose the uncovered scope. | **Owner**: Android | **Change Location**: `dialog_summary`"""
        self.assertEqual(validate_report(report(finding, fields=(field(),))), [])
        legacy = validate_report(current_layout(self.complete)[0], require_compact=True)
        self.assertTrue(any("compact report lines" in error for error in legacy), legacy)
        missing = finding.replace(' | **In-App Disclosure Verdict**: Needs Confirmation · Verify the loan flow.', '')
        self.assert_rejected(report(missing, fields=(field(),)), 'In-App Disclosure Verdict')
        verbose = finding.replace(' | **Owner**: ', '\n- **Owner**: ')
        self.assert_rejected(report(verbose, fields=(field(),)), 'compact report lines')
        grouped_legacy = report(finding + '\n- **Retest**: Verify the SMS status language in the dialog.', fields=(field(),))
        self.assertEqual(validate_report(grouped_legacy), [])
        errors = validate_report(current_layout(grouped_legacy)[0], require_compact=True)
        self.assertTrue(any('compact report lines' in error for error in errors), errors)
        for label in ('Retest', 'Retest Evidence', 'Remediation Status', 'Remediation Version'):
            with self.subTest(label=label):
                with_tracking = report(f'{finding} | **{label}**: `example`', fields=(field(),))
                self.assert_rejected(with_tracking, 'remediation tracking fields')

    def test_current_confirmed_finding_requires_policy_and_remediation_outcome(self):
        finding = """### 2.1 [BLOCKER] Missing SMS disclosure

- **Evidence**: [Source Code] `MessageCollector` reads the SMS status `read_flag`, which the loan dialog does not explain.
- **Policy**: Play Policy · In-App Prominent Disclosure · Explain unexpected sensitive data processing and purpose in the app.
- **How to Fix**: Explain the actual SMS data and purpose in `dialog_summary`.
- **Remediation Outcome**: Pending Remediation · No remediation result is available."""
        self.assertEqual(validate_report(current_layout(report(finding, fields=(field(),)))[0], require_compact=True), [])
        for label in ('Evidence', 'Policy', 'How to Fix', 'Remediation Outcome'):
            with self.subTest(label=label):
                omitted = '\n'.join(line for line in finding.splitlines() if not line.startswith(f'- **{label}**'))
                errors = validate_report(current_layout(report(omitted, fields=(field(),)))[0], require_compact=True)
                self.assertTrue(any('compact report lines' in error for error in errors), errors)
        self.assert_rejected(report(finding.replace('Play Policy ·', 'Internal Requirement ·'), fields=(field(),)),
                             'official policy only')
        self.assert_rejected(report(finding.replace('Play Policy ·', 'Production Privacy Policy ·'), fields=(field(),)),
                             'requires an official policy source')
        unsupported = finding.replace('Pending Remediation · No remediation result is available.', 'Partially Remediated · Copy changed.')
        self.assert_rejected(report(unsupported, fields=(field(),)), 'located evidence for the reported remediation result')
        partial = unsupported.replace('Copy changed.', '[Source Code] `dialog_summary` covers SMS status. Production policy verification is pending.')
        self.assertEqual(validate_report(report(partial, fields=(field(),))), [])
        completed = partial.replace('Partially Remediated ·', 'Remediated ·')
        completed = completed.replace('covers SMS status. Production policy verification is pending.', 'and `privacy_policy` both cover SMS status in candidate version 43.')
        self.assertEqual(validate_report(current_layout(report(completed))[0], require_compact=True), [])

    def test_strict_findings_require_verification_for_every_cited_policy_source(self):
        finding = """### 2.1 [BLOCKER] Sharing of personal messages

- **Evidence**: [Source Code] `MessageCollector` sends unfiltered SMS.
- **Policy**: Play Policy, Spyware · Limit collection and sharing to policy-compliant purposes.
- **How to Fix**: Stop sharing unfiltered SMS from `MessageCollector`.
- **Remediation Outcome**: Pending Remediation · No remediation evidence is available."""
        text, coverage = current_layout(report(finding))
        errors = validate_report(text, require_compact=True, coverage_text=coverage)
        self.assertIn('section 7 for: Spyware. Use NEEDS_CONFIRMATION', '\n'.join(errors))
        spyware_link = f'- [Spyware]({PUBLIC_SOURCES["Spyware"]})'
        verified = text.replace(spyware_link, spyware_link + ' · Verified 2026-12-01 · Financial SMS guidance')
        self.assertEqual(validate_report(verified, require_compact=True, coverage_text=coverage), [])
        for record, error in (
            ('', 'section 7 for: Play Policy'),
            (' · Verified 2026-02-30 · Prominent Disclosure & Consent Requirement', 'valid verification date'),
            (' · Verified 2026-12-01 · TBD', 'official clause, heading, table row or FAQ verified'),
        ):
            with self.subTest(record=record):
                invalid = verified.replace(USER_DATA_VERIFICATION, record)
                errors = validate_report(invalid, require_compact=True, coverage_text=coverage)
                self.assertIn(error, '\n'.join(errors))

    def test_store_listing_is_evidence_and_cannot_be_the_applicable_rule(self):
        finding = """### 2.1 [BLOCKER] Incomplete listing

- **Evidence**: [Public Page] `store listing` omits the minimum repayment period.
- **Policy**: Play Policy · Publish the applicable repayment terms.
- **How to Fix**: Add the minimum term to the `store listing`.
- **Remediation Outcome**: Pending Remediation · No remediation evidence is available."""
        text, coverage = current_layout(report(finding))
        listing = text.replace(PUBLIC_SOURCES['Play Policy'], 'https://play.google.com/store/apps/details?id=com.example')
        self.assertIn('requires an official policy source', '\n'.join(
            validate_report(listing, require_compact=True, coverage_text=coverage)))
        agreement = text.replace(PUBLIC_SOURCES['Play Policy'],
                                 'https://play.google.com/intl/en_us/about/developer-distribution-agreement.html')
        self.assertEqual(validate_report(agreement, require_compact=True, coverage_text=coverage), [])

    def test_sms_source_does_not_require_console_evidence_for_proven_exfiltration(self):
        finding = """### 2.1 [BLOCKER] Non-financial SMS sharing

- **Evidence**: [Backend] `sandbox-capture.json` confirms that personal messages were sent to a third party.
- **Policy**: Google Play SMS Permissions Policy · Personal-loan apps may not share personal SMS history.
- **How to Fix**: Exclude personal messages in `MessageCollector` before any transfer.
- **Remediation Outcome**: Pending Remediation · No remediation evidence is available."""
        text, coverage = current_layout(report(finding))
        sms_link = f'- [{SMS_POLICY}]({PUBLIC_SOURCES[SMS_POLICY]})'
        verified = text.replace(sms_link, sms_link + ' · Verified 2026-12-01 · Invalid uses')
        self.assertEqual(validate_report(verified, require_compact=True, coverage_text=coverage), [])

    def test_unavailable_official_policy_can_be_recorded_as_pending(self):
        finding = """### 2.1 [NEEDS_CONFIRMATION] Policy evidence unavailable

- **Evidence**: [Evidence Collection Record] `policy-fetch.log` records an official page timeout.
- **Policy**: Play Policy · Confirm the applicable disclosure clause.
- **Evidence Needed**: Read the official scope and compare it with the verified data use."""
        text, coverage = current_layout(report(finding))
        text = text.replace(USER_DATA_VERIFICATION, '')
        self.assertEqual(validate_report(text, require_compact=True, coverage_text=coverage), [])

    def test_official_field_comparison_can_record_a_pending_policy_decision(self):
        finding = """### 2.1 [NEEDS_CONFIRMATION] Purpose of device information needs confirmation

- **Evidence**: [Source Code] `DeviceCollector` collects `model`. Its purpose and recipients are unverified.
- **Policy**: Play Policy · Privacy Policy · The policy must comprehensively describe data processing.
- **Evidence Needed**: Verify the actual purpose and recipients against the production policy."""
        row = field(meaning='Device model', key='`model`', group='Device information', result='2.1 Needs Confirmation')
        self.assertEqual(validate_report(current_layout(report(finding, fields=(row,)))[0], require_compact=True), [])

    def test_official_field_links_to_its_disclosure_with_independent_identifier_note(self):
        disclosure_finding = """### 2.1 [BLOCKER] Device UUID purpose undisclosed

- **Evidence**: [Source Code] `uuid` is used for device linkage. `dialog_summary` only says device information.
- **Policy**: Play Policy · In-App Prominent Disclosure · Disclose unexpected sensitive data and its purpose.
- **How to Fix**: Explain the actual data and purpose in `dialog_summary`.
- **Remediation Outcome**: Pending Remediation · No remediation result is available."""
        linkage_finding = """### 2.2 [BLOCKER] Persistent identifier linked to sensitive data

- **Evidence**: [Backend] `uuid` is linked to `imei` and loan accounts.
- **Policy**: Play Policy · Persistent identifiers cannot be used for this linkage.
- **How to Fix**: Remove the prohibited linkage in `DeviceProfile`.
- **Remediation Outcome**: Pending Remediation · No remediation result is available."""
        row = field('Device UUID', '`uuid`', dialog='Generic · Only says device information.', policy='Generic · Only says device information.',
                    group='Device information', result='2.1 BLOCKER. 2.2 BLOCKER')
        valid, _ = current_layout(report(disclosure_finding, linkage_finding, fields=(row,)))
        self.assertEqual(validate_report(valid, require_compact=True), [])
        wrong_finding = valid.replace('2.1 BLOCKER. 2.2 BLOCKER', '2.2 BLOCKER')
        self.assertIn('must reference a matching disclosure obligation in 2.2',
                      '\n'.join(validate_report(wrong_finding, require_compact=True)))
        self.assertEqual(validate_report(wrong_finding), [])  # Reports created before scope markers remain readable.
        wrong_field = valid.replace('`uuid` is used for device linkage', '`model` is used for device linkage')
        self.assertIn('has no matching field identifier in 2.1 evidence',
                      '\n'.join(validate_report(wrong_field, require_compact=True)))
        wrong_side = valid.replace('Generic · Only says device information. | Generic', '✅ | Generic')
        self.assertIn('must reference a matching disclosure obligation in 2.1',
                      '\n'.join(validate_report(wrong_side, require_compact=True)))

    def test_pending_approval_does_not_replace_a_confirmed_sms_disclosure_gap(self):
        disclosure_finding = """### 2.1 [BLOCKER] Background SMS use missing from the dialog

- **Evidence**: [Source Code] `read_flag` is used for loan assessment. `dialog_summary` does not explain that purpose.
- **Policy**: Play Policy · In-App Prominent Disclosure · Disclose unexpected sensitive data and its purpose in the app.
- **How to Fix**: Explain the actual purpose in `dialog_summary`.
- **Remediation Outcome**: Pending Remediation · No remediation result is available."""
        approval_finding = """### 2.2 [NEEDS_CONFIRMATION] Financial SMS approval scope needs confirmation

- **Evidence**: [Source Code] `READ_SMS` reads `read_flag`. The approved scope has not been obtained.
- **Policy**: Google Play SMS Permissions Policy · Verify that actual use falls within the approved scope.
- **Evidence Needed**: Obtain the package approval scope in Play Console and compare it with loan assessment use."""
        row = field(policy='✅', result='2.1 BLOCKER. 2.2 Needs Confirmation')
        valid, _ = current_layout(report(disclosure_finding, approval_finding, fields=(row,)))
        self.assertEqual(validate_report(valid, require_compact=True), [])
        self.assertIn('BLOCKER: 1 | WARNING: 0 | INFO: 0 | NEEDS_CONFIRMATION: 2', valid)
        for secondary, error in (
            ('2.999 Needs Confirmation', 'references 2.999 with no matching finding or severity'),
            ('2.2 WARNING', 'references 2.2 with no matching finding or severity'),
            ('2.2 Needs Confirmation. 2.999 Needs Confirmation', 'references 2.999 with no matching finding or severity'),
            ('2.1 BLOCKER', 'repeats the finding reference 2.1'),
            ('2.2 Needs Confirmation. 2.2 Needs Confirmation', 'repeats the finding reference 2.2'),
            ('See 2.2', 'invalid secondary finding reference'),
        ):
            with self.subTest(secondary=secondary):
                invalid = valid.replace('2.1 BLOCKER. 2.2 Needs Confirmation', f'2.1 BLOCKER. {secondary}')
                self.assertIn(error, '\n'.join(validate_report(invalid, require_compact=True)))
        wrong_reference = valid.replace('2.1 BLOCKER. 2.2 Needs Confirmation', '2.2 Needs Confirmation')
        self.assertIn('must reference a matching disclosure obligation in 2.2',
                      '\n'.join(validate_report(wrong_reference, require_compact=True)))

    def test_sdk_field_without_public_key_uses_field_meaning_in_pending_evidence(self):
        finding = """### 2.1 [NEEDS_CONFIRMATION] SDK field disclosure scope needs confirmation

- **Evidence**: [SDK Documentation] `Device model` is collected by the SDK, which does not publish a wire key or actual recipients.
- **Policy**: Play Policy · Privacy Policy · Describe data handling and sharing parties comprehensively.
- **Evidence Needed**: Verify actual SDK sharing and compare it with the production text."""
        row = field('Device model', 'SDK Key Undisclosed: Device model', dialog='✅', policy='Needs Confirmation · Recipients unavailable.',
                    group='Device information', result='2.1 Needs Confirmation')
        valid, _ = current_layout(report(finding, fields=(row,)))
        self.assertEqual(validate_report(valid, require_compact=True), [])

    def test_confirmed_inapp_inapplicability_does_not_require_a_disclosure_finding(self):
        row = field('Device model', '`model`', dialog='Not Applicable · This scenario does not trigger in-app prominent disclosure.',
                    policy='✅', group='Device information', result='Covered')
        valid, _ = current_layout(report(fields=(row,)))
        self.assertEqual(validate_report(valid, require_compact=True), [])

    def test_disclosure_requires_both_google_play_verdicts_and_user_data_source(self):
        for label in ('Privacy Policy Verdict', 'In-App Disclosure Verdict', 'Official Sources'):
            with self.subTest(label=label):
                omitted = '\n'.join(line for line in self.messages.splitlines() if not line.startswith(f'- **{label}**'))
                expected = label if label != 'Official Sources' else 'official User Data policy source'
                self.assert_rejected(report(omitted, fields=self.rows), expected)
        unrelated = self.messages.replace('**Official Sources**: Play Policy', '**Official Sources**: Production Privacy Policy')
        self.assert_rejected(report(unrelated, fields=self.rows), 'official User Data policy source')
        unreasoned = self.messages.split('- **In-App Disclosure Verdict**: ')[0] + '- **In-App Disclosure Verdict**: Needs Confirmation · Pending'
        self.assert_rejected(report(unreasoned, fields=self.rows), 'In-App Disclosure Verdict')

    def test_confirmed_policy_violation_updates_existing_disclosure_finding(self):
        row = field('Net income', '`income`', group='Application', policy='Missing · Production policy section 2 lists only the name for loan applications.')
        finding = disclosure(1, 'Incomplete application data disclosure', 'Application', 1)
        finding = finding.replace('**Privacy Policy Verdict**: Needs Confirmation · Retrieve the production policy and compare the actual data types and scope.',
                                  '**Privacy Policy Verdict**: Noncompliant · The loan application collects net income. Production policy section 2 lists only the name.')
        self.assert_rejected(report(finding, fields=(row,)), 'disclosure attribution must match')
        joint = finding.replace('**Attribution**: Internal Requirement', '**Attribution**: Google Play + Internal Requirement')
        self.assertEqual(validate_report(report(joint, fields=(row,))), [])
        warning = joint.replace('[BLOCKER]', '[WARNING]')
        self.assert_rejected(report(warning, fields=(row.replace('BLOCKER', 'WARNING'),)), 'requires BLOCKER')

    def test_pending_policy_decision_cannot_use_joint_attribution(self):
        joint = self.messages.replace('**Attribution**: Internal Requirement', '**Attribution**: Google Play + Internal Requirement')
        self.assert_rejected(report(joint, fields=self.rows), 'disclosure attribution must match')

    def test_confirmed_gap_cannot_be_downgraded_to_warning(self):
        warning = self.complete.replace('[BLOCKER]', '[WARNING]').replace('2.1 BLOCKER |', '2.1 WARNING |')
        self.assert_rejected(warning, 'require an internal BLOCKER')

    def test_ordinary_gap_is_a_nonblocking_warning(self):
        row = field('Monthly income', '`monthly_income`', group='Application', result='2.1 WARNING')
        finding = disclosure(1, 'Missing income disclosure', 'Application', 1, severity='WARNING')
        self.assertEqual(validate_report(report(finding, fields=(row,))), [])
        self.assert_rejected(report(finding.replace('[WARNING]', '[BLOCKER]'),
                                    fields=(row.replace('WARNING', 'BLOCKER'),)), 'require an internal WARNING')

    def test_each_high_risk_category_blocks_for_either_side(self):
        for group in ('SMS History', 'Installed Apps', 'Device Fingerprint'):
            with self.subTest(group=group):
                row = field(group, '`verified_signal`', 'Needs Confirmation · First-launch screen not observed',
                            'Generic · Production policy section 4 does not identify the field', group=group)
                finding = disclosure(1, 'One high-risk gap', 'Risk assessment data', 1)
                self.assertEqual(validate_report(report(finding, fields=(row,))), [])
                candidate = report(finding.replace('[BLOCKER]', '[WARNING]'), fields=(row.replace('BLOCKER', 'WARNING'),))
                self.assert_rejected(candidate, 'require an internal BLOCKER')

    def test_only_fields_with_confirmed_gaps_influence_severity(self):
        ordinary = field('Device model', '`device_model`', group='Device', result='2.1 WARNING')
        pending = field('Historical SMS', '`history`', 'Needs Confirmation · Dialog not opened', result='2.2 Needs Confirmation')
        covered = field('Installed Apps', '`apps`', '✅', '✅', group='Installed Apps', result='Covered')
        finding = disclosure(1, 'Only the ordinary field gap was verified', 'Collection', 1, severity='WARNING')
        self.assertEqual(validate_report(report(finding, PENDING, fields=(ordinary, pending, covered))), [])

    def test_independent_policy_blocker_is_not_downgraded_by_ordinary_disclosure_warning(self):
        blocker = self.messages.split('- **Disclosure Scope**', 1)[0].replace('Internal Requirement', 'Google Play')
        blocker = f'{blocker}\n\n{GOOGLE_FIELDS}'
        ordinary = field('Name', '`full_name`', group='Application', result='2.2 WARNING')
        warning = disclosure(2, 'Missing name disclosure', 'Application', 1, severity='WARNING')
        self.assertEqual(validate_report(report(blocker, warning, fields=(ordinary,))), [])

    def test_retest_pending_preserves_blocker_and_version_is_required(self):
        finding = self.messages.replace('Pending Remediation', 'Changed, Pending Retest')
        self.assertEqual(validate_report(report(finding, fields=self.rows)), [])
        self.assert_rejected(report(finding.replace('- **Remediation Version**: com.example.audit 42 (Debug)', '')),
                             'requires Remediation Version')

    def test_verified_closure_preserves_reference_without_blocking(self):
        finding = self.messages.replace('Pending Remediation', 'Closed After Retest')
        self.assert_rejected(report(finding), 'requires located retest evidence')
        evidence = ('- **Retest Evidence**: [Debug Device Test] `retest-43.log` verifies the first-launch disclosure in Debug 43, '
                    'and production policy section 4 was checked field by field.')
        finding = finding.replace('- **Disclosure Scope**', f'{evidence}\n- **Disclosure Scope**')
        self.assertEqual(validate_report(report(finding)), [])
        self.assert_rejected(report(finding.replace('[Debug Device Test]', '[Source Code]')), 'requires located retest evidence')
        self.assert_rejected(report(finding, policy='Unavailable · Production Needs Confirmation 2.1'), 'referenced pending finding')
        self.assertEqual(validate_report(report(finding, PENDING)), [])

    def test_critical_coverage_needs_distinct_checks_and_real_references(self):
        row = '| Organization Account Type | deployment.md | Not Applicable | — | This synthetic fixture does not exercise the check |'
        self.assert_rejected(self.complete.replace(row, ''), 'requires all 14 independent critical checks')
        self.assert_rejected(self.complete.replace(row, '| Organization Account Type | deployment.md | Passed | 5.1.9 | To verify |'),
                             'unknown finding or passed check')

    def test_public_data_safety_label_does_not_pass_console_reconciliation(self):
        prefix = '| Data Safety Declaration | data-privacy.md | '
        old = prefix + 'Not Applicable | — | This synthetic fixture does not exercise the check |'
        decision = prefix + 'Passed | 5.1.2 | Reconciled |'
        public = '| 5.1.2 | Data Safety Declaration | Play Store listing | [Public Page] `public-label.html` shows categories only |'
        candidate = report(passes=f'{PASS_ROW}\n{public}').replace(old, decision)
        self.assert_rejected(candidate, 'requires Play Console reconciliation evidence')
        console = '| 5.1.2 | Data Safety Declaration | All published versions | [Play Console] `export.csv` reconciled each entry |'
        self.assertEqual(validate_report(candidate.replace(public, console)), [])
        pending = prefix + 'Needs Confirmation | 2.1 | Public label read. Actual declaration unavailable. |'
        gap = PENDING.replace('2.2', '2.1').replace('Production text needs confirmation', 'Data Safety form needs confirmation')
        self.assertEqual(validate_report(report(gap, passes=f'{PASS_ROW}\n{public}').replace(old, pending)), [])

    def test_financial_sms_for_underwriting_with_unknown_approval_is_pending(self):
        self.assertEqual(validate_report(report(sms_permission_finding())), [])
        for source, reference in ((SMS_POLICY, 'General SMS check'), ('Play Policy', 'permissions.md §3.1.1')):
            with self.subTest(source=source, reference=reference):
                unsupported = sms_permission_finding('BLOCKER', 'Console record unavailable', source=source,
                                                     reference=reference)
                self.assert_rejected(report(unsupported), 'unverified SMS permission approval')

    def test_scope_mismatch_blocks_only_with_console_evidence(self):
        finding = sms_permission_finding('BLOCKER', 'Approved Scope Mismatch')
        self.assert_rejected(report(finding), 'requires located Play Console declaration evidence')
        self.assert_rejected(report(finding + '\n- **Declaration Evidence**: [Source Code] `SmsCollector.kt`'),
                             'requires located Play Console declaration evidence')
        self.assertEqual(validate_report(report(finding + f'\n- **Declaration Evidence**: {SMS_CONSOLE_EVIDENCE}')), [])

    def test_access_with_express_unsupported_use_requires_prohibition_text(self):
        finding = sms_permission_finding('BLOCKER', 'Not Applicable')
        self.assert_rejected(report(finding), 'requires an explicit official prohibition')

    def test_verified_personal_sms_sharing_remains_an_independent_blocker(self):
        spyware = sms_permission_finding('BLOCKER', 'Not Applicable', reference='spyware-policy.md §11.4',
                                         source='Spyware')
        spyware = spyware.replace('Financial SMS history used for credit assessment and underwriting', 'Confirmed transmission of personal SMS').replace(
            'Play Console → App content → Permissions Declaration', 'Not Applicable')
        spyware = spyware.replace('[Packaged Artifact] `debug-manifest.xml` declares READ_SMS. Source shows an upload path, and the production policy states credit assessment and underwriting.',
                                  '[Backend] `sandbox-capture.json` confirms that synthetic samples uploaded by this version contain personal messages.')
        pending = sms_permission_finding().replace('### 2.1 ', '### 2.2 ', 1)
        self.assertEqual(validate_report(report(spyware, pending)), [])

    def test_complete_report_passes_command_line(self):
        with TemporaryDirectory() as directory:
            path = Path(directory, 'play-store-audit-report.md')
            path.write_text(self.complete, encoding='utf-8')
            run = subprocess.run([sys.executable, '-B', str(SCRIPTS / 'validate_report.py'), str(path)],
                                 capture_output=True, text=True)
        self.assertEqual(run.returncode, 0, run.stderr)

    def test_saved_chinese_report_is_accepted_only_in_compatibility_mode(self):
        # Saved report encoded as escapes so the fixture documents the historical schema without template copy.
        saved = """# \u5386\u53f2\u62a5\u544a

## 1. \u53d1\u7248\u7ed3\u8bba

- **\u53d1\u7248\u7ed3\u8bba**\uff1a\u53ef\u63d0\u4ea4
- **\u53d1\u73b0\u6570\u91cf**\uff1aBLOCKER: 0 | WARNING: 0 | INFO: 0 | NEEDS_CONFIRMATION: 0
- **\u5ba1\u6838\u8303\u56f4**\uff1aDebug fixture
- **\u9690\u79c1\u534f\u8bae**\uff1a\u751f\u4ea7\uff5cSample source

## 2. \u5ba1\u6838\u660e\u7ec6

\u65e0

## 3. \u6570\u636e\u6536\u96c6\u5bf9\u7167\u603b\u8868

| \u5206\u7ec4 | \u5b57\u6bb5\u4e0e\u5b9e\u9645\u6807\u8bc6 | \u5e94\u7528\u5185\u5f39\u7a97 | \u751f\u4ea7\u9690\u79c1\u534f\u8bae | \u6838\u5bf9\u7ed3\u679c\u4e0e\u5173\u8054 |
| --- | --- | --- | --- | --- |
| \u8bbe\u5907\u4fe1\u606f | **\u8bbe\u5907\u578b\u53f7**\uff08`model`\u3001`device_model`\uff09 | ✅ | ✅ | \u5df2\u8986\u76d6 |

## 4. \u672a\u751f\u6548\u8981\u6c42

\u65e0

## 5. \u5df2\u901a\u8fc7\u7684\u68c0\u67e5

- **\u8bbe\u5907\u5b9e\u6d4b**\uff1a1 \u9879\u901a\u8fc7 \u00b7 Debug fixture

| \u7f16\u53f7 | \u68c0\u67e5\u9879 | \u9002\u7528\u8303\u56f4 | \u901a\u8fc7\u8bc1\u636e |
| --- | --- | --- | --- |
| 5.1 | First launch | Debug fixture | [Debug \u5b9e\u6d4b] `maestro.log` shows the disclosure |

## 6. \u53d1\u7248\u6e05\u5355

| \u5ba1\u6838\u9886\u57df | \u72b6\u6001 | \u5f15\u7528\u6216\u7406\u7531 |
| --- | --- | --- |
| \u6784\u5efa\u4e0e\u76ee\u6807\u7248\u672c | \u4e0d\u9002\u7528 | No submitted artifact |
| \u6743\u9650\u4e0e\u5b9e\u9645\u6570\u636e\u4f7f\u7528 | \u4e0d\u9002\u7528 | No restricted permission |
| \u9690\u79c1\u4e09\u65b9\u6838\u5bf9\u4e0e\u540c\u610f\u6d41\u7a0b | \u901a\u8fc7 | 5.1 |
| \u7ec4\u7ec7\u8d26\u6237\u3001\u8d44\u8d28\u548c Console \u7533\u62a5 | \u4e0d\u9002\u7528 | Synthetic fixture |
| \u5546\u5e97\u8d44\u6599\u4e0e\u5ba1\u6838\u8bbf\u95ee | \u4e0d\u9002\u7528 | No listing |
| \u5176\u4ed6\u9002\u7528\u68c0\u67e5 | \u4e0d\u9002\u7528 | None in fixture |

## 7. \u516c\u5f00\u6765\u6e90

- [Sample source](https://example.com/policy)
"""
        self.assertEqual(validate_report(saved), [])
        self.assertIn("Sections must match", "\n".join(validate_report(saved, require_compact=True)))

    def test_english_template_headings_and_strict_command_line(self):
        template = (SCRIPTS.parent / 'references/report-template.md').read_text(encoding='utf-8')
        sample = template.split('```markdown\n', 1)[1].split('\n```', 1)[0]
        self.assertEqual(re.findall(r'^## [1-7]\. (.+)$', sample, re.M), list(SECTIONS))
        checklist = sample.split('## 6. Release Checklist', 1)[1].split('## 7. Public Sources', 1)[0]
        self.assertEqual(re.findall(r'^\| (.+?) \| <status> \|', checklist, re.M), list(RELEASE_CHECKS))
        report_text, coverage_text = current_layout(report())
        with TemporaryDirectory() as directory:
            report_path = Path(directory, 'play-store-audit-report.md')
            coverage_path = Path(directory, 'coverage.md')
            report_path.write_text(report_text, encoding='utf-8')
            coverage_path.write_text(coverage_text, encoding='utf-8')
            run = subprocess.run([sys.executable, '-B', str(SCRIPTS / 'validate_report.py'),
                                  '--compact', '--coverage', str(coverage_path), str(report_path)],
                                 capture_output=True, text=True)
            missing_coverage = subprocess.run([sys.executable, '-B', str(SCRIPTS / 'validate_report.py'),
                                               '--compact', str(report_path)], capture_output=True, text=True)
        self.assertNotEqual(missing_coverage.returncode, 0)
        self.assertIn('--compact requires --coverage', missing_coverage.stderr)
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertIn('all 14 reference rows checked for consistency', run.stdout)
        self.assertIn(f'all {len(RELEASE_CHECKS)} required rows checked for consistency', run.stdout)

    def test_pending_finding_requires_owner_evidence_and_decision(self):
        body = PENDING.replace('- **Decision Criteria**: Compare the production text with the collected fields.', '')
        self.assert_rejected(report(self.messages, body), '2.2 requires Decision Criteria')

    def test_fallback_requires_reference_to_a_pending_production_finding(self):
        fallback = 'Test Fallback · Production text timed out. Read `test/privacy.html`. Production Needs Confirmation 2.2.'
        self.assert_rejected(report(self.messages, policy=fallback), 'referenced pending finding')
        self.assertEqual(validate_report(report(self.messages, PENDING, fields=self.rows, policy=fallback)), [])

    def test_coverage_needs_all_reference_rows(self):
        partial = self.complete.replace('| 14 | restricted-content.md | Not Applicable | — | No corresponding behavior in this fixture |\n', '')
        self.assert_rejected(partial, 'requires all 14 reference rows')

    def test_unverified_pass_and_wrong_checklist_severity_are_rejected(self):
        self.assert_rejected(self.complete.replace(PASS_ROW, PASS_ROW.replace('`debug-manifest.xml`', 'Passed')),
                             'requires a check name, scope, and located evidence')
        wrong_severity = self.complete.replace('Blocked | 2.1', 'Needs Confirmation | 2.1')
        self.assert_rejected(wrong_severity, 'checklist status conflicts')

    def test_broken_references_and_numbering_are_rejected(self):
        self.assert_rejected(self.complete.replace('Passed | 5.1.1', 'Passed | 5.1.8'), 'unknown finding or passed check')
        self.assert_rejected(self.complete.replace('### 2.1', '### 2.8'), 'Expected finding 2.1, got 2.8')

    def test_coverage_checks_remain_available_for_the_slim_report(self):
        report_text, coverage_text = current_layout(report())
        self.assertEqual(validate_report(report_text, require_compact=True, coverage_text=coverage_text), [])
        self.assert_rejected(report_text.replace('Passed | 5.1', 'Passed | 5.8'), 'unknown finding or passed check')
        incomplete = '\n'.join(line for line in coverage_text.splitlines() if not line.startswith('| 14 |'))
        errors = validate_report(report_text, require_compact=True, coverage_text=incomplete)
        self.assertTrue(any('requires all 14 reference rows' in error for error in errors), errors)
        incomplete = '\n'.join(line for line in report_text.splitlines() if not line.startswith('| Foldable Readiness |'))
        errors = validate_report(incomplete, require_compact=True, coverage_text=coverage_text)
        self.assertTrue(any('requires each release check once' in error for error in errors), errors)
        repeated = report_text.replace('## 6.', '### 5.2 Audit Coverage and Outstanding Evidence\n\n' + coverage_text + '## 6.', 1)
        self.assert_rejected(repeated, 'requires only the passed-check table')

    def test_release_checklist_requires_each_policy_check_in_the_deliverable(self):
        text, coverage = current_layout(report())
        for check in ('Full-Screen Intents', 'Public Exposure of Financial and Government ID Data', 'Package Registration'):
            with self.subTest(check=check):
                missing = '\n'.join(line for line in text.splitlines() if not line.startswith(f'| {check} |'))
                errors = validate_report(missing, require_compact=True, coverage_text=coverage)
                self.assertIn('Section 6 requires each release check once', '\n'.join(errors))

    def test_mandatory_release_checks_cannot_be_skipped(self):
        report_text, coverage = current_layout(report(passes=''), mark_missing_release_evidence=False)
        self.assertIn('**Release Verdict**: Ready to Submit', report_text)
        errors = validate_report(report_text, require_compact=True, coverage_text=coverage)
        for check in ALWAYS_APPLICABLE_RELEASE_CHECKS:
            with self.subTest(check=check):
                self.assertIn(f'{check} always applies', '\n'.join(errors))
        text, coverage = current_layout(report())
        text = text.replace('| Data Safety Declaration | Needs Confirmation | 2.1 |',
                            '| Data Safety Declaration | Not Yet Effective | — |')
        errors = validate_report(text, require_compact=True, coverage_text=coverage)
        self.assertEqual(len(errors), 1, errors)
        self.assertIn('Data Safety Declaration always applies', errors[0])
        text, coverage = current_layout(report())
        text = text.replace('| Trader Status Declaration | Needs Confirmation | 2.1 |',
                            '| Trader Status Declaration | Not Applicable | — |')
        errors = validate_report(text, require_compact=True, coverage_text=coverage)
        self.assertEqual(errors, ['Trader Status Declaration applies regardless of distribution countries.'])

    def test_release_checklist_checks_pass_scope_and_console_evidence(self):
        text, coverage = current_layout(report())
        def scoped_pass(check, scope, evidence):
            row = next(line for line in text.splitlines() if line.startswith(f'| {check} |'))
            with_pass = text.replace(row, f'| {check} | Passed | 5.1 | Verified fixture scope |')
            with_pass = with_pass.replace('| Effective SDK | Passed | 5.1 | Debug APK check in this fixture |\n', '')
            return with_pass.replace('| 5.1 | Effective SDK | Current Debug APK |', f'| 5.1 | {check} | {scope} |').replace(
                '[Packaged Artifact] `debug-manifest.xml` confirms API 36', evidence)

        artifact = '[Packaged Artifact] `variant-manifest.xml` confirms API 36'
        debug = scoped_pass('Submission Target API', 'Debug APK', artifact)
        errors = validate_report(debug, require_compact=True, coverage_text=coverage)
        self.assertIn('pass requires a Submission scope', '\n'.join(errors))
        submission = scoped_pass('Submission Target API', 'Submission · Candidate app bundle, version code 42', artifact)
        self.assertEqual(validate_report(submission, require_compact=True, coverage_text=coverage), [])
        unsupported = scoped_pass('Package Registration', 'Active package', '[Public Page] `store listing` shows the app')
        errors = validate_report(unsupported, require_compact=True, coverage_text=coverage)
        self.assertIn('pass requires section 5 evidence of type Play Console', '\n'.join(errors))
        console = unsupported.replace('[Public Page] `store listing` shows the app',
                                      '[Play Console] Home → App verification confirms registration')
        self.assertEqual(validate_report(console, require_compact=True, coverage_text=coverage), [])

    def test_device_summary_counts_only_debug_passes(self):
        device = '| 5.1.2 | Disclosure shown at first launch | Debug 42 first launch | [Debug Device Test] `maestro.log` asserts the disclosure is visible |'
        text, _ = current_layout(report(passes=f'{PASS_ROW}\n{device}'))
        self.assertEqual(validate_report(text, require_compact=True), [])
        self.assert_rejected(text.replace('1 passed', '2 passed'), 'device summary count must match')
        empty, _ = current_layout(report(passes=''))
        self.assertEqual(validate_report(empty, require_compact=True), [])

    def test_current_layout_requires_device_summary_and_verified_passes(self):
        text, _ = current_layout(report())
        without_summary = text.replace('- **Device Tests**: 0 passed · Fixture did not run on a device\n\n', '')
        self.assertEqual(validate_report(without_summary), [])
        errors = validate_report(without_summary, require_compact=True)
        self.assertTrue(any('requires a device summary' in error for error in errors), errors)
        self.assert_rejected(text.replace('[Packaged Artifact]', '[Evidence Collection Record]'), 'requires a verified result')

    def test_previous_hollow_report_is_rejected_by_command_line(self):
        hollow = self.complete.replace(REMEDIATION, '')
        hollow = hollow[:hollow.index('### 5.1')] + 'None\n\n' + hollow[hollow.index('## 6.'):]
        with TemporaryDirectory() as directory:
            path = Path(directory, 'play-store-audit-report.md')
            path.write_text(hollow, encoding='utf-8')
            run = subprocess.run([sys.executable, '-B', str(SCRIPTS / 'validate_report.py'), str(path)],
                                 capture_output=True, text=True)
        self.assertEqual(run.returncode, 1)
        self.assertIn('reference-coverage subsections', run.stderr)


if __name__ == '__main__':
    unittest.main()
