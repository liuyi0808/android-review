"""Validate the structure and cross-references of a Play Store audit report."""

import argparse
from collections import Counter
from datetime import date
from pathlib import Path
import re
import sys
from typing import Optional
from urllib.parse import urlsplit


SECTIONS = (
    'Release Verdict', 'Findings', 'Data Collection Comparison',
    'Upcoming Requirements', 'Passed Checks', 'Release Checklist', 'Public Sources',
)
STATUSES = ('BLOCKER', 'WARNING', 'INFO', 'NEEDS_CONFIRMATION')
ISSUE = re.compile(rf'^(2\.\d+) \[({"|".join(STATUSES)})\] (\S.*)$')
LABEL = re.compile(r'^- \*\*([^*]+)\*\*:[ \t]*(.*?)[ \t]*$', re.MULTILINE)
COMPACT_LABEL = re.compile(r'\|[ \t]*(?=\*\*[^*]+\*\*:)')
EVIDENCE = re.compile(r'^\[(Source Code|Packaged Artifact|Debug Device Test|Public Page|Play Console|Backend|SDK Documentation|Evidence Collection Record)\]\s+(.+)$')
DISCLOSURE = re.compile(r'^(Generic|Missing|Needs Confirmation|Not Applicable) · (.+)$')
DISCLOSURE_SIDES = ('In-App Prominent Disclosure', 'Privacy Policy')
DISCLOSURE_GAPS = {'Missing', 'Generic'}
FIELD_NAME = re.compile(r'(.+?) \((.+)\)')
FIELD_COLUMNS = ('Category', 'Field and Identifier', 'In-App Dialog', 'Production Privacy Policy', 'Result and References')
FIELD_IDENTIFIERS = re.compile(r'`[^`\n]+`(?:, `[^`\n]+`)*')
FIELD_REFERENCE = re.compile(r'(2\.\d+) (BLOCKER|WARNING|Needs Confirmation)(?:\. .+)?')
SECONDARY_FIELD_REFERENCE = re.compile(r'(2\.\d+) (BLOCKER|WARNING|INFO|Needs Confirmation)')
SOURCE_LINK = re.compile(r'- \[([^\]\n]+)\]\((https://[^\s)]+)\)(?: · Verified (\d{4}-\d{2}-\d{2}) · (.+))?')
REPORT_LINK = re.compile(r'https?://|file://|!?\[[^\]\n]*\][ \t]*\(|^\s*\[[^\]\n]+\]:|<(?:a|img)\b', re.M | re.I)
LOCAL_PATH = re.compile(r'(?<![\w:/])/(?:Users|home|private|tmp|var|mnt|workspace)/|[A-Za-z]:\\')
HIGH_RISK_FIELDS = {'SMS History', 'Installed Apps', 'Device Fingerprint'}
DISCLOSURE_POLICY_LABELS = ('Privacy Policy Verdict', 'In-App Disclosure Verdict')
DISCLOSURE_POLICY_RESULT = re.compile(r'(Compliant|Noncompliant|Needs Confirmation|Not Applicable) · (.+)')
USER_DATA_POLICY_URL = re.compile(r'https://support\.google\.com/googleplay/android-developer/answer/10144311/?(?:[?#].*)?')
JOINT_ATTRIBUTION = 'Google Play + Internal Requirement'
CLOSED = 'Closed After Retest'
RETEST_TYPES = {'Packaged Artifact', 'Debug Device Test', 'Public Page', 'Play Console', 'Backend'}
LEGACY_TRACKING_LABELS = {'Retest', 'Retest Evidence', 'Remediation Status', 'Remediation Version'}
REMEDIATION_RESULT = re.compile(r'(Pending Remediation|Remediation Needs Confirmation|Partially Remediated|Remediated) · (.+)')
DECISION_STATUSES = {'Blocked': 'BLOCKER', 'Needs Confirmation': 'NEEDS_CONFIRMATION', 'Warning': 'WARNING', 'Passed': 'Passed'}
PASSES = ('ID', 'Check', 'Scope', 'Passing Evidence')
DEVICE_SUMMARY = re.compile(r'- \*\*Device Tests\*\*:[ \t]*([0-9]+) passed · (.+)')
COVERAGE = ('No.', 'Reference', 'Coverage Status', 'References', 'Notes')
CRITICAL_COVERAGE = ('Check', 'Reference', 'Status', 'References', 'Notes')
CRITICAL_CHECKS = (
    ('Organization Account Type', 'deployment.md'), ('Organization Identity Verification', 'deployment.md'), ('Package Registration', 'deployment.md'),
    ('Distribution Countries', 'financial-declaration.md'), ('Operating Licenses', 'financial-declaration.md'),
    ('Financial Features Declaration', 'financial-declaration.md'), ('Data Safety Declaration', 'data-privacy.md'),
    ('IARC Content Rating', 'store-listing.md'), ('Reviewer Access', 'deployment.md'), ('Trader Status Declaration', 'deployment.md'),
    ('Memory Thresholds', 'deployment.md'), ('DEX Optimization', 'deployment.md'), ('Zero-Tap Sign-In Restoration', 'deployment.md'),
    ('Foldable Readiness', 'deployment.md'),
)
RELEASE_CHECKLIST = ('Check', 'Status', 'References', 'Notes')
RELEASE_CHECKS = (
    'Submission Target API', 'App Bundle and Signing', 'Release Version Code',
    '16 KB Page Compatibility', 'Play Billing',
    'Loan-Prohibited Permissions', 'SMS and Call Log Permission Approval', 'SMS Content Handling',
    'Installed-App Visibility', 'Location Permissions', 'Photo and Storage Access',
    'Foreground Service Types', 'Full-Screen Intents', 'Accessibility and Device Abuse',
    'Device Identifier Use and Linkage', 'Public Exposure of Financial and Government ID Data',
    'Third-Party SDK Data Handling', 'In-App Privacy Disclosure', 'Consent and Permission Timing',
    'Privacy Policy Content and Access', 'Account Deletion',
    'Finance Category and Published Loan Terms', 'Actual Loan Offers and Repayment Terms', 'Debt Collection',
    'Store Listing Assets and Metadata', 'Reviewer and User Flow Consistency',
    'Intellectual Property', 'Restricted Content',
    *(name for name, _ in CRITICAL_CHECKS),
)
ALWAYS_APPLICABLE_RELEASE_CHECKS = {
    'Submission Target API', 'App Bundle and Signing', 'Release Version Code',
    'Loan-Prohibited Permissions', 'Privacy Policy Content and Access',
    'Finance Category and Published Loan Terms', 'Store Listing Assets and Metadata',
    'Organization Account Type', 'Organization Identity Verification',
    'Distribution Countries', 'Financial Features Declaration', 'Data Safety Declaration', 'IARC Content Rating',
}
REQUIRED_PASS_EVIDENCE = {
    'Submission Target API': {'Packaged Artifact', 'Play Console'},
    'App Bundle and Signing': {'Packaged Artifact', 'Play Console'},
    'Release Version Code': {'Play Console'},
    'SMS and Call Log Permission Approval': {'Play Console'},
    'Organization Account Type': {'Play Console'},
    'Organization Identity Verification': {'Play Console'},
    'Package Registration': {'Play Console'},
    'Distribution Countries': {'Play Console'},
    'Financial Features Declaration': {'Play Console'},
    'Data Safety Declaration': {'Play Console'},
    'IARC Content Rating': {'Play Console'},
    'Trader Status Declaration': {'Play Console'},
}
SUBMISSION_SCOPED_CHECKS = {
    'Submission Target API', 'App Bundle and Signing', 'Release Version Code',
    '16 KB Page Compatibility', 'Loan-Prohibited Permissions',
}
CHECKLIST = ('Audit Area', 'Status', 'References or Reason')
CHECKLIST_DOMAINS = (
    'Build and Target API', 'Permissions and Actual Data Use', 'Privacy Verification and Consent',
    'Organization, Licensing and Console Declarations', 'Store Listing and Reviewer Access', 'Other Applicable Checks',
)
REFERENCES = (
    'build-and-signing.md', 'permissions.md', 'financial-declaration.md',
    'data-privacy.md', 'store-listing.md', 'deceptive-behavior.md',
    'spyware-policy.md', 'device-abuse.md', 'consent-flow.md', 'loan-harassment.md',
    'deployment.md', 'code-audit.md', 'intellectual-property.md', 'restricted-content.md',
)
DASH = '—'
SMS_DECLARATION = 'SMS and Call Log Permissions Declaration'
SMS_POLICY_URL = re.compile(r'https://support\.google\.com/googleplay/android-developer/answer/(?:10208820|17225965)(?![\w/])')
SMS_POLICY_REFERENCE = re.compile(r'permissions\.md[`\s]*§\s*3\.1(?:\.[1-3])?(?![\d.])', re.IGNORECASE)
SMS_PROVEN_DECLARATION_GAPS = {'Not Declared', 'Rejected', 'Approved Scope Mismatch'}

