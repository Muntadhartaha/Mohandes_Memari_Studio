#!/usr/bin/env python3
"""
Main Cloud Orchestrator for Mohandes Memari Studio (مهندس معماري _ architect).

Workflow:
  1. Connects to Google Sheets (Reels_Plan) and Google Drive (Ready_Reels)
     using GOOGLE_CREDENTIALS_JSON from environment variables (supports both
     Service Account JSON and OAuth2 Authorized User JSON).
  2. Finds the first row in `Plan` tab with status == "جديد"
     (or uses --ep-id and --topic for manual runs).
  3. Calls Gemini AI (ai_architect.py) to engineer the 3-slide blueprint + caption.
  4. Renders scene.html & cover.html (scene_engine.py).
  5. Synthesizes 18.0s 98 BPM audio track (build_audio.py).
  6. Renders 9:16 cover PNG & 18.0s 1080x1920 30fps MP4 via Headless Chrome + FFmpeg (render_reel.mjs).
  7. Uploads `<ep_id>.mp4` and `<ep_id>_cover.png` to `Ready_Reels` folder in Google Drive.
  8. Updates the row in `Reels_Plan` (`Plan` tab): status -> "جاهز للنشر", caption -> generated caption,
     and appends an audit record to `Logs` tab.
"""
import argparse
import datetime
import json
import os
import re
import subprocess
import sys
from pathlib import Path

from dotenv import load_dotenv
from google import genai
from google.genai import types
from google.auth.transport.requests import Request
from google.oauth2 import service_account
from google.oauth2.credentials import Credentials as OAuthCredentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "scripts"))

from ai_architect import generate_episode_blueprint
from build_audio import build_track
from scene_engine import generate_episode_html

SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive",
]

DEFAULT_SHEET_ID = "1NAw6HfpmyWnEiz8ScXxa_y18rreYRD47GOIRY4rp-lg"
DEFAULT_DRIVE_FOLDER_ID = "1zuYs-Z1c_7u5M_xhtG3nBGvLPnoVs7Qn"
YEMEN_TZ = datetime.timezone(datetime.timedelta(hours=3))


def load_google_credentials():
    """Load Google credentials from GOOGLE_CREDENTIALS_JSON env var or local token.json (OAuth2 or Service Account)."""
    raw = os.getenv("GOOGLE_CREDENTIALS_JSON", "").strip()
    if not raw:
        cred_file = os.getenv("GOOGLE_APPLICATION_CREDENTIALS", "").strip()
        if cred_file and Path(cred_file).exists():
            raw = Path(cred_file).read_text(encoding="utf-8").strip()
    if not raw:
        local_token = REPO_ROOT / "token.json"
        if local_token.exists():
            print(f"[AUTH] Loading local {local_token.name}...")
            raw = local_token.read_text(encoding="utf-8").strip()
    if not raw:
        raise RuntimeError(
            "Missing GOOGLE_CREDENTIALS_JSON environment variable (and no local token.json found). "
            "Paste the contents of token.json into GitHub Secret GOOGLE_CREDENTIALS_JSON."
        )

    info = json.loads(raw)
    cred_type = info.get("type", "")
    if cred_type == "service_account":
        print("[AUTH] Using Google Service Account credentials.")
        return service_account.Credentials.from_service_account_info(info, scopes=SCOPES)
    elif cred_type == "authorized_user" or "refresh_token" in info:
        print("[AUTH] Using Google OAuth2 Authorized User credentials (token.json).")
        # Ensure from_authorized_user_info works even if token.json omitted "type"
        if "type" not in info:
            info["type"] = "authorized_user"
        creds = OAuthCredentials.from_authorized_user_info(info, scopes=SCOPES)
        if (not creds.valid or creds.expired) and creds.refresh_token:
            print("[AUTH] Refreshing OAuth2 access token...")
            creds.refresh(Request())
        return creds
    else:
        raise ValueError(
            f"Unsupported Google credentials JSON type: '{cred_type}'. "
            "Expected OAuth2 token.json ('authorized_user' with 'refresh_token') or 'service_account'."
        )


