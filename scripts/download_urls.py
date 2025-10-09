#!/usr/bin/env python3
"""
下载给定的 URL 列表到本地目录，使用与项目相同的原子写入（.part -> rename）并记录简单日志。
用法示例：
    python3 scripts/download_urls.py --out-base videos/zh --chapter 1 <url1> <url2>

如果没有指定 chapter，会把文件放到 <out-base>/manual_downloads/ 中。
"""
import argparse
import os
import requests
import time
from urllib.parse import urlparse, unquote


def atomic_download(url, dest_path, timeout=60):
    os.makedirs(os.path.dirname(dest_path), exist_ok=True)
    tmp = dest_path + '.part'
    with requests.get(url, stream=True, timeout=timeout) as r:
        r.raise_for_status()
        with open(tmp, 'wb') as fh:
            for chunk in r.iter_content(chunk_size=8192):
                if not chunk:
                    continue
                fh.write(chunk)
                fh.flush()
                try:
                    os.fsync(fh.fileno())
                except Exception:
                    pass
    os.replace(tmp, dest_path)


def filename_from_url(url):
    p = urlparse(url)
    name = os.path.basename(p.path)
    name = unquote(name)
    if not name:
        # fallback to timestamped name
        name = f"download-{int(time.time())}.mp4"
    return name


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out-base', default='videos/zh', help='输出基础目录（默认 videos/zh）')
    parser.add_argument('--chapter', type=int, default=None, help='章节号，如果指定，会放在 chapter_{n} 子目录')
    parser.add_argument('urls', nargs='+')
    args = parser.parse_args()

    for i, url in enumerate(args.urls, start=1):
        try:
            name = filename_from_url(url)
            if args.chapter:
                dest_dir = os.path.join(args.out_base, f"chapter_{args.chapter}")
            else:
                dest_dir = os.path.join(args.out_base, 'manual_downloads')
            os.makedirs(dest_dir, exist_ok=True)
            dest_path = os.path.join(dest_dir, name)
            print(f"Downloading {url} -> {dest_path}")
            atomic_download(url, dest_path)
            size = os.path.getsize(dest_path)
            print(f"Saved {dest_path} ({size} bytes)")
        except Exception as e:
            print(f"Failed to download {url}: {e}")

if __name__ == '__main__':
    main()
