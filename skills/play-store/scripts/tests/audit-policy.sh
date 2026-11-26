#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR=$(cd -- "$(dirname -- "$0")/.." && pwd)
FIXTURE=$(mktemp -d)
trap 'rm -rf -- "$FIXTURE"' EXIT
mkdir -p "$FIXTURE/app/src/main"
MANIFEST="$FIXTURE/app/src/main/AndroidManifest.xml"

printf '%s\n' '<manifest xmlns:android="http://schemas.android.com/apk/res/android" />' > "$MANIFEST"
output=$(bash "$SCRIPT_DIR/audit.sh" "$FIXTURE")
[[ "$output" == *'Total findings: 1'* && "$output" == *'[NEEDS_CONFIRMATION] Submission targetSdkVersion'* ]]
[[ "$output" != *'Possible AppFunctions exposure'* ]]

# Source configuration cannot pass or block a submission. Only use the supplied variant.
printf '%s\n' 'android { defaultConfig { targetSdk = 35 } }' > "$FIXTURE/app/build.gradle.kts"
VARIANT="$FIXTURE/submitted manifest.xml"
for target_sdk in 34 35 36 37; do
    cat > "$VARIANT" <<XML
<manifest xmlns:a="http://schemas.android.com/apk/res/android">
    <uses-sdk a:minSdkVersion="24" a:targetSdkVersion="$target_sdk" />
</manifest>
XML
    status=0
    output=$(bash "$SCRIPT_DIR/audit.sh" "$FIXTURE" --manifest "$VARIANT") || status=$?
    if (( target_sdk < 36 )); then
        [[ "$status" == 1 && "$output" == *'[BLOCKER] Submission targetSdkVersion below API 36'* ]]
        [[ "$output" == *"$VARIANT:2: targetSdkVersion=$target_sdk"* && "$output" == *'BLOCKER findings: 1'* ]]
    else
        [[ "$status" == 0 && "$output" == *"[PASS] Submission targetSdkVersion=$target_sdk meets API 36+"* ]]
        [[ "$output" != *'[NEEDS_CONFIRMATION] Submission targetSdkVersion'* ]]
    fi
done
for target_sdk in 35 36; do
    cat > "$VARIANT" <<XML
<manifest xmlns:a="http://schemas.android.com/apk/res/android">
    <uses-sdk a:targetSdkVersion="$target_sdk" />
    <application a:debuggable="true" />
</manifest>
XML
    output=$(bash "$SCRIPT_DIR/audit.sh" "$FIXTURE" --manifest "$VARIANT")
    [[ "$output" == *'[NEEDS_CONFIRMATION] Submission targetSdkVersion'* ]]
    [[ "$output" == *"debuggable variant targetSdkVersion=$target_sdk"* && "$output" == *'BLOCKER findings: 0'* ]]
    [[ "$output" != *'[PASS] Submission targetSdkVersion'* ]]
done
for sdk_element in '<uses-sdk a:minSdkVersion="35" />' '<uses-sdk a:targetSdkVersion="${targetApi}" />' \
    '<uses-sdk a:targetSdkVersion="35" /><uses-sdk a:targetSdkVersion="36" />'; do
    printf '<manifest xmlns:a="http://schemas.android.com/apk/res/android">%s</manifest>\n' "$sdk_element" > "$VARIANT"
    output=$(bash "$SCRIPT_DIR/audit.sh" "$FIXTURE" --manifest "$VARIANT")
    [[ "$output" == *'[NEEDS_CONFIRMATION] Submission targetSdkVersion'* && "$output" == *'BLOCKER findings: 0'* ]]
    [[ "$output" != *'[PASS] Submission targetSdkVersion'* ]]
done
printf '%s\n' '<manifest xmlns:a="http://schemas.android.com/apk/res/android"><uses-sdk a:targetSdkVersion="35" /></manifest>' > "$MANIFEST"
output=$(bash "$SCRIPT_DIR/audit.sh" "$FIXTURE")
[[ "$output" == *'Total findings: 1'* && "$output" == *'[NEEDS_CONFIRMATION] Submission targetSdkVersion'* ]]
[[ "$output" == *'BLOCKER findings: 0'* ]]
printf '%s\n' 'PASS: submitted target SDK boundary, missing evidence, and source-only scan'

# Only executable URL query leads should require review, with values redacted.
SOURCE="$FIXTURE/app/src/main/ScannerExamples.kt"
cat > "$SOURCE" <<'KOTLIN'
// Documentation only: "https://example.invalid/?token=fixture-comment-token"
/* Block comment /* nested */ "https://example.invalid/?password=fixture-comment-password" */
val docsUrl = "https://example.invalid/?token=placeholder"
val label = "token=public-label"
val docsFragment = "https://example.invalid/#section?secret=fixture-fragment-value"
KOTLIN
output=$(bash "$SCRIPT_DIR/audit.sh" "$FIXTURE")
[[ "$output" == *'Total findings: 1'* && "$output" == *'[NEEDS_CONFIRMATION] Submission targetSdkVersion'* ]]
cat >> "$SOURCE" <<'KOTLIN'
fun buildUrl(sessionValue: String): String = "https://example.invalid/path?token=$sessionValue"
val fixedUrl = "https://example.invalid/path?public=1&KEY=fixture-value"
fun appendQuery(value: String): String = "?password=" + value
KOTLIN
output=$(bash "$SCRIPT_DIR/audit.sh" "$FIXTURE")
[[ "$output" == *'[NEEDS_CONFIRMATION] Possible sensitive data in URL query parameters'* ]]
[[ "$output" == *'ScannerExamples.kt:6'* && "$output" == *'ScannerExamples.kt:7'* && "$output" == *'ScannerExamples.kt:8'* ]]
[[ "$output" == *'BLOCKER findings: 0'* && "$output" != *'fixture-'* && "$output" != *'https://'* ]]

# Service declarations alone cannot establish foreground execution or a missing type.
cat > "$MANIFEST" <<'XML'
<manifest xmlns:a="http://schemas.android.com/apk/res/android">
    <uses-sdk a:targetSdkVersion="36" />
    <application>
        <service a:name=".TypedForegroundService"
                 a:foregroundServiceType="dataSync" />
        <service a:name=".OrdinaryBoundService" />
    </application>
</manifest>
XML
printf '%s\n' '// startForeground(1, notification)' 'fun bind() = bindService(intent, connection, flags)' > "$SOURCE"
output=$(bash "$SCRIPT_DIR/audit.sh" "$FIXTURE" --manifest "$MANIFEST")
[[ "$output" == *'Total findings: 0'* ]]
printf '%s\n' 'fun promote() = startForeground(1, notification)' > "$SOURCE"
output=$(bash "$SCRIPT_DIR/audit.sh" "$FIXTURE" --manifest "$MANIFEST")
[[ "$output" == *'[NEEDS_CONFIRMATION] Foreground service entry points'* && "$output" == *'ScannerExamples.kt:1'* ]]
[[ "$output" != *'[WARNING] Foreground service'* && "$output" != *'OrdinaryBoundService'* ]]
: > "$SOURCE"

# Simulate a command error in a direct grep and in the first half of a pipeline.
SHIMS="$FIXTURE/bin"
mkdir -p "$SHIMS"
REAL_GREP=$(command -v grep)
cat > "$SHIMS/grep" <<'SH'
#!/bin/sh
for argument do
    case "$argument" in
        *"$AUDIT_TEST_FAIL_PATTERN"*) printf '%s\n' 'fixture-error-details' >&2; exit 2 ;;
    esac
