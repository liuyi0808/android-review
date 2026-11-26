# Store Listing & Content Rating

## Table of Contents
- [8. Store Listing](#8-store-listing)
  - [8.1 Required Assets](#81-required-assets)
    - [8.1.1 Foldable Screenshots (April 2027)](#811-foldable-screenshots-april-2027)
  - [8.2 Listing Quality](#82-listing-quality)
  - [8.3 Financial App Listing Requirements](#83-financial-app-listing-requirements)
  - [8.4 Metadata Anti-Patterns](#84-metadata-anti-patterns-rejection-triggers)
- [9. Content Rating](#9-content-rating-mandatory)
  - [9.1 Process](#91-process)
  - [9.2 Rules](#92-rules)
---

## 8. Store Listing

### 8.1 Required Assets

| Asset | Specification |
|-------|--------------|
| App icon ([Play Console asset requirements](https://support.google.com/googleplay/android-developer/answer/9866151#high-res_icon)) | 512 × 512 px, 32-bit PNG with alpha |
| Feature graphic | 1024x500 PNG or JPEG |
| Phone screenshots | 2–8 images. JPEG or 24-bit PNG without alpha, up to 8 MB per image. Each side must be 320–3,840 px. The longer side may be at most 2.3 times the shorter side. |
| Short description | Max 80 characters |
| Full description | Max 4000 characters |

Verify the phone screenshot set in Play Console for the listing being submitted. A confirmed count or specification failure is a `BLOCKER`. Use `NEEDS_CONFIRMATION` when the submitted listing cannot be verified. Ordinary tablet screenshots are optional for the mobile listing. Follow §8.1.1 for the dedicated foldable set. The eligibility criteria for large-format recommendations are separate from the publication requirements. See [Google Play preview asset specifications](https://support.google.com/googleplay/android-developer/answer/9866151).

#### 8.1.1 Foldable Screenshots (April 2027)

From April 2027, standard apps must include a dedicated foldable screenshot set for new app submissions, app updates, and store listing edits. Verify it in Play Console under **Grow users > Store presence > Store listings** for the listing being submitted. The set is additional to the minimum two standard phone screenshots. Check the [Google Play adaptive quality announcement](https://developer.android.com/blog/posts/google-play-adaptive-quality-standards) and [preview asset specifications](https://support.google.com/googleplay/android-developer/answer/9866151).

- Verify **3–8 foldable screenshots**, PNG or JPEG, up to **8 MB** each, with each side between **960 and 3,840 px**.
- Verify at least one screenshot for each required view: **1:1 unfolded square inner display**, **4:3 unfolded wide inner display in landscape**, and **10:16 folded outer display in portrait**. Screenshots can come from a physical device or Android Emulator.
- Record the screenshot count, views and evidence for the submitted listing. Once enforcement applies, a confirmed missing or invalid required asset is a release-readiness `BLOCKER`. Missing listing evidence is `NEEDS_CONFIRMATION`. Use `deployment.md` §17.5 for timing and existing apps.

### 8.2 Listing Quality

- [ ] Title: accurate, no keyword stuffing (max 30 chars)
- [ ] Short description: clear value proposition
- [ ] Full description: features and functionality, not marketing fluff
- [ ] Screenshots: actual app UI (not mockups with misleading content)
- [ ] No misleading claims about functionality
- [ ] No references to other platforms ("also on iOS")
- [ ] No excessive capitalization or emoji spam
- [ ] Contact email is valid and monitored

### 8.3 Financial App Listing Requirements

For personal loan apps, the description MUST include:
- [ ] Minimum and maximum repayment period
- [ ] Maximum APR (Annual Percentage Rate)
- [ ] Representative cost example (principal + all fees)
- [ ] Loan service provider name
- [ ] Licensing information for applicable countries

### 8.4 Metadata Anti-Patterns (Rejection Triggers)

- Mark confirmed text or imagery indicating store performance or ranking in the app title, icon, or developer name as `BLOCKER`, even if a third party verifies the claim. Apply the rule to the meaning of the claim in each submitted locale. See the [Google Play Metadata policy](https://support.google.com/googleplay/android-developer/answer/9898842).
- Assess similar claims in the short description under the [preview asset guidelines](https://support.google.com/googleplay/android-developer/answer/9866151#short_description). Record a recommendation-only issue as `WARNING`. Mark a confirmed misleading claim as `BLOCKER` under the Metadata policy.
- NEVER reference competitor app names
- NEVER include call-to-action in icon ("FREE", "SALE")
- NEVER show content in screenshots that differs from actual app
- NEVER use misleading app category
- NEVER include promotional pricing that isn't currently active

---

## 9. Content Rating (Mandatory)

### 9.1 Process

1. Complete IARC (International Age Rating Coalition) questionnaire in Play Console
2. Answer questions about: violence, sexual content, language, controlled substances, user interaction, data sharing, location sharing, in-app purchases
3. Receive automatic ratings for multiple regions (ESRB, PEGI, etc.)

### 9.2 Rules

**Important** ([source](https://support.google.com/googleplay/android-developer/answer/9898843)): The content rating is specific to the content within your app. It does not include other features and practices, such as consumer agreements or ads. **However**, ads that appear in the app must not be significantly more mature in content than the primary content within the app itself.

- [ ] Content rating questionnaire completed
- [ ] Rating matches actual app content (not ads or ToS)
- [ ] Re-submit questionnaire if app content changes significantly
- [ ] Apps without rating will be removed from Google Play