def find_next_new_episode(sheets_svc, sheet_id: str):
    """Returns (row_number_1based, ep_id, topic) for the first row with status == 'جديد', or None."""
    res = sheets_svc.spreadsheets().values().get(
        spreadsheetId=sheet_id,
        range="Plan!A:D",
    ).execute()
    rows = res.get("values", [])
    for idx, row in enumerate(rows[1:], start=2):  # Skip header row
        ep_id = row[0].strip() if len(row) > 0 else ""
        topic = row[1].strip() if len(row) > 1 else ""
        status = row[2].strip() if len(row) > 2 else ""
        if ep_id and topic and status == "جديد":
            return idx, ep_id, topic
    return None


def auto_replenish_plan(sheets_svc, sheet_id: str, count: int = 15):
    """
    When no 'جديد' rows remain in Reels_Plan:
      1. Reads all existing ep_ids & topics to avoid duplicates and continue sequential numbering.
      2. Asks gemini-3.5-flash-lite for `count` fresh Arabic architectural/interior reel topics.
      3. Appends them to `Plan!A:D` with status 'جديد' and logs the replenishment in `Logs!A:D`.
    """
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError("Missing GEMINI_API_KEY environment variable for auto-replenishing Reels_Plan.")

    res = sheets_svc.spreadsheets().values().get(
        spreadsheetId=sheet_id,
        range="Plan!A:D",
    ).execute()
    rows = res.get("values", [])

    existing_topics = []
    existing_norm = set()
    max_num = 0
    for row in rows[1:]:
        ep = row[0].strip() if len(row) > 0 else ""
        tp = row[1].strip() if len(row) > 1 else ""
        if tp:
            existing_topics.append(tp)
            existing_norm.add(tp.lower())
        m = re.search(r"(\d+)$", ep)
        if m:
            max_num = max(max_num, int(m.group(1)))

    prev_list = "\n".join(f"- {t}" for t in existing_topics) if existing_topics else "(لا توجد عناوين سابقة)"
    prompt = f"""أنت مهندس معماري ومصمم داخلي خبير لقناة «مهندس معماري _ architect».
نحتاج إلى توليد {count} فكرة جديدة تماماً لحلقات ريلز معماري (مقارنات مخططات ثنائية الأبعاد ❌ مقابل ✅ لمشاكل توزيع الأثاث ومسارات الحركة والأبعاد الهندسية في المنازل والشقق).

العناوين السابقة الموجودة في الجدول (يُمنع تكرارها أو تكرار نفس الفكرة بصياغة مشابهة):
{prev_list}

المطلوب:
- أرجع JSON فقط بصيغة: {{"topics": ["عنوان 1", "عنوان 2", ...]}}
- أن يحتوي "topics" على {count} عنواناً عربياً مختصراً وجذاباً (2 إلى 6 كلمات لكل عنوان)، قابلة للرسم كمخطط معماري 2D واضح (مثل غرف، زوايا، مطابخ، حمامات، مكاتب منزلية، غرف نوم، حدائق، سلالم، مخازن، مجالس، إلخ).
- لا تذكر أسماء كتب أو أكواد بناء.
"""

    print(f"[PLAN] No 'جديد' rows found. Asking gemini-3.5-flash-lite for {count} fresh architectural topics...")
    client = genai.Client(api_key=api_key)
    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            temperature=0.7,
        ),
    )
    raw = response.text.strip()
    if raw.startswith("```"):
        raw = raw.split("\n", 1)[1].rsplit("```", 1)[0].strip()
    parsed = json.loads(raw)
    raw_topics = parsed.get("topics", []) if isinstance(parsed, dict) else parsed

    new_topics = []
    for t in raw_topics:
        t_clean = str(t).strip()
        if t_clean and t_clean.lower() not in existing_norm:
            existing_norm.add(t_clean.lower())
            new_topics.append(t_clean)
        if len(new_topics) >= count:
            break

    if not new_topics:
        raise RuntimeError("gemini-3.5-flash-lite returned no valid unique topics for auto-replenishment.")

    new_rows = []
    start_num = max_num + 1
    for i, tp in enumerate(new_topics):
        ep_num = start_num + i
        ep_id = f"ep_short_{ep_num:03d}"
        new_rows.append([ep_id, tp, "جديد", ""])

    sheets_svc.spreadsheets().values().append(
        spreadsheetId=sheet_id,
        range="Plan!A:D",
        valueInputOption="USER_ENTERED",
        insertDataOption="INSERT_ROWS",
        body={"values": new_rows},
    ).execute()

    first_id = new_rows[0][0]
    last_id = new_rows[-1][0]
    print(f"[PLAN] Auto-replenished {len(new_rows)} new episodes ({first_id} -> {last_id}) in Reels_Plan.")

    now_str = datetime.datetime.now(YEMEN_TZ).strftime("%Y-%m-%d %H:%M:%S +03:00")
    sheets_svc.spreadsheets().values().append(
        spreadsheetId=sheet_id,
        range="Logs!A:D",
        valueInputOption="USER_ENTERED",
        insertDataOption="INSERT_ROWS",
        body={"values": [[now_str, f"{first_id}..{last_id}", "تعبئة تلقائية", f"تم توليد وإضافة {len(new_rows)} فكرة ريلز معماري جديدة عبر gemini-3.5-flash-lite."]]},
    ).execute()


