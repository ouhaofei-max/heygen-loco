# Quick integration test for seq reservation and queue monitor
import os
import json
from pathlib import Path
from local_heygen import LocalHeyGenVideoGenerator
import download_queue
import time

# ensure scripts dir exists
BASE = Path.cwd()
status_path = BASE / '.heygen_gui_status.json'
# remove status for clean slate
try:
    if status_path.exists():
        status_path.unlink()
except Exception:
    pass

# create generator
api = os.environ.get('HEYGEN_API_KEY', '')
g = LocalHeyGenVideoGenerator(api)
# ensure output dir
out = Path(g.output_base_dir)
out.mkdir(parents=True, exist_ok=True)

# reserve 3 seq for the same chapter using DB API
lang = 'zh'
chapter = 1
reserved = []
for i in range(3):
    seq = download_queue.reserve_seq(lang, chapter)
    reserved.append(seq)

print('reserved (db):', reserved)
print('allocated seqs (db):', download_queue.get_allocated_seqs())

# enqueue some fake download tasks
for seq in reserved:
    fake_url = f"https://example.com/video_{seq}.mp4"
    local_path = str(Path(g.output_base_dir) / 'zh' / f'chapter_{chapter}' / f'ai-cn-{chapter}-v{seq:03d}.mp4')
    qid = download_queue.enqueue(video_url=fake_url, local_path=local_path, video_id=f"vid-{seq}")
    print('enqueued', qid, local_path)

# list tasks
print('queue tasks:')
for t in download_queue.list_tasks(20):
    print(t)

# try instantiating GUI and opening queue monitor (no mainloop)
import gui_heygen
root = gui_heygen.tk.Tk()
app = gui_heygen.HeyGenGUI(root)
app.open_queue_monitor()
app._refresh_queue_view()
app._refresh_recent_downloads()
print('GUI queue monitor opened (headless) and refreshed')
# Now test cancelling one of the queued tasks via GUI helper which should unreserve seq
ids = [t['id'] for t in download_queue.list_tasks(100) if t['local_path'].endswith('v004.mp4')]
if ids:
    tid = ids[0]
    print('cancelling', tid)
    app._queue_tree.selection_set(app._queue_tree.get_children()[0])
    app._on_queue_cancel()
    # read DB to ensure seq removed
    try:
        alloc = download_queue.get_allocated_seqs()
    except Exception:
        alloc = {}
    print('allocated after cancel (db):', alloc)

root.destroy()
