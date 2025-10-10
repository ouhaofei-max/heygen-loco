#!/usr/bin/env python3
"""
Scan a chapter directory for mp4 files and inject them into .heygen_gui_status.json as recent_downloads.
Usage:
  python3 scripts/inject_status.py --dir videos/zh/chapter_1
"""
import argparse
import json
import os
import time
from pathlib import Path

parser = argparse.ArgumentParser()
parser.add_argument('--dir', required=True)
parser.add_argument('--status-file', default='.heygen_gui_status.json')
args = parser.parse_args()

chapter = Path(args.dir)
if not chapter.exists():
    print('Directory not found:', chapter)
    raise SystemExit(1)

status_path = Path(args.status_file)
existing = {}
if status_path.exists():
    try:
        existing = json.loads(status_path.read_text(encoding='utf-8'))
    except Exception:
        existing = {}

recs = existing.get('recent_downloads') or []

for f in sorted(chapter.glob('*.mp4')):
    rec = {
        'video_id': None,
        'video_url': None,
        'local_path': str(f),
        'size_bytes': f.stat().st_size,
        'timestamp': int(time.time())
    }
    recs.append(rec)

existing['recent_downloads'] = recs[-50:]
existing['_updated_at'] = int(time.time())
status_path.write_text(json.dumps(existing, ensure_ascii=False, indent=2), encoding='utf-8')
print('Injected', len(recs), 'records into', status_path)