# Import aliases for saved reports. Unicode escapes keep this compatibility vocabulary
# separate from the English template and user-facing messages.
LEGACY_REPORT_TERMS = {
    '\u53d1\u7248\u7ed3\u8bba': 'Release Verdict',
    '\u5ba1\u6838\u660e\u7ec6': 'Findings',
    '\u6570\u636e\u6536\u96c6\u5bf9\u7167\u603b\u8868': 'Data Collection Comparison',
    '\u672a\u751f\u6548\u8981\u6c42': 'Upcoming Requirements',
    '\u5df2\u901a\u8fc7\u7684\u68c0\u67e5': 'Passed Checks',
    '\u53d1\u7248\u6e05\u5355': 'Release Checklist',
    '\u516c\u5f00\u6765\u6e90': 'Public Sources',
    '\u6e90\u7801': 'Source Code',
    '\u6253\u5305\u6784\u4ef6': 'Packaged Artifact',
    'Debug \u5b9e\u6d4b': 'Debug Device Test',
    '\u516c\u5f00\u9875\u9762': 'Public Page',
    '\u540e\u53f0': 'Backend',
    'SDK \u6587\u6863': 'SDK Documentation',
    '\u53d6\u8bc1\u8bb0\u5f55': 'Evidence Collection Record',
    '\u6cdb\u79f0': 'Generic',
    '\u9057\u6f0f': 'Missing',
    '\u5f85\u6838\u9a8c': 'Needs Confirmation',
    '\u4e0d\u9002\u7528': 'Not Applicable',
    '\u5e94\u7528\u5185\u663e\u8457\u62ab\u9732': 'In-App Prominent Disclosure',
    '\u9690\u79c1\u534f\u8bae': 'Privacy Policy',
    '\u5206\u7ec4': 'Category',
    '\u5b57\u6bb5\u4e0e\u5b9e\u9645\u6807\u8bc6': 'Field and Identifier',
    '\u5e94\u7528\u5185\u5f39\u7a97': 'In-App Dialog',
    '\u751f\u4ea7\u9690\u79c1\u534f\u8bae': 'Production Privacy Policy',
    '\u6838\u5bf9\u7ed3\u679c\u4e0e\u5173\u8054': 'Result and References',
    '\u77ed\u4fe1\u5386\u53f2': 'SMS History',
    '\u5e94\u7528\u5217\u8868': 'Installed Apps',
    '\u8bbe\u5907\u6307\u7eb9': 'Device Fingerprint',
    '\u9690\u79c1\u534f\u8bae\u5224\u5b9a': 'Privacy Policy Verdict',
    '\u5e94\u7528\u5185\u62ab\u9732\u5224\u5b9a': 'In-App Disclosure Verdict',
    '\u7b26\u5408': 'Compliant',
    '\u4e0d\u7b26\u5408': 'Noncompliant',
    '\u5185\u90e8\u8981\u6c42': 'Internal Requirement',
    '\u5df2\u590d\u9a8c\u5173\u95ed': 'Closed After Retest',
    '\u590d\u9a8c': 'Retest',
    '\u590d\u9a8c\u8bc1\u636e': 'Retest Evidence',
    '\u6574\u6539\u72b6\u6001': 'Remediation Status',
    '\u6574\u6539\u7248\u672c': 'Remediation Version',
    '\u5f85\u6574\u6539': 'Pending Remediation',
    '\u6574\u6539\u7ed3\u679c\u5f85\u6838\u9a8c': 'Remediation Needs Confirmation',
    '\u90e8\u5206\u6574\u6539': 'Partially Remediated',
    '\u5df2\u6574\u6539': 'Remediated',
    '\u963b\u65ad': 'Blocked',
    '\u6709\u63d0\u9192': 'Warning',
    '\u901a\u8fc7': 'Passed',
    '\u7f16\u53f7': 'ID',
    '\u68c0\u67e5\u9879': 'Check',
    '\u9002\u7528\u8303\u56f4': 'Scope',
    '\u901a\u8fc7\u8bc1\u636e': 'Passing Evidence',
    '\u8bbe\u5907\u5b9e\u6d4b': 'Device Tests',
    '\u5e8f\u53f7': 'No.',
    '\u53c2\u8003': 'Reference',
    '\u8986\u76d6\u72b6\u6001': 'Coverage Status',
    '\u5f15\u7528': 'References',
    '\u5907\u6ce8': 'Notes',
    '\u72b6\u6001': 'Status',
    '\u7ec4\u7ec7\u8d26\u6237\u7c7b\u578b': 'Organization Account Type',
    '\u7ec4\u7ec7\u8eab\u4efd\u9a8c\u8bc1': 'Organization Identity Verification',
    '\u5305\u540d\u6ce8\u518c': 'Package Registration',
    '\u5206\u53d1\u56fd\u5bb6': 'Distribution Countries',
    '\u7ecf\u8425\u8d44\u8d28': 'Operating Licenses',
    '\u91d1\u878d\u529f\u80fd\u58f0\u660e': 'Financial Features Declaration',
    'Data Safety \u7533\u62a5': 'Data Safety Declaration',
    'IARC \u5185\u5bb9\u5206\u7ea7': 'IARC Content Rating',
    '\u5ba1\u6838\u5458\u8bbf\u95ee': 'Reviewer Access',
    '\u5546\u5bb6\u8eab\u4efd\u7533\u62a5': 'Trader Status Declaration',
    '\u5185\u5b58\u95e8\u69db': 'Memory Thresholds',
    'DEX \u4f18\u5316': 'DEX Optimization',
    '\u96f6\u70b9\u51fb\u767b\u5f55\u6062\u590d': 'Zero-Tap Sign-In Restoration',
    '\u6298\u53e0\u5c4f\u90e8\u7f72': 'Foldable Readiness',
    '\u5ba1\u6838\u9886\u57df': 'Audit Area',
    '\u5f15\u7528\u6216\u7406\u7531': 'References or Reason',
    '\u6784\u5efa\u4e0e\u76ee\u6807\u7248\u672c': 'Build and Target API',
    '\u6743\u9650\u4e0e\u5b9e\u9645\u6570\u636e\u4f7f\u7528': 'Permissions and Actual Data Use',
    '\u9690\u79c1\u4e09\u65b9\u6838\u5bf9\u4e0e\u540c\u610f\u6d41\u7a0b': 'Privacy Verification and Consent',
    '\u7ec4\u7ec7\u8d26\u6237\u3001\u8d44\u8d28\u548c Console \u7533\u62a5': 'Organization, Licensing and Console Declarations',
    '\u5546\u5e97\u8d44\u6599\u4e0e\u5ba1\u6838\u8bbf\u95ee': 'Store Listing and Reviewer Access',
    '\u5176\u4ed6\u9002\u7528\u68c0\u67e5': 'Other Applicable Checks',
    '\u77ed\u4fe1\u53ca\u901a\u8bdd\u8bb0\u5f55\u6743\u9650\u7533\u62a5': 'SMS and Call Log Permissions Declaration',
    '\u672a\u7533\u62a5': 'Not Declared',
    '\u5df2\u62d2\u7edd': 'Rejected',
    '\u6279\u51c6\u8303\u56f4\u4e0d\u7b26': 'Approved Scope Mismatch',
    '\u65e0': 'None',
    '\u5f85\u5b9a': 'Pending',
    '\u8bc1\u636e': 'Evidence',
    '\u653f\u7b56': 'Policy',
    '\u5224\u5b9a': 'Decision',
    '\u5982\u4f55\u6574\u6539': 'How to Fix',
    '\u6574\u6539\u7ed3\u679c': 'Remediation Outcome',
    '\u6574\u6539': 'Remediation',
    '\u5f85\u8865\u8bc1\u636e': 'Evidence Needed',
    '\u660e\u786e\u7981\u6b62': 'explicitly prohibits',
    '\u5f52\u5c5e': 'Attribution',
    '\u4f9d\u636e': 'Basis',
    '\u5de5\u7a0b\u5efa\u8bae': 'Engineering Recommendation',
    '\u8d23\u4efb\u65b9': 'Owner',
    '\u4fee\u6539\u4f4d\u7f6e': 'Change Location',
    '\u653f\u7b56\u8981\u6c42': 'Policy Requirement',
    '\u5224\u5b9a\u6761\u4ef6': 'Decision Criteria',
    '\u5b98\u65b9\u51fa\u5904': 'Official Sources',
    '\u7533\u62a5\u6e20\u9053': 'Declaration Channel',
    '\u7533\u62a5\u72b6\u6001': 'Declaration Status',
    '\u671f\u9650': 'Deadline',
    '\u62ab\u9732\u8303\u56f4': 'Disclosure Scope',
    '\u5b57\u6bb5\u8bc1\u636e': 'Field Evidence',
    '\u7533\u62a5\u8bc1\u636e': 'Declaration Evidence',
    '\u660e\u786e\u7981\u6b62\u539f\u6587': 'Explicit Prohibition Text',
    '\u5df2\u4fee\u6539\u5f85\u590d\u9a8c': 'Changed, Pending Retest',
    '\u65e0\u6280\u672f\u952e': 'No Technical Key',
    'SDK \u672a\u516c\u5f00': 'SDK Key Undisclosed',
    '\u5df2\u8986\u76d6': 'Covered',
    '\u5df2\u5ba1': 'Reviewed',
    '\u672a\u5b8c\u6210': 'Incomplete',
    '\u672a\u751f\u6548': 'Not Yet Effective',
    '\u5ba1\u6838\u8303\u56f4': 'Audit Scope',
    '\u53d1\u73b0\u6570\u91cf': 'Finding Counts',
    '\u751f\u4ea7': 'Production',
    '\u6d4b\u8bd5\u56de\u9000': 'Test Fallback',
    '\u672a\u53d6\u5f97': 'Unavailable',
    '\u751f\u4ea7\u5f85\u6838\u9a8c': 'Production Needs Confirmation',
    '\u53ef\u63d0\u4ea4': 'Ready to Submit',
    '\u53d1\u7248\u963b\u65ad': 'Release Blocked',
    '\u5ba1\u6838\u8986\u76d6\u4e0e\u8bc1\u636e': 'Audit Coverage and Evidence',
    '\u5ba1\u6838\u8986\u76d6\u4e0e\u5269\u4f59\u8bc1\u636e': 'Audit Coverage and Outstanding Evidence',
}
LEGACY_RELEASE_HEADING = '## 1. \u53d1\u7248\u7ed3\u8bba'
LEGACY_TERMS = re.compile('|'.join(map(re.escape, sorted(LEGACY_REPORT_TERMS, key=len, reverse=True))))
LEGACY_SECTION_LOCATOR = re.compile(r'\u7b2c\s*(\d+(?:\.\d+)*)\s*\u8282')
LEGACY_FIELD_COUNT = re.compile(r'\u89c1\u7b2c 3 \u8282\uff0c\u5171 (\d+) \u884c\u3002')
LEGACY_POLICY_SOURCE = re.compile(r'(Production|Test Fallback|Unavailable|Not Applicable)\uff5c')
LEGACY_FIELD_REASON = re.compile(r'(No Technical Key|SDK Key Undisclosed|Needs Confirmation)\uff5c')
LEGACY_FIELD_NOTE = re.compile(r'((?:2\.\d+ (?:BLOCKER|WARNING|Needs Confirmation))|Covered|Not Applicable)\u3002')