def upload_or_update_drive_file(drive_svc, folder_id: str, local_path: Path, drive_name: str, mime_type: str) -> str:
    """Uploads file to Drive folder (updates in-place if a file with the same name already exists)."""
    q = f"name = '{drive_name}' and '{folder_id}' in parents and trashed = false"
    existing = drive_svc.files().list(q=q, fields="files(id, name)").execute().get("files", [])
    media = MediaFileUpload(str(local_path), mimetype=mime_type, resumable=True)

    if existing:
        file_id = existing[0]["id"]
        updated = drive_svc.files().update(
            fileId=file_id,
            media_body=media,
            fields="id, webViewLink",
        ).execute()
        print(f"[DRIVE] Updated existing {drive_name} (ID: {updated['id']})")
        return updated["id"]
    else:
        metadata = {"name": drive_name, "parents": [folder_id]}
        created = drive_svc.files().create(
            body=metadata,
            media_body=media,
            fields="id, webViewLink",
        ).execute()
        print(f"[DRIVE] Uploaded {drive_name} (ID: {created['id']})")
        return created["id"]


def update_sheet_and_log(sheets_svc, sheet_id: str, row_num: int, ep_id: str, topic: str, caption: str, details: str):
    """Updates Plan row status -> 'جاهز للنشر' + caption, and appends a row to Logs."""
    if row_num:
        sheets_svc.spreadsheets().values().update(
            spreadsheetId=sheet_id,
            range=f"Plan!C{row_num}:D{row_num}",
            valueInputOption="USER_ENTERED",
            body={"values": [["جاهز للنشر", caption]]},
        ).execute()
        print(f"[SHEETS] Updated Plan row {row_num} ({ep_id}) -> جاهز للنشر")

    now_str = datetime.datetime.now(YEMEN_TZ).strftime("%Y-%m-%d %H:%M:%S +03:00")
    sheets_svc.spreadsheets().values().append(
        spreadsheetId=sheet_id,
        range="Logs!A:D",
        valueInputOption="USER_ENTERED",
        insertDataOption="INSERT_ROWS",
        body={"values": [[now_str, ep_id, "نجح", details]]},
    ).execute()
    print(f"[SHEETS] Appended audit log to Logs tab.")