done
exec "$AUDIT_TEST_REAL_GREP" "$@"
SH
chmod +x "$SHIMS/grep"
for pattern in 'minifyEnabled' 'SP_BODY'; do
    status=0
    output=$(PATH="$SHIMS:$PATH" AUDIT_TEST_REAL_GREP="$REAL_GREP" AUDIT_TEST_FAIL_PATTERN="$pattern" \
        bash "$SCRIPT_DIR/audit.sh" "$FIXTURE" --manifest "$MANIFEST" 2>&1) || status=$?
    [[ "$status" == 2 && "$output" == *'ERROR: Check failed (status 2)'* ]]
    [[ "$output" != *'Audit Summary'* && "$output" != *'fixture-error-details'* ]]
done
cat > "$SHIMS/find" <<'SH'
#!/bin/sh
exit 1
SH
chmod +x "$SHIMS/find"
status=0
output=$(PATH="$SHIMS:$PATH" AUDIT_TEST_REAL_GREP="$REAL_GREP" AUDIT_TEST_FAIL_PATTERN='unmatched-fixture-pattern' \
    bash "$SCRIPT_DIR/audit.sh" "$FIXTURE" --manifest "$MANIFEST" 2>&1) || status=$?
[[ "$status" == 2 && "$output" == *'ERROR: Check failed (status 1): Native library source evidence'* ]]
[[ "$output" != *'Audit Summary'* ]]

printf '%s\n' 'PASS: URL and foreground-service evidence, redaction, and direct and piped check errors'

printf '%s\n' \
    '<manifest xmlns:android="http://schemas.android.com/apk/res/android" xmlns:tools="http://schemas.android.com/tools">' \
    '<uses-permission android:name="android.permission.READ_SMS" />' \
    '<uses-permission android:name="android.permission.READ_CALL_LOG" />' \
    '<uses-permission android:name="android.permission.READ_CONTACTS" tools:node="remove" />' \
    '<uses-permission android:name="android.permission.READ_MEDIA_VIDEO" />' \
    '<uses-permission android:name="android.permission.ACCESS_FINE_LOCATION"' \
    '    android:usesPermissionFlags="onlyForLocationButton" />' \
    '<uses-permission android:name="android.permission.ACCESS_COARSE_LOCATION" />' \
    '<uses-permission android:name="android.permission.ACCESS_BACKGROUND_LOCATION" />' \
    '<uses-permission android:name="android.permission.USE_FULL_SCREEN_INTENT" />' \
    '<uses-permission android:name="android.permission.ACCESS_LOCAL_NETWORK" />' \
    '<uses-permission android:name="android.permission.MANAGE_CONTACTS" />' \
    '<uses-permission android:name="android.permission.MANAGE_EXTERNAL_STORAGE" />' \
    '</manifest>' > "$MANIFEST"
printf '%s\n' \
    'import androidx.appfunctions.AppFunction' \
    '@AppFunction(isEnabled = true)' \
    'fun requestLoan(): Unit = Unit' \
    'fun onUserAction(node: AccessibilityNodeInfo): Unit = run { node.performAction(AccessibilityNodeInfo.ACTION_CLICK) }' \
    'fun loadReference(): Unit = run { ContactsContract.Contacts.CONTENT_URI }' \
    'fun configureFirebase(context: Context): Unit { FirebaseApp.initializeApp(context) }' \
    'fun configureFacebook(context: Context): Unit { FacebookSdk.initialize(context) }' \
    > "$FIXTURE/app/src/main/LoanExample.kt"
mkdir -p "$FIXTURE/gradle" "$FIXTURE/app/src/main/jniLibs/arm64-v8a"
printf '%s\n' 'billing = { module = "com.android.billingclient:billing-ktx", version = "7.1.1" }' > "$FIXTURE/gradle/libs.versions.toml"
touch "$FIXTURE/app/src/main/jniLibs/arm64-v8a/libkyc_fixture.so"

output=$(bash "$SCRIPT_DIR/audit.sh" "$FIXTURE")
for check in 'SMS/Call Log permissions' 'Loan-policy permission candidates' 'Location permissions' \
    'Conditional local network/contact management' 'All Files Access' 'Full-screen intent permission' \
    'Possible AppFunctions exposure' 'Accessibility service evidence' 'Contact data access' \
    'Firebase init' 'Facebook SDK init' \
    'Submission targetSdkVersion' 'Play Billing dependency evidence' 'Native library source evidence'; do
    if [[ "$output" != *"[NEEDS_CONFIRMATION] $check"* ]]; then
        printf 'Missing evidence-only check: %s\n%s\n' "$check" "$output" >&2
        exit 1
    fi
done
[[ "$output" == *'BLOCKER findings: 0'* ]]
[[ "$output" == *'READ_MEDIA_VIDEO'* && "$output" == *'ACCESS_FINE_LOCATION'* ]]
[[ "$output" == *'android:usesPermissionFlags="onlyForLocationButton"'* ]]
for permission in ACCESS_COARSE_LOCATION ACCESS_BACKGROUND_LOCATION USE_FULL_SCREEN_INTENT; do
    [[ "$output" == *"android.permission.$permission"* ]]
done

printf '%s\n' 'PASS: clean scan and evidence-only loan and build policy leads'

# Cover KaLoan's multiline removal markers, namespace aliases and generated-code false positive.
cat > "$MANIFEST" <<'XML'
<manifest xmlns:a="http://schemas.android.com/apk/res/android"
          xmlns:t="http://schemas.android.com/tools">
    <!-- <uses-permission a:name="android.permission.QUERY_ALL_PACKAGES" /> -->
    <uses-permission
        a:name="android.permission.READ_CALL_LOG"
        t:node="remove" />
    <uses-permission a:name="android.permission.READ_CONTACTS" t:node="remove" t:selector="sample.sdk" />
    <uses-permission t:node="removeAll" />
    <uses-permission a:name="android.permission.ACCESS_FINE_LOCATION" t:node="remove" />
    <uses-permission a:name="android.permission.READ_SMS" />
    <permission a:name="android.permission.MANAGE_EXTERNAL_STORAGE" />