def normalized(value: str) -> str:
    return ' '.join(value.split()).casefold()


def has_value(value: str) -> bool:
    return normalized(value) not in {'', '-', DASH, 'none', 'pending', 'tbd', 'todo'}


def table_rows(text: str, columns: tuple[str, ...], label: str, errors: list[str],
               allow_empty: bool = False) -> list[tuple[str, ...]]:
    if allow_empty and text.strip() == 'None':
        return []
    lines = text.splitlines()
    tables = []
    for index, line in enumerate(lines):
        if split_row(line) == columns:
            tables.append(index)
    if len(tables) != 1:
        errors.append(f'{label} requires exactly one {" / ".join(columns)} table.')
        return []
    data = []
    for line in lines[tables[0] + 1:]:
        cells = split_row(line)
        if not cells:
            break
        data.append(cells)
    if (len(data) < 2 or len(data[0]) != len(columns)
            or not all(re.fullmatch(r':?-{3,}:?', cell) for cell in data[0])):
        errors.append(f'{label} requires a table separator and at least one data row.')
        return []
    rows = []
    for cells in data[1:]:
        if len(cells) != len(columns) or any(not cell for cell in cells):
            errors.append(f'{label} has a row with a missing or extra cell.')
        else:
            rows.append(cells)
    return rows


