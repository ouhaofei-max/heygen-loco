import requests
import os
from pathlib import Path

# 使用你之前贴的其中一个视频 URL（注意它们有有效期）
video_url = "https://files2.heygen.ai/aws_pacific/avatar_tmp/841738eeb6f245b599b4f11be21457bc/a4031bc5fd5d4f8dbcfd85cda3b2e2f2.mp4?Expires=1760601037&Signature=mX96aH5EkWi9TSllRlvRlluCzSvaarGwn~l8xZEFx~0G0RH6ipKnToV-BaWQQBTrav8lJLo-~I9PYa4K~Pe4MdztROdk33EFUEPYJq8c2jQRWxEgsOPZV9jSl5TnWuYDx17AXPYnxbKdk3a6~hdk2hgb2pq9x6ybeC30o0R~B6llBPdGkM-qJGFlS4UQq4MIr0YKXD19-31L6VqmrdZxhjBvtmDbyRQGF8-~8v~vJDoNqFeTxLcRL1QV56OSawycJ4DDTXgvxxV9iKNbnb8J66WP2IanIqG5QTTblL3TrZdP608mD9Ia1-SfF89qno8BDnDS9kkcnJ8mSeDvCcSTJg__&Key-Pair-Id=K38HBHX5LX3X2H"

out1 = Path('/tmp/heygen_test.mp4')
out2_dir = Path('videos/webhook')
out2_dir.mkdir(parents=True, exist_ok=True)
out2 = out2_dir / 'downloaded_test.mp4'

print('Downloading to', out1)
resp = requests.get(video_url, stream=True, timeout=60)
resp.raise_for_status()
with open(out1, 'wb') as f:
    for ch in resp.iter_content(8192):
        if ch:
            f.write(ch)
print('Saved to', out1, out1.stat().st_size)

print('Now copying to', out2)
with open(out1, 'rb') as fr, open(out2, 'wb') as fw:
    fw.write(fr.read())
print('Saved to', out2, out2.stat().st_size)
