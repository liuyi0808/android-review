# Deceptive Behavior Policy (Common Rejection Cause)

## Table of Contents
- [10.1 Misleading Claims & Metadata Mismatch](#101-misleading-claims--metadata-mismatch)
- [10.2 System UI Mimicry](#102-system-ui-mimicry)
- [10.3 Undisclosed Data Collection](#103-undisclosed-data-collection)
- [10.4 Disclosure-vs-Reality Gap](#104-disclosure-vs-reality-gap)
- [10.5 Hidden Functionality](#105-hidden-functionality)
- [10.6 Permissions Policy](#106-permissions-policy)
- [10.7 Ads Compliance](#107-ads-compliance-if-applicable)

---

Google Play's Deceptive Behavior policy is a **leading cause of app rejection** *(commonly reported by developers, not officially ranked by Google)*. This section requires deep code-level audit beyond simple checklist items.

### 10.1 Misleading Claims & Metadata Mismatch

- [ ] App description precisely matches actual functionality — no exaggeration
- [ ] Screenshots show real app UI, not misleading mockups
- [ ] No claims of features that don't exist or require undisclosed conditions
- [ ] App category correctly reflects primary functionality
- [ ] No keyword stuffing in title or description

#### 10.1.1 Minimum Functionality (WebView Wrapper Risk)

Apply the [Minimum Functionality policy](https://support.google.com/googleplay/android-developer/answer/14983486) to the submitted experience. Exercise representative eligible loan and account flows and verify meaningful functionality, working content and stable behavior. A WebView may be part of that experience. Separately check the [Webviews and Affiliate Spam policy](https://support.google.com/googleplay/android-developer/answer/9899034) if the app primarily displays a website or drives affiliate traffic. Verify the website owner's permission and the app's primary purpose. Record the proven policy condition before assigning a `BLOCKER`.

Check the [Misrepresentation policy](https://support.google.com/googleplay/android-developer/answer/9888689) when account, listing or product evidence suggests impersonation, concealed or misrepresented ownership or primary purpose, or coordinated misleading activity, including misrepresented country of origin when targeting users abroad. Reuse the organization, lender and store-listing evidence already gathered for the submission.

### 10.2 System UI Mimicry

Apps must NEVER create UI that mimics Android system dialogs, notifications, or warnings.

**Code audit**:
```bash
# Check for dialogs that might mimic system warnings:
grep -rn "AlertDialog\|MaterialAlertDialog" --include="*.kt" app/src/main/

# Check for strings containing system-like urgency language:
grep -rn "warning\|alert\|system\|update.*required\|security.*risk" --include="*.xml" app/src/main/res/values/
```

- [ ] No AlertDialogs styled to look like system warnings
- [ ] No notifications that mimic system notifications
- [ ] No fake "virus detected" or "system update required" messages
- [ ] No UI elements that look like Android system settings

### 10.3 Undisclosed Data Collection

This is the intersection of Deceptive Behavior and Spyware policies. An app is deceptive if it collects data that users would not reasonably expect based on its description and disclosures.

**Code audit**:
```bash
# Check if data collection starts before consent dialog:
grep -rn "onCreate\|initializeModules\|init(" --include="*.kt" app/src/main/ | grep -i "application\|app\.kt"

# Locate SDK initialization and startup for consent timing review:
python3 skills/play-store/scripts/audit_evidence.py source "$PROJECT_ROOT" | awk -F '\t' '$1 == "appsflyer_init" || $1 == "appsflyer_start"'
grep -rn "FirebaseApp\|Facebook\|Adjust\|MixPanel" --include="*.kt" app/src/main/ | grep -i "init\|start\|configure"

# Check startup sequence — is consent shown before data collection?
grep -rn "showComplianceWindow\|showConsentDialog\|showDisclosure" --include="*.kt"
```

**Critical check**: Compare the order of operations at app startup:
1. What SDKs are initialized in `Application.onCreate()`?
2. When is the consent/compliance dialog shown?
3. Does any data leave the device BEFORE the user sees the consent dialog?

Confirmed SDK access, collection, or transmission before consent is a **BLOCKER** where consent is required. Trace the actual behavior from initialization and startup. [Google Play User Data](https://support.google.com/googleplay/android-developer/answer/10144311?hl=en)

- [ ] Required consent is obtained before the SDK accesses, collects, or transmits the covered data
- [ ] Consent dialog appears on FIRST app launch, not buried in settings
- [ ] Actual data collection matches what consent dialog describes

### 10.4 Disclosure-vs-Reality Gap

Reuse the main skill's shared field inventory, verified in-app disclosure and selected privacy-policy text. Evaluate the Play Console Data Safety declaration against the actual app and SDK collection using [§5](data-privacy.md#5-data-safety-section-mandatory). Use the same evidence for any independent finding under [Deceptive Behavior](https://support.google.com/googleplay/android-developer/answer/17006354) or [User Data](https://support.google.com/googleplay/android-developer/answer/10144311). Identify the applicable clause and the observed behavior that supports each finding.

Collection leads can include SMS, installed packages, identifiers, location, network information, screen and device attributes, and sensor data. Track each lead to actual behavior and feed any verified new path into the main inventory. The unified report records disclosure gaps and independent policy findings once each.

### 10.5 Hidden Functionality

Apps must not contain functionality that is not disclosed to users or that changes behavior based on conditions not visible to users.

**Code audit**:
```bash
# Class loader calls (trace the contents and source).
python3 skills/play-store/scripts/audit_evidence.py source "$PROJECT_ROOT" | awk -F '\t' '$1 == "dynamic_loader_call" { print $2 }'

# Command execution calls (verify command, trigger and impact).
python3 skills/play-store/scripts/audit_evidence.py source "$PROJECT_ROOT" | awk -F '\t' '$1 == "command_execution_call" { print $2 }'

# Native-loading leads.
grep -rn "System.loadLibrary\|System.load(" --include="*.kt" | grep -v "native"

# Dynamic feature loading from server:
grep -rn "Class.forName\|classLoader\|loadClass" --include="*.kt"

# Behavior change based on server flags (not inherently bad, but must be disclosed):
grep -rn "feature.*flag\|remote.*config\|A/B.*test\|experiment" --include="*.kt" -i

# Check if app behavior changes based on user's loan status or region:
grep -rn "isOverdue\|isDefaulted\|loanStatus.*==\|delinquent" --include="*.kt" -i
```

- [ ] Trace loader inputs to the submitted package or their download source. Treat `DexClassLoader`, `PathClassLoader`, and `InMemoryDexClassLoader` constructor candidates as `NEEDS_CONFIRMATION` until the relevant behavior is verified. Review other code-loading paths manually.
- [ ] Record a `BLOCKER` when evidence confirms that the app or an SDK downloads executable code such as DEX, JAR, or native libraries from outside Google Play. Apply the interpreter exception and its runtime restrictions as documented in [Device and Network Abuse](https://support.google.com/googleplay/android-developer/answer/16559646?hl=en).
- [ ] Treat possible `Runtime.exec()`, `ProcessBuilder.start()` and `ProcessBuilder.startPipeline()` calls as `NEEDS_CONFIRMATION`. Trace the executed command, its trigger and effects. Record a `BLOCKER` when evidence confirms behavior prohibited by the applicable policy, such as interference with other apps under [Device and Network Abuse](https://support.google.com/googleplay/android-developer/answer/16559646?hl=en).
- [ ] No undisclosed remote configuration that changes core behavior
- [ ] No behavior differences based on user's loan/debt status that aren't disclosed

**Play review manipulation** ([Deceptive Behavior policy](https://support.google.com/googleplay/android-developer/answer/17006354), clarified October 29, 2026): Do not mislead reviewers about the app's purpose or functionality or change behavior to hide noncompliant features during review. For a personal loan app:

1. Compare the supplied reviewer account with a normal test account under equivalent eligibility, locale, loan status and app version. Walk onboarding, consent, offer and fees, application, repayment, and any enabled collection flow. Use test identities and avoid submitting a live loan or payment.
2. Inspect account routing, server flags, rollout and time/locale rules when flows differ. Record the condition, actual user-facing difference, listing/Console disclosures and any missing server evidence. A reviewer demo account, staged rollout, legitimate country restriction or borrower-state difference is not proof of manipulation by itself.
3. Report a current violation when evidence shows the reviewer path misrepresents real functionality or hides noncompliant behavior. If routine-user or backend behavior cannot be verified, report `NEEDS_CONFIRMATION`. Apply any independently proven loan disclosure or sensitive-data violation separately.

### 10.6 Permissions Policy

- [ ] Request ONLY permissions necessary for core functionality
- [ ] Pre-permission rationale dialog before each runtime request
- [ ] App functions gracefully when permissions denied
- [ ] NO sensitive permissions (location/contacts/SMS) for non-core use
- [ ] All Permissions Declaration Forms submitted in Play Console
- [ ] Foreground service permissions declared and justified with video demo

### 10.7 Ads Compliance (if applicable)

- [ ] No ads mimicking app UI or system notifications
- [ ] No unexpected fullscreen interstitial ads (e.g., appearing at start of game level, content segment, or navigation action) *(see [Better Ads Experiences policy](https://support.google.com/googleplay/android-developer/answer/12271244): "prevent unexpected full screen interstitials")*
- [ ] No ads triggered by accidental taps (misleading close buttons)
- [ ] Ad SDKs declared in Data Safety section
- [ ] Ad frequency reasonable (not overwhelming)