def split_row(line: str) -> tuple[str, ...]:
    line = line.strip()
    if not (line.startswith('|') and line.endswith('|')):
        return ()
    return tuple(cell.strip() for cell in re.split(r'(?<!\\)\|', line[1:-1]))


def required_labels(text: str, required: tuple[str, ...], label: str,
                    errors: list[str]) -> dict[str, str]:
    pairs = LABEL.findall(text)
    labels = dict(pairs)
    for name, count in Counter(name for name, _ in pairs).items():
        if count > 1:
            errors.append(f'{label} repeats the {name} label.')
    for name in required:
        if not has_value(labels.get(name, '')):
            errors.append(f'{label} requires {name}.')
    return labels


def evidence_is_located(value: str) -> bool:
    match = EVIDENCE.fullmatch(value)
    if not match:
        return False
    return has_locator(match[2])


def has_locator(value: str) -> bool:
    return bool(re.search(r'`[^`]+`|\S\s*→\s*\S|§\s*\d|\b[\w.-]+\.[\w]+:\d+|\b[Ss]ection\s+\d+(?:\.\d+)*\b', value))


def check_compact_layout(text: str, status: str, identifier: str, errors: list[str],
                         current: bool, legacy: bool) -> None:
    names = tuple(name for name, _ in LABEL.findall(text))
    expected = ('Evidence', 'Policy') if current else ('Decision', 'Evidence')
    if status in {'BLOCKER', 'WARNING'}:
        if current:
            expected += ('How to Fix', 'Remediation Outcome')
        else:
            expected += ('Remediation', 'Retest') if legacy else ('Remediation',)
    elif status == 'NEEDS_CONFIRMATION':
        expected += ('Evidence Needed',)
    if names != expected or any(not LABEL.fullmatch(line) for line in text.strip().splitlines() if line.strip()):
        errors.append(f'{identifier} requires these compact report lines: {", ".join(expected)}.')


def is_official_policy_url(url: str) -> bool:
    address = urlsplit(url)
    if address.scheme != 'https':
        return False
    if address.hostname == 'support.google.com':
        return address.path.startswith('/googleplay/android-developer/')
    if address.hostname == 'developer.android.com':
        return True
    return address.hostname == 'play.google.com' and bool(re.match(r'^/(?:intl/[^/]+/)?about/', address.path))


def check_official_finding(text: str, status: str, identifier: str, sources: dict[str, str],
                           errors: list[str], verified_sources: Optional[set[str]] = None) -> dict[str, str]:
    check_compact_layout(text, status, identifier, errors, current=True, legacy=False)
    labels = required_labels(text, ('Evidence', 'Policy'), identifier, errors)
    if COMPACT_LABEL.search(text) or 'Internal Requirement' in text or 'Retest**' in text:
        errors.append(f'{identifier} must use plain report lines and official policy only.')
    evidence = labels.get('Evidence', '')
    if not evidence_is_located(evidence):
        errors.append(f'{identifier} requires typed evidence with a locator.')
    names, separator, rule = labels.get('Policy', '').partition(' · ')
    source_names = names.split(', ')
    urls = [sources.get(name, '') for name in source_names]
    if not separator or not has_value(rule) or any(
        not is_official_policy_url(url) for url in urls
    ):
        errors.append(f'{identifier} requires an official policy source from section 7 and its applicable requirement.')
    elif verified_sources is not None and status != 'NEEDS_CONFIRMATION':
        unverified = [name for name in source_names if name not in verified_sources]
        if unverified:
            errors.append(f'{identifier} requires dated official policy verification in section 7 for: '
                          f'{", ".join(unverified)}. Use NEEDS_CONFIRMATION when policy evidence is unavailable.')
    for label in ('How to Fix', 'Evidence Needed'):
        if label in labels and not has_value(labels[label]):
            errors.append(f'{identifier} requires a concrete {label} value.')
    if status in {'BLOCKER', 'WARNING'}:
        check_remediation_result(labels.get('Remediation Outcome', ''), identifier, errors)
    return labels


def check_finding(text: str, status: str, identifier: str, sources: dict[str, str], errors: list[str],
                  compact: bool, current: bool, legacy: bool) -> dict[str, str]:
    if compact:
        check_compact_layout(text, status, identifier, errors, current, legacy)
        text = COMPACT_LABEL.sub('\n- ', text)
        policy_label = 'Policy' if current else 'Decision'
        text = text.replace(f'- **{policy_label}**', '- **Attribution**', 1)
    labels = required_labels(text, ('Attribution', 'Basis', 'Evidence'), identifier, errors)
    if not legacy and LEGACY_TRACKING_LABELS.intersection(labels):
        errors.append(f'{identifier} includes remediation tracking fields from an older report layout.')
    kind = labels.get('Attribution')
    if kind not in {'Google Play', 'Internal Requirement', 'Engineering Recommendation', JOINT_ATTRIBUTION}:
        errors.append(f'{identifier} has an invalid finding attribution.')
    if kind == 'Engineering Recommendation' and status == 'BLOCKER':
        errors.append(f'{identifier} cannot use an engineering suggestion as a blocker.')
    if not evidence_is_located(labels.get('Evidence', '')):
        errors.append(f'{identifier} requires typed evidence with a locator.')
    if status in {'BLOCKER', 'WARNING'}:
        action = ('Owner', 'Change Location', 'How to Fix' if current else 'Remediation')
        if current:
            check_remediation_result(labels.get('Remediation Outcome', ''), identifier, errors)
            if kind != 'Google Play':
                action += ('Policy Requirement',)
        if legacy:
            action += ('Retest',)
            if compact and 'Remediation Status' not in labels:
                labels['Remediation Status'] = 'Pending Remediation'
            if not compact or labels.get('Remediation Status') != 'Pending Remediation':
                action += ('Remediation Status', 'Remediation Version')
            check_retest(labels, identifier, errors)
        location = labels.get('Change Location', '')
        if has_value(location) and not has_locator(location):
            errors.append(f'{identifier} requires a specific change locator.')
    elif status == 'NEEDS_CONFIRMATION':
        action = ('Owner', 'Evidence Needed', 'Decision Criteria')
    else:
        action = ()
    if status not in {'BLOCKER', 'WARNING'} and {'Remediation Status', 'Remediation Outcome'}.intersection(labels):
        errors.append(f'{identifier} has a remediation result for an unsupported severity.')
    if kind == 'Google Play':
        action += ('Official Sources', 'Policy Requirement', 'Declaration Channel', 'Declaration Status', 'Deadline')
        source_names = labels.get('Official Sources', '').split(' · ')
        if any(name not in sources for name in source_names):
            errors.append(f'{identifier} requires official policy source names from section 7.')
        if (labels.get('Declaration Channel', '').startswith(SMS_DECLARATION)
                or any(SMS_POLICY_URL.search(sources.get(name, '')) for name in source_names)
                or SMS_POLICY_REFERENCE.search(labels.get('Basis', ''))):
            check_sms_declaration(labels, status, identifier, errors)
    for name in action:
        if not has_value(labels.get(name, '')):
            errors.append(f'{identifier} requires {name}.')
    if 'Disclosure Scope' in labels or 'Field Evidence' in labels:
        check_disclosure_policy(labels, status, identifier, sources, errors)
    elif kind == JOINT_ATTRIBUTION:
        errors.append(f'{identifier} joint attribution requires a field disclosure finding.')
    return labels


