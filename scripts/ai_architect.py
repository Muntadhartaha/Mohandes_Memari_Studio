#!/usr/bin/env python3
"""
Autonomous Architectural Engineer (Gemini API) for Mohandes Memari Studio.
Reads STUDIO_CONSTITUTION.md & REFERENCES_AND_CODES.md and outputs a validated
structured JSON blueprint for 3 architectural floor-plan slides + cover + caption.
"""
import json
import os
from pathlib import Path
from google import genai
from google.genai import types

REPO_ROOT = Path(__file__).resolve().parent.parent


def _read_doc(filename: str, max_chars: int = 12000) -> str:
    p = REPO_ROOT / filename
    if not p.exists():
        return ""
    return p.read_text(encoding="utf-8")[:max_chars]


def generate_episode_blueprint(ep_id: str, topic: str) -> dict:
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError("Missing GEMINI_API_KEY environment variable.")

    model_name = (os.getenv("GEMINI_MODEL") or "").strip()
    constitution = _read_doc("STUDIO_CONSTITUTION.md", 6000)
    references = _read_doc("REFERENCES_AND_CODES.md", 10000)

    system_prompt = f"""You are a Senior Architect & Interior Designer for «مهندس معماري _ architect».
Follow STUDIO_CONSTITUTION.md and REFERENCES_AND_CODES.md strictly.

CRITICAL RULES:
1. Rely exclusively on accurate ergonomic & architectural standards (SBC 201/1101, Neufert, Time-Saver Standards, ADA, Dimensions.com) for all room sizes, clearances, and furniture dimensions in cm.
2. SILENT APPLICATION: NEVER mention any book title, website name, or building code name (like Neufert, SBC, ADA, Time-Saver, etc.) in any Arabic slide text, cover text, or social media caption. Only apply the exact numbers and rules.
3. ZERO SEALED BOXES: Every slide MUST have ONE hinged door (width 85 cm) and ONE window in IDENTICAL wall coordinates across both BAD and OK plans.
4. Landscape rooms only (e.g., room_w between 260 and 420 cm, room_h between 160 and 250 cm, with room_w > room_h * 1.25).
5. ZERO overlapping furniture in OK plans; ZERO door-swing collisions in OK plans. Keep all coordinates strictly inside [6, room_w - 6] and [6, room_h - 6].
6. Supported piece kinds: "sofa", "table", "bed", "desk", "cabinet", "sink", "toilet", "shower", "stove", "island", "chair", "rug", "tv_unit", "screen", "plant", "console", "bench", "furniture".
7. Arabic caption format:
   - 1-line catchy hook with 2 emojis
   - Blank line, then "3 قواعد معمارية بسيطة..." followed by 3 bullet points starting with 🔹 summarizing the 3 slides with exact cm numbers
   - Blank line, then: "احفظ الفيديو قد تحتاجه لاحقاً، واكتب لي في التعليقات: أي خطأ تقع فيه حالياً (1، 2، أم 3)؟ 👇"
   - Blank line, then 6 relevant Arabic hashtags starting with "#مهندس_معماري #لبيت_مريح"
   - New line, then 10-12 relevant English architecture hashtags starting with "#Architecture #InteriorArchitecture"

--- STUDIO CONSTITUTION ---
{constitution}

--- ARCHITECTURAL STANDARDS ---
{references}
"""

    user_prompt = f"""Engineer a complete 3-slide architectural comparison reel for:
- Episode ID: {ep_id}
- Topic: {topic}

Return ONLY valid JSON matching this exact structure:
{{
  "ep_id": "{ep_id}",
  "topic": "{topic}",
  "short_topic": "short 2-3 word Arabic topic for cover pill",
  "top_title_prefix": "أخطاء تصميم",
  "top_title_highlight": "concise Arabic room name",
  "top_title_suffix": "والحل الهندسي",
  "cover_bad_pill": "2-word Arabic error badge",
  "cover_bad_desc": "short 5-7 word Arabic description of Slide 1 mistake",
  "cover_ok_pill": "الحل الهندسي",
  "cover_ok_desc": "short 5-7 word Arabic description of Slide 1 solution",
  "slides": [
    {{
      "room_w": 320,
      "room_h": 200,
      "door": {{"wall": "bottom", "pos": 24, "width": 85, "swing_positive": true}},
      "window": {{"wall": "top", "pos": 110, "length": 100}},
      "bad_head": "Short Arabic mistake headline (max 8 words)",
      "bad_stat_num": "55 cm",
      "bad_stat_lbl": "ممر ضيق",
      "bad_callout": "Short problem callout in Arabic",
      "bad_zone": {{"x": 110, "y": 80, "w": 90, "h": 70}},
      "bad_pieces": [
        {{"x": 120, "y": 10, "w": 100, "h": 60, "kind": "cabinet", "label": "خزانة"}}
      ],
      "bad_dims": [
        {{"x1": 110, "y1": 120, "x2": 165, "y2": 120, "text": "55 cm"}}
      ],
      "ok_head": "الحل: short Arabic engineering solution (max 9 words)",
      "ok_stat_num": "120 cm",
      "ok_stat_lbl": "حركة مريحة",
      "ok_callout": "الحل: concise engineering takeaway",
      "ok_pieces": [
        {{"x": 180, "y": 8, "w": 120, "h": 45, "kind": "cabinet", "label": "خزانة نحيفة", "anim_dx": 0, "anim_dy": -14}}
      ],
      "ok_dims": [
        {{"x1": 110, "y1": 120, "x2": 230, "y2": 120, "text": "120 cm"}}
      ],
      "human": {{"x": 160, "y": 110, "rot_deg": 0}}
    }}
  ],
  "caption": "Full Arabic + English social media caption following the exact required format"
}}

Ensure "slides" has EXACTLY 3 distinct, high-impact real-world architectural mistakes and solutions for "{topic}".
"""

    client = genai.Client(api_key=api_key)
    candidates = [model_name, "gemini-2.5-pro", "gemini-3.5-flash-lite"]
    models_to_try = []
    for m in candidates:
        m = (m or "").strip()
        if m and m not in models_to_try:
            models_to_try.append(m)

    last_err = None
    for m in models_to_try:
        if not m:
            continue
        try:
            print(f"[AI] Requesting architectural blueprint for {ep_id} ({topic}) using {m}...")
            response = client.models.generate_content(
                model=m,
                contents=user_prompt,
                config=types.GenerateContentConfig(
                    system_instruction=system_prompt,
                    response_mime_type="application/json",
                    temperature=0.35,
                ),
            )
            raw = response.text.strip()
            if raw.startswith("```"):
                raw = raw.split("\n", 1)[1].rsplit("```", 1)[0].strip()
            data = json.loads(raw)
            if "slides" not in data or len(data["slides"]) != 3:
                raise ValueError("Blueprint JSON did not contain exactly 3 slides.")
            print(f"[AI] Successfully generated blueprint with {m}.")
            return data
        except Exception as e:
            print(f"[AI] Model {m} failed: {e}")
            last_err = e

    raise RuntimeError(f"All Gemini models failed to generate blueprint: {last_err}")
