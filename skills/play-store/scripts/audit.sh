#!/usr/bin/env bash
# Google Play Code Audit Script
# Wraps the automated checks from references/code-audit.md
# into a single executable report.
#
# Usage: ./audit.sh <project-root-path> [--manifest <variant-manifest.xml>] [--runtime-dependencies <gradle-report.txt>]
# Requires Bash and Python 3 (standard library only).
#
# Exit codes:
#   0 = no automated blockers (manual review may still be required)
#   1 = one or more automated blockers
#   2 = invalid arguments or evidence could not be read

set -euo pipefail

usage() {
    printf 'Usage: %s <project-root-path> [--manifest <variant-manifest.xml>] [--runtime-dependencies <gradle-report.txt>]\n' "$0" >&2
    exit 2
}

if [[ $# -lt 1 ]]; then
    usage
fi
PROJECT_ROOT="$1"
if [[ ! -d "$PROJECT_ROOT" ]]; then
    printf 'ERROR: Directory not found: %s\n' "$PROJECT_ROOT" >&2
    exit 2
fi
PROJECT_ROOT=$(cd -- "$PROJECT_ROOT" && pwd -P) || exit 2
SCRIPT_DIR=$(cd -- "$(dirname -- "$0")" && pwd -P) || exit 2
shift
SUBMITTED_MANIFEST=''
RUNTIME_DEPENDENCIES=''
while [[ $# -gt 0 ]]; do
    [[ $# -ge 2 && -n "$2" ]] || usage
    case "$1" in
        --manifest)
            [[ -z "$SUBMITTED_MANIFEST" ]] || usage
            SUBMITTED_MANIFEST="$2"
            ;;
        --runtime-dependencies)
            [[ -z "$RUNTIME_DEPENDENCIES" ]] || usage
            RUNTIME_DEPENDENCIES="$2"
            ;;
        *) usage ;;
    esac
    shift 2
done

if ! command -v python3 >/dev/null 2>&1; then
    echo 'ERROR: Python 3 is required for XML and source evidence checks.' >&2
    exit 2
fi

if [[ -n "$SUBMITTED_MANIFEST" ]]; then
    if [[ ! -f "$SUBMITTED_MANIFEST" ]]; then
        printf 'ERROR: Manifest file not found: %s\n' "$SUBMITTED_MANIFEST" >&2
        exit 2
    fi
    MANIFESTS="$SUBMITTED_MANIFEST"
    MANIFEST_SCOPE='Supplied variant manifest (confirm that it matches the audited build)'
else
    MANIFESTS=$(find "$PROJECT_ROOT" -type d \( -name build -o -name generated \
        -o -name .git -o -name .gradle -o -name node_modules \) -prune \
        -o -type f -name AndroidManifest.xml -path '*/src/main/*' -print) || exit 2
    MANIFEST_SCOPE='Source manifests only (variant and dependency merging still require verification)'
fi
TOTAL_FINDINGS=0
BLOCKER_FINDINGS=0
application_entries=''
application_class=''

print_header() {
    echo ""
    echo "================================================================"
    echo "  $1"
    echo "================================================================"
}

print_section() {
    echo ""
    echo "--- $1 ---"
}

run_check() {
    local description="$1"
    local severity="$2"
    shift 2
    local output status
    output=$("$@" 2>/dev/null) || {
        status=$?
        printf 'ERROR: Check failed (status %s): %s\n' "$status" "$description" >&2
        exit 2
    }
    if [ -n "$output" ]; then
        TOTAL_FINDINGS=$((TOTAL_FINDINGS + 1))
        if [ "$severity" = "BLOCKER" ]; then
            BLOCKER_FINDINGS=$((BLOCKER_FINDINGS + 1))
        fi
        echo "  [$severity] $description"
        # Keep grep output location-only so report logs cannot expose source values.
        case "$1" in
            grep_matches|filter_source_matches)
                output=$(printf '%s\n' "$output" | sed -E 's/(^|:)([0-9]+):.*/\1\2/') || exit 2
                ;;
        esac
        printf '%s\n' "$output" | sed 's/^/    /' || exit 2
        echo ""
    fi
}

grep_matches() {
    local status=0
    grep "$@" || status=$?
    # grep status 1 is an empty result. Preserve errors for run_check and pipefail.
    if [[ "$status" -eq 1 ]]; then
        return 0
    fi
    return "$status"
}

filter_source_matches() {
    local filter="$1"
    shift
    grep_matches "$@" | grep_matches -Ei -- "$filter"
}

select_evidence() {
    printf '%s\n' "$1" | awk -v kind="$2" 'index($0, kind "\t") == 1 { print substr($0, length(kind) + 2) }'
}

select_permission() {
    grep_matches -E -- "$2" <<< "$1"
}

print_header "Google Play Code Audit Report"
echo "Project: $PROJECT_ROOT"
echo "Date: $(date '+%Y-%m-%d %H:%M:%S')"

# ============================================================
# 18.1 Manifest Audit
# ============================================================
print_section "18.1 Manifest Audit"

echo "  Evidence: $MANIFEST_SCOPE"
if [ -n "$MANIFESTS" ]; then
    while IFS= read -r manifest; do
        echo "  Scanning: $manifest"
        manifest_evidence=$(python3 "$SCRIPT_DIR/audit_evidence.py" manifest "$manifest") || exit 2
        permissions=$(select_evidence "$manifest_evidence" declared) || exit 2
        application_evidence=$(select_evidence "$manifest_evidence" application) || exit 2
        if [[ -n "$application_evidence" ]]; then
            IFS=$'\t' read -r application_line declared_class <<< "$application_evidence"
            application_entries+="${application_entries:+$'\n'}$manifest:$application_line: ${declared_class:-unresolved android:name}"
            if [[ -n "$SUBMITTED_MANIFEST" ]]; then
                application_class="$declared_class"
            fi
        fi

        run_check "Permission removal directives (review merge scope)" "INFO" \
            select_evidence "$manifest_evidence" removed

        run_check "SMS/Call Log permissions (verify runtime purpose and Play Console eligibility/approval)" "NEEDS_CONFIRMATION" \
            select_permission "$permissions" 'android\.permission\.(READ_SMS|SEND_SMS|RECEIVE_SMS|RECEIVE_MMS|RECEIVE_WAP_PUSH|WRITE_SMS|READ_CALL_LOG|WRITE_CALL_LOG|PROCESS_OUTGOING_CALLS)( |$)'

        run_check "Loan-policy permission candidates (verify category and submitted merged manifest)" "NEEDS_CONFIRMATION" \
            select_permission "$permissions" 'android\.permission\.(READ_CONTACTS|READ_PHONE_NUMBERS|ACCESS_FINE_LOCATION|READ_MEDIA_IMAGES|READ_MEDIA_VIDEO|READ_EXTERNAL_STORAGE|WRITE_EXTERNAL_STORAGE|QUERY_ALL_PACKAGES)( |$)'

        run_check "Location permissions (verify minimum scope, location button, background use and applicable declaration)" "NEEDS_CONFIRMATION" \
            select_permission "$permissions" 'android\.permission\.ACCESS_(COARSE|FINE|BACKGROUND)_LOCATION( |$)'

        run_check "Full-screen intent permission (verify purpose, special access and applicable declaration)" "NEEDS_CONFIRMATION" \
            select_permission "$permissions" 'android\.permission\.USE_FULL_SCREEN_INTENT( |$)'

        run_check "Conditional local network/contact management (verify target SDK, policy date, alternatives and declaration)" "NEEDS_CONFIRMATION" \
            select_permission "$permissions" 'android\.permission\.(ACCESS_LOCAL_NETWORK|MANAGE_CONTACTS)( |$)'

        run_check "All Files Access (verify core use, third-party purpose, scoped alternatives and declaration)" "NEEDS_CONFIRMATION" \
            select_permission "$permissions" 'android\.permission\.MANAGE_EXTERNAL_STORAGE( |$)'

        if [[ -n "$SUBMITTED_MANIFEST" ]]; then
            run_check "Device admin receiver in supplied variant (verify actual behavior)" "NEEDS_CONFIRMATION" \
                select_evidence "$manifest_evidence" device_admin_receiver
        else
            run_check "Device admin receiver in source (verify submitted merged manifest)" "NEEDS_CONFIRMATION" \
                select_evidence "$manifest_evidence" device_admin_receiver
        fi

        run_check "Exported components (verify protection)" "INFO" \
            grep_matches -n 'exported="true"' "$manifest"

        run_check "Backup configuration" "INFO" \
            grep_matches -n "allowBackup" "$manifest"
    done <<< "$MANIFESTS"
else
    echo "  WARNING: No AndroidManifest.xml found"
fi

SOURCE_EVIDENCE=$(python3 "$SCRIPT_DIR/audit_evidence.py" source "$PROJECT_ROOT" \
    --application-class "$application_class") || exit 2

# ============================================================
# 18.2 Code Audit
# ============================================================
print_section "18.2 Code Audit"

run_check "Credential-like literals (verify actual use and privilege, values redacted)" "NEEDS_CONFIRMATION" \
    select_evidence "$SOURCE_EVIDENCE" credential

run_check "Embedded BuildConfig credential-like literals (verify use and privilege; values redacted)" "NEEDS_CONFIRMATION" \
    select_evidence "$SOURCE_EVIDENCE" embedded

run_check "Possible sensitive data in URL query parameters (trace the actual value and destination)" "NEEDS_CONFIRMATION" \
    select_evidence "$SOURCE_EVIDENCE" sensitive_url

run_check "Foreground service entry points (verify component and type in the merged manifest)" "NEEDS_CONFIRMATION" \
    select_evidence "$SOURCE_EVIDENCE" foreground_call

run_check "Possible AppFunctions exposure (verify published schema, behavior and Data Safety)" "NEEDS_CONFIRMATION" \
    grep_matches -rEn 'androidx\.appfunctions|@AppFunction([[:space:](]|$)' --include='*.kt' --include='*.java' --include='*.gradle' --include='*.gradle.kts' "$PROJECT_ROOT"

run_check "Debug logging (review context for BuildConfig.DEBUG guard)" "WARNING" \
    select_evidence "$SOURCE_EVIDENCE" debug_logging

run_check "printStackTrace (verify BuildConfig.DEBUG guard)" "WARNING" \
    select_evidence "$SOURCE_EVIDENCE" stack_trace

run_check "Device ID collection (verify actual use and Data Safety)" "WARNING" \
    select_evidence "$SOURCE_EVIDENCE" device_identifier

run_check "SMS content access detected (apply spyware-policy.md §11.4 two-gate review)" "INFO" \
    grep_matches -rn 'Telephony.Sms\|SmsMessage\|pdus' --include="*.kt" --include="*.java" "$PROJECT_ROOT"

run_check "Installed apps enumeration" "WARNING" \
    select_evidence "$SOURCE_EVIDENCE" installed_apps

# ============================================================
# 18.3 Build Config Audit
# ============================================================
print_section "18.3 Build Config Audit"

MINIMUM_TARGET_SDK=36
target_sdk_evidence=''
debuggable_evidence=''
if [[ -n "$SUBMITTED_MANIFEST" ]]; then
    target_sdk_evidence=$(select_evidence "$manifest_evidence" target_sdk) || exit 2
    debuggable_evidence=$(select_evidence "$manifest_evidence" debuggable) || exit 2
fi
if [[ -n "$debuggable_evidence" && -n "$target_sdk_evidence" ]]; then
    IFS=$'\t' read -r target_sdk_line target_sdk_version <<< "$target_sdk_evidence"
    run_check "Submission targetSdkVersion" "NEEDS_CONFIRMATION" \
        printf '%s:%s: debuggable variant targetSdkVersion=%s. Supply the intended submission manifest.\n' \
        "$MANIFESTS" "$target_sdk_line" "$target_sdk_version"
elif [[ -z "$target_sdk_evidence" ]]; then
    run_check "Submission targetSdkVersion" "NEEDS_CONFIRMATION" \
        printf '%s\n' "Supply the submitted variant's merged or packaged manifest with a resolved targetSdkVersion."
else
    IFS=$'\t' read -r target_sdk_line target_sdk_version <<< "$target_sdk_evidence"
    if (( target_sdk_version < MINIMUM_TARGET_SDK )); then
        run_check "Submission targetSdkVersion below API $MINIMUM_TARGET_SDK" "BLOCKER" \
            printf '%s:%s: targetSdkVersion=%s\n' "$MANIFESTS" "$target_sdk_line" "$target_sdk_version"
    else
        printf '  [PASS] Submission targetSdkVersion=%s meets API %s+\n' "$target_sdk_version" "$MINIMUM_TARGET_SDK"
    fi
fi

run_check "Play Billing dependency evidence (verify the submitted variant's resolved version)" "NEEDS_CONFIRMATION" \
    grep_matches -rnF 'com.android.billingclient' --include='*.gradle' --include='*.gradle.kts' --include='*.toml' "$PROJECT_ROOT"

if [[ -n "$RUNTIME_DEPENDENCIES" ]]; then
    dependency_evidence=$(python3 -B "$SCRIPT_DIR/audit_dependencies.py" resolved "$RUNTIME_DEPENDENCIES") || exit 2
    dependency_scope='Submitted variant runtime dependency report.'
else
    dependency_evidence=$(python3 -B "$SCRIPT_DIR/audit_dependencies.py" source "$PROJECT_ROOT") || exit 2
    dependency_scope='Gradle source dependencies. Supply a runtime dependency report for variant and transitive evidence.'
fi
if [[ -n "$dependency_evidence" ]]; then
    run_check "AppsFlyer dependency without a resolved Install Referrer match (SDK integration evidence)" "INFO" \
        select_evidence "$dependency_evidence" missing
    run_check "AppsFlyer dependency resolution is incomplete (SDK integration evidence)" "INFO" \
        select_evidence "$dependency_evidence" unresolved
    printf '  Dependency evidence: %s\n\n' "$dependency_scope"
fi

run_check "Native library source evidence (verify the actual bundle and 16 KB compatibility)" "NEEDS_CONFIRMATION" \
    find "$PROJECT_ROOT" -type f -path '*/src/*/jniLibs/*.so'

run_check "Minify/Shrink configuration" "INFO" \
    grep_matches -rn --binary-files=without-match 'minifyEnabled\|isMinifyEnabled\|shrinkResources\|isShrinkResources' --include="*.gradle.kts" --include="*.gradle" "$PROJECT_ROOT"

run_check "Gradle signing password candidates (engineering evidence, values redacted)" "INFO" \
    select_evidence "$SOURCE_EVIDENCE" signing

# ============================================================
# 18.4 Spyware & Consent Flow Audit
# ============================================================
print_section "18.4 Spyware & Consent Flow Audit"

if [[ -n "$application_entries" ]]; then
    application_sources=$(select_evidence "$SOURCE_EVIDENCE" application_source) || exit 2
    if [[ -z "$SUBMITTED_MANIFEST" ]]; then
        application_sources='Supply the submitted variant manifest to identify the effective Application class.'
    elif [[ -z "$application_sources" ]]; then
        application_sources='Verify the resolved Application class and its implementation in the submitted build or dependencies.'
    fi
    run_check "Application startup entry (trace initialization and consent order)" "NEEDS_CONFIRMATION" \
        printf '%s\n' "$application_entries" "$application_sources"
fi

run_check "AppsFlyer init calls (verify data access and consent order)" "NEEDS_CONFIRMATION" \
    select_evidence "$SOURCE_EVIDENCE" appsflyer_init

run_check "AppsFlyer start calls (trace triggers, data and consent order)" "NEEDS_CONFIRMATION" \
    select_evidence "$SOURCE_EVIDENCE" appsflyer_start

run_check "Firebase init (verify actual data handling and applicable consent)" "NEEDS_CONFIRMATION" \
    grep_matches -rn 'FirebaseApp.initializeApp' --include="*.kt" --include="*.java" "$PROJECT_ROOT"

run_check "Facebook SDK init (verify actual data handling and applicable consent)" "NEEDS_CONFIRMATION" \
    grep_matches -rn 'FacebookSdk.*initialize' --include="*.kt" --include="*.java" "$PROJECT_ROOT"

run_check "SMS body content upload path detected (apply spyware-policy.md §11.4 two-gate review)" "INFO" \
    filter_source_matches 'add|put|property' -rEn 'SP_BODY|sms_body|message_body' --include='*.kt' --include='*.java' -- "$PROJECT_ROOT"

# ============================================================
# 18.5 Device Abuse Audit
# ============================================================
print_section "18.5 Device Abuse Audit"

run_check "Possible device settings writes (verify behavior, user knowledge and consent, reversibility and purpose)" "NEEDS_CONFIRMATION" \
    select_evidence "$SOURCE_EVIDENCE" settings_write

run_check "Accessibility service evidence (verify applicable Console approval, designation, disclosure, consent and behavior)" "NEEDS_CONFIRMATION" \
    grep_matches -rEn 'AccessibilityService|BIND_ACCESSIBILITY_SERVICE|isAccessibilityTool|AccessibilityNodeInfo.*ACTION_|performGlobalAction|dispatchGesture|GestureDescription|getRootInActiveWindow' --include="*.xml" --include="*.kt" --include="*.java" "$PROJECT_ROOT"

run_check "Possible device admin API calls (verify receiver type, actual behavior and uninstall impact)" "NEEDS_CONFIRMATION" \
    select_evidence "$SOURCE_EVIDENCE" device_admin_call

run_check "Possible dynamic code loading (trace loaded code and its source)" "NEEDS_CONFIRMATION" \
    select_evidence "$SOURCE_EVIDENCE" dynamic_loader_call

run_check "Possible runtime command execution (verify command, trigger and impact)" "NEEDS_CONFIRMATION" \
    select_evidence "$SOURCE_EVIDENCE" command_execution_call

run_check "Screen capture API references (verify handling of protected content)" "WARNING" \
    grep_matches -rn 'MediaProjection\|createScreenCapture\|PixelCopy' --include="*.kt" --include="*.java" "$PROJECT_ROOT"

run_check "Possible FLAG_SECURE clearing (verify window ownership and actual effect)" "NEEDS_CONFIRMATION" \
    select_evidence "$SOURCE_EVIDENCE" secure_flag_clear_call

# ============================================================
# 18.6 Loan App Harassment Audit
# ============================================================
print_section "18.6 Loan App Harassment Audit"

run_check "Contact data access (distinguish picker-scoped data from broad reads; trace lending/collection use)" "NEEDS_CONFIRMATION" \
    grep_matches -rn 'ContactsContract\|READ_CONTACTS' --include="*.kt" --include="*.java" "$PROJECT_ROOT"

run_check "Possible programmatic SMS (verify actual recipients and purpose)" "NEEDS_CONFIRMATION" \
    grep_matches -rn 'SmsManager\|sendTextMessage' --include="*.kt" --include="*.java" "$PROJECT_ROOT"

run_check "Possible direct calling (verify actual recipients and purpose)" "NEEDS_CONFIRMATION" \
    grep_matches -rn 'ACTION_CALL\b' --include="*.kt" --include="*.java" "$PROJECT_ROOT"

run_check "Possible sensitive inputs to credit scoring (trace data to decision)" "NEEDS_CONFIRMATION" \
    select_evidence "$SOURCE_EVIDENCE" credit_scoring_input

# ============================================================
# Summary
# ============================================================
print_header "Audit Summary"
echo "Total findings: $TOTAL_FINDINGS"
echo "BLOCKER findings: $BLOCKER_FINDINGS"
if [ "$TOTAL_FINDINGS" -eq 0 ]; then
    echo "No issues detected. Review manually before submission."
elif [ "$BLOCKER_FINDINGS" -gt 0 ]; then
    echo "BLOCKER items found — must be fixed before submission."
    exit 1
else
    echo "No BLOCKER items from this scan. Review NEEDS_CONFIRMATION/WARNING/INFO findings above."
fi
echo ""
