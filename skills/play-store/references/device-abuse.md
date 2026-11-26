# Device and Network Abuse

## Table of Contents
- [12.1 Device Settings Modification](#121-device-settings-modification)
- [12.2 Accessibility Service Abuse](#122-accessibility-service-abuse)
- [12.3 App Interference](#123-app-interference)
- [12.4 Network Abuse](#124-network-abuse)
- [12.5 FLAG_SECURE Compliance](#125-flag_secure-compliance)
- [12.6 Device Abuse Checklist](#126-device-abuse-checklist)

---

### 12.1 Device Settings Modification

Under [Deceptive Behavior §§2.1–2.2](https://support.google.com/googleplay/android-developer/answer/17006354?hl=en), changes to device settings or features outside the app require the user's knowledge and consent, and must be easy for the user to reverse. Modifying settings for advertising purposes or as a service to third parties is prohibited.

The scanner reports calls to `putString`, `putInt`, `putLong` and `putFloat` on `Settings.System`, `Settings.Secure` or `Settings.Global` as `NEEDS_CONFIRMATION`. It skips read calls, comments and string literals. Verify actual behavior, user knowledge and consent, reversibility and purpose before recording a `BLOCKER` for a confirmed violation. Review other write paths manually. Reading `ANDROID_ID` remains in the device identifier and privacy checks.

**Code audit**:
```bash
# Collect Kotlin and Java Settings write call locations with the same scanner used by audit.sh:
python3 skills/play-store/scripts/audit_evidence.py source "$PROJECT_ROOT" | awk -F '\t' '$1 == "settings_write" { print $2 }'

# Check for WiFi/Bluetooth manipulation:
grep -rn "WifiManager.*setWifiEnabled\|BluetoothAdapter.*enable\|BluetoothAdapter.*disable" --include="*.kt"

# Check for volume/brightness changes:
grep -rn "AudioManager.*setStreamVolume\|SCREEN_BRIGHTNESS" --include="*.kt"

# Collect device admin API and receiver evidence using the submitted manifest.
bash skills/play-store/scripts/audit.sh "$PROJECT_ROOT" --manifest "$VARIANT_MANIFEST"
```

- [ ] No modification of system settings without explicit user action
- [ ] Review the use and necessity of any device-admin receiver in the submitted variant
- [ ] No WiFi/Bluetooth state changes
- [ ] No volume/brightness manipulation

### 12.2 Accessibility Service Abuse

Apply the [Accessibility API policy](https://support.google.com/googleplay/android-developer/answer/16558241#accessibility), not a blanket ban on non-accessibility-tool apps. For target API 31+ using `AccessibilityService`, verify Play Console declaration and approval, including any required video. For non-tools also verify listing documentation, prominent in-app disclosure and affirmative consent. Review designation eligibility and actual behavior as described in `permissions.md` §3.12.

#### Policy Update (announced October 30, 2025; enforcement deadline January 28, 2026)

Google's updated policy states ([source](https://support.google.com/googleplay/android-developer/answer/10964491)):

> "Any use of the Accessibility API that enables an app to autonomously initiate, plan, and execute actions **or decisions** is strictly prohibited."

**Exception** ([source](https://support.google.com/googleplay/android-developer/answer/10964491)): "This does not prohibit deterministic, rule-based automation, where behavior follows a static, human-defined script (for example, 'If Trigger X occurs, perform Action Y')."

**Exemption**: An eligible, verified accessibility tool may use autonomous functionality only for its core purpose of assisting people with disabilities. `isAccessibilityTool='true'` is not proof of verification and does not waive other restrictions ([source](https://support.google.com/googleplay/android-developer/answer/10964491)).

**Behaviors to investigate** (check the actual behavior and applicable restriction, not merely the presence of an API):
- Automatically modifying device settings or system preferences
- Bypassing Android privacy controls or permission dialogs
- Performing UI actions (clicks, scrolls, gestures) without real-time user awareness
- Automated form filling, screenshot capture, or button clicks via Accessibility API
- Executing UI operations in a deceptive manner (e.g., hidden overlay clicks)

**Loan app evidence**: Inspect whether the service is used during KYC, submission or to read other apps. Determine who initiates and controls the action, what data is accessed, why the scope is necessary and whether access bypasses privacy controls or reaches an unauthorized destination. Examples of leads:
- Automated identity verification flows (auto-filling KYC forms)
- Automated form submission on behalf of the user
- Reading screen content from other apps (e.g., reading OTPs from SMS app, scraping bank balances)

**Code audit — autonomous action detection**:
```bash
# Locate action APIs and trace whether the behavior is autonomous:
grep -rn "performAction\|performGlobalAction\|dispatchGesture" --include="*.kt"
grep -rn "AccessibilityNodeInfo.*ACTION_" --include="*.kt"

# Check for gesture injection:
grep -rn "GestureDescription\|StrokeDescription" --include="*.kt"

# Check for window content reading across apps:
grep -rn "getRootInActiveWindow\|getWindows" --include="*.kt"
```

**Code audit — standard accessibility checks**:
```bash
# Check for accessibility service declaration:
grep -rn "AccessibilityService\|BIND_ACCESSIBILITY_SERVICE" --include="*.xml" --include="*.kt"
grep -rn "accessibilityservice" --include="*.xml" app/src/main/

# Check for accessibility API usage:
grep -rn "AccessibilityEvent\|AccessibilityNodeInfo\|performAction" --include="*.kt"
```

- [ ] Confirm eligible `isAccessibilityTool` designation, or verify listing disclosure, prominent in-app disclosure and affirmative consent
- [ ] Verify Play Console declaration and approval for target API 31+ with `AccessibilityService`, including video evidence where required
- [ ] Distinguish prohibited autonomy, security/privacy bypass or covert data collection from a user-driven or deterministic action; validate actual scope and outcome

### 12.3 App Interference

[Device and Network Abuse](https://support.google.com/googleplay/android-developer/answer/16559646?hl=en) prohibits interference with a user's device or other apps. When an app uses accessibility to prevent users from disabling or uninstalling apps or services, apply the specific [Accessibility API rule](https://support.google.com/googleplay/android-developer/answer/16558241?hl=en#accessibility). Its exceptions cover authorized parental control or enterprise management.

Mark device-admin API call candidates and manifest receiver declarations as `NEEDS_CONFIRMATION`. The scanner uses selected qualified API call names and receiver declarations with `android.permission.BIND_DEVICE_ADMIN` or `android.app.device_admin` metadata. Verify the receiver type, the submitted merged manifest, activation and authorization, and what the app actually does. Check whether users can deactivate the admin and uninstall the app. Record a `BLOCKER` when evidence confirms a violation of the applicable rule.

**Code audit**:
```bash
# Check for overlay permissions/usage:
grep -rn "SYSTEM_ALERT_WINDOW\|TYPE_APPLICATION_OVERLAY\|TYPE_SYSTEM_ALERT" --include="*.kt" --include="*.xml"

# Check for task/process manipulation:
grep -rn "ActivityManager.*killBackgroundProcesses\|forceStopPackage" --include="*.kt"

# Check for preventing uninstallation:
grep -rn "ACTION_UNINSTALL\|DELETE_PACKAGES\|PREVENT_UNINSTALL" --include="*.kt" --include="*.xml"
```

- [ ] No SYSTEM_ALERT_WINDOW for non-essential overlay functionality
- [ ] No killing other apps' background processes
- [ ] No mechanism to prevent or complicate app uninstallation

### 12.4 Network Abuse

**Code audit**:
```bash
# Check for proxy/VPN functionality:
grep -rn "VpnService\|BIND_VPN_SERVICE" --include="*.kt" --include="*.xml"

# Check for excessive network requests:
grep -rn "PeriodicWorkRequest\|repeatInterval\|setInitialDelay" --include="*.kt"
```

- [ ] No VPN/proxy functionality unless core to app purpose (see [VpnService policy](https://support.google.com/googleplay/android-developer/answer/12564964) for permitted use cases)
- [ ] No excessive background network polling

### 12.5 FLAG_SECURE Compliance

**Policy** ([source](https://support.google.com/googleplay/android-developer/answer/16559646?hl=en#flag-secure)): `FLAG_SECURE` is a display flag declared in an app's code to indicate that its UI contains sensitive data intended to be limited to a secure surface. For security and privacy purposes, all apps distributed on Google Play are required to respect the `FLAG_SECURE` declaration of other apps. Apps must not facilitate or create workarounds to bypass the `FLAG_SECURE` settings in other apps.

**Exemption**: Apps that qualify as an [Accessibility Tool](https://support.google.com/googleplay/android-developer/answer/10964491) are exempt, as long as they do not transmit, save, or cache `FLAG_SECURE` protected content for access outside of the user's device.

**Financial app relevance**: Financial apps commonly encounter `FLAG_SECURE` when integrating with banking SDKs, payment flows, or secure document viewers.

**Code audit**:
```bash
# Check for screen capture APIs that may violate FLAG_SECURE:
grep -rn "MediaProjection\|createScreenCapture\|PixelCopy" --include="*.kt" --include="*.java"

# Find clearFlags calls that mention FLAG_SECURE in their arguments:
python3 skills/play-store/scripts/audit_evidence.py source "$PROJECT_ROOT" | awk -F '\t' '$1 == "secure_flag_clear_call" { print $2 }'

# Check for screen recording functionality:
grep -rn "MediaRecorder.*setVideoSource\|SURFACE\|createVirtualDisplay" --include="*.kt" --include="*.java"
```

The automated scanner marks `clearFlags(...)` calls mentioning `FLAG_SECURE` as `NEEDS_CONFIRMATION`. Verify the window owner, whether the call clears the flag in the running app, and any capture or sharing behavior. Record a `BLOCKER` only when the evidence establishes a violation of the applicable policy. Review protection of the loan app's own sensitive screens under the app's security and privacy requirements.

- [ ] App respects `FLAG_SECURE` set by other apps
- [ ] No `MediaProjection` usage unless core screen-sharing functionality
- [ ] No attempt to clear or bypass `FLAG_SECURE` on other apps' windows
- [ ] If app sets `FLAG_SECURE` on its own windows: verify it is applied consistently on sensitive screens (login, payment, KYC)

### 12.6 Device Abuse Checklist

- [ ] No device settings modification
- [ ] No accessibility service abuse
- [ ] No app interference
- [ ] No network abuse
- [ ] No preventing uninstallation
- [ ] App respects FLAG_SECURE set by other apps
- [ ] Check autonomous actions or decisions against §12.2; distinguish deterministic rules from autonomy and require evidence for any verified-tool exemption
- [ ] Device settings changes are easily reversible
