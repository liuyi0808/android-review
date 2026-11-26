# Code-Level Audit Checklist

## Table of Contents
- [18.1 Manifest Audit](#181-manifest-audit)
- [18.2 Code Audit](#182-code-audit)
- [18.3 Build Config Audit](#183-build-config-audit)
- [18.4 Spyware & Consent Flow Audit](#184-spyware--consent-flow-audit)
- [18.5 Device Abuse Audit](#185-device-abuse-audit)
- [18.6 Loan App Harassment Audit](#186-loan-app-harassment-audit)

---

Run these checks to discover leads before submission. A source grep cannot confirm app category, the effective submitted manifest, runtime behavior or Play Console approval. For loan-sensitive findings record which of those was verified before assigning severity.

Run `bash scripts/audit.sh <project-root-path>` from the play-store skill directory. With Bash and Python 3 the script parses permission XML and scans supported source assignments for literal credentials. Use `--manifest <variant-manifest.xml>` with the merged or packaged text XML from the audited variant. In source mode, `tools:node="remove"` and `removeAll` are merge directives and appear apart from permission declarations. Review the actual merged result before closing any permission finding.

### 18.1 Manifest Audit

```bash
# SMS/Call Log permissions — requires Permissions Declaration Form and exception approval:
grep -n "READ_SMS\|SEND_SMS\|RECEIVE_SMS\|RECEIVE_MMS\|RECEIVE_WAP_PUSH\|WRITE_SMS\|READ_CALL_LOG\|WRITE_CALL_LOG\|PROCESS_OUTGOING_CALLS" AndroidManifest.xml

# Loan-policy leads; confirm product scope and check the merged manifest for the submitted variant:
grep -En 'READ_CONTACTS|READ_PHONE_NUMBERS|ACCESS_FINE_LOCATION|READ_MEDIA_IMAGES|READ_MEDIA_VIDEO|READ_EXTERNAL_STORAGE|WRITE_EXTERNAL_STORAGE|QUERY_ALL_PACKAGES' AndroidManifest.xml

# Contacts Permissions Policy (effective 2027-01-27, target API 37+):
# Trace the queried URI; a picker-scoped URI is not proof of broad access.
grep -rn "ContactsContract\.Contacts\.CONTENT_URI\|CommonDataKinds\.Phone\.CONTENT_URI" --include="*.kt" --include="*.java"
grep -rn "ActivityResultContracts\.PickContact\|ACTION_PICK.*Contacts" --include="*.kt" --include="*.java"
# — If READ_CONTACTS is declared but Contact Picker is not used, broad access must be justified via Play Developer Declaration.

# Location leads (2027-01-27; button for one-time or infrequent precise location on target API 37+):
grep -nE 'ACCESS_FINE_LOCATION|ACCESS_COARSE_LOCATION|ACCESS_BACKGROUND_LOCATION|onlyForLocationButton' AndroidManifest.xml
# Inspect the effective ACCESS_FINE_LOCATION element for usesPermissionFlags="onlyForLocationButton" when button-only.
# Trace purpose and duration, verify the applicable Console declaration, and apply the loan ban independently (permissions.md §3.4).

# Geofencing via FGS (removed from approved use cases 2027-01-27):
grep -rn "GeofencingClient\|addGeofences" --include="*.kt" --include="*.java"
grep -n "FOREGROUND_SERVICE_LOCATION\|foregroundServiceType=\"location\"" AndroidManifest.xml
# — If GeofencingClient is used alongside a location FGS, confirm FGS is not the geofencing transport; use Geofence API directly.

# Photo/Video permissions (need declaration):
grep -n "READ_MEDIA_IMAGES\|READ_MEDIA_VIDEO\|READ_EXTERNAL_STORAGE" AndroidManifest.xml

# Conditional permissions: verify SDK, dates, core use, alternatives and declaration (permissions.md §§3.11–3.12):
grep -En 'ACCESS_LOCAL_NETWORK|MANAGE_CONTACTS|MANAGE_EXTERNAL_STORAGE' AndroidManifest.xml

# Foreground services: use the entry-point leads from scripts/audit.sh.
# Trace each call to the service that runs in the foreground and check its
# android:foregroundServiceType in the audited variant's merged manifest.

# Exported components without protection:
grep -n "exported=\"true\"" AndroidManifest.xml

# Backup configuration:
grep -n "allowBackup" AndroidManifest.xml
```

### 18.2 Code Audit

`scripts/audit.sh` reports file and line for `Log.d/v/i`, `printStackTrace()`, device identifiers, and installed-app enumeration across Android modules. It excludes build output, generated sources, and test source sets. Check whether each logging call is reachable in the submitted variant and whether a `BuildConfig.DEBUG` guard covers it. For identifiers and package queries, verify the actual access, purpose, data flow, and applicable declarations.

```bash
# Literal credentials: use `scripts/audit.sh` for redacted file and line evidence.
# It skips generated/build/test files, detects common Kotlin/Java/Gradle literal assignments,
# and reports quoted BuildConfig values as leads for purpose and privilege review.
# Verify how each literal is used. Field names, documentation and public identifiers can resemble credentials.
# Keep actual values out of findings and logs. Assess confirmed exposures against the applicable policy.

# Sensitive URL query parameters: scripts/audit.sh reports redacted source locations.
# Trace the runtime value and destination before calling it a confirmed exposure.

# SMS content access (requires exception approval; must comply with Spyware Policy):
grep -rn "Telephony.Sms\|SmsMessage\|pdus\|content://sms" --include="*.kt" --include="*.java"
```

### 18.3 Build Config Audit

Use the resolved runtime dependency tree to identify attribution SDKs when verifying data behavior and consent (see `build-and-signing.md` §1.6).

Pass `--manifest` with the submitted mobile variant's merged or packaged text XML to check its effective `targetSdkVersion` against §1.1. For a manifest with `android:debuggable="true"`, the scanner records the observed SDK level and leaves the submission decision at `NEEDS_CONFIRMATION`.

```bash
# Billing leads; verify the resolved dependency for the submitted variant (§1.3):
grep -rn 'com\.android\.billingclient' --include="*.gradle*" --include="*.toml"

# Native source leads; inspect the actual bundle for all native libraries and 16 KB compatibility (§1.5):
find . -type f -path '*/src/*/jniLibs/*.so'

# Check minify/shrink:
grep -rn "minifyEnabled\|shrinkResources" --include="*.gradle*"

# Review signing password literals at the redacted locations from `scripts/audit.sh`.
# Trace candidates and secret providers to the signing configuration used for the submitted variant.

# Check for debug-only code that might leak to release:
grep -rn "BuildConfig.DEBUG" --include="*.kt" --include="*.java" -c
```

---

### 18.4 Spyware & Consent Flow Audit

Run `scripts/audit.sh <project-root> --manifest <variant-manifest.xml>` with the submitted variant's merged or packaged Manifest to resolve `<application android:name>` and locate its class declaration across modules. Trace initialization from that class and verify when user data is first accessed. Treat class matches and unresolved source or manifest evidence as `NEEDS_CONFIRMATION`.

```bash
# Consent dialog — does "decline" actually prevent data collection?
grep -rn "okListener\|confirmListener\|agreeListener" --include="*.kt" --include="*.java" -A 3
grep -rn "refuseListener\|cancelListener\|declineListener" --include="*.kt" --include="*.java" -A 3

# Locate AppsFlyer init and start separately:
python3 skills/play-store/scripts/audit_evidence.py source "$PROJECT_ROOT" | awk -F '\t' '$1 == "appsflyer_init" || $1 == "appsflyer_start"'
# Locate other SDK initialization calls:
grep -rn "FirebaseApp.initializeApp" --include="*.kt" --include="*.java"
grep -rn "FacebookSdk.*initialize" --include="*.kt" --include="*.java"

# SMS body content upload — locate transmission paths for investigation.
# Verdict is governed by spyware-policy.md §11.4 two-gate model
# (Gate 1 Permissions Declaration / Gate 2 actually-exfiltrated content),
# not by the presence or absence of these patterns.
grep -rn "SP_BODY\|sms_body\|message_body" --include="*.kt" --include="*.java" | grep -i "add\|put\|property"

# Incremental/continuous SMS collection — locate scheduling/state markers:
grep -rn "SMS_SUCCESS_TIME\|last.*sms.*time\|sms.*timestamp" --include="*.kt" --include="*.java"

# SQL LIKE patterns near SMS code — locate any in-query filtering logic:
grep -rn "LIKE\|like" --include="*.kt" --include="*.java" | grep -i "sms\|body\|message"
```

AppsFlyer calls are reported as `NEEDS_CONFIRMATION`. The scanner locates calls through `AppsFlyerLib.getInstance()` and recognizable same-file SDK variables. Trace wrappers, callbacks, and the submitted SDK version to determine when data is accessed, collected, or transmitted. [SDK 6 integration](https://dev.appsflyer.com/hc/docs/integrate-android-sdk) · [SDK 7 integration](https://dev.appsflyer.com/hc/docs/integrate-android-sdk-7) · [Google Play User Data](https://support.google.com/googleplay/android-developer/answer/10144311?hl=en)

### 18.5 Device Abuse Audit

```bash
# Device settings write leads: verify behavior, consent, reversibility and purpose (device-abuse.md §12.1).
python3 skills/play-store/scripts/audit_evidence.py source "$PROJECT_ROOT" | awk -F '\t' '$1 == "settings_write" { print $2 }'

# Accessibility service leads: confirm Console approval and actual behavior (permissions.md §3.12).
grep -rn "AccessibilityService\|BIND_ACCESSIBILITY_SERVICE" --include="*.xml" --include="*.kt" --include="*.java"

# Action APIs identify code to inspect, not autonomous behavior or a policy violation:
grep -rn "performAction\|performGlobalAction\|dispatchGesture" --include="*.kt" --include="*.java"
grep -rn "AccessibilityNodeInfo.*ACTION_" --include="*.kt" --include="*.java"
grep -rn "GestureDescription\|StrokeDescription" --include="*.kt" --include="*.java"
grep -rn "getRootInActiveWindow\|getWindows" --include="*.kt" --include="*.java"

# Device admin API and receiver evidence (device-abuse.md §12.3).
python3 skills/play-store/scripts/audit_evidence.py source "$PROJECT_ROOT" | awk -F '\t' '$1 == "device_admin_call" { print $2 }'
python3 skills/play-store/scripts/audit_evidence.py manifest "$VARIANT_MANIFEST" | awk -F '\t' '$1 == "device_admin_receiver" { print $2 }'

# Class loader calls (trace the contents and source, see deceptive-behavior.md §10.5).
python3 skills/play-store/scripts/audit_evidence.py source "$PROJECT_ROOT" | awk -F '\t' '$1 == "dynamic_loader_call" { print $2 }'

# Command execution calls (verify command, trigger and impact).
python3 skills/play-store/scripts/audit_evidence.py source "$PROJECT_ROOT" | awk -F '\t' '$1 == "command_execution_call" { print $2 }'

# System UI mimicry:
grep -rn "AlertDialog" --include="*.kt" --include="*.java" | grep -i "system\|update\|warning\|virus\|security"

# FLAG_SECURE compliance (all apps must respect FLAG_SECURE):
grep -rn "MediaProjection\|createScreenCapture\|PixelCopy" --include="*.kt" --include="*.java"
python3 skills/play-store/scripts/audit_evidence.py source "$PROJECT_ROOT" | awk -F '\t' '$1 == "secure_flag_clear_call" { print $2 }'
grep -rn "MediaRecorder.*setVideoSource\|createVirtualDisplay" --include="*.kt" --include="*.java"
```

### 18.6 Loan App Harassment Audit

```bash
# Contact list access for collection:
grep -rn "ContactsContract\|READ_CONTACTS" --include="*.kt" --include="*.java"

# Automated SMS/calling to contacts:
grep -rn "SmsManager\|sendTextMessage" --include="*.kt" --include="*.java"
grep -rn "ACTION_CALL\b" --include="*.kt" --include="*.java"

# Debt collection language:
grep -rn "cobro\|cobranza\|mora\|deuda\|vencido\|atrasado" --include="*.xml" --include="*.kt" --include="*.java" -i

# Aggressive notification scheduling:
grep -rn "NotificationManager\|NotificationCompat" --include="*.kt" --include="*.java" | grep -i "overdue\|payment\|remind\|cobr"

# Possible SMS, installed-app or contact inputs to credit scoring:
python3 skills/play-store/scripts/audit_evidence.py source "$PROJECT_ROOT" | awk -F '\t' '$1 == "credit_scoring_input" { print $2 }'
```

Credit-scoring leads use same-line terms in Kotlin or Java source. Paths, build output and test source sets are excluded from matching. Trace the actual data to the lending decision, including flows spread across files or handled by a server.