def main():
    load_dotenv(REPO_ROOT / ".env")

    parser = argparse.ArgumentParser(description="Autonomous Cloud Architectural Reel Producer")
    parser.add_argument("--ep-id", help="Optional override episode ID (skips searching Plan for 'جديد')")
    parser.add_argument("--topic", help="Optional override architectural topic")
    parser.add_argument("--dry-run", action="store_true", help="Render locally without uploading or updating Sheets")
    args = parser.parse_args()

    sheet_id = os.getenv("REELS_PLAN_SHEET_ID", DEFAULT_SHEET_ID).strip() or DEFAULT_SHEET_ID
    folder_id = os.getenv("READY_REELS_FOLDER_ID", DEFAULT_DRIVE_FOLDER_ID).strip() or DEFAULT_DRIVE_FOLDER_ID

    sheets_svc = None
    drive_svc = None
    row_num = None

    if not args.dry_run:
        creds = load_google_credentials()
        sheets_svc = build("sheets", "v4", credentials=creds)
        drive_svc = build("drive", "v3", credentials=creds)

    if args.ep_id and args.topic:
        ep_id = args.ep_id.strip()
        topic = args.topic.strip()
        print(f"[PLAN] Manual override -> {ep_id}: {topic}")
    else:
        if args.dry_run:
            raise RuntimeError("In --dry-run mode, please pass --ep-id and --topic.")
        nxt = find_next_new_episode(sheets_svc, sheet_id)
        if not nxt:
            auto_replenish_plan(sheets_svc, sheet_id, count=15)
            nxt = find_next_new_episode(sheets_svc, sheet_id)
            if not nxt:
                raise RuntimeError("Auto-replenishment succeeded but no 'جديد' row was found in Reels_Plan.")
        row_num, ep_id, topic = nxt
        print(f"[PLAN] Selected row {row_num} -> {ep_id}: {topic}")

    ep_dir = REPO_ROOT / "episodes" / ep_id
    ep_dir.mkdir(parents=True, exist_ok=True)

    # 1. Generate AI architectural blueprint & caption
    blueprint = generate_episode_blueprint(ep_id, topic)
    (ep_dir / "blueprint.json").write_text(json.dumps(blueprint, ensure_ascii=False, indent=2), encoding="utf-8")
    caption = blueprint.get("caption", "").strip()
    (ep_dir / "caption.txt").write_text(caption, encoding="utf-8")

    # 2. Generate scene.html & cover.html
    generate_episode_html(blueprint, str(ep_dir))

    # 3. Synthesize 18.0s 98 BPM audio track
    audio_wav = ep_dir / "final_audio.wav"
    build_track(str(audio_wav))

    # 4. Render cover PNG + 18.0s 1080x1920 MP4 via Node + Headless Chrome CDP + FFmpeg
    render_cmd = ["node", str(REPO_ROOT / "scripts" / "render_reel.mjs"), "--dir", str(ep_dir), "--ep", ep_id]
    print(f"[RENDER] Running: {' '.join(render_cmd)}")
    subprocess.run(render_cmd, check=True, cwd=str(REPO_ROOT))

    cover_png = ep_dir / f"{ep_id}_cover.png"
    final_mp4 = ep_dir / f"{ep_id}_final.mp4"
    if not cover_png.exists() or not final_mp4.exists():
        raise RuntimeError(f"Expected output files missing: {cover_png}, {final_mp4}")

    print(f"[DONE] Local outputs ready: {final_mp4} ({final_mp4.stat().st_size} bytes), {cover_png} ({cover_png.stat().st_size} bytes)")

    if args.dry_run:
        print("[DRY-RUN] Skipping Drive upload and Sheets update.")
        return

    # 5. Upload to Google Drive (Ready_Reels) matching existing naming convention: <ep_id>.mp4 & <ep_id>_cover.png
    upload_or_update_drive_file(drive_svc, folder_id, final_mp4, f"{ep_id}.mp4", "video/mp4")
    upload_or_update_drive_file(drive_svc, folder_id, cover_png, f"{ep_id}_cover.png", "image/png")

    # 6. Update Reels_Plan (Plan + Logs)
    details = (
        f"تم إنتاج {ep_id} ({topic}) تلقائياً عبر GitHub Actions بمدة 18.0s (1080x1920, 30fps) "
        f"مع دمج الغلاف ورفع {ep_id}.mp4 و {ep_id}_cover.png إلى Ready_Reels وتحديث Plan."
    )
    update_sheet_and_log(sheets_svc, sheet_id, row_num, ep_id, topic, caption, details)
    print(f"[SUCCESS] Cloud production completed for {ep_id} ({topic})!")


if __name__ == "__main__":
    main()
