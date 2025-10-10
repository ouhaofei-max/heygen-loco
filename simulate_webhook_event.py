"""Simulate a HeyGen webhook event locally without running the FastAPI app.

This script inserts an event into the DB and runs the download logic directly.
"""
import webhook_store
from local_heygen import LocalHeyGenVideoGenerator
import os


def main():
    webhook_store.init_db()
    api_key = os.getenv("HEYGEN_API_KEY") or ""
    gen = LocalHeyGenVideoGenerator(api_key=api_key)
    gen.set_output_directory("videos")

    # sample public small video for testing; can be overridden with SAMPLE_VIDEO_URL env var
    sample_video_url = os.getenv("SAMPLE_VIDEO_URL") or "http://localhost:8001/sample.bin"
    event_data = {
        "video_id": "test123",
        "url": sample_video_url,
        "callback_id": "cb_test"
    }

    event_id = webhook_store.insert_event("avatar_video.success", event_data)
    print("Inserted event id:", event_id)

    # Use generator's filename formatter to follow existing directory layout
    # provide lang and chapter via event_data if present
    lang = event_data.get('lang', 'zh')
    chapter = int(event_data.get('chapter', 1))
    filename = gen._format_filename(lang=lang, chapter=chapter)
    try:
        gen._download_video(sample_video_url, filename)
        webhook_store.update_event_status(event_id, "completed", video_url=sample_video_url)
        print("Download completed, file:", filename)
    except Exception as e:
        webhook_store.update_event_status(event_id, f"failed: {e}")
        print("Download failed:", e)


if __name__ == "__main__":
    main()