</manifest>
XML
mkdir -p "$FIXTURE/app/build/generated/source/proto/debug" "$FIXTURE/app/src/test"
cat > "$FIXTURE/app/build/generated/source/proto/debug/UserProfile.java" <<'JAVA'
private String token_ = "";
public String getToken() { return token_; }
private static final String API_KEY = "fixture-generated-only";
JAVA
printf '%s\n' 'val apiKey = "fixture-test-only"' > "$FIXTURE/app/src/test/FakeCredentials.kt"
cat > "$FIXTURE/app/src/main/CredentialExamples.kt" <<'KOTLIN'
// val apiKey = "fixture-comment-only"
val token: String = session.token
val tokenAlias = "accessToken"
val token = "token"
val password = ""
val clientSecret = "${project.secret}"
val authToken = "Bearer " + currentSession()
fun preview() = PasswordScreen(password = "fixture-preview-value")
KOTLIN
cat >> "$FIXTURE/app/build.gradle.kts" <<'GRADLE'
storePassword = System.getenv("STORE_PASSWORD")
keyPassword = providers.gradleProperty("uploadKeyPassword").orNull
buildConfigField("String", "API_KEY", "\"fixture-embedded-config\"")
GRADLE
output=$(bash "$SCRIPT_DIR/audit.sh" "$FIXTURE")
[[ "$output" == *'[INFO] Permission removal directives'* ]]
[[ "$output" == *'[NEEDS_CONFIRMATION] SMS/Call Log permissions'* && "$output" == *'android.permission.READ_SMS'* ]]
[[ "$output" == *'[NEEDS_CONFIRMATION] Embedded BuildConfig credential-like literals'* ]]
[[ "$output" == *'BLOCKER findings: 0'* ]]
for unexpected in 'Loan-policy permission candidates' 'Location permissions' 'All Files Access' \
    'QUERY_ALL_PACKAGES' 'UserProfile.java' 'CredentialExamples.kt' 'fixture-'; do
    [[ "$output" != *"$unexpected"* ]] || { printf 'Unexpected source result: %s\n' "$unexpected" >&2; exit 1; }
done

# Explicit variant evidence can confirm SDK/overlay additions even with source removal markers.
VARIANT="$FIXTURE/app/build/merged manifest.xml"
cat > "$VARIANT" <<'XML'
<manifest xmlns:a="http://schemas.android.com/apk/res/android">
    <uses-permission-sdk-23 a:name="android.permission.READ_CONTACTS" />
    <uses-permission a:name="android.permission.QUERY_ALL_PACKAGES" />
</manifest>
XML
output=$(bash "$SCRIPT_DIR/audit.sh" "$FIXTURE" --manifest "$VARIANT")
[[ "$output" == *'Supplied variant manifest'* && "$output" == *'[NEEDS_CONFIRMATION] Loan-policy permission candidates'* ]]
[[ "$output" == *'android.permission.READ_CONTACTS'* && "$output" == *'android.permission.QUERY_ALL_PACKAGES'* ]]
[[ "$output" != *'Permission removal directives'* && "$output" != *'READ_SMS'* ]]

# Literal candidates still surface from Gradle signing and nested source modules without exposing values.
MODULE="$FIXTURE/feature's source"
mkdir -p "$MODULE/src/main"
cat > "$MODULE/src/main/RealCredential.kt" <<'KOTLIN'
val apiKey: String =
    "fixture-source-secret"
fun log() = Log.i("Demo", apiKey)
KOTLIN
cat > "$MODULE/build.gradle" <<'GRADLE'
storePassword 'fixture-signing-secret'
GRADLE
cat >> "$FIXTURE/app/src/main/CredentialExamples.kt" <<'KOTLIN'
val clientSecret = "fixture-log-secret"; Log.i("tag", "fixture-context.kt:123:output")
KOTLIN
status=0
output=$(bash "$SCRIPT_DIR/audit.sh" "$FIXTURE" --manifest "$VARIANT") || status=$?
[[ "$status" == 0 && "$output" == *'BLOCKER findings: 0'* ]]
[[ "$output" == *'[NEEDS_CONFIRMATION] Credential-like literals'* ]]
[[ "$output" == *'[INFO] Gradle signing password candidates'* ]]
[[ "$output" == *'RealCredential.kt:1 [literal redacted]'* && "$output" == *'build.gradle:1 [literal redacted]'* ]]
[[ "$output" != *'fixture-'* ]]

# Missing arguments and malformed variant XML must have their own exit status.
status=0
output=$(bash "$SCRIPT_DIR/audit.sh" 2>&1) || status=$?
[[ "$status" == 2 && "$output" == *'Usage:'* ]]
printf '%s\n' '<manifest><uses-permission>' > "$VARIANT"
status=0
output=$(bash "$SCRIPT_DIR/audit.sh" "$FIXTURE" --manifest "$VARIANT" 2>&1) || status=$?
[[ "$status" == 2 && "$output" == *'Cannot read manifest evidence'* ]]

printf '%s\n' 'PASS: source removals, supplied variant evidence, credential redaction and exit codes'

# Module names and an empty app directory must not influence source evidence.
MODULE_PROJECT="$FIXTURE/module-project"
MOBILE_SOURCE="$MODULE_PROJECT/mobile/src/main/java"
mkdir -p "$MOBILE_SOURCE"
cat > "$MOBILE_SOURCE/MobileEvidence.kt" <<'KOTLIN'
fun logState(): Unit = run { Log.d("Example", "fixture-private-log") }
fun recordException(error: Exception): Unit = error.printStackTrace()
fun readIdentifier(context: Context): Info = AdvertisingIdClient.getAdvertisingIdInfo(context)
fun listPackages(manager: PackageManager): List<PackageInfo> = manager.getInstalledPackages(0)
KOTLIN
cat > "$MOBILE_SOURCE/CommentOnly.kt" <<'KOTLIN'
// Log.v("Example", "fixture-comment"); error.printStackTrace(); getInstalledPackages(0)
val note: String = "Log.i( ANDROID_ID printStackTrace() queryIntentActivities()"
KOTLIN
for excluded in build/generated generated src/test src/androidTest src/testFixtures src/testDemo src/androidTestDemo; do
    mkdir -p "$MODULE_PROJECT/mobile/$excluded"
    cp "$MOBILE_SOURCE/MobileEvidence.kt" "$MODULE_PROJECT/mobile/$excluded/ExcludedEvidence.kt"
done

assert_mobile_evidence() {
    local findings="$1" check line
    for check in 'Debug logging' 'printStackTrace' 'Device ID collection' 'Installed apps enumeration'; do
        [[ "$findings" == *"[WARNING] $check"* ]]
    done
    for line in 1 2 3 4; do
        [[ "$findings" == *"MobileEvidence.kt:$line"* ]]
    done
    for check in 'Source directory not found' 'fixture-private-log' 'CommentOnly.kt' 'ExcludedEvidence.kt'; do
        [[ "$findings" != *"$check"* ]]
    done
    [[ "$findings" == *'BLOCKER findings: 0'* ]]
}

single_module_output=$(bash "$SCRIPT_DIR/audit.sh" "$MODULE_PROJECT")
assert_mobile_evidence "$single_module_output"
mkdir -p "$MODULE_PROJECT/app/src/main"
output=$(bash "$SCRIPT_DIR/audit.sh" "$MODULE_PROJECT")
assert_mobile_evidence "$output"

FEATURE_SOURCE="$MODULE_PROJECT/feature/src/demo/java"
mkdir -p "$FEATURE_SOURCE"
cat > "$FEATURE_SOURCE/FeatureEvidence.java" <<'JAVA'
class FeatureEvidence {
    void report(RuntimeException error) { android.util.Log.i("Example", "fixture-private-log"); error.printStackTrace(); }
    void list(PackageManager manager, Intent request) { manager.queryIntentActivities(request, 0); }
}
JAVA
output=$(bash "$SCRIPT_DIR/audit.sh" "$MODULE_PROJECT")
assert_mobile_evidence "$output"
[[ "$output" == *'feature/src/demo/java/FeatureEvidence.java:2'* && "$output" == *'feature/src/demo/java/FeatureEvidence.java:3'* ]]
printf '%s\n' 'PASS: module-independent source evidence, variant sources and test/build exclusions'