def check_disclosure_policy(labels: dict[str, str], status: str, identifier: str,
                            sources: dict[str, str], errors: list[str]) -> None:
    names = labels.get('Official Sources', '').split(' · ')
    if not all(name in sources for name in names) or not any(
            USER_DATA_POLICY_URL.fullmatch(sources.get(name, '')) for name in names):
        errors.append(f'{identifier} requires the official User Data policy source from section 7.')
    for name in DISCLOSURE_POLICY_LABELS:
        match = DISCLOSURE_POLICY_RESULT.fullmatch(labels.get(name, ''))
        if not match or not has_value(match[2]):
            errors.append(f'{identifier} requires {name} with a Google Play verdict and a specific reason.')
    expected = JOINT_ATTRIBUTION if has_disclosure_policy_violation(labels) else 'Internal Requirement'
    if labels.get('Attribution') != expected:
        errors.append(f'{identifier} disclosure attribution must match the official disclosure verdicts: {expected}.')
    if expected == JOINT_ATTRIBUTION and status != 'BLOCKER':
        errors.append(f'{identifier} a confirmed Google Play disclosure violation requires BLOCKER.')


def has_disclosure_policy_violation(labels: dict[str, str]) -> bool:
    return any(labels.get(name, '').startswith('Noncompliant · ') for name in DISCLOSURE_POLICY_LABELS)


def check_sms_declaration(labels: dict[str, str], status: str, identifier: str, errors: list[str]) -> None:
    declaration_status = labels.get('Declaration Status')
    if status == 'NEEDS_CONFIRMATION' and declaration_status == 'Needs Confirmation':
        return
    if status == 'BLOCKER' and declaration_status in SMS_PROVEN_DECLARATION_GAPS:
        evidence = labels.get('Declaration Evidence', '')
        if not evidence.startswith('[Play Console] ') or not evidence_is_located(evidence):
            errors.append(f'{identifier} SMS permission blocker requires located Play Console declaration evidence.')
        return
    if status == 'BLOCKER' and declaration_status == 'Not Applicable':
        if not has_value(labels.get('Explicit Prohibition Text', '')):
            errors.append(f'{identifier} SMS permission blocker without declaration requires an explicit official prohibition.')
        return
    errors.append(f'{identifier} unverified SMS permission approval or scope requires NEEDS_CONFIRMATION and Needs Confirmation.')


def check_remediation_result(value: str, identifier: str, errors: list[str]) -> None:
    match = REMEDIATION_RESULT.fullmatch(value)
    if not match or not has_value(match[2]):
        errors.append(f'{identifier} requires Remediation Outcome with a valid status and a concrete result or evidence gap.')
    elif match[1] in {'Partially Remediated', 'Remediated'} and not evidence_is_located(match[2]):
        errors.append(f'{identifier} requires located evidence for the reported remediation result.')


def check_retest(labels: dict[str, str], identifier: str, errors: list[str]) -> None:
    state = labels.get('Remediation Status')
    if state not in {'Pending Remediation', 'Changed, Pending Retest', CLOSED}:
        errors.append(f'{identifier} has an invalid remediation state.')
    if state == CLOSED:
        value = labels.get('Retest Evidence', '')
        match = EVIDENCE.fullmatch(value)
        if not match or match[1] not in RETEST_TYPES or not has_locator(match[2]):
            errors.append(f'{identifier} requires located retest evidence from an applicable environment.')


def check_field_identifier(group: str, field: str, seen: set[tuple[str, str, str]], errors: list[str]) -> None:
    match = FIELD_NAME.fullmatch(field)
    if not match or not has_value(match[1].strip('*')):
        errors.append(f'Section 3 field {field} requires a meaning and an identifier.')
        return
    meaning, identifiers = match.groups()
    if re.search(r'[,;]', meaning):
        errors.append(f'Section 3 field {meaning} must describe one field, not an enumeration.')
    if FIELD_IDENTIFIERS.fullmatch(identifiers):
        keys = re.findall(r'`([^`\n]+)`', identifiers)
    else:
        keys = []
        if not re.fullmatch(r'(?:No Technical Key|SDK Key Undisclosed|Needs Confirmation): \S.*', identifiers):
            errors.append(f'Section 3 field {meaning} requires an identifier or a reason it is unavailable. '
                          'Write each equivalent key in backticks, separated by commas.')
    identities = [('meaning', meaning.strip('*')), *(('identifier', key) for key in dict.fromkeys(keys))]
    for kind, value in identities:
        identity = (normalized(group), kind, normalized(value))
        if identity in seen:
            errors.append(f'Section 3 repeats disclosure field {group} / {value}.')
        seen.add(identity)


def disclosure_state(cell: str, field: str, side: str, errors: list[str]) -> str:
    if cell == '✅':
        return 'Covered'
    match = DISCLOSURE.fullmatch(cell)
    if match and has_value(match[2]):
        return match[1]
    errors.append(f'Section 3 field {field} needs a {side} result or pending reason.')
    return ''


def check_field_result(field: str, result: str, states: set[str], known: dict[str, str],
                       disclosure_findings: dict[str, dict[str, str]], errors: list[str],
                       official: bool = False) -> str:
    reference = FIELD_REFERENCE.fullmatch(result)
    if states & DISCLOSURE_GAPS:
        if official and reference and reference[2] == 'Needs Confirmation' and known.get(reference[1]) == 'NEEDS_CONFIRMATION':
            return ''
        if (reference and reference[1] in disclosure_findings and reference[2] in {'BLOCKER', 'WARNING'}
                and known.get(reference[1]) == reference[2]):
            return reference[1]
        errors.append(f'Section 3 field {field} must reference its confirmed disclosure gap in section 2.')
    elif 'Needs Confirmation' in states:
        if not reference or reference[2] != 'Needs Confirmation' or known.get(reference[1]) != 'NEEDS_CONFIRMATION':
            errors.append(f'Section 3 field {field} requires a pending finding reference.')
    else:
        expected = 'Not Applicable' if states == {'Not Applicable'} else 'Covered'
        if not re.fullmatch(rf'{expected}(?:\. .+)?', result):
            errors.append(f'Section 3 field {field} requires a {expected} result for the recorded sides.')
    return ''


def check_secondary_field_references(field: str, result: str, known: dict[str, str], errors: list[str]) -> None:
    primary, _, secondary = result.partition('. ')
    if not secondary:
        return
    seen = {primary.split(' ', 1)[0]}
    for item in secondary.split('. '):
        match = SECONDARY_FIELD_REFERENCE.fullmatch(item)
        if not match:
            errors.append(f'Section 3 field {field} has an invalid secondary finding reference: {item}.')
            continue
        identifier, severity = match.groups()
        expected = 'NEEDS_CONFIRMATION' if severity == 'Needs Confirmation' else severity
        if identifier in seen:
            errors.append(f'Section 3 field {field} repeats the finding reference {identifier}.')
        elif known.get(identifier) != expected:
            errors.append(f'Section 3 field {field} references {identifier} with no matching finding or severity.')
        seen.add(identifier)


