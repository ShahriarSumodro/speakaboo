# Questions for Owner

> Plain-English questions where your input, asset, or approval is needed. Work continues on all unblocked tasks while you answer.

---

### Q1. Sticker Pop Reference Image (`design/reference/reference.jpg`)
- **What is missing:** The folder `design/reference/reference.jpg` is not in the project yet.
- **Impact:** I will build the Sticker Pop design system and Home screen using every written rule in Section 9 (colors, fonts, 2px outlines, hard offset shadows, dot grid, layout). Once you add the photo, I can adjust any visual details to match it even closer.
- **Suggested answer:** Put your reference image at `F:\Speakaboo\design\reference\reference.jpg` (or drop any new artwork in `F:\Speakaboo\design\assets\`).
- **How to do it:**
  1. Open File Explorer and go to `F:\Speakaboo`.
  2. Create a folder named `design\reference` if it isn't there.
  3. Copy your reference picture there and name it `reference.jpg`.

---

### Q2. Connect Your Android Phone for Live App Testing
- **What is missing:** No Android phone is currently plugged in (`adb devices` shows 0 devices, and no Android emulator is installed).
- **Impact:** I can run all automated tests on the computer, and later I will need your phone plugged in to install the app, test mic/audio, and take real-phone screenshots & recordings.
- **Suggested answer:** Plug your Android phone in with USB debugging enabled when you are ready for live device checks.
- **How to do it:**
  1. On your phone, open **Settings > About phone** and tap **Build number** 7 times.
  2. Go back to **Settings > System > Developer options** and turn on **USB debugging**.
  3. Plug the phone into your PC with a USB cable and tap **Allow** on the phone's "Allow USB debugging?" popup.

---

### Q3. Choosing a Pronunciation Scoring Provider (Future Spend — Ask Before Buying)
- **What is missing:** Currently there is no pronunciation scoring service connected. Until one is added, Speakaboo will clearly tell students *"Pronunciation not scored"* and exclude it from Speaking band estimates.
- **Current official provider options & prices (checked 2026-11-28):**
  1. **Microsoft Azure AI Speech — Pronunciation Assessment** *(Recommended starting option)*
     - **Price:** **$1.00 per audio hour** (same as standard real-time Speech-to-Text). Adding prosody (stress/intonation) scoring is **+$0.30 per audio hour** ($1.30/hr total). Pay-as-you-go, no monthly minimum.
     - **Good for:** Phoneme accuracy, fluency, completeness, and prosody scores with low entry cost.
  2. **SpeechAce API**
     - **Price:** Subscription tiers starting around **$40/month** (Basic, includes ~5,000 x 15-sec requests; $0.008 per extra 15-sec request), **$80/month** (Pro), **$125+/month** (Premium). They also offer a 14-day developer trial.
     - **Good for:** Built-in IELTS-style speaking/phoneme scoring rubric out of the box, if monthly volume justifies the fixed monthly fee.
- **Suggested answer:** Wait until we finish the core Speaking + AI Plug Room, then test **Azure AI Speech Pronunciation Assessment** pay-as-you-go (around $1.00–$1.30 per hour of user audio) because it has no $40/month fixed fee while launching. Tell me if/when you want to set up an account and spend on it.

---

### Q4. Real IELTS Examiner-Marked Calibration Answers (for Scoring Accuracy)
- **What is missing:** To verify that our AI estimates match real IELTS examiners (Section 7), I need **30+ real Speaking and Writing answers marked by certified IELTS teachers/examiners** (without student personal details).
- **Impact:** Until we compare against real marked scripts, every score in the app will stay honestly labelled **"AI practice estimate"** (we can still verify consistency: weak < middle < strong and repeatable within 0.5 band).
- **Suggested answer:** Gather 30+ anonymized Writing essays and/or Speaking transcripts with official/examiner band scores from an IELTS teacher when available.

---

### Q5. Pass Prices (30 / 60 / 90 Days) & Payment Approval
- **What is missing:** Confirm what prices (in BDT and/or USD for Google Play) you want for the **30-day, 60-day, and 90-day** passes, and whether you want Google Play Billing only (required for Google Play Store in Bangladesh) or also direct bKash/Nagad for a website APK.
- **Suggested answer:** Keep all payments in test/sandbox mode for now, use configurable prices in server settings (e.g., 30-day = 300 BDT, 60-day = 550 BDT, 90-day = 750 BDT), and ask you before enabling any real money charges.

---

### Q6. Character Name & Visual Replacement for Old `rule_farmer` (Examiner)
- **What is missing:** Hard Rule 3 requires removing the old sitcom-inspired `Farmer Reggie` (`rule_farmer`). Section 5.8 specifies 3 original roles:
  1. **Examiner** (calm, neutral, no jokes or help; runs mocks)
  2. **Coach** (reusing **Professor Anika** — teaches and corrects)
  3. **Practice friend** (reusing **Detective Kabir** — relaxed missions)
- **Suggested answer:** Create a new original Bangladeshi/international **Examiner** character — e.g., **Dr. Tariq Rahman** (calm, polite, neutral IELTS-style mock examiner) — while keeping **Professor Anika** (Coach) and **Detective Kabir** (Practice Friend), plus a friendly mascot for onboarding. Let me know if you prefer a different name or look!

---

### Q7. Accept Groq Voice (Orpheus) Model Terms for Live Character Audio
- **What is happening:** Groq speech-to-text and AI chat work right now, but Groq's voice model (`canopylabs/orpheus-v1-english`) returned an error saying the account owner must accept its terms first. Until accepted, character voice playback falls back to the phone's built-in robotic voice.
- **Suggested answer:** Accept the model terms once in your Groq Console (no cost to accept terms).
- **How to do it:**
  1. Sign in to [Groq Console](https://console.groq.com/playground?model=canopylabs%2Forpheus-v1-english).
  2. Click **Accept Terms** on the `canopylabs/orpheus-v1-english` banner.
  3. Tell me when done so I can verify live voice playback.


---

### Q8. Home Screen Sticker Pop Design Approval (Light & Dark) — Before Styling Remaining Screens
- **What is ready for review:** I built the new **Sticker Pop Home screen** (`home_v4_light.png`, `home_v4_dark.png`, and scrolled lower section `home_v4_light_lower.png` in `F:\Speakaboo\design\after\`).
- **Why I am asking before styling the other screens:** Section 9 asks me to get your thumbs-up on the Home look in Light and Dark mode first before applying Sticker Pop to all other screens.
- **Suggested answer:** Open the three screenshots below and tell me *"Approved"* (or tell me any colors, button sizes, spacing, or wording you want adjusted). While you check them, I will keep building the IELTS Phase 3 engines and content.
- **Screenshots to check:**
  1. `F:\Speakaboo\design\after\home_v4_light.png`
  2. `F:\Speakaboo\design\after\home_v4_dark.png`
  3. `F:\Speakaboo\design\after\home_v4_light_lower.png`