# Credit-input leads must come from application source, not from paths or generated code.
CREDIT_PROJECT="$FIXTURE/credit-project"
mkdir -p "$CREDIT_PROJECT"
CREDIT_PROJECT=$(cd -- "$CREDIT_PROJECT" && pwd -P)
CREDIT_SOURCE="$CREDIT_PROJECT/app/src/main/java/contact"
CREDIT_VARIANT="$CREDIT_PROJECT/feature/src/demo/java"
mkdir -p "$CREDIT_SOURCE" "$CREDIT_VARIANT"
cat > "$CREDIT_SOURCE/PositiveInput.kt" <<'KOTLIN'
fun evaluate(sms: String) = riskScore(sms)
fun evaluateApps(installedApps: List<String>) = creditScore(installedApps)
val mapping = mapOf("riskScore" to "sms_fixture_redacted")
KOTLIN
cat > "$CREDIT_VARIANT/PositiveInput.java" <<'JAVA'
class PositiveInput {
    void evaluate(String contactNumber) { assess(contactNumber); }
}
JAVA
cat > "$CREDIT_SOURCE/CreditOnly.kt" <<'KOTLIN'
package com.example.credit.apps
import com.example.credit.assessContact
// riskScore(sms)
/* riskScore(sms) */
fun requestCredit() = getCredit()
val creditApproved = true
KOTLIN
for excluded in app/build/generated/ksp/debug/java generated app/src/test app/src/androidTest app/src/testFixtures app/src/testDemo; do
    mkdir -p "$CREDIT_PROJECT/$excluded"
    printf '%s\n' 'class ExcludedCreditEvidence { int score = riskScore(sms); }' \
        > "$CREDIT_PROJECT/$excluded/ExcludedCreditEvidence.java"
done
output=$(bash "$SCRIPT_DIR/audit.sh" "$CREDIT_PROJECT")
lead='[NEEDS_CONFIRMATION] Possible sensitive inputs to credit scoring (trace data to decision)'
expected=$(printf '  %s\n    %s\n' "$lead" "$CREDIT_SOURCE/PositiveInput.kt:1")
expected+=$(printf '\n    %s' "$CREDIT_SOURCE/PositiveInput.kt:2" "$CREDIT_SOURCE/PositiveInput.kt:3" "$CREDIT_VARIANT/PositiveInput.java:2")
if [[ "$output" != *"$expected"* || "$output" != *'BLOCKER findings: 0'* ]]; then
    printf '%s\n' 'FAIL: missing expected credit-input locations or unexpected blocker' >&2
    exit 1
fi
if [[ "$output" == *'CreditOnly.kt:'* || "$output" == *'ExcludedCreditEvidence.java:'* || "$output" == *'sms_fixture_redacted'* ]]; then
    printf '%s\n' 'FAIL: credit-input scan reported unrelated evidence or printed a source value' >&2
    exit 1
fi
printf '%s\n' 'PASS: credit-input evidence excludes paths, comments and generated/test code and prints only locations'

# Exercise AppsFlyer independently of project layout, wrapper names, and Kotlin/Java call style.
SDK_PROJECT="$FIXTURE/sdk-project"
mkdir -p "$SDK_PROJECT"
SDK_PROJECT=$(cd -- "$SDK_PROJECT" && pwd -P)
KOTLIN_SDK_SOURCE="$SDK_PROJECT/mobile/src/main/kotlin"
JAVA_SDK_SOURCE="$SDK_PROJECT/tracking/src/demo/java"
mkdir -p "$KOTLIN_SDK_SOURCE" "$JAVA_SDK_SOURCE"
cat > "$KOTLIN_SDK_SOURCE/Attribution.kt" <<'KOTLIN'
import com.appsflyer.AppsFlyerLib as AttributionClient
fun configure(context: Context) {
    val client = AttributionClient.getInstance()
    client.init("fixture-private-sdk-key", null, context)
    if (hasConsent()) client.start(context)
    run { val client = OtherClient(); client.start() }
}
fun defer(context: Context) {
    AttributionClient.getInstance()
        .init("fixture-private-sdk-key", null, context)
    AttributionClient.getInstance().registerSessionReadyListener {
        if (hasConsent()) AttributionClient.getInstance().start()
    }
}
fun startNullable() {
    val instance: AttributionClient? = findClient()
    instance?.start()
}
fun otherWork() { val client = OtherClient(); client.start(); client.init() }
KOTLIN
cat > "$JAVA_SDK_SOURCE/Tracker.java" <<'JAVA'
import com.appsflyer.AppsFlyerLib;
class Tracker {
    private final AppsFlyerLib sdk = AppsFlyerLib.getInstance();
    void initialize(Context context) { sdk.init("fixture-private-sdk-key", null, context); }
    void start(Context context) { this.sdk.start(context); }
    void qualified(Context context) { com.appsflyer.AppsFlyerLib.getInstance().start(context); }
    void other() { OtherClient sdk = new OtherClient(); sdk.start(); }
    void fluent(Context context) {
        AppsFlyerLib.getInstance().init("fixture-private-sdk-key", null, context)
            .start(context);
    }
}
JAVA
cat > "$KOTLIN_SDK_SOURCE/Incidental.kt" <<'KOTLIN'
import com.appsflyer.AppsFlyerLib
// AppsFlyerLib.getInstance().start()
/* AppsFlyerLib.getInstance().init(key, null, context) */
val sample = "AppsFlyerLib.getInstance().start()"
val unrelated = AppsFlyerLib.getInstance().getAppsFlyerUID(context)
fun incidental() { AppsFlyerLib.getInstance(); other.start() }
fun fake() { sample.appsflyer.AppsFlyerLib.getInstance().start() }
fun restart() { AppsFlyerLib.getInstance().restart() }
KOTLIN
for excluded in mobile/build/generated/ksp mobile/src/test mobile/src/androidTestDemo; do
    mkdir -p "$SDK_PROJECT/$excluded"
    cp "$JAVA_SDK_SOURCE/Tracker.java" "$SDK_PROJECT/$excluded/ExcludedAppsFlyer.java"
done
sdk_rows=$(python3 "$SCRIPT_DIR/audit_evidence.py" source "$SDK_PROJECT" | awk '/^appsflyer_/')
expected_sdk_rows=$(printf '%s\t%s\n' \
    appsflyer_init "$KOTLIN_SDK_SOURCE/Attribution.kt:4" \
    appsflyer_start "$KOTLIN_SDK_SOURCE/Attribution.kt:5" \
    appsflyer_init "$KOTLIN_SDK_SOURCE/Attribution.kt:10" \
    appsflyer_start "$KOTLIN_SDK_SOURCE/Attribution.kt:12" \
    appsflyer_start "$KOTLIN_SDK_SOURCE/Attribution.kt:17" \
    appsflyer_init "$JAVA_SDK_SOURCE/Tracker.java:4" \
    appsflyer_start "$JAVA_SDK_SOURCE/Tracker.java:5" \
    appsflyer_start "$JAVA_SDK_SOURCE/Tracker.java:6" \
    appsflyer_init "$JAVA_SDK_SOURCE/Tracker.java:9" \
    appsflyer_start "$JAVA_SDK_SOURCE/Tracker.java:10")
if [[ "$sdk_rows" != "$expected_sdk_rows" ]]; then
    printf 'FAIL: unexpected AppsFlyer source locations\n%s\n' "$sdk_rows" >&2
    exit 1
