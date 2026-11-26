# Restricted Content Policy

## Table of Contents
- [RC.1 Scope](#rc1-scope)
- [RC.2 Child Endangerment](#rc2-child-endangerment)
- [RC.3 Sexual Content and Profanity](#rc3-sexual-content-and-profanity)
- [RC.4 Hate Speech](#rc4-hate-speech)
- [RC.5 Violence](#rc5-violence)
- [RC.6 Violent Extremism](#rc6-violent-extremism)
- [RC.7 Sensitive Events](#rc7-sensitive-events)
- [RC.8 Bullying and Harassment](#rc8-bullying-and-harassment)
- [RC.9 Dangerous Products](#rc9-dangerous-products)
- [RC.10 Marijuana](#rc10-marijuana)
- [RC.11 Tobacco and Alcohol](#rc11-tobacco-and-alcohol)
- [RC.12 Financial App Relevance](#rc12-financial-app-relevance)
- [RC.13 Restricted Content Checklist](#rc13-restricted-content-checklist)

---

## RC.1 Scope

Restricted Content policies apply to **all apps on Google Play**, regardless of category. For loan and financial apps, the main exposure surface is user-visible text: in-app copy, notifications, customer-support messages, marketing banners, and any assets shipped inside the APK.

**Policy reference**: [Google Play Restricted Content](https://support.google.com/googleplay/android-developer/topic/9877466?hl=en)

## RC.2 Child Endangerment

Google Play prohibits using apps to endanger children. Apps that fail to prohibit users from creating, uploading, or distributing material that facilitates child exploitation or abuse are subject to immediate removal. [Child Endangerment policy](https://support.google.com/googleplay/android-developer/answer/9878809?hl=en)

## RC.3 Sexual Content and Profanity

Google Play prohibits apps that contain or promote sexual content or profanity, including pornography, sexually gratifying services, compensated sexual acts, predatory sexual behavior or non-consensual sexual content. The policy provides specific conditions for non-gratuitous nudity with an educational, documentary, scientific or artistic purpose and for eligible book or video catalogs. [Sexual Content and Profanity policy](https://support.google.com/googleplay/android-developer/answer/9878810?hl=en#sexual_content)

## RC.4 Hate Speech

Google Play prohibits promoting violence or inciting hatred against people or groups on protected grounds, including race, ethnicity, religion, disability, age, nationality, veteran status, sexual orientation, gender, gender identity, caste, immigration status and other characteristics associated with systemic discrimination or marginalization. [Hate Speech policy](https://support.google.com/googleplay/android-developer/answer/9878810?hl=en#hate_speech)

## RC.5 Violence

Google Play prohibits depicting or facilitating gratuitous violence or other dangerous activities. Fictional violence in a game context is generally allowed. [Violence policy](https://support.google.com/googleplay/android-developer/answer/9878810?hl=en#violence)

## RC.6 Violent Extremism

Google Play bars terrorist organizations and other dangerous groups involved in violence against civilians from publishing apps. It also prohibits content tied to violent extremism or the planning, preparation or glorification of violence against civilians. Content presented for educational, documentary, scientific or artistic purposes should include relevant context. [Violent Extremism policy](https://support.google.com/googleplay/android-developer/answer/9878810?hl=en#violent_extremism)

## RC.7 Sensitive Events

Google Play prohibits exploiting or showing insensitivity toward significant sensitive events, including emergencies, disasters, conflicts and other tragedies. Content providing educational, documentary, scientific or artistic value or intended to alert or inform users about the event is generally allowed. [Sensitive Events policy](https://support.google.com/googleplay/android-developer/answer/9878810?hl=en#sensitive_events)

## RC.8 Bullying and Harassment

Google Play prohibits apps that contain or enable threatening, harassing or bullying behavior. Apply this rule to collection notifications, in-app copy and communications the app facilitates. [Bullying and Harassment policy](https://support.google.com/googleplay/android-developer/answer/9878810?hl=en#bullying_harassment)

For collection flows involving device or user data, trace access, collection, transmission and recipients. Apply the loan-specific sensitive-data restrictions and the Spyware rules when supported by the evidence. [Loan harassment review](loan-harassment.md) · [Financial Services policy](https://support.google.com/googleplay/android-developer/answer/9876821?hl=en#personal-loans) · [Spyware policy](https://support.google.com/googleplay/android-developer/answer/9888380?hl=en#spyware)

## RC.9 Dangerous Products

Google Play prohibits facilitating sales of explosives, firearms, ammunition or restricted firearm accessories. The policy also prohibits weapon-manufacturing instructions. [Dangerous Products policy](https://support.google.com/googleplay/android-developer/answer/9878810?hl=en#dangerous_products)

## RC.10 Marijuana

Google Play prohibits facilitating sales of marijuana or marijuana products, including where the sale is legal. [Marijuana policy](https://support.google.com/googleplay/android-developer/answer/9878810?hl=en#marijuana)

## RC.11 Tobacco and Alcohol

Google Play restricts apps that facilitate tobacco or nicotine sales or encourage illegal or inappropriate use of alcohol, tobacco or nicotine. Check the policy's additional conditions for alcohol sales and limited tobacco sales in food or grocery apps. [Tobacco and Alcohol policy](https://support.google.com/googleplay/android-developer/answer/9878810?hl=en#tobacco_alcohol)

## RC.12 Financial App Relevance

Review the following surfaces for restricted content in a loan app.

| Surface | Risk | Example |
|---------|------|---------|
| In-app strings | Harassment / threatening language in overdue notifications | "We will expose you" / insulting debtor language |
| Customer support chat | Agents or chatbot using abusive or discriminatory language | Scripts or AI responses not moderated |
| Marketing banners | Insensitive imagery during a sensitive event | Ads referencing an active civil emergency |
| Store listing copy | Hate speech or incitement against a protected group | Claims urging hostility toward an ethnic group |
| Bundled assets | Restricted content in images, music or video | Promo video depicting gratuitous violence |

**Code audit**:

```bash
# Scan string resources for threatening / harassing language:
grep -rn --include="*.xml" -iE "(expose|shame|humiliate|threaten|warn your contacts|amenaza|amenazar|vergüenza)" app/src/main/res/values*/

# Scan notifications / messages for harassment patterns:
grep -rn --include="*.kt" --include="*.java" -iE "(expose|shame|threaten|public)" | grep -iE "(notif|message|sms|push)"

# Scan for discriminatory targeting in copy:
grep -rn --include="*.xml" -iE "(only for|solo para|excluded|not eligible).*(race|religion|gender|caste|nationality|age)" app/src/main/res/values*/
```

## RC.13 Restricted Content Checklist

- [ ] No sexual content, profanity, or gratuitous violence in any in-app text, image, audio, or video
- [ ] No hate speech or content inciting hatred against protected groups in app copy, notifications, or support messages
- [ ] No threatening, shaming, or harassing language in overdue / collection notifications (see also `loan-harassment.md`)
- [ ] Customer-support scripts and AI chatbot responses reviewed for harassment and discrimination
- [ ] No sales facilitation prohibited under RC.9–RC.11 and no encouragement of illegal or inappropriate use of alcohol, tobacco or nicotine
- [ ] Marketing and promotional material does not reference active sensitive events (natural disasters, conflicts, public health emergencies) in a way that capitalizes on them
- [ ] Store listing assets (screenshots, feature graphic, description) contain none of the restricted content categories above
- [ ] Bundled media assets (videos, music, sounds) reviewed for restricted content
