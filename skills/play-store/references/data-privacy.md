# Data Safety, Account Deletion & Privacy Policy

## Table of Contents
- [5. Data Safety Section](#5-data-safety-section-mandatory)
  - [5.1 When Required](#51-when-required)
  - [5.2 What to Declare](#52-what-to-declare)
  - [5.3 For Each Data Type](#53-for-each-data-type-declare)
  - [5.4 SDK Audit](#54-sdk-audit-critical)
    - [5.4.2 Device Identifier Review](#542-device-identifier-review)
  - [5.5 Data Deletion Questions](#55-data-deletion-questions-mandatory)
  - [5.6 Checklist](#56-checklist)
- [6. Account Deletion Requirement](#6-account-deletion-requirement-mandatory)
  - [6.1 Policy](#61-policy)
  - [6.2 What Must Be Deleted](#62-what-must-be-deleted)
  - [6.3 Exceptions](#63-exceptions)
  - [6.4 What Does NOT Qualify](#64-what-does-not-qualify)
  - [6.5 Play Console Requirements](#65-play-console-requirements)
- [7. Privacy Policy](#7-privacy-policy-mandatory)
  - [7.1 Requirements](#71-requirements)
  - [7.2 Content Must Include](#72-content-must-include)
  - [7.3 Personal Loan Disclosure Scope](#73-personal-loan-disclosure-scope)
  - [7.4 Anti-Patterns](#74-anti-patterns)

---

## 5. Data Safety Section (Mandatory)

### 5.1 When Required

ALL apps on Google Play, including those that collect NO data.
Required for: closed testing, open testing, and production tracks.
Only exempted: internal testing track.

### 5.2 What to Declare

Use one global Data Safety form per package. Combine actual data collection and sharing across the applicable versions currently distributed on Play, including regional differences and SDKs absent from the new submission. Record the versions, markets, data flows and SDKs used to establish coverage. If evidence is limited to the submitted variant, mark package-wide coverage `NEEDS_CONFIRMATION`. See the [Data Safety guide and regional FAQ](https://support.google.com/googleplay/android-developer/answer/10787469).

For EVERY piece of data your app or ANY SDK collects:

| Data Category | Examples ([source](https://support.google.com/googleplay/android-developer/answer/10787469)) |
|--------------|---------|
| Location | Approximate, precise — **July 2026 clarification** ([source](https://support.google.com/googleplay/android-developer/answer/17134731)): Declare the most precise level your app can access, even if rarely used. Clearly distinguish between approximate (coarse, city-level) and precise (fine, exact coordinates). |
| Personal info | Name, email, user ID, address, phone, race/ethnicity, political/religious beliefs, sexual orientation, other (DOB, gender identity, veteran status) |
| Financial info | Payment info, purchase history, credit score, other financial info (salary, debts) |
| Health & fitness | Health data, fitness data |
| Messages | Emails, SMS/MMS, other messages |
| Photos & videos | Photos, videos |
| Audio | Voice/sound recordings, music files, other audio files |
| Files & docs | Files, documents |
| Calendar | Calendar events |
| Contacts | Contacts |
| App activity | App interactions, in-app search history, installed apps, other user-generated content, other actions |
| Web browsing | Web history |
| App info & performance | Crash logs, diagnostics, other app performance data |
| Device or other IDs | IMEI, MAC address, Widevine Device ID, Firebase installation ID, advertising identifier |

### 5.3 For Each Data Type, Declare

1. **Collection**. Trace off-device transfers from app code, SDKs and controlled WebViews. Local-only processing is outside this collection definition. Include ephemeral off-device processing in the form response. The public label omits it when data is kept only in memory for the real-time request. Verify any end-to-end encryption exception by checking who can decrypt, including intermediaries and the developer.
2. **Sharing**. Check SDK, server-to-server, controlled WebView and on-device app-to-app transfers. Verify the evidence for any exception, including processors that act solely on the developer’s instructions, specific legal transfers, user-initiated transfers the user reasonably expects, qualifying prominent disclosure and consent, and fully anonymized data. Evaluate collection and other User Data obligations independently.
3. **Required or optional**. Verify the choice available to users across the covered versions and markets.
4. **Purpose**. Match the actual use to the applicable form categories, including analytics, advertising, fraud prevention and account management.
5. **App-level answers**. Verify encryption in transit and the applicable deletion answers.

Use the [Data Safety guide’s Data collection and Data sharing sections](https://support.google.com/googleplay/android-developer/answer/10787469) for the complete definitions and conditions. Record `NEEDS_CONFIRMATION` when the data destination, processor role or exception conditions lack evidence.

### 5.4 SDK Audit (Critical)

YOU are responsible for ALL data collected by third-party SDKs ([source](https://support.google.com/googleplay/android-developer/answer/10787469)). Google states: "When Google becomes aware of a discrepancy between your app behavior and your declaration, we may take appropriate action, including enforcement action."

For each SDK:
1. Check SDK documentation for data collection practices
2. Verify with SDK's own Data Safety guidance (most major SDKs publish this)
3. Include SDK's data collection in YOUR Data Safety form
4. Update whenever SDK version changes

Reuse the field inventory from the main skill's three-way verification. Evaluate App and SDK data handling against the [User Data policy](https://support.google.com/googleplay/android-developer/answer/10144311). Verify that the app and any SDK limit sensitive data to permitted uses, transmit it securely and do not sell it. Apply §5.4.2 to device identifiers and fingerprint signals.

Under [User Data — Other Requirements](https://support.google.com/googleplay/android-developer/answer/10144311#other-requirements), apps must never publicly disclose personal or sensitive financial or payment data or government identification numbers. Trace applicable account, repayment and identity data to public-facing views, links, exports and server resources. Record whether access is public or restricted to authorized recipients. Confirmed public disclosure violates this rule. A field name, endpoint or SDK reference alone leaves exposure unverified.

### 5.4.1 Third-Party AI Integrations (July 2026 Clarification)

**Policy** ([source](https://support.google.com/googleplay/android-developer/answer/17134731)): User Data policy now explicitly applies to third-party AI integrations. Developers are responsible for ensuring AI service providers comply with data handling requirements, including "limited use, disclosure and consent."

Trace actual on-device processing and off-device transfers to the AI provider. Verify the provider’s role, uses and any Data Safety service-provider exception based on evidence. Apply privacy policy and prominent disclosure requirements independently of Data Safety classification or retention claims.

**Code audit**:
```bash
# Check for AI/LLM SDK integrations:
grep -rn "openai\|anthropic\|gemini\|langchain\|huggingface" --include="*.kt" --include="*.java" --include="*.gradle"

# Check for AI API endpoints:
grep -rn "api.openai.com\|generativelanguage.googleapis.com\|api.anthropic.com" --include="*.kt" --include="*.java"
```

- [ ] Third-party AI service data handling disclosed in Data Safety
- [ ] AI data processing explained in privacy policy
- [ ] Where required, obtain consent before the covered access, collection or transfer to the AI service
- [ ] AI provider's data retention and usage policies reviewed

Common SDKs and their data collection (**Note**: This table is compiled from each SDK's official documentation, not from Google Play policy. Actual data collection may vary by SDK version. Always check [Google Play SDK Index](https://play.google.com/sdks) and each SDK's own Data Safety guidance for current information):

| SDK | Data Collected |
|-----|---------------|
| Firebase Analytics | Device ID, app activity, diagnostics |
| Firebase Crashlytics | Crash logs, device info, stack traces |
| Firebase Messaging | Push tokens, device ID |
| Firebase Performance | Performance metrics, device info |
| AdMob/Google Ads | Advertising ID, location, app activity |
| Facebook SDK | Device ID, app activity, advertising data |
| AppsFlyer | Device ID, attribution data, app activity |
| Adjust | Device ID, attribution data |
| Google Play Services (Ads ID) | Advertising identifier |

**Code audit for SDK data collection**:
```
# Find all SDKs in build.gradle:
grep -n "implementation\|api(" build.gradle* build-script/*.gradle

# Check for device ID collection:
grep -rn "ANDROID_ID\|getAdvertisingIdInfo\|MediaDrm\|IMEI\|getDeviceId" --include="*.kt"

# Check for contact/SMS/call log access:
grep -rn "ContactsContract\|Telephony.Sms\|CallLog" --include="*.kt"
```

### 5.4.2 Device Identifier Review

Use the Android Developers [Best practices for unique identifiers](https://developer.android.com/identity/user-data-ids?hl=zh-cn) to assess whether the identifier's scope and lifetime fit its verified purpose. Prefer the narrowest scope and a resettable identifier. For most non-advertising use cases, consider a Firebase installation ID (FID) or a privately stored GUID. For device authenticity and abuse detection, consider Play Integrity. The guide discusses Widevine under DRM content protection. Put these API choices under `Suggested implementation` in findings.

1. **Trace the actual value and use.** In the shared field inventory, record the App or SDK source, identifier type, scope (app instance, app group or device), persistence and reset conditions, collection trigger, purpose and recipients. Check fallback values when access fails or the ID is unavailable. Follow hashing, encoding or aggregation to the actual output. Treat `MediaDrm` calls, generic field names and scanner hits as leads. Verify whether an identifier or signal is actually used to build or recognize a device fingerprint before assigning `Device Fingerprint`.
2. **Verify the linkage.** Trace joins or mappings across requests, SDKs and backend records using code, verified SDK behavior, configuration or runtime evidence. Check whether account or session keys can link IDs even when sent separately. Treat co-transmission, hashing and potential join keys as leads. Record confirmed associations and mark missing evidence `NEEDS_CONFIRMATION` when it prevents a decision. Reuse these evidence references for the privacy comparison and Data Safety review.
3. **Apply the applicable Play terms.** Google Play prohibits linking persistent device identifiers (such as IMEI, IMSI or SIM serial number) to other personal and sensitive user data or resettable device identifiers. Its exceptions cover telephony linked to a SIM identity and enterprise device management in device owner mode, with prominent disclosure. For App Set ID, apply the separate usage, association and transparency terms in the same policy. See the [User Data policy](https://support.google.com/googleplay/android-developer/answer/10144311).
   - For Android Advertising ID (AAID), apply the association rules for the verified use (advertising or analytics) and verify how the app honors opt-out. If a reset ID is linked to the old ID or its derived data, verify explicit user consent. Check whether a fallback reconnects the device to prior AAID data after deletion. See the [Ads policy](https://support.google.com/googleplay/android-developer/answer/9857753).
   - A Play `BLOCKER` requires a matching mandatory clause and confirmed behavior. Assess any disclosure differences separately under the applicable requirements in §7.2.1.

### 5.5 Data Deletion Questions (Mandatory)

You MUST answer data deletion questions in the Data Safety form:
- Can users request data deletion?
- What data is deleted vs. retained?
- Retention justification for data not deleted

### 5.6 Checklist

- [ ] Data Safety form completed in Play Console
- [ ] ALL SDKs audited for data collection (see table above)
- [ ] Collection matches actual app behavior (discrepancies may trigger enforcement)
- [ ] Data handling matches privacy policy text
- [ ] Encryption in transit declared accurately
- [ ] Data deletion mechanism declared
- [ ] Updated whenever SDK or data practices change
- [ ] Account deletion data questions answered

For the `Data Safety Declaration` decision in report section 6, reconcile the shared App/SDK field inventory with the actual Play Console declaration (provided CSV/export, screenshots or submission materials that reproduce the form). Record the declaration date and applicable versions currently distributed on Play. For each applicable data category, map the underlying fields and paths to collection and sharing, purposes, and whether collection is required or optional. Check exceptions against the official Data Safety rules and record any version or market differences in the package-wide comparison. Reuse inventory references instead of creating duplicate findings for the same discrepancy.

When only the public Data Safety label is available, record the exact categories and attributes visible there, list any form fields and version coverage still unverified, and point to the `NEEDS_CONFIRMATION` finding for the missing Console evidence. A public label alone cannot establish a completed Console reconciliation. Determine confirmed contradictions under the applicable Data Safety policy independently of any dialog or privacy policy findings.

---

## 6. Account Deletion Requirement (Mandatory)

### 6.1 Policy

If your app allows users to create an account, you MUST:
1. Provide a discoverable in-app path for users to request deletion of their account and associated data
2. Provide a **web link** where users can request account and data deletion (for users who already uninstalled)
3. **Delete associated user data** when account is deleted

### 6.2 What Must Be Deleted

All user data associated with the account ([source](https://support.google.com/googleplay/android-developer/answer/13327111)):
- Personal and sensitive user data
- Personally identifiable information
- Financial and payment information
- Authentication information
- Phonebook, contacts, device location
- SMS and call-related data
- Health data, Health Connect data
- Inventory of other apps on the device
- Microphone, camera, and other sensitive device or usage data
- Any other data linked to the account

Verify deletion on the developer's servers and requests for service providers processing the data to delete their copies, subject to applicable retention. When the server or service-provider evidence is unavailable, record `NEEDS_CONFIRMATION`.

### 6.3 Exceptions

**Exempt app types** ([source](https://support.google.com/googleplay/android-developer/answer/13327111)): "Permanently private and enterprise device management apps are exempt from this policy requirement." Non-mobile apps (Android TV, Wear OS) do not need in-app deletion but must provide a web resource.

**Data retention**: You may retain data for legitimate reasons ([source](https://support.google.com/googleplay/android-developer/answer/13327111)):
- Security and fraud prevention
- Regulatory compliance (financial record retention)
- BUT must clearly inform users about data retention practices (e.g., in privacy policy)

### 6.4 What Does NOT Qualify

- Account deactivation, disabling, or "freezing" does NOT count as deletion
- Must be permanent, actual deletion

### 6.5 Play Console Requirements

- [ ] Account deletion available in-app
- [ ] Web link for account deletion provided in Play Console
- [ ] Web link works without reinstalling the app, identifies the app or developer as shown on Play, and makes the deletion request path easy to find
- [ ] Any prerequisite is clearly described and users have a support path to initiate the process
- [ ] Backend deletion and requests to applicable service providers are evidenced for a test account
- [ ] Data deletion questions answered in Data Safety form
- [ ] Privacy policy documents data retention policy

**Code audit**:
```
# Check for account deletion functionality:
grep -rn "delete.*account\|account.*delet\|remove.*account" --include="*.kt" -i
grep -rn "deleteAccount\|removeAccount\|accountDeletion" --include="*.kt"
```

---

## 7. Privacy Policy (Mandatory)

### 7.1 Requirements

- [ ] Hosted on active, publicly accessible, **non-editable** URL (NOT PDF, NOT geofenced) ([source](https://support.google.com/googleplay/android-developer/answer/10144311))
- [ ] URL provided in Play Console designated field
- [ ] Privacy policy link or text accessible within the app itself
- [ ] The policy names the entity listed on the Google Play store listing or names the app
- [ ] Privacy contact or inquiry mechanism included

### 7.2 Content Must Include

**Required by policy** ([source](https://support.google.com/googleplay/android-developer/answer/10144311)):
- [ ] Developer information and a privacy point of contact or inquiry mechanism
- [ ] Comprehensive description of how the app accesses, collects, uses and shares user data, including the types of personal and sensitive data and applicable SDK practices
- [ ] Parties with which personal or sensitive user data is shared
- [ ] Secure data handling procedures for personal and sensitive user data
- [ ] Developer's data retention and deletion policy
- [ ] Clear labeling as a privacy policy

Check additional wording or language requirements against the official rule for the relevant audience or market. A revision date is useful for identifying the version reviewed.

### 7.2.1 Official Disclosure Verdicts for Field Findings

Use both the **Privacy Policy** and **Prominent Disclosure & Consent Requirement** subsections of [Google Play User Data](https://support.google.com/googleplay/android-developer/answer/10144311). Apply any relevant loan-specific disclosure terms as well.

1. **Privacy policy:** Read the production policy together with applicable in-app disclosures. Verify comprehensive and accurate coverage of how the app accesses, collects, uses and shares user data, including personal or sensitive data types and sharing parties. A verified difference in scope, such as describing collection of only package names and installation presence while the audited code also collects app labels, installation times and versions, requires a policy decision. Judge each statement in the context of the full text. Tie the decision to the audited variant and the verified behavior. Scope a Debug result to the verified flow. Where evidence depends on an unresolved release override or behavior, identify the missing evidence.
2. **In-app disclosure:** For each applicable path, check whether users may reasonably be unaware of the access, collection, use or sharing, and whether a more specific Play rule requires disclosure. When required, verify the data and its use or sharing are explained in-app immediately before requesting consent or relevant runtime permissions. Check affirmative consent precedes collection or access. A disclosed category may cover multiple technical fields if the wording accurately describes the handling. Test accessible flows and identify evidence gaps for the remaining paths.
3. **Assess both obligations:** Identify the relevant official duty and explain the observed mismatch. Confirmed violations are `BLOCKER`. Use `NEEDS_CONFIRMATION` for an unresolved applicable obligation, with the evidence needed to decide it. The field table records text coverage. Keep approval and prohibited handling tied to their respective requirements.

### 7.3 Personal Loan Disclosure Scope

- [ ] Apply [Google Play Financial Services](https://support.google.com/googleplay/android-developer/answer/9876821) and the User Data checks in §§7.1–7.2.1 above. Check comprehensive disclosure of actual access, collection, use and sharing of personal and sensitive user data. Include financial data and its actual use in credit assessment or underwriting when applicable. Identify credit bureaus, financial partners or other parties with which that data is actually shared.
- [ ] Check the minimum and maximum repayment term, maximum APR (or applicable equivalent calculated under local law), and a representative total cost example including principal and all applicable fees in the Play store metadata. See `financial-declaration.md` §4.3.
- [ ] Verify additional disclosures for each actual target market. Record the applicable official source and the surface where it requires the disclosure. Assess any required explanation of credit decisions, loan-terms link or market-specific statement under that particular requirement.

### 7.4 Anti-Patterns

- Policy text that fails to describe the audited app's actual practices
- Unavailable, inaccessible or otherwise noncompliant policy URL
- Omitted SDK data handling within the applicable disclosure scope
- Material inconsistency with the Data Safety declaration where relevant