fi
output=$(bash "$SCRIPT_DIR/audit.sh" "$SDK_PROJECT")
if [[ "$output" != *'[NEEDS_CONFIRMATION] AppsFlyer init calls'* || "$output" != *'[NEEDS_CONFIRMATION] AppsFlyer start calls'* ||
    "$output" != *'BLOCKER findings: 0'* || "$output" == *'fixture-private-sdk-key'* || "$output" == *'[WARNING] AppsFlyer'* ]]; then
    printf '%s\n' 'FAIL: incorrect AppsFlyer report status or source redaction' >&2
    exit 1
fi
printf '%s\n' 'PASS: AppsFlyer Kotlin and Java call sites, scope and source exclusions, and report status'

# Report attribution dependency evidence without changing the release verdict.
DEPENDENCY_PROJECT="$FIXTURE/dependency-project"
mkdir -p "$DEPENDENCY_PROJECT/app" "$DEPENDENCY_PROJECT/gradle" "$DEPENDENCY_PROJECT/app/build/generated"
DEPENDENCY_BUILD="$DEPENDENCY_PROJECT/app/build.gradle.kts"
DEPENDENCY_INFO='[INFO] AppsFlyer dependency without a resolved Install Referrer match'
DEPENDENCY_UNRESOLVED='[INFO] AppsFlyer dependency resolution is incomplete'
cat > "$DEPENDENCY_PROJECT/gradle/libs.versions.toml" <<'TOML'
[libraries]
attribution-sdk = { module = "com.appsflyer:af-android-sdk", version = "7.0.0" }
play_referrer = { group = "com.android.installreferrer", name = "installreferrer", version = "2.2" }
[bundles]
attribution = [
    "attribution-sdk",
    "play_referrer",
]
TOML
cat > "$DEPENDENCY_BUILD" <<'GRADLE'
dependencies {
    implementation(libs.attribution.sdk.get())
    debugImplementation(libs.play.referrer)
    testImplementation("com.android.installreferrer:installreferrer:2.2")
    // implementation("com.android.installreferrer:installreferrer:2.2")
    constraints { implementation("com.android.installreferrer:installreferrer:2.2") }
}
GRADLE
printf '%s\n' 'dependencies { implementation("com.android.installreferrer:installreferrer:2.2") }' \
    > "$DEPENDENCY_PROJECT/app/build/generated/build.gradle.kts"
status=0
output=$(bash "$SCRIPT_DIR/audit.sh" "$DEPENDENCY_PROJECT") || status=$?
if [[ "$status" != 0 || "$output" != *"$DEPENDENCY_INFO"* || "$output" != *'app/build.gradle.kts:2'* ]]; then
    printf '%s\n' 'FAIL: source AppsFlyer dependency without a runtime referrer must be informational' >&2
    exit 1
fi
printf '%s\n' 'dependencies { implementation(libs.bundles.attribution) }' > "$DEPENDENCY_BUILD"
output=$(bash "$SCRIPT_DIR/audit.sh" "$DEPENDENCY_PROJECT")
if [[ "$output" == *"$DEPENDENCY_INFO"* || "$output" == *"$DEPENDENCY_UNRESOLVED"* ]]; then
    printf '%s\n' 'FAIL: both runtime dependencies are present through a catalog bundle' >&2
    exit 1
fi
printf '%s\n' 'dependencies { testImplementation(libs.attribution.sdk); implementation(libs.play.referrer) }' > "$DEPENDENCY_BUILD"
output=$(bash "$SCRIPT_DIR/audit.sh" "$DEPENDENCY_PROJECT")
if [[ "$output" == *"$DEPENDENCY_INFO"* || "$output" == *"$DEPENDENCY_UNRESOLVED"* ]]; then
    printf '%s\n' 'FAIL: an unused catalog alias or test-only AppsFlyer must not trigger the check' >&2
    exit 1
fi
mv "$DEPENDENCY_BUILD" "$DEPENDENCY_PROJECT/app/build.gradle"
cat > "$DEPENDENCY_PROJECT/app/build.gradle" <<'GRADLE'
dependencies {
    implementation 'com.appsflyer:af-android-sdk:7.0.0'
}
GRADLE
status=0
output=$(bash "$SCRIPT_DIR/audit.sh" "$DEPENDENCY_PROJECT") || status=$?
if [[ "$status" != 0 || "$output" != *"$DEPENDENCY_INFO"* || "$output" != *'app/build.gradle:2'* ]]; then
    printf '%s\n' 'FAIL: the same dependency rule must apply to a Groovy build script' >&2
    exit 1
fi
RUNTIME_REPORT="$DEPENDENCY_PROJECT/runtime classpath.txt"
cat > "$RUNTIME_REPORT" <<'REPORT'
debugRuntimeClasspath - Runtime classpath of debug.
+--- com.example:wrapper:1.0
|    \--- com.appsflyer:af-android-sdk:6.0.0 -> 7.0.0
\--- com.android.installreferrer:installreferrer:2.2 (c)
REPORT
status=0
output=$(bash "$SCRIPT_DIR/audit.sh" "$DEPENDENCY_PROJECT" --runtime-dependencies "$RUNTIME_REPORT" --manifest "$MANIFEST") || status=$?
if [[ "$status" != 0 || "$output" != *"$DEPENDENCY_INFO"* || "$output" != *'runtime classpath.txt:3'* ]]; then
    printf '%s\n' 'FAIL: a Gradle constraint must not satisfy the pairing for transitive AppsFlyer' >&2
    exit 1
fi
printf '%s\n' '\--- com.android.installreferrer:installreferrer:2.2' >> "$RUNTIME_REPORT"
output=$(bash "$SCRIPT_DIR/audit.sh" "$DEPENDENCY_PROJECT" --manifest "$MANIFEST" --runtime-dependencies "$RUNTIME_REPORT")
if [[ "$output" == *"$DEPENDENCY_INFO"* || "$output" == *"$DEPENDENCY_UNRESOLVED"* ]]; then
    printf '%s\n' 'FAIL: the resolved runtime referrer satisfies the pairing' >&2
    exit 1
fi
printf '%s\n' 'compileClasspath - The compile classpath.' 'No dependencies' > "$RUNTIME_REPORT"
status=0
output=$(bash "$SCRIPT_DIR/audit.sh" "$DEPENDENCY_PROJECT" --runtime-dependencies "$RUNTIME_REPORT" 2>&1) || status=$?
if [[ "$status" != 2 || "$output" != *'Expected one Gradle runtimeClasspath dependency tree.'* ]]; then
    printf '%s\n' 'FAIL: a compile classpath is not valid runtime evidence' >&2
    exit 1
fi
printf '%s\n' 'PASS: AppsFlyer dependency evidence is informational'