def check_disclosure_reference(field: str, result: str, side_states: dict[str, str],
                               findings: dict[str, dict[str, str]], errors: list[str]) -> None:
    reference = FIELD_REFERENCE.fullmatch(result)
    if not reference:
        return
    identifier, severity = reference.groups()
    labels = findings.get(identifier, {})
    policy = labels.get('Policy', '').split(' · ', 2)
    scope = set(policy[1].split(', ')) if len(policy) == 3 and has_value(policy[2]) else set()
    applicable_states = DISCLOSURE_GAPS | {'Needs Confirmation'} if severity == 'Needs Confirmation' else DISCLOSURE_GAPS
    affected_sides = {side for side, state in side_states.items() if state in applicable_states}
    if not scope.intersection(affected_sides) or scope.difference(DISCLOSURE_SIDES):
        errors.append(f'Section 3 field {field} must reference a matching disclosure obligation in {identifier}.')
        return
    match = FIELD_NAME.fullmatch(field)
    if not match:
        return  # The field identifier check already reports the malformed row.
    meaning, identifiers = match.groups()
    keys = set(re.findall(r'`([^`]+)`', identifiers)) if FIELD_IDENTIFIERS.fullmatch(identifiers) else {meaning.strip('*')}
    evidence_keys = set(re.findall(r'`([^`]+)`', labels.get('Evidence', '')))
    if keys.isdisjoint(evidence_keys):
        errors.append(f'Section 3 field {field} has no matching field identifier in {identifier} evidence.')


def check_fields(text: str, known: dict[str, str], findings: dict[str, dict[str, str]], errors: list[str],
                 compact: bool = False, official: bool = False,
                 reference_findings: Optional[dict[str, dict[str, str]]] = None) -> None:
    seen: set[tuple[str, str, str]] = set()
    gap_groups: dict[str, list[str]] = {identifier: [] for identifier in findings}
    scope = findings if not official else {key: {} for key, status in known.items()
                                          if status in {'BLOCKER', 'WARNING'}}
    for group, field, dialog, policy, result in table_rows(text, FIELD_COLUMNS, 'Section 3', errors, allow_empty=True):
        check_field_identifier(group, field, seen, errors)
        states = (disclosure_state(dialog, field, 'dialog', errors), disclosure_state(policy, field, 'policy', errors))
        reference = check_field_result(field, result, set(states), known, scope, errors, official)
        if reference and not official:
            gap_groups[reference].append(group)
        if reference_findings is not None:
            check_secondary_field_references(field, result, known, errors)
            check_disclosure_reference(field, result, dict(zip(DISCLOSURE_SIDES, states)), reference_findings, errors)
    for identifier, groups in gap_groups.items():
        labels = findings[identifier]
        count = len(groups)
        if not count or ((not compact or 'Field Evidence' in labels)
                         and labels.get('Field Evidence') != f'See section 3 ({count} rows).'):
            errors.append(f'{identifier} field evidence count must match its referenced rows in section 3.')
        if has_disclosure_policy_violation(labels):
            continue  # The official violation sets the finding's severity in check_disclosure_policy.
        severity = 'BLOCKER' if HIGH_RISK_FIELDS.intersection(groups) else 'WARNING'
        if count and known[identifier] != severity:
            errors.append(f'{identifier} confirmed disclosure gaps require an internal {severity}.')


def check_sources(text: str, errors: list[str]) -> tuple[dict[str, str], set[str]]:
    sources: dict[str, str] = {}
    verified: set[str] = set()
    if text.strip() == 'None':
        return sources, verified
    for line in filter(str.strip, text.splitlines()):
        match = SOURCE_LINK.fullmatch(line)
        if not match or LOCAL_PATH.search(line):
            errors.append('Section 7 accepts only named public HTTPS sources with optional dated verification, or None.')
            continue
        name, url, verified_date, locator = match.groups()
        if name in sources or url in sources.values():
            errors.append(f'Section 7 repeats source {name}.')
        sources[name] = url
        if verified_date:
            try:
                date.fromisoformat(verified_date)
            except ValueError:
                errors.append(f'Section 7 source {name} requires a valid verification date.')
                continue
            if not has_value(locator):
                errors.append(f'Section 7 source {name} requires the official clause, heading, table row or FAQ verified.')
                continue
            verified.add(name)
    if not sources:
        errors.append('Section 7 requires public sources or None.')
    return sources, verified


def reference_ids(value: str) -> list[str]:
    return re.split(r'\s*,\s*', value)


def check_references(value: str, known: dict[str, str], label: str, errors: list[str]) -> set[str]:
    statuses = set()
    for identifier in reference_ids(value):
        if identifier not in known:
            errors.append(f'{label} references an unknown finding or passed check: {identifier}.')
        else:
            statuses.add(known[identifier])
    return statuses


def check_passes(section: str, known: dict[str, str], errors: list[str],
                 prefix: str = '5', require_device_summary: bool = False) -> dict[str, tuple[str, str, str]]:
    first_line, _, remaining = section.strip().partition('\n')
    device_summary = DEVICE_SUMMARY.fullmatch(first_line)
    if device_summary and has_value(device_summary[2]):
        section = remaining
    elif require_device_summary or first_line.startswith('- **Device Tests**'):
        errors.append('Section 5 requires a device summary with a passed-check count and scope or reason.')
    lines = section.strip().splitlines()
    if prefix == '5' and lines != ['None'] and (not lines or any(not split_row(line) for line in lines)):
        errors.append('Section 5 requires only the passed-check table or None.')
    pass_evidence = {}
    rows = table_rows(section, PASSES, 'Section 5', errors, allow_empty=True)
    device_count = sum(evidence.startswith('[Debug Device Test] ') for _, _, _, evidence in rows)
    if device_summary and device_summary[1] != str(device_count):
        errors.append('Section 5 device summary count must match the number of [Debug Device Test] passed checks.')
    for index, (identifier, name, scope, evidence) in enumerate(rows, 1):
        expected = f'{prefix}.{index}'
        if identifier != expected:
            errors.append(f'Section 5 expected passed check {expected}, got {identifier}.')
        if not has_value(name) or not has_value(scope) or not evidence_is_located(evidence):
            errors.append(f'Passed check {identifier} requires a check name, scope, and located evidence.')
        if (require_device_summary or device_summary) and evidence.startswith('[Evidence Collection Record] '):
            errors.append(f'Passed check {identifier} requires a verified result rather than a collection record.')
        if identifier == expected:
            known[identifier] = 'Passed'
            match = EVIDENCE.fullmatch(evidence)
            if match and match[1] != 'Evidence Collection Record':
                pass_evidence[identifier] = (name, match[1], scope)
    return pass_evidence


