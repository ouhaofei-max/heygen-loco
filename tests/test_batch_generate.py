import sys
import json
import os
import tempfile
import requests
import pytest
from unittest.mock import patch

# make sure project root is importable
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from batch_generate import process_task, PRESET_MAP
from local_heygen import LocalHeyGenVideoGenerator


class DummyGenerator(LocalHeyGenVideoGenerator):
    def __init__(self, api_key: str, tmpdir: str):
        super().__init__(api_key)
        self.set_output_directory(tmpdir)


def test_avatar_flow_requests_mock(requests_mock, tmp_path):
    api_key = "fake"
    gen = DummyGenerator(api_key, str(tmp_path))

    # mock v2/video/generate for avatar
    requests_mock.post("https://api.heygen.com/v2/video/generate", json={"data": {"video_id": "vid-123"}}, status_code=200)
    # mock status endpoint
    requests_mock.get("https://api.heygen.com/v1/video_status.get", json={"status": "completed", "video_url": "https://example.com/video.mp4"}, status_code=200)

    task = {"preset": "dongshuo", "text": "hello", "lang": "zh", "chapter": 1, "title": "t"}

    res = process_task(gen, task, download=False, timeout_seconds=10, max_retries=0, backoff_factor=0)
    assert res["success"] is True
    assert "video_url" in res and res["video_url"].startswith("https://")


def test_avatar_flow_download_mock(requests_mock, tmp_path):
    api_key = "fake"
    gen = DummyGenerator(api_key, str(tmp_path))

    # mock v2/video/generate for avatar
    requests_mock.post("https://api.heygen.com/v2/video/generate", json={"data": {"video_id": "vid-123"}}, status_code=200)
    # mock status endpoint
    requests_mock.get("https://api.heygen.com/v1/video_status.get", json={"status": "completed", "video_url": "https://example.com/video.mp4"}, status_code=200)

    task = {"preset": "dongshuo", "text": "hello", "lang": "zh", "chapter": 1, "title": "t"}

    with patch.object(gen, '_download_video') as mock_download:
        res = process_task(gen, task, download=True, timeout_seconds=10, max_retries=0, backoff_factor=0)
        assert res["success"] is True
        assert "filename" in res and res["filename"] is not None
        mock_download.assert_called_once()

def test_template_flow_requests_mock(requests_mock, tmp_path):
    api_key = "fake"
    gen = DummyGenerator(api_key, str(tmp_path))

    # mock template detail and generate
    template_id = gen.default_template_id
    requests_mock.get(f"https://api.heygen.com/v2/template/{template_id}", json={"data": {"variables": {}}}, status_code=200)
    requests_mock.post(f"https://api.heygen.com/v2/template/{template_id}/generate", json={"data": {"video_id": "vid-456"}}, status_code=200)
    # mock status endpoint
    requests_mock.get("https://api.heygen.com/v1/video_status.get", json={"status": "completed", "video_url": "https://example.com/video2.mp4"}, status_code=200)

    task = {"text": "hello template", "lang": "en", "chapter": 2, "title": "t2"}

    res = process_task(gen, task, download=False, timeout_seconds=10, max_retries=0, backoff_factor=0)
    assert res["success"] is True
    assert res.get("video_url") is not None
