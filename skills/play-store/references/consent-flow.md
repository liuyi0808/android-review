# Consent Flow & Data Transparency Audit

## Table of Contents
- [13.1 Consent Flow Sequence Audit](#131-consent-flow-sequence-audit)
- [13.2 Permission Denial Handling](#132-permission-denial-handling)
- [13.3 Prominent Disclosure Content Requirements](#133-prominent-disclosure-content-requirements)
- [13.4 Third-Party Data Sharing Transparency](#134-third-party-data-sharing-transparency)

---

This section provides a structured audit of the entire consent and data transparency flow. It goes beyond individual policy checks to evaluate the **end-to-end user experience** of data collection.

### 13.1 Consent Flow Sequence Audit

**Trace the complete app startup and data collection sequence**:

```
Step 1: App starts (Application.onCreate)
  → What SDKs initialize here?
  → Does any data leave the device at this point?

Step 2: Splash screen / loading screen
  → Is any data collected during splash?
  → How long is the splash? Does it hide data collection?

Step 3: Consent/compliance dialog
  → What does the dialog say?
  → What are the button options?
  → What happens for each button choice?
  → Is there a checkbox or just buttons?

Step 4: Permission requests
  → What permissions are requested?
  → In what order?
  → What happens when each is denied?

Step 5: First user action that triggers data upload
  → What triggers the upload?
  → What data is in the upload payload?
  → Is the user aware of the upload?
```

**Code audit**:

Resolve the submitted variant's `Application` using `<application android:name>` in its merged or packaged Manifest. Use the source location from the scanner's Application startup finding to trace constructors, initializers, `attachBaseContext()`, `onCreate()`, and their call chains. Confirm the active source set when multiple files declare the same class.

```bash
# Map consent dialog trigger:
grep -rn "showComplianceWindow\|showConsentDialog\|showDisclosure\|showPermissionDialog" --include="*.kt"

# Map permission request triggers:
grep -rn "requestPermissions\|ActivityCompat.requestPermissions\|registerForActivityResult" --include="*.kt"

# Map data upload triggers:
grep -rn "uploadInfo\|uploadData\|uploadDeviceInfo\|uploadBigData" --include="*.kt"
# For each, trace the call chain back to a user action or automatic trigger
```

- [ ] Show the disclosure and obtain consent before the covered data access or collection, including collection by SDKs
- [ ] Each permission has a pre-request rationale dialog explaining WHY it's needed
- [ ] User action (not automatic timer) triggers data uploads
- [ ] Loading indicator visible during data upload
- [ ] Clear separation between "data needed for app to work" vs "optional data"

For each applicable path, record the state tested before consent (including an untouched prompt), after explicit refusal and after consent. Include restart or withdrawal when the flow supports it. Separately record the observed UI and permission requests, local reads or cached values, and outbound requests and their confirmed contents. Identify the evidence for each layer and state what is still unknown, including encrypted or unobserved payload contents. Offline UI evidence supports only the UI assertions exercised. Use safe Debug/sandbox data and cite independent source, instrumentation or authorized sandbox evidence for the other layers.

### 13.2 Permission Denial Handling

For each runtime permission, verify what happens when the user DENIES it:

| Permission | Denied Behavior | Acceptable? |
|-----------|----------------|-------------|
| READ_SMS | ? | Must still allow loan application |
| CAMERA | ? | May block KYC step (acceptable with explanation) |
| ACCESS_COARSE_LOCATION | ? | Explain any affected feature and verify handling under the applicable location policy |

**Code audit**:
```bash
# Check permission denial handling:
grep -rn "onRequestPermissionsResult\|PERMISSION_DENIED\|shouldShowRequestPermissionRationale" --include="*.kt"

# Check if app crashes or becomes unusable when permissions denied:
grep -rn "finish()\|exitProcess\|System.exit" --include="*.kt" | grep -v "test"
```

- [ ] App does NOT crash when any permission is denied
- [ ] Trace `finish()` or `System.exit()` on denial to assess adverse behavior and verify the applicable rule.
- [ ] Verify denial leaves permission-dependent processing disabled and evaluate any alternative flow required by the specific policy.
- [ ] No repeated permission request loops — be mindful of user fatigue, respect user's choice if declined ([source](https://support.google.com/googleplay/android-developer/answer/11150561))

### 13.3 Prominent Disclosure Content Requirements

When [User Data](https://support.google.com/googleplay/android-developer/answer/10144311#prominent-disclosure) or an applicable feature policy requires prominent disclosure, check that it:

1. Appears in the normal in-app flow and is separate from the privacy policy, terms and unrelated disclosures.
2. Describes the covered data access or collection and explains use and/or sharing.
3. Immediately precedes the covered consent and runtime permission requests. Obtain consent before covered access or collection, including local reads.
4. Requires a clear, affirmative action. Refusal, navigation away, timeouts and passive actions leave consent withheld.

**Content audit**. Compare actual data types and purposes to the disclosure using the applicable rule:

- [ ] "We collect SMS messages" (if applicable) — not just "device information"
- [ ] "We collect list of installed apps" (if applicable)
- [ ] "We collect your location" (if applicable)
- [ ] "We collect device identifiers" (if applicable)
- [ ] Verify the stated purposes and applicable sharing against the actual data flows.
- [ ] Verify secure handling and the in-app privacy policy link or text under their respective User Data clauses.

#### 13.3.1 Common Prominent Disclosure Violations (Audit Guidance)

The following are common violation patterns observed in Google Play enforcement *(audit guidance — not verbatim from a single policy page)*:

**Common violation scenarios**:

1. **Undisclosed location purpose**: App collects location data but does not explain which feature uses it, or fails to disclose background location usage.
2. **Installed apps / contacts not treated as sensitive**: App accesses the list of installed applications or the user's contact list but does not treat this data as personal/sensitive data requiring prominent disclosure.
3. **Screen recording not treated as sensitive**. Verify that the recording and its purpose are covered by the applicable disclosure and consent requirements.
4. **Background restricted-permission usage without consent**: App uses restricted permissions in the background (for tracking, research, or marketing) without adequate disclosure and affirmative consent.
5. **Disclosure buried in ToS / privacy policy**: Data collection is mentioned only within Terms of Service or Privacy Policy, rather than in a standalone in-app Prominent Disclosure.
6. **Disclosure outside the app**: Disclosure appears only in the app's Play Store description or external website, not within the app itself before data collection.
7. **Missing required pre-request disclosure**. The app requests a runtime permission before the applicable disclosure.

**Background location — special Prominent Disclosure requirements**

[Google's background location guidance](https://support.google.com/googleplay/android-developer/answer/9799150) requires the in-app disclosure to:
- Explicitly identify **location** as the data accessed.
- Describe the actual background access using one of the listed phrases (`background`, `when the app is closed`, `always in use`, `when the app is not in use`) or its translation in the app language.
- List **all features** that use background location.
- Appear before the app requests the location runtime permission.

**Recommended internal template**

Use both background phrases when they accurately describe app behavior. Adapt the feature list and the access scenario to the actual app.

> "This app collects your **location** in the **background**, even **when the app is closed**, to provide real-time delivery tracking."

**SDK data collection — Prominent Disclosure obligations**:

If a third-party SDK integrated in the app **defaults to collecting sensitive data** (device identifiers, location, etc.):
- The developer remains responsible for applying the relevant disclosure and consent requirements to the SDK’s data handling.
- If Google Play requests evidence, respond within two weeks of receipt or within the longer period specified in the request.
- "I didn't know the SDK collected that" is not a valid defense

**Auditor guidance — detecting "form-compliant but substance-violating" disclosures**:

Watch for these patterns that pass surface inspection but violate the spirit of the policy:

| Pattern | Problem | How to Detect |
|---------|---------|--------------|
| Data types listed but no purpose | Disclosure says "we collect location" but never says why | Check each data type has a corresponding "for [purpose]" clause |
| Disclosure buried in settings | Disclosure exists but is in a deep settings menu, not in the normal app flow | Trace the flow in which the app first accesses or collects the covered data |
| Disclosure text doesn't match reality | Disclosure mentions "fraud prevention" but code also uploads data for marketing | Compare disclosure text against actual data transmission code (Section 13.1 audit) |
| Generic catch-all language | "We may collect various device information" instead of specific data types | Flag any disclosure that uses "may", "various", "information", or "data" without specifics |
| Pre-checked consent | Consent checkbox is checked by default | Verify consent requires affirmative user action |

**Extended audit checklist**:
- [ ] Disclosure is standalone (not inside ToS or privacy policy)
- [ ] Disclosure is shown in-app (not only in store listing or website)
- [ ] Disclosure and consent precede the covered data access or collection, including collection by SDKs
- [ ] Each data type has a stated purpose (not just a list of data types)
- [ ] Where background location applies, the in-app disclosure identifies location, describes actual background access using a listed phrase, and lists every affected feature before the location permission request (§13.3.1)
- [ ] Compare every SDK’s data handling against the applicable disclosure obligations.
- [ ] Disclosure text matches actual data collection behavior (no disclosure-vs-reality gap)
- [ ] No generic catch-all language ("various information", "device data", etc.)
- [ ] Consent requires affirmative action (no pre-checked boxes)

### 13.4 Third-Party Data Sharing Transparency

Use the shared field inventory for App and SDK transfers. Add verified fields, recipients, purposes and triggers for attribution, crash reporting, credit checks, collections and any other transfers actually used. Record the observed in-app language and consent evidence for these paths. The main three-way verification uses this evidence alongside the selected privacy-policy text; the Data Safety check uses it for the organization's actual Console declaration.

Verify recipient and sharing disclosures against the applicable requirement in [§7](data-privacy.md#7-privacy-policy-mandatory) and the consent requirements above. Attach the evidence to the relevant field or separate consent finding in the unified report.