def check_coverage(section: str, known: dict[str, str], errors: list[str]) -> None:
    rows = table_rows(section, COVERAGE, 'Working coverage', errors)
    if [(row[0], row[1].strip('`')) for row in rows] != [
        (str(index), name) for index, name in enumerate(REFERENCES, 1)
    ]:
        errors.append('Working coverage requires all 14 reference rows in the template order.')
    for _, name, status, refs, notes in rows:
        if status == 'Not Applicable':
            if not has_value(notes) or refs != DASH:
                errors.append(f'{name} requires a scope reason and {DASH} for inapplicable coverage.')
        elif status in {'Reviewed', 'Incomplete'}:
            statuses = check_references(refs, known, name, errors)
            if statuses == {CLOSED}:
                errors.append(f'{name} requires current coverage evidence.')
            if status == 'Incomplete' and ('NEEDS_CONFIRMATION' not in statuses or not has_value(notes)):
                errors.append(f'{name} needs a pending finding and reason for incomplete coverage.')
        else:
            errors.append(f'{name} has an invalid coverage status: {status}.')



def check_decision(status: str, references: str, known: dict[str, str], label: str,
                   errors: list[str]) -> None:
    if status not in DECISION_STATUSES:
        errors.append(f'{label} has an invalid decision status: {status}.')
        return
    statuses = check_references(references, known, label, errors)
    strongest = next((decision for decision, severity in DECISION_STATUSES.items() if severity in statuses), None)
    if status != strongest:
        errors.append(f'{label} checklist status conflicts with its referenced findings or passed checks.')


def check_critical_coverage(section: str, known: dict[str, str], console_passes: set[str],
                            errors: list[str]) -> None:
    rows = table_rows(section, CRITICAL_COVERAGE, 'Working coverage critical checks', errors)
    if tuple((name, reference.strip('`')) for name, reference, *_ in rows) != CRITICAL_CHECKS:
        errors.append('Working coverage requires all 14 independent critical checks in the template order.')
    for name, _, status, refs, notes in rows:
        if not has_value(notes):
            errors.append(f'{name} requires coverage notes.')
        if status in {'Not Applicable', 'Not Yet Effective'}:
            if refs != DASH:
                errors.append(f'{name} requires {DASH} for a check that is inapplicable or not yet effective.')
            continue
        check_decision(status, refs, known, name, errors)
        if name == 'Data Safety Declaration' and status == 'Passed' and not console_passes.intersection(reference_ids(refs)):
            errors.append('Data Safety declaration pass requires Play Console reconciliation evidence.')


def check_checklist(text: str, known: dict[str, str], errors: list[str]) -> None:
    rows = table_rows(text, CHECKLIST, 'Section 6', errors)
    if tuple(row[0] for row in rows) != CHECKLIST_DOMAINS:
        errors.append('Section 6 requires all six checklist domains in the template order.')
    for domain, status, reference in rows:
        if status == 'Not Applicable':
            if not has_value(reference):
                errors.append(f'{domain} requires a reason for not applying.')
        else:
            check_decision(status, reference, known, domain, errors)
    statuses = {row[1] for row in rows}
    if ('Blocked' in statuses) != ('BLOCKER' in known.values()):
        errors.append('Checklist statuses must agree with the blocker count.')
    if 'BLOCKER' not in known.values() and ('Needs Confirmation' in statuses) != ('NEEDS_CONFIRMATION' in known.values()):
        errors.append('Checklist statuses must agree with outstanding verification.')


def check_release_checklist(text: str, known: dict[str, str], pass_evidence: dict[str, tuple[str, str, str]],
                            errors: list[str], *, require_compact: bool = False) -> None:
    rows = table_rows(text, RELEASE_CHECKLIST, 'Section 6', errors)
    names = tuple(row[0] for row in rows)
    if names[:len(RELEASE_CHECKS)] != RELEASE_CHECKS or len(set(names)) != len(names):
        errors.append('Section 6 requires each release check once in the template order.')
    linked_findings = set()
    for name, status, refs, notes in rows:
        if not has_value(name) or not has_value(notes):
            errors.append(f'{name or "Section 6"} requires check-specific scope notes.')
        if status in {'Not Applicable', 'Not Yet Effective'}:
            if require_compact and name in ALWAYS_APPLICABLE_RELEASE_CHECKS:
                errors.append(f'{name} always applies to a public personal loan submission. '
                              'Use Needs Confirmation if evidence is missing.')
            if require_compact and name == 'Trader Status Declaration' and status == 'Not Applicable':
                errors.append('Trader Status Declaration applies regardless of distribution countries.')
            if refs != DASH:
                errors.append(f'{name} requires {DASH} for a check that is inapplicable or not yet effective.')
            continue
        check_decision(status, refs, known, name, errors)
        identifiers = reference_ids(refs)
        linked_findings.update(identifiers)
        if status != 'Passed':
            continue
        matches = [pass_evidence[identifier] for identifier in identifiers if identifier in pass_evidence
                   and pass_evidence[identifier][0] == name]
        if not matches:
            errors.append(f'{name} pass requires a same-named verified check in section 5.')
            continue
        allowed_types = REQUIRED_PASS_EVIDENCE.get(name)
        if allowed_types is not None:
            matches = [evidence for evidence in matches if evidence[1] in allowed_types]
            if not matches:
                errors.append(f'{name} pass requires section 5 evidence of type {" or ".join(sorted(allowed_types))}.')
                continue
        if name in SUBMISSION_SCOPED_CHECKS and not any(
            scope.startswith('Submission · ') and has_value(scope.removeprefix('Submission · ')) for _, _, scope in matches
        ):
            errors.append(f'{name} pass requires a Submission scope identifying the intended release.')
    missing = [identifier for identifier, status in known.items()
               if status in {'BLOCKER', 'WARNING', 'NEEDS_CONFIRMATION'} and identifier not in linked_findings]
    if missing:
        errors.append(f'Section 6 must reference every open issue and pending check: {", ".join(missing)}.')


def check_summary(text: str, known: dict[str, str], errors: list[str]) -> None:
    counts = Counter(known.values())
    summary = required_labels(text, ('Release Verdict', 'Finding Counts', 'Audit Scope', 'Privacy Policy'), 'Section 1', errors)
    policy = summary.get('Privacy Policy', '')
    match = re.fullmatch(r'(Production|Test Fallback|Unavailable|Not Applicable) · (.+)', policy)
    if not match or not has_value(match[2]):
        errors.append('Section 1 requires a privacy policy source and its evidence scope.')
    elif match[1] in {'Test Fallback', 'Unavailable'}:
        pending = re.search(r'Production Needs Confirmation:?\s*(2\.\d+)\b', match[2])
        if not pending or known.get(pending[1]) != 'NEEDS_CONFIRMATION':
            errors.append('Unverified production policy requires a referenced pending finding.')
    verdict = 'Ready to Submit'
    if counts['BLOCKER']:
        verdict = 'Release Blocked'
    elif counts['NEEDS_CONFIRMATION']:
        verdict = 'Needs Confirmation'
    total = ' | '.join(f'{status}: {counts[status]}' for status in STATUSES)
    if summary.get('Finding Counts') != total:
        errors.append(f'Expected summary counts: {total}')
    if summary.get('Release Verdict') != verdict:
        errors.append(f'Expected release verdict: {verdict}')



