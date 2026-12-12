---
name: arch-reels-factory
description: >-
  Autonomous production pipeline for Architectural Reels (مهندس معماري _ architect).
  Use when asked to produce an architectural reel episode ({ep_id}) for a given
  architectural or interior design topic ({topic}), including the 18-second 9:16 vertical
  video, 9:16 cover image, Neufert-standard 2D floor plan audit, and Arabic social media caption.
---

# Skill: Architectural Reels Factory (مهندس معماري _ architect)

Whenever asked to produce an episode (`{ep_id}`) for a given architectural topic (`{topic}`), act as a **Senior Architect & Interior Designer**, read `STUDIO_CONSTITUTION.md` and `REFERENCES_AND_CODES.md`, and autonomously engineer, audit, render, and write the caption for TWO deliverables in ONE run:
1. **18-second Vertical Reel:** `episodes/{ep_id}/{ep_id}_final.mp4` (1080x1920, 30fps, H.264 `-preset veryfast`, `-crf 20`).
2. **9:16 Vertical Reel Cover:** `episodes/{ep_id}/{ep_id}_cover.png` (1080x1920, crisp PNG, 1:1 grid-safe centered layout inside y: 420px–1500px).

## 1. Autonomous Engineering & Zero-Error Audit (CRITICAL)
- Invent 3 high-impact, real-world architectural/interior layout mistakes and their exact ergonomic solutions for `{topic}`.
- **MANDATORY STANDARDS & REFERENCES COMPLIANCE (`REFERENCES_AND_CODES.md`):**
  - Rely **exclusively** on the dimensions, circulation paths, clearances, and design standards in `REFERENCES_AND_CODES.md` (especially: **Saudi Building Code SBC 201/1101**, **Neufert Architects' Data**, **Time-Saver Standards for Interior Design**, **Human Dimension & Interior Space**, **ADA Standards**, **Dimensions.com**, and **First In Architecture**) when drawing the `❌` and `✅` floor plans and writing all metric dimensions.
  - Before rendering, whenever any measurement or code requirement needs verification, check the open links in `REFERENCES_AND_CODES.md` (`dimensions.com`, `firstinarchitecture.co.uk`, `codes.iccsafe.org`, `sbc.gov.sa`) to guarantee 100% accuracy.
  - **Silent Application:** Never mention reference names, book titles, or code names inside the video slides or the caption — apply their standards and exact numbers only.
- **MANDATORY ARCHITECTURAL OPENINGS RULE (ZERO SEALED BOXES):** Every single 2D floor plan (all 3 slides + cover) MUST include at least ONE standard hinged door (`85 cm`, clean wall gap + 90° dashed swing arc — NO sliding/pocket doors) and ONE architectural window (double-line glazing) in **IDENTICAL wall coordinates** across both Top (`❌`) and Bottom (`✅`) plans.
- **Self-Audit Before Render:** Landscape floor plans (never stretched vertically), zero furniture overlaps, zero door-swing collisions, top-down human figures, and crisp metric dimensions (`cm`) in `#F2C14E`.

## 2. Brand Assets & Local Fonts
- Background: `Assets/brand/grid_bg.jpg` + dark studio vignette (`#0D1017`). Avoid heavy per-frame blur filters.
- Fonts (`@font-face`): Headlines `Assets/fonts/Jomhuria-Regular.ttf` (`'Jomhuria'`, ~1.35x) | Specs/Footer `Assets/fonts/IBMPlexSansArabic-Bold.ttf` (700) & `Medium.ttf` (500).
- Portrait: `Assets/brand/avatar.jpg`.
- Social Handles: Gold Facebook icon `مهندس معماري _ architect` | Gold Instagram icon `montdr_77`.

## 3. Video Structure, Audio & Choreography (Strictly 18.0s)
- **Pacing:** Slide 1 (`0–5s`), Slide 2 (`5–10s`), Slide 3 (`10–15s`), Branded Outro (`15–18s`).
- **Audio:** Modern Luxury Minimalist Groove at **98 BPM** (muted felt piano/soft pluck + deep minimal kick + subtle finger-snap, NO voiceover, NO noisy EDM, normalized `-1.5 dBTP`, fade-out `17.2s–18.0s`). Soft airy whoosh at `5s, 10s, 15s` + light wooden/glass tap clicks on piece drops.
- **Persistent Top Title (`0–15s`, Typewriter `0–1.8s`):** Bold Arabic title in `Jomhuria` inside dark translucent badge, highlighting the main room/subject in `#F2C14E`.
- **Persistent Footer (`0–15s`):** Compact dark bar with circular `avatar.jpg` (`1.5px solid #F2C14E`) + both gold social handles.
- **Per-Slide Choreography (Dark Luxury SVG: `#FFFFFF` walls, `#12161F` cards, thin gold border):**
  - `0.0s–1.0s`: Top `❌` plan (pulsing red problem zone + red leader arrow & callout) while Bottom `✅` plan starts **COMPLETELY EMPTY** (walls + identical door & window only).
  - `1.0s–3.5s`: Animate furniture into Bottom `✅` plan piece-by-piece (ease-out slide/scale + tap SFX). Immediately after each piece lands, draw its exact gold metric dimension (`cm`).
  - `3.2s–5.0s`: Animate emerald/gold solution leader arrow & badge (`الحل: ...`), ergonomic/light flow, top-down human figure, and `✅` glow. Zero text/furniture overlap.
- **Outro (`15–18s`):** Hide persistent title/footer. Show `grid_bg.jpg` + gold corner brackets + circular `avatar.jpg` (~260px, gold ring) + CTA in `Jomhuria`: `احفظ الفيديو قد تحتاجه لاحقاً` with clean gold SVG Bookmark icon (NO 📌 emoji) + Social Accounts Card.

## 4. Cover (`{ep_id}_cover.png`)
- Same local fonts & `grid_bg.jpg` + gold corner brackets. All key elements inside `y: 420px–1500px`:
  - Top Pill (`#1B1F26`, gold border): `لبيت مريح • {short_topic}`
  - Headline (`Jomhuria`): Line 1 `#FFFFFF` (`أخطاء تصميم`) | Line 2 `#F2C14E` (`{topic} والحل الهندسي`)
  - Center Hero: High-contrast 2D SVG Top (`❌`) vs Bottom (`✅`) comparison from Slide 1 with dimension ticks.
  - Bottom Safe-Zone Brand Bar: `avatar.jpg` + both gold social handles.

## 5. Arabic Social Media Caption Format
Write a concise Arabic caption following this exact structure:
- Catchy 1-line hook with 2 relevant emojis.
- "3 قواعد معمارية بسيطة..." followed by 3 bullet points starting with `🔹` summarizing the 3 slides.
- Engagement CTA: `احفظ الفيديو قد تحتاجه لاحقاً، واكتب لي في التعليقات: أي خطأ تقع فيه حالياً (1، 2، أم 3)؟ 👇`
- 6 relevant Arabic hashtags starting with `#مهندس_معماري #لبيت_مريح`.
- **No Reference/Code Names:** Do NOT mention any book, website, or building code names in the caption (only reflect their accurate measurements and engineering rules).