# Resolve the effective startup class by manifest name and source package.
cat > "$MOBILE_SOURCE/Startup.kt" <<'KOTLIN'
package example.loan
class LoanApp : android.app.Application()
KOTLIN
cat > "$MOBILE_SOURCE/Unrelated.kt" <<'KOTLIN'
package example.other
class LoanApp : android.app.Application()
class ReportApplication : Any()
KOTLIN
cat > "$FEATURE_SOURCE/VariantEntry.java" <<'JAVA'
package example.variant;
public class VariantEntry extends android.app.Application {}
JAVA
STARTUP_MANIFEST="$MODULE_PROJECT/mobile/src/main/AndroidManifest.xml"
MERGED_STARTUP_MANIFEST="$MODULE_PROJECT/merged startup.xml"
write_startup_manifest() {
    cat > "$1" <<XML
<manifest xmlns:a="http://schemas.android.com/apk/res/android" package="example.loan">
    <uses-sdk a:targetSdkVersion="36" />
    <application $2 />
</manifest>
XML
}
STARTUP_FINDING='[NEEDS_CONFIRMATION] Application startup entry'
write_startup_manifest "$STARTUP_MANIFEST" 'a:name=".LoanApp"'
output=$(bash "$SCRIPT_DIR/audit.sh" "$MODULE_PROJECT")
[[ "$output" == *"$STARTUP_FINDING"* && "$output" == *'Supply the submitted variant manifest'* ]]
[[ "$output" != *'Startup.kt:'* ]]
for name in '.LoanApp' 'LoanApp' 'example.loan.LoanApp'; do
    write_startup_manifest "$MERGED_STARTUP_MANIFEST" "a:name=\"$name\""
    output=$(bash "$SCRIPT_DIR/audit.sh" "$MODULE_PROJECT" --manifest "$MERGED_STARTUP_MANIFEST")
    [[ "$output" == *"$STARTUP_FINDING"* && "$output" == *'merged startup.xml:3: example.loan.LoanApp'* ]]
    [[ "$output" == *'Startup.kt:2'* && "$output" != *'Unrelated.kt'* && "$output" != *'VariantEntry.java'* ]]
    [[ "$output" == *'BLOCKER findings: 0'* ]]
done
write_startup_manifest "$MERGED_STARTUP_MANIFEST" 'a:name="example.variant.VariantEntry"'
output=$(bash "$SCRIPT_DIR/audit.sh" "$MODULE_PROJECT" --manifest "$MERGED_STARTUP_MANIFEST")
[[ "$output" == *"$STARTUP_FINDING"* && "$output" == *'VariantEntry.java:2'* && "$output" != *'Startup.kt:'* ]]
for name in '${applicationClass}' 'external.sdk.Entry'; do
    write_startup_manifest "$MERGED_STARTUP_MANIFEST" "a:name=\"$name\""
    output=$(bash "$SCRIPT_DIR/audit.sh" "$MODULE_PROJECT" --manifest "$MERGED_STARTUP_MANIFEST")
    [[ "$output" == *"$STARTUP_FINDING"* && "$output" == *'implementation in the submitted build or dependencies'* ]]
    [[ "$output" != *'${applicationClass}'* && "$output" != *'Startup.kt:'* ]]
done
for attributes in '' 'a:name="android.app.Application"'; do
    write_startup_manifest "$MERGED_STARTUP_MANIFEST" "$attributes"
    output=$(bash "$SCRIPT_DIR/audit.sh" "$MODULE_PROJECT" --manifest "$MERGED_STARTUP_MANIFEST")
    [[ "$output" != *'Application startup entry'* && "$output" != *'Unrelated.kt'* ]]
done
printf '%s\n' 'PASS: effective Application class, variant override, and uncertain or default startup paths'

# Android Settings reads, comments and strings do not establish a write.
SETTINGS_READ_SOURCE="$MOBILE_SOURCE/SettingsReads.kt"
cat > "$SETTINGS_READ_SOURCE" <<'KOTLIN'
import android.provider.Settings
val brightness = Settings.System.getInt(resolver, Settings.System.SCREEN_BRIGHTNESS, 0)
val identifier = Settings.Secure.getString(resolver, Settings.Secure.ANDROID_ID)
// Settings.Global.putInt(resolver, key, 1)
/* Settings.System.putLong(resolver, key, 1L) */
val example = "Settings.Secure.putString(resolver, key, value)"
val reference = Settings.System::putInt
val local = System.putInt(key, 1)
KOTLIN
SETTINGS_FINDING='[NEEDS_CONFIRMATION] Possible device settings writes'
output=$(bash "$SCRIPT_DIR/audit.sh" "$MODULE_PROJECT" --manifest "$MERGED_STARTUP_MANIFEST")
[[ "$output" != *'Possible device settings writes'* && "$output" == *'BLOCKER findings: 0'* ]]
[[ "$output" == *'[WARNING] Device ID collection'* && "$output" == *'SettingsReads.kt:3'* ]]

cat > "$FEATURE_SOURCE/SettingsWrites.kt" <<'KOTLIN'
import android.provider.Settings as AndroidSettings
import android.provider.Settings.Global as GlobalSettings
fun updateSettings() {
    AndroidSettings.System
        .putInt(resolver, key, 1)
    GlobalSettings.putLong(resolver, key, 1L)
}
KOTLIN
cat > "$MOBILE_SOURCE/SettingsWrites.java" <<'JAVA'
import android.provider.Settings.Secure;
class SettingsWrites {
    void write(ContentResolver resolver, String key, String value) {
        Secure.putString(resolver, key, value);
        android.provider.Settings.System.putFloat(resolver, key, 1f);
    }
}
JAVA
cat > "$MODULE_PROJECT/mobile/src/androidTest/ExcludedSettingsWrite.java" <<'JAVA'
class ExcludedSettingsWrite { void write() { Settings.System.putInt(resolver, key, 1); } }
JAVA
output=$(bash "$SCRIPT_DIR/audit.sh" "$MODULE_PROJECT" --manifest "$MERGED_STARTUP_MANIFEST")
[[ "$output" == *"$SETTINGS_FINDING"* && "$output" == *'BLOCKER findings: 0'* ]]
settings_locations=$(python3 "$SCRIPT_DIR/audit_evidence.py" source "$MODULE_PROJECT" | awk -F '\t' '$1 == "settings_write" { print $2 }')
expected_locations=$(printf '%s\n' "$FEATURE_SOURCE/SettingsWrites.kt:4" "$FEATURE_SOURCE/SettingsWrites.kt:6" \
    "$MOBILE_SOURCE/SettingsWrites.java:4" "$MOBILE_SOURCE/SettingsWrites.java:5")
[[ "$settings_locations" == "$expected_locations" ]]
while IFS= read -r location; do
    [[ "$output" == *"$location"* ]]
done <<< "$settings_locations"
printf '%s\n' 'PASS: Settings read exclusions, write evidence, and independent ANDROID_ID finding'

# Device-admin words are incidental unless an API call or receiver is found.
ADMIN_PROJECT="$FIXTURE/admin-project"
ADMIN_SOURCE="$ADMIN_PROJECT/mobile/src/main/java"
ADMIN_MANIFEST="$ADMIN_PROJECT/mobile/src/main/AndroidManifest.xml"
ADMIN_VARIANT="$ADMIN_PROJECT/variant.xml"
mkdir -p "$ADMIN_SOURCE" "$ADMIN_PROJECT/mobile/src/androidTest"
cat > "$ADMIN_SOURCE/AdminNotes.kt" <<'KOTLIN'
import android.app.admin.DevicePolicyManager
// Document why DevicePolicyManager is not used. manager.setUninstallBlocked(admin, name, true)
/* manager.isAdminActive(admin) */
val help = "DeviceAdminReceiver / BIND_DEVICE_ADMIN / manager.isAdminActive(admin)"
fun isAdminActive(admin: Any): Boolean = false
KOTLIN
cat > "$ADMIN_MANIFEST" <<'XML'
<manifest xmlns:a="http://schemas.android.com/apk/res/android" xmlns:t="http://schemas.android.com/tools">
    <uses-sdk a:targetSdkVersion="36" />
    <application>
        <!-- <receiver a:permission="android.permission.BIND_DEVICE_ADMIN" /> -->
        <receiver a:name=".Removed" a:permission="android.permission.BIND_DEVICE_ADMIN" t:node="remove">
            <meta-data a:name="android.app.device_admin" />
        </receiver>
        <receiver a:name=".Ordinary">
            <meta-data a:name="android.app.device_admin" t:node="remove" />
            <meta-data a:name="notes" a:value="BIND_DEVICE_ADMIN" />
        </receiver>
    </application>
