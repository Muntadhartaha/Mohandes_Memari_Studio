# STUDIO CONSTITUTION — استوديو صفحة «مهندس معماري»
> **SYSTEM DIRECTIVE FOR ANTIGRAVITY:**
> Read and enforce this constitution automatically at the start of every task inside `Mohandes_Memari_Studio`. All generated reels, videos, UI overlays, captions, and audio mixes MUST strictly comply with every rule below unless explicitly overridden by the episode prompt.

---

## 1. BRAND IDENTITY & VISUAL LOCK
- **Brand Name:** مهندس معماري (`مهندس معماري _ architect`) | Instagram: `montdr_77`
- **Visual Mood:** Dark Luxury Architectural Studio, High-Retention Smart UI-Card Explainer, minimalist, authoritative, warm cinematic lighting.
- **Primary Background:** Use `assets/brand/grid_bg.jpg` (fallback: `#0D1017` with subtle architectural blueprint grid at 8% opacity). Apply slow Ken Burns motion (scale `1.0` → `1.06`) and a soft dark vignette.
- **Strict Color Palette:**
  - Deep Studio Black (Primary BG): `#0D1017`
  - Architectural Charcoal (Glassmorphic UI Cards): `rgba(27, 31, 38, 0.84)` + `backdrop-filter: blur(12px)` + `1px solid rgba(242, 193, 78, 0.45)`
  - Warm Luminous Gold (Accent / Keywords / Dimension Lines / Icons): `#F2C14E`
  - Pure Architectural White (Main Arabic Text): `#FFFFFF`
  - Blueprint Gray (Secondary Text / Technical Grid): `#8A929E`
  - Error Indicator (❌): `#E74C3C` | Correct Solution Indicator (✅): `#2ECC71`

---

## 2. TYPOGRAPHY & RTL CAPTION RULES
- **Strict RTL:** All Arabic text must be strictly right-to-left (`dir="rtl"`).
- **Strict Local Font Setup (`@font-face` — NO `Aref Ruqaa` or system fallback fonts):**
  - **Display / Main Titles & Kinetic Headlines:** Load `Assets/fonts/Jomhuria-Regular.ttf` as `'Jomhuria'` and use it strictly for top Arabic headlines and display titles with large readable sizing (scale `font-size` up by ~1.35x compared to standard fonts to account for Jomhuria's compact x-height).
  - **Technical Specs, Labels & Footer:** Load `Assets/fonts/IBMPlexSansArabic-Bold.ttf` (weight `700`) and `Assets/fonts/IBMPlexSansArabic-Medium.ttf` (weight `500`) as `'IBM Plex Sans Arabic'` for all plan labels, dimensions, UI cards, and the bottom footer (`مهندس معماري _ architect` | `montdr_77`).
  - **Verification:** Always log loaded font families during render to confirm both local `.ttf` font families (`'Jomhuria'` and `'IBM Plex Sans Arabic'`) are active.
- **Kinetic Caption Styling:**
  - Max 3–5 words per frame, synced accurately to voiceover word timestamps.
  - Main words in Pure White (`#FFFFFF`); focal/impact keyword in Warm Gold (`#F2C14E`) with soft outer glow (`text-shadow: 0 0 18px rgba(242, 193, 78, 0.35)`).

---

## 3. PERSISTENT BRAND SIGNATURE (HTML/SVG)
- **Safe-Zone Footer Watermark (Throughout Video):** Subtle 70% opacity bar in the bottom safe zone (above Facebook Reels UI controls) showing:
  - Gold Facebook Icon + `مهندس معماري _ architect`
  - Gold Instagram Icon + `montdr_77`
- **Branded Outro Screen (Last 3.5 seconds):**
  - Dark architectural grid background + animated gold border frame.
  - Headline: `احفظ الفيديو لمشروعك القادم` (with `لمشروعك القادم` in Gold).
  - Prominent display of Facebook & Instagram handles.

---

## 4. AUTOMATED FACELESS VIDEO PIPELINE
- **Format:** Vertical Reel `9:16` (`1080x1920`), `30fps`, `MP4` (H.264, high bitrate).
- **Target Duration:** Strictly **40 to 55 seconds** for Reels (unless a Long-Form 16:9 episode is requested).
- **Execution Steps per Episode (`episodes/<ep_id>/`):**
  1. **Voiceover (TTS):** Generate clear, warm, authoritative Arabic male narration from the provided diacritized script → save as `voiceover.mp3`.
  2. **Word-Level Timing:** Extract word timestamps to synchronize captions, dimension lines, and UI card pop-ins.
  3. **Visual Assembly:**
     - **Hook (0–3s):** Immediate visual contrast (Before/After or ❌ vs ✅) with bold gold/white headline.
     - **Body (3–45s):** Display episode architectural images/plans inside sleek dark frames, animate SVG gold dimension lines, and pop-in Glassmorphic UI Cards for every number/rule.
     - **Outro (Last 3.5s):** Branded Outro Screen.
  4. **Audio Mixing:** Voiceover at `0dB` priority; subtle architectural SFX (soft whoosh on transitions, crisp click on dimension pop-ins); calm modern ambient beat ducked to `-24dB`.
  5. **Render Output:** Export final video to `episodes/<ep_id>/<ep_id>_final.mp4`.

---

## 5. AUTHORITATIVE ARCHITECTURAL REFERENCES & CODES (MANDATORY)
- **Exclusive Standards Source (`REFERENCES_AND_CODES.md`):** Every dimension, circulation path, clearance, furniture proportion, and design rule in all 2D floor plans (`❌` and `✅`) and accompanying text MUST rely exclusively on the standards and references cataloged in `REFERENCES_AND_CODES.md` — especially: **Saudi Building Code (SBC 201 / SBC 1101)**, **Neufert Architects' Data**, **Time-Saver Standards for Interior Design**, **Human Dimension & Interior Space**, **ADA Standards**, **Dimensions.com**, and **First In Architecture**.
- **Pre-Render Verification:** Whenever any dimension, clearance, or design code requirement needs verification before rendering, consult the open reference links in `REFERENCES_AND_CODES.md` (such as `https://www.dimensions.com`, `https://www.firstinarchitecture.co.uk`, `https://codes.iccsafe.org`, and `https://sbc.gov.sa`) to guarantee 100% engineering accuracy of all floor plans and numbers.
- **Silent Application Rule (No Citations in Output):** Do **NOT** mention reference names, book titles, website names, or building code names inside the video or in the Arabic social media caption. Apply their exact measurements and engineering standards seamlessly in the floor plans and text only.

---

## Mandatory Architectural Openings Rule (Zero Sealed Boxes)
EVERY 2D architectural floor plan MUST include at least ONE **standard hinged door** (with a clear wall gap + 90-degree dashed swing arc) and ONE **architectural window** (double-line glazing symbol) in identical wall coordinates across both `❌` and `✅` plans. Never render a sealed room without entry/exit and natural light.