def import_legacy_report(text: str) -> str:
    """Normalize the fixed vocabulary of a saved report before compatibility validation."""
    text = text.replace(' \u9879\u901a\u8fc7', ' passed')
    text = LEGACY_FIELD_COUNT.sub(r'See section 3 (\1 rows).', text)
    text = LEGACY_SECTION_LOCATOR.sub(r'section \1', text)
    text = LEGACY_TERMS.sub(lambda token: LEGACY_REPORT_TERMS[token[0]], text)
    text = LEGACY_POLICY_SOURCE.sub(r'\1 · ', text)
    text = LEGACY_FIELD_REASON.sub(r'\1: ', text)
    text = LEGACY_FIELD_NOTE.sub(r'\1. ', text)
    return text.translate(str.maketrans({
        '\uff1a': ': ', '\uff5c': ' | ', '\u3001': ', ', '\uff0c': ', ',
        '\uff08': ' (', '\uff09': ')',
    }))


def validate_report(text: str, require_compact: bool = False, coverage_text: Optional[str] = None) -> list[str]:
    if not require_compact and LEGACY_RELEASE_HEADING in text.splitlines():
        text = import_legacy_report(text)
        if coverage_text is not None:
            coverage_text = import_legacy_report(coverage_text)
    errors = []
    parts = re.split(r'^## (.+)$', text, flags=re.MULTILINE)
    expected = [f'{number}. {title}' for number, title in enumerate(SECTIONS, 1)]
    old_headings = [*expected[:4], '5. Audit Coverage and Evidence', *expected[5:]]
    old_coverage = not require_compact and parts[1::2] == old_headings
    if parts[1::2] != expected and not old_coverage:
        return ['Sections must match the seven numbered headings in the report template.']

    summary, findings, fields, _, passes, checklist, source_section = parts[2::2]
    if old_coverage:
        old_parts = re.split(r'^### (.+)$', passes, flags=re.MULTILINE)
        if old_parts[1::2] != ['5.1 Passed Checks', '5.2 Audit Coverage and Outstanding Evidence']:
            return ['Section 5 requires the passed-check and reference-coverage subsections.']
        passes = old_parts[2]
        if coverage_text is None:
            coverage_text = old_parts[4]
    sources, verified_sources = check_sources(source_section, errors)
    body = text.split('\n## 7. Public Sources', 1)[0]
    if REPORT_LINK.search(body) or LOCAL_PATH.search(body):
        errors.append('Use plain text in sections 1–6, without links, HTML anchors, or local absolute paths.')
    policies = [value for name, value in LABEL.findall(findings) if name == 'Policy']
    official = require_compact or (bool(policies) and not any(COMPACT_LABEL.search(value) for value in policies))
    current = official or bool(policies)
    compact = current or bool(re.search(r'^- \*\*Decision\*\*:', findings, re.MULTILINE))
    legacy = not current and (not compact or any(name == 'Retest' for name, _ in LABEL.findall(findings)))
    findings = re.split(r'^### (.+)$', findings, flags=re.MULTILINE)
    if not findings[1::2] and findings[0].strip() != 'None':
        errors.append('Section 2 requires numbered findings or None.')
    if any(split_row(line) == FIELD_COLUMNS for block in (findings[0], *findings[2::2], passes)
           for line in block.splitlines()):
        errors.append('The field comparison table belongs only in section 3.')
    known = {}
    titles = set()
    disclosure_scopes = {}
    disclosure_findings = {}
    official_findings = {}
    previous_rank = -1
    for number, (heading, body) in enumerate(zip(findings[1::2], findings[2::2]), 1):
        match = ISSUE.fullmatch(heading)
        if not match:
            errors.append(f'Invalid finding heading: {heading}')
            continue
        identifier, status, title = match.groups()
        if identifier != f'2.{number}':
            errors.append(f'Expected finding 2.{number}, got {identifier}.')
        rank = STATUSES.index(status)
        if rank < previous_rank:
            errors.append(f'Finding {identifier} is out of severity order.')
        previous_rank = rank
        if normalized(title) in titles:
            errors.append(f'Repeated finding title: {title}')
        titles.add(normalized(title))
        if official:
            labels = check_official_finding(body, status, identifier, sources, errors,
                                            verified_sources if require_compact else None)
            official_findings[identifier] = labels
        else:
            labels = check_finding(body, status, identifier, sources, errors, compact, current, legacy)
        closed = (legacy and labels.get('Remediation Status') == CLOSED
                  or current and labels.get('Remediation Outcome', '').startswith('Remediated · '))
        known[identifier] = CLOSED if closed else status
        scope = labels.get('Disclosure Scope', '')
        if 'Disclosure Scope' in labels or 'Field Evidence' in labels:
            if not has_value(scope) or status not in {'BLOCKER', 'WARNING'}:
                errors.append(f'{identifier} needs one disclosure scope and a disclosure finding severity.')
            elif not closed:
                if normalized(scope) in disclosure_scopes:
                    errors.append(f'{identifier} shares a disclosure scope with {disclosure_scopes[normalized(scope)]}: {scope}.')
                disclosure_scopes[normalized(scope)] = identifier
                disclosure_findings[identifier] = labels
    check_fields(fields, known, disclosure_findings, errors, compact, official,
                 reference_findings=official_findings if require_compact else None)
    check_summary(summary, known, errors)
    pass_evidence = check_passes(passes, known, errors, prefix='5.1' if old_coverage else '5',
                                 require_device_summary=require_compact)
    checklist_header = split_row(checklist.strip().split('\n', 1)[0])
    detailed_checklist = require_compact or checklist_header == RELEASE_CHECKLIST
    if coverage_text is not None:
        check_coverage(coverage_text, known, errors)
        if not detailed_checklist:
            console_passes = {identifier for identifier, (name, kind, _) in pass_evidence.items()
                              if name == 'Data Safety Declaration' and kind == 'Play Console'}
            check_critical_coverage(coverage_text, known, console_passes, errors)
    if detailed_checklist:
        check_release_checklist(checklist, known, pass_evidence, errors, require_compact=require_compact)
    else:
        check_checklist(checklist, known, errors)
    return errors


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('report_path', type=Path)
    parser.add_argument('--compact', action='store_true', help='require the current compact report layout')
    parser.add_argument('--coverage', type=Path, help='validate the working reference coverage table against the report')
    arguments = parser.parse_args()
    if arguments.compact and arguments.coverage is None:
        parser.error('--compact requires --coverage with the working reference table')
    try:
        coverage_text = arguments.coverage.read_text(encoding='utf-8') if arguments.coverage else None
        errors = validate_report(arguments.report_path.read_text(encoding='utf-8'),
                                 require_compact=arguments.compact, coverage_text=coverage_text)
    except (OSError, UnicodeError) as error:
        sys.exit(str(error))
    if errors:
        sys.exit('\n'.join(errors))
    print('Report format, references, numbering and verdict consistency checked.')
    if arguments.coverage:
        print('Working coverage: all 14 reference rows checked for consistency.')
    if arguments.compact:
        print(f'Release checklist: all {len(RELEASE_CHECKS)} required rows checked for consistency.')