</manifest>
XML
cp "$ADMIN_MANIFEST" "$ADMIN_VARIANT"
printf '%s\n' 'class AdminTest { boolean active() { return manager.isAdminActive(admin); } }' \
    > "$ADMIN_PROJECT/mobile/src/androidTest/AdminTest.java"
output=$(bash "$SCRIPT_DIR/audit.sh" "$ADMIN_PROJECT" --manifest "$ADMIN_VARIANT")
[[ "$output" == *'Total findings: 0'* ]]

cat > "$ADMIN_MANIFEST" <<'XML'
<manifest xmlns:a="http://schemas.android.com/apk/res/android">
    <uses-sdk a:targetSdkVersion="36" />
    <application>
        <receiver a:name=".Candidate" a:permission="android.permission.BIND_DEVICE_ADMIN">
            <meta-data a:name="android.app.device_admin" a:resource="@xml/admin" />
        </receiver>
        <receiver a:name=".MetadataOnly">
            <meta-data a:name="android.app.device_admin" a:resource="@xml/admin" />
        </receiver>
    </application>
</manifest>
XML
output=$(bash "$SCRIPT_DIR/audit.sh" "$ADMIN_PROJECT")
[[ "$output" == *'[NEEDS_CONFIRMATION] Device admin receiver in source (verify submitted merged manifest)'* ]]
output=$(bash "$SCRIPT_DIR/audit.sh" "$ADMIN_PROJECT" --manifest "$ADMIN_VARIANT")
[[ "$output" == *'Total findings: 0'* ]]
cp "$ADMIN_MANIFEST" "$ADMIN_VARIANT"
cat > "$ADMIN_SOURCE/AdminCalls.java" <<'JAVA'
class AdminCalls {
    boolean active() { return manager.isAdminActive(admin); }
}
JAVA
cat > "$ADMIN_SOURCE/AdminCalls.kt" <<'KOTLIN'
fun reviewImpact() = manager
    ?.setUninstallBlocked(admin, name, false)
KOTLIN
output=$(bash "$SCRIPT_DIR/audit.sh" "$ADMIN_PROJECT" --manifest "$ADMIN_VARIANT")
[[ "$output" == *'[NEEDS_CONFIRMATION] Device admin receiver in supplied variant'* ]]
[[ "$output" == *'[NEEDS_CONFIRMATION] Possible device admin API calls'* ]]
[[ "$output" == *'4: device-admin receiver'* && "$output" == *'7: device-admin receiver'* ]]
[[ "$output" == *'AdminCalls.java:2'* && "$output" == *'AdminCalls.kt:2'* ]]
[[ "$output" != *'AdminNotes.kt:'* && "$output" != *'AdminTest.java:'* && "$output" == *'BLOCKER findings: 0'* ]]
admin_receivers=$(python3 "$SCRIPT_DIR/audit_evidence.py" manifest "$ADMIN_VARIANT" | awk -F '\t' '$1 == "device_admin_receiver" { print $2 }')
[[ "$admin_receivers" == $'4: device-admin receiver\n7: device-admin receiver' ]]
printf '%s\n' 'PASS: device admin comment exclusions, submitted receivers, and API call evidence'

# A loader name in documentation, imports or a type reference is not a call.
LOADER_PROJECT="$FIXTURE/loader-project"
LOADER_SOURCE="$LOADER_PROJECT/mobile/src/main/java"
LOADER_MANIFEST="$LOADER_PROJECT/mobile/src/main/AndroidManifest.xml"
LOADER_VARIANT_SOURCE="$LOADER_PROJECT/feature/src/demo/java"
mkdir -p "$LOADER_SOURCE" "$LOADER_VARIANT_SOURCE" "$LOADER_PROJECT/mobile/src/androidTest"
write_startup_manifest "$LOADER_MANIFEST" ''
cat > "$LOADER_SOURCE/LoaderNotes.kt" <<'KOTLIN'
import dalvik.system.DexClassLoader
import dalvik.system.PathClassLoader
// DexClassLoader(path, cache, null, parent)
/* Loader usage /* nested example */ InMemoryDexClassLoader(buffer, parent) */
val sample = "PathClassLoader(path, parent)"
val loaderClass = DexClassLoader::class
fun PathClassLoader(): Unit = Unit
KOTLIN
cat > "$LOADER_PROJECT/mobile/src/androidTest/TestLoader.kt" <<'KOTLIN'
fun testLoader() = PathClassLoader(path, parent)
KOTLIN
output=$(bash "$SCRIPT_DIR/audit.sh" "$LOADER_PROJECT" --manifest "$LOADER_MANIFEST")
[[ "$output" == *'Total findings: 0'* ]]

cat > "$LOADER_SOURCE/LoaderCalls.java" <<'JAVA'
class LoaderCalls {
    Object loader() { return new dalvik.system.DexClassLoader(path, cache, null, parent); }
}
JAVA
cat > "$LOADER_VARIANT_SOURCE/LoaderCalls.kt" <<'KOTLIN'
import dalvik.system.InMemoryDexClassLoader as MemoryLoader
import dalvik.system.PathClassLoader
fun memoryLoader() = MemoryLoader(buffer, parent)
fun appLoader() = PathClassLoader(
    appPath, parent)
KOTLIN
output=$(bash "$SCRIPT_DIR/audit.sh" "$LOADER_PROJECT" --manifest "$LOADER_MANIFEST")
[[ "$output" == *'[NEEDS_CONFIRMATION] Possible dynamic code loading'* && "$output" == *'BLOCKER findings: 0'* ]]
loader_locations=$(python3 "$SCRIPT_DIR/audit_evidence.py" source "$LOADER_PROJECT" | awk -F '\t' '$1 == "dynamic_loader_call" { print $2 }')
expected_locations=$(printf '%s\n' "$LOADER_VARIANT_SOURCE/LoaderCalls.kt:3" "$LOADER_VARIANT_SOURCE/LoaderCalls.kt:4" "$LOADER_SOURCE/LoaderCalls.java:2")
[[ "$loader_locations" == "$expected_locations" ]]
while IFS= read -r location; do
    [[ "$output" == *"$location"* ]]
done <<< "$loader_locations"
printf '%s\n' 'PASS: dynamic loader call evidence and comment, string, type and test-source exclusions'

# Creating or mentioning a process builder does not execute a command.
COMMAND_PROJECT="$FIXTURE/command-project"
COMMAND_SOURCE="$COMMAND_PROJECT/mobile/src/main/java"
COMMAND_MANIFEST="$COMMAND_PROJECT/mobile/src/main/AndroidManifest.xml"
mkdir -p "$COMMAND_SOURCE" "$COMMAND_PROJECT/mobile/src/androidTest"
write_startup_manifest "$COMMAND_MANIFEST" ''
cat > "$COMMAND_SOURCE/CommandNotes.kt" <<'KOTLIN'
// The app does not use ProcessBuilder. Runtime.getRuntime().exec(example)
/* ProcessBuilder(example).start() */
val docs = "ProcessBuilder(example).start()"
val builder = ProcessBuilder(example)
val memory = Runtime.getRuntime().maxMemory()
fun configure(value: ProcessBuilder) = value.redirectErrorStream(true)
fun unrelated() { timer.start(); database.exec(example) }
KOTLIN
cat > "$COMMAND_PROJECT/mobile/src/androidTest/CommandTest.kt" <<'KOTLIN'
fun testCommand() = ProcessBuilder(testCommand).start()
KOTLIN
output=$(bash "$SCRIPT_DIR/audit.sh" "$COMMAND_PROJECT" --manifest "$COMMAND_MANIFEST")
[[ "$output" == *'Total findings: 0'* ]]

cat > "$COMMAND_SOURCE/CommandCalls.java" <<'JAVA'
class CommandCalls {
    void direct() { java.lang.Runtime.getRuntime().exec("fixture-argv"); }
    void local() { var process = new ProcessBuilder(argv); process.start(); }
    void chained() { new ProcessBuilder(args(value)).redirectErrorStream(true).start(); }
    void pipeline() { ProcessBuilder.startPipeline(builders); }
}
JAVA
cat > "$COMMAND_SOURCE/CommandCalls.kt" <<'KOTLIN'
fun useBuilder(builder: ProcessBuilder?) = builder?.start()
fun direct() = Runtime.getRuntime()
    .exec(argv)
fun fromVariable() {
    val runtime = Runtime.getRuntime()
    runtime.exec(argv)
}
KOTLIN
output=$(bash "$SCRIPT_DIR/audit.sh" "$COMMAND_PROJECT" --manifest "$COMMAND_MANIFEST")
[[ "$output" == *'[NEEDS_CONFIRMATION] Possible runtime command execution'* && "$output" == *'BLOCKER findings: 0'* ]]
[[ "$output" != *'fixture-argv'* ]]
command_locations=$(python3 "$SCRIPT_DIR/audit_evidence.py" source "$COMMAND_PROJECT" | awk -F '\t' '$1 == "command_execution_call" { print $2 }')
expected_locations=$(printf '%s\n' "$COMMAND_SOURCE/CommandCalls.java:2" "$COMMAND_SOURCE/CommandCalls.java:3" \
    "$COMMAND_SOURCE/CommandCalls.java:4" "$COMMAND_SOURCE/CommandCalls.java:5" "$COMMAND_SOURCE/CommandCalls.kt:1" \
    "$COMMAND_SOURCE/CommandCalls.kt:3" "$COMMAND_SOURCE/CommandCalls.kt:6")
[[ "$command_locations" == "$expected_locations" ]]
while IFS= read -r location; do
    [[ "$output" == *"$location"* ]]
done <<< "$command_locations"
printf '%s\n' 'PASS: command execution evidence, builder-only and comment exclusions, and argument redaction'

# Reproduce the three remaining false blockers and verify the target SDK boundary still applies.
BLOCKER_PROJECT="$FIXTURE/blocker-project"
BLOCKER_SOURCE="$BLOCKER_PROJECT/mobile/src/main/java"
BLOCKER_MANIFEST="$BLOCKER_PROJECT/mobile/src/main/AndroidManifest.xml"
mkdir -p "$BLOCKER_SOURCE" "$BLOCKER_PROJECT/mobile/src/test"
write_startup_manifest "$BLOCKER_MANIFEST" ''
cat > "$BLOCKER_SOURCE/WindowNotes.kt" <<'KOTLIN'
// Never call window.clearFlags(FLAG_SECURE) on this screen.
/* window.clearFlags(FLAG_SECURE) */
val advice = "Never call window.clearFlags(FLAG_SECURE) on this screen."
fun protect(window: Window) = window.addFlags(WindowManager.LayoutParams.FLAG_SECURE)
fun reset(window: Window) = window.clearFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)
KOTLIN
printf '%s\n' 'fun testClear(window: Window) = window.clearFlags(FLAG_SECURE)' > "$BLOCKER_PROJECT/mobile/src/test/WindowTest.kt"
output=$(bash "$SCRIPT_DIR/audit.sh" "$BLOCKER_PROJECT" --manifest "$BLOCKER_MANIFEST")
[[ "$output" == *'Total findings: 0'* ]]

cat > "$BLOCKER_SOURCE/WireFormat.kt" <<'KOTLIN'
private const val TOKEN = "session_token"
fun readField(payload: org.json.JSONObject): String = payload.getString(TOKEN)
KOTLIN
cat > "$BLOCKER_PROJECT/mobile/build.gradle.kts" <<'GRADLE'
val storePassword = "Password for the local debug keystore"
tasks.register("explainDebugSigning") { description = storePassword }
GRADLE
cat > "$BLOCKER_SOURCE/WindowCalls.kt" <<'KOTLIN'
fun clearOwnWindow(window: Window) {
    window.clearFlags(
        FLAG_SECURE or FLAG_KEEP_SCREEN_ON
    )
}
KOTLIN
cat > "$BLOCKER_SOURCE/WindowCalls.java" <<'JAVA'
class WindowCalls {
    void clearOwnWindow(Window window) { window.clearFlags(WindowManager.LayoutParams.FLAG_SECURE); }
}
JAVA
output=$(bash "$SCRIPT_DIR/audit.sh" "$BLOCKER_PROJECT" --manifest "$BLOCKER_MANIFEST")
[[ "$output" == *'[NEEDS_CONFIRMATION] Credential-like literals'* && "$output" == *'WireFormat.kt:1 [literal redacted]'* ]]
[[ "$output" == *'[INFO] Gradle signing password candidates'* && "$output" == *'build.gradle.kts:1 [literal redacted]'* ]]
[[ "$output" == *'[NEEDS_CONFIRMATION] Possible FLAG_SECURE clearing'* && "$output" == *'BLOCKER findings: 0'* ]]
[[ "$output" == *'WindowCalls.kt:2'* && "$output" == *'WindowCalls.java:2'* ]]
[[ "$output" != *'WindowNotes.kt:'* && "$output" != *'WindowTest.kt:'* ]]
[[ "$output" != *'session_token'* && "$output" != *'Password for the local debug keystore'* ]]

sed 's/targetSdkVersion="36"/targetSdkVersion="35"/' "$BLOCKER_MANIFEST" > "$BLOCKER_PROJECT/api35.xml"
status=0
output=$(bash "$SCRIPT_DIR/audit.sh" "$BLOCKER_PROJECT" --manifest "$BLOCKER_PROJECT/api35.xml") || status=$?
[[ "$status" == 1 && "$output" == *'[BLOCKER] Submission targetSdkVersion below API 36'* ]]
[[ "$output" == *'BLOCKER findings: 1'* ]]
printf '%s\n' 'PASS: FLAG_SECURE and literal candidate false blockers, redaction, and preserved API 36 boundary'
