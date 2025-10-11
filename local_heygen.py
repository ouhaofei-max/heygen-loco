import requests
import os
import time
import argparse
import json
from typing import Optional, List, Dict, Any
from dotenv import load_dotenv

# Load environment variables from .env.heygen file
load_dotenv('.env.heygen')


class HeyGenStageError(RuntimeError):
    """封装带阶段信息的异常，便于上层展示更精确的错误上下文。"""

    def __init__(self, stage: str, message: str,
                 status_code: Optional[int] = None,
                 response_snippet: Optional[str] = None,
                 payload_snippet: Optional[str] = None):
        self.stage = stage
        self.base_message = message
        self.status_code = status_code
        self.response_snippet = response_snippet
        self.payload_snippet = payload_snippet

        parts = [f"阶段: {stage}", message]
        if status_code is not None:
            parts.append(f"HTTP {status_code}")
        if response_snippet:
            parts.append(f"响应片段: {response_snippet}")
        if payload_snippet:
            parts.append(f"Payload: {payload_snippet}")
        super().__init__(' | '.join(parts))

    def as_dict(self) -> Dict[str, Any]:
        return {
            "stage": self.stage,
            "message": self.base_message,
            "status_code": self.status_code,
            "response_snippet": self.response_snippet,
            "payload_snippet": self.payload_snippet,
        }

class LocalHeyGenVideoGenerator:
    def get_user_info(self) -> dict:
        """查询HeyGen账号用户信息，返回字典。"""
        url = "https://api.heygen.com/v1/user/me"
        api_key = self.api_key or os.getenv('HEYGEN_API_KEY', '')
        headers = {
            "accept": "application/json",
            "x-api-key": api_key
        }
        if not api_key or api_key.strip() in ('', '<your-api-key>'):
            return {"error": "API Key 未配置或无效，请在设置中填写有效的 HEYGEN_API_KEY。"}
        try:
            resp = self._session.get(url, headers=headers, timeout=10)
            try:
                data = resp.json()
            except Exception:
                data = None
            if resp.status_code != 200:
                return {"error": f"HTTP {resp.status_code}", "response": data or resp.text}
            if not data:
                return {"error": "返回内容为空或非JSON", "response": resp.text}
            return data
        except Exception as e:
            return {"error": f"请求异常: {e}"}
    def get_remaining_quota(self) -> dict:
        """查询HeyGen账号剩余配额，返回字典。"""
        url = "https://api.heygen.com/v2/user/remaining_quota"
        api_key = self.api_key or os.getenv('HEYGEN_API_KEY', '')
        headers = {
            "accept": "application/json",
            "x-api-key": api_key
        }
        if not api_key or api_key.strip() in ('', '<your-api-key>'):
            return {"error": "API Key 未配置或无效，请在设置中填写有效的 HEYGEN_API_KEY。"}
        try:
            resp = self._session.get(url, headers=headers, timeout=10)
            try:
                data = resp.json()
            except Exception:
                data = None
            if resp.status_code != 200:
                return {"error": f"HTTP {resp.status_code}", "response": data or resp.text}
            if not data:
                return {"error": "返回内容为空或非JSON", "response": resp.text}
            return data
        except Exception as e:
            return {"error": f"请求异常: {e}"}
    def __init__(self, api_key: str,
                 retry_total: Optional[int] = None,
                 retry_backoff: Optional[float] = None,
                 retry_status_forcelist: Optional[List[int]] = None):
        """
        api_key: HeyGen API key
        retry_*: optional retry configuration. If None, values are read from environment variables:
          HEYGEN_REQUEST_RETRY_TOTAL (int), HEYGEN_REQUEST_RETRY_BACKOFF (float),
          HEYGEN_REQUEST_RETRY_STATUS (comma-separated ints)
        Constructor params override environment variables.
        """
        self.api_key = api_key
        self.video_count = 0
        self.default_template_id = "f5816b4a65764e068f0ada4f7b15162e"
        self.output_base_dir = "videos"
        # create a requests Session with retry/backoff to improve resiliency
        try:
            from requests.adapters import HTTPAdapter
            from urllib3.util.retry import Retry
            # determine retry params (constructor args override env vars)
            import os
            try:
                env_total = int(os.getenv('HEYGEN_REQUEST_RETRY_TOTAL')) if os.getenv('HEYGEN_REQUEST_RETRY_TOTAL') else None
            except Exception:
                env_total = None
            try:
                env_backoff = float(os.getenv('HEYGEN_REQUEST_RETRY_BACKOFF')) if os.getenv('HEYGEN_REQUEST_RETRY_BACKOFF') else None
            except Exception:
                env_backoff = None
            try:
                env_status = os.getenv('HEYGEN_REQUEST_RETRY_STATUS')
                env_status_list = [int(x.strip()) for x in env_status.split(',')] if env_status else None
            except Exception:
                env_status_list = None

            total = retry_total if retry_total is not None else (env_total if env_total is not None else 3)
            backoff = retry_backoff if retry_backoff is not None else (env_backoff if env_backoff is not None else 0.5)
            status_forcelist = retry_status_forcelist if retry_status_forcelist is not None else (env_status_list if env_status_list is not None else [429, 500, 502, 503, 504])

            self._session = requests.Session()
            retries = Retry(total=total, backoff_factor=backoff, status_forcelist=tuple(status_forcelist), allowed_methods=frozenset(['GET','POST']))
            adapter = HTTPAdapter(max_retries=retries)
            self._session.mount('https://', adapter)
            self._session.mount('http://', adapter)
        except Exception:
            # fallback to using top-level requests if session setup fails
            self._session = requests

    @staticmethod
    def _shorten_text(text: Optional[str], max_length: int = 300) -> Optional[str]:
        if text is None:
            return None
        value = str(text)
        if len(value) > max_length:
            return value[:max_length] + "..."
        return value

    @staticmethod
    def _safe_json_snippet(data: Any, max_length: int = 300) -> Optional[str]:
        if data is None:
            return None
        try:
            text = json.dumps(data, ensure_ascii=False)
        except Exception:
            text = str(data)
        return LocalHeyGenVideoGenerator._shorten_text(text, max_length)

    def _payload_summary(self, payload: Optional[Dict[str, Any]]) -> Optional[str]:
        if not payload:
            return None
        return self._safe_json_snippet(payload, 300)

    def _response_snippet(self, response: Optional[requests.Response]) -> Optional[str]:
        if response is None:
            return None
        try:
            content_type = response.headers.get('content-type', '')
        except Exception:
            content_type = ''
        if isinstance(content_type, str) and 'application/json' in content_type.lower():
            try:
                data = response.json()
            except Exception:
                data = response.text
            return self._safe_json_snippet(data, 400)
        try:
            text = response.text
        except Exception:
            text = None
        return self._shorten_text(text, 400)

    @staticmethod
    def _headers_snippet(headers: Optional[Dict[str, Any]], max_items: int = 12) -> Optional[str]:
        if not headers:
            return None
        try:
            items = list(headers.items())
        except Exception:
            return None
        snippet = '; '.join(f"{k}: {v}" for k, v in items[:max_items])
        return LocalHeyGenVideoGenerator._shorten_text(snippet, 400)

    def set_output_directory(self, base_dir: str) -> None:
        """设置输出基础目录"""
        self.output_base_dir = base_dir

    def list_downloaded_videos(self) -> dict:
        """列出已下载的视频，按语言和章节整理"""
        import os
        import glob

        if not os.path.exists(self.output_base_dir):
            return {}

        videos_by_lang = {}

        # 遍历所有语言文件夹
        for lang_dir in os.listdir(self.output_base_dir):
            lang_path = os.path.join(self.output_base_dir, lang_dir)
            if not os.path.isdir(lang_path):
                continue

            videos_by_lang[lang_dir] = {}

            # 遍历章节文件夹
            for chapter_dir in os.listdir(lang_path):
                chapter_path = os.path.join(lang_path, chapter_dir)
                if not os.path.isdir(chapter_path) or not chapter_dir.startswith("chapter_"):
                    continue

                chapter_num = chapter_dir.replace("chapter_", "")
                videos_by_lang[lang_dir][chapter_num] = []

                # 查找该章节的所有视频文件
                video_pattern = os.path.join(chapter_path, "*.mp4")
                for video_file in glob.glob(video_pattern):
                    filename = os.path.basename(video_file)
                    file_size = os.path.getsize(video_file)
                    videos_by_lang[lang_dir][chapter_num].append({
                        "filename": filename,
                        "path": video_file,
                        "size_mb": round(file_size / (1024 * 1024), 2)
                    })

        return videos_by_lang

    def _format_filename(self, lang: str, chapter: int, seq_num: int = None) -> str:
        """格式化文件名并返回完整路径：{base_dir}/{lang}/chapter_{chapter}/ai-{lang}-{chapter}-v{num}.mp4

        新增参数（保持向后兼容）：
        - ensure_unique_in_dir (布尔): 如果为 True，会在目标章节目录中扫描现有同名前缀文件并挑选下一个可用序号，避免覆盖并生成可预测的 vNNN 名称。
        """
        # If caller provided an explicit sequence number, use it (deterministic naming)
        video_num = None
        if seq_num is not None:
            try:
                video_num = f"{int(seq_num):03d}"
            except Exception:
                video_num = None

        # by default increment session counter when no explicit seq_num provided
        if video_num is None:
            self.video_count += 1
            video_num = f"{self.video_count:03d}"
        # Note: callers can pass `ensure_unique_in_dir=True` by calling with keyword arg via direct call in code.

        # 语言代码映射
        lang_map = {
            "zh": "cn",
            "en": "en",
            "ja": "jp",
            "ko": "ko"
        }
        lang_code = lang_map.get(lang, lang)  # 如果没有映射，使用原语言代码

        # 创建文件夹结构
        import os, re
        dir_path = os.path.join(self.output_base_dir, lang, f"chapter_{chapter}")
        os.makedirs(dir_path, exist_ok=True)

        # If caller set attribute _ensure_unique_next (legacy) and no explicit seq provided,
        # compute next free index in this dir
        try:
            ensure_unique = getattr(self, '_ensure_unique_next', False)
        except Exception:
            ensure_unique = False

        if ensure_unique and seq_num is None:
            # scan for files matching ai-{lang_code}-{chapter}-vNNN.mp4 and pick next NNN
            pattern = re.compile(rf"^ai-{re.escape(lang_code)}-{chapter}-v(\d{{3}})\.mp4$")
            existing_nums = []
            try:
                for f in os.listdir(dir_path):
                    m = pattern.match(f)
                    if m:
                        try:
                            existing_nums.append(int(m.group(1)))
                        except Exception:
                            pass
            except Exception:
                existing_nums = []
            next_num = 1
            if existing_nums:
                next_num = max(existing_nums) + 1
            video_num = f"{next_num:03d}"
            # clear the flag for future calls
            try:
                delattr(self, '_ensure_unique_next')
            except Exception:
                try:
                    del self._ensure_unique_next
                except Exception:
                    pass

        filename = f"ai-{lang_code}-{chapter}-v{video_num}.mp4"
        return os.path.join(dir_path, filename)

    def get_next_sequence(self, lang: str, chapter: int) -> int:
        """扫描目标章节目录并返回下一个可用的序号（整数）—不创建文件。

        例如，如果目录中已有 v001, v002 则返回 3。
        """
        import re
        import os
        # map language to file code same as _format_filename
        lang_map = {
            "zh": "cn",
            "en": "en",
            "ja": "jp",
            "ko": "ko"
        }
        lang_code = lang_map.get(lang, lang)
        dir_path = os.path.join(self.output_base_dir, lang, f"chapter_{chapter}")
        if not os.path.exists(dir_path):
            return 1
        pattern = re.compile(rf"^ai-{re.escape(lang_code)}-{chapter}-v(\d{{3}})\.mp4$")
        existing = []
        try:
            for f in os.listdir(dir_path):
                m = pattern.match(f)
                if m:
                    try:
                        existing.append(int(m.group(1)))
                    except Exception:
                        pass
        except Exception:
            return 1
        if not existing:
            return 1
        return max(existing) + 1

    def get_template_variables(self, template_id: str) -> dict:
        """获取模板的变量信息"""
        url = f"https://api.heygen.com/v2/template/{template_id}"
        headers = {"X-Api-Key": self.api_key, "Accept": "application/json"}

        print(f"获取模板 {template_id} 的变量信息...")
        resp = self._session.get(url, headers=headers, timeout=10)
        resp.raise_for_status()

        data = resp.json()
        variables = data.get("data", {}).get("variables", {})
        print(f"模板支持的变量: {list(variables.keys()) if variables else '无'}")
        return variables

    def list_avatars(self) -> list:
        """从 HeyGen 列出可用的 avatars，返回 list of {"id":..., "name":...}"""
        urls = [
            "https://api.heygen.com/v1/avatars",
            "https://api.heygen.com/v2/avatars",
        ]
        headers = {"X-Api-Key": self.api_key, "Accept": "application/json"}
        last_err = None
        for url in urls:
            try:
                resp = self._session.get(url, headers=headers, timeout=10)
                resp.raise_for_status()
                j = resp.json()
                # try common shapes
                data = None
                # normalize to a list of items regardless of wrapper shape
                if isinstance(j, dict):
                    data = j.get("data") or j.get("avatars") or j.get("items") or j.get("result")
                elif isinstance(j, list):
                    data = j
                else:
                    data = None

                # if data is a dict wrapping the real list under 'avatars'
                if isinstance(data, dict):
                    if 'avatars' in data and isinstance(data['avatars'], list):
                        data = data['avatars']
                    elif 'items' in data and isinstance(data['items'], list):
                        data = data['items']

                items = []
                if isinstance(data, list):
                    for it in data:
                        if isinstance(it, dict):
                            # common fields in HeyGen responses: avatar_id, avatar_name
                            _id = it.get("id") or it.get("avatar_id") or it.get("_id") or it.get("avatarId")
                            _name = it.get("name") or it.get("avatar_name") or it.get("label") or it.get("title")
                            if _id:
                                items.append({"id": _id, "name": _name or _id})
                return items
            except Exception as e:
                last_err = e
                continue
        # if reached here, raise the last exception for visibility
        if last_err:
            raise RuntimeError(f"Failed to list avatars: {last_err}")
        return []

    def list_voices(self) -> list:
        """从 HeyGen 列出可用的 voices，返回 list of {"id":..., "name":...}"""
        urls = [
            "https://api.heygen.com/v1/voices",
            "https://api.heygen.com/v2/voices",
        ]
        headers = {"X-Api-Key": self.api_key, "Accept": "application/json"}
        last_err = None
        for url in urls:
            try:
                resp = self._session.get(url, headers=headers, timeout=10)
                resp.raise_for_status()
                j = resp.json()
                # normalize structure
                if isinstance(j, dict):
                    data = j.get("data") or j.get("voices") or j.get("items") or j.get("result")
                elif isinstance(j, list):
                    data = j
                else:
                    data = None

                if isinstance(data, dict):
                    if 'voices' in data and isinstance(data['voices'], list):
                        data = data['voices']
                    elif 'items' in data and isinstance(data['items'], list):
                        data = data['items']

                items = []
                if isinstance(data, list):
                    for it in data:
                        if isinstance(it, dict):
                            _id = it.get("id") or it.get("voice_id") or it.get("_id") or it.get("voiceId")
                            _name = it.get("name") or it.get("label") or it.get("title")
                            if _id:
                                items.append({"id": _id, "name": _name or _id})
                return items
            except Exception as e:
                last_err = e
                continue
        if last_err:
            raise RuntimeError(f"Failed to list voices: {last_err}")
        return []

    def _create_video_from_template(self, template_id: str, title: str, variables: dict, dimension: dict = None) -> str:
        """使用模板变量生成视频，支持可选的 dimension 字段"""
        url = f"https://api.heygen.com/v2/template/{template_id}/generate"
        headers = {"X-Api-Key": self.api_key, "Content-Type": "application/json"}
        payload = {"caption": False, "title": title, "variables": variables}
        if dimension:
            payload["dimension"] = dimension

        print("Submitting template video generation request...")
        print(f"URL: {url}")
        print(f"Variables: {list(variables.keys()) if variables else '无'}")
        resp = self._session.post(url, headers=headers, json=payload, timeout=60)

        print(f"Response status: {resp.status_code}")
        if resp.status_code != 200:
            print(f"Response text: {resp.text}")
            resp.raise_for_status()

        result = resp.json()
        video_id = result.get("data", {}).get("video_id")
        if not video_id:
            raise RuntimeError(f"HeyGen API did not return video_id. Response: {result}")
        print(f"Video generation started with ID: {video_id}")
        return video_id

    # NOTE: _poll_status with progress_callback is implemented below and used

    def _poll_status(self, video_id: str, timeout_seconds: int = 600, progress_callback=None) -> Optional[str]:
        """轮询视频状态，支持 progress_callback(status_key, percent, message)

        如果提供 progress_callback，会在轮询过程中发送进度估算。
        """
        status_url = f"https://api.heygen.com/v1/video_status.get?video_id={video_id}"
        import time
        start_time = time.time()

        last_percent = 50
        if progress_callback:
            try:
                progress_callback('polling', last_percent, '开始轮询状态')
            except Exception:
                pass

        last_status_data = None

        while True:
            elapsed = time.time() - start_time
            # 估算进度：从50%开始，随着时间推进最多到90%
            try:
                pct = 50 + min(40, int((elapsed / max(1.0, timeout_seconds)) * 40))
            except Exception:
                pct = last_percent
            if pct > last_percent:
                last_percent = pct
                if progress_callback:
                    try:
                        progress_callback('polling', last_percent, f'轮询中... 已用 {int(elapsed)}s')
                    except Exception:
                        pass

            if elapsed > timeout_seconds:
                # include last polled status data to help diagnose why the job did not complete
                raise TimeoutError(f"Video generation timed out after {timeout_seconds} seconds. Last status: {last_status_data}")

            resp = self._session.get(status_url, headers={"X-Api-Key": self.api_key}, timeout=10)
            resp.raise_for_status()
            resp_json = resp.json()
            # Support wrapper { code:..., data: {...}, message: ... } or raw data
            if isinstance(resp_json, dict) and 'data' in resp_json and isinstance(resp_json.get('data'), dict):
                status_data = resp_json.get('data')
            else:
                status_data = resp_json
            # capture last status data for diagnostic output on timeout
            last_status_data = status_data
            status = status_data.get("status")
            # provide distinct callbacks for queued/pending states
            if status in ("waiting", "pending"):
                if progress_callback:
                    try:
                        progress_callback('queued', 20, f"Task queued ({status}). 等待中...")
                    except Exception:
                        pass
                # continue polling
                time.sleep(5)
                continue
            if status == "completed":
                if progress_callback:
                    try:
                        progress_callback('polling', 95, '即将完成')
                    except Exception:
                        pass
                return status_data.get("video_url")
            if status == "failed":
                # Extract structured error information if present
                err = status_data.get('error')
                if isinstance(err, dict):
                    err_code = err.get('code')
                    err_detail = err.get('detail') or err.get('message') or str(err)
                    # Friendly suggestions for known error codes
                    suggestion = ''
                    try:
                        if int(err_code) == 40119 or (isinstance(err_detail, str) and 'too long' in err_detail.lower()):
                            suggestion = ' 建议：视频时长超过限制，请缩短视频或升级 API 套餐。'
                    except Exception:
                        suggestion = ''
                    raise RuntimeError(f"Video generation failed: code={err_code}, detail={err_detail}.{suggestion}")
                else:
                    raise RuntimeError(f"Video generation failed: {err}")
            time.sleep(5)

    def _download_video(self, video_url: str, filename: str, progress_callback=None) -> None:
        """下载视频文件，支持进度显示，并在出错时记录详细日志到 <target_dir>/download_errors.log。"""
        import os
        import time
        import traceback

        target_dir = os.path.dirname(filename) or '.'
        os.makedirs(target_dir, exist_ok=True)
        log_file = os.path.join(target_dir, 'download_errors.log')

        def _log(msg: str):
            try:
                with open(log_file, 'a', encoding='utf-8') as lh:
                    lh.write(f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] {msg}\n")
            except Exception:
                pass

        print(f"💾 正在下载视频到 {filename}...")
        _log(f"START_DOWNLOAD url={video_url} target={filename}")

        tmp_filename = filename + '.part'

        try:
            max_attempts = int(os.getenv('HEYGEN_DOWNLOAD_RETRY_TOTAL', '3') or 3)
        except Exception:
            max_attempts = 3
        try:
            backoff = float(os.getenv('HEYGEN_DOWNLOAD_RETRY_BACKOFF', '1.5') or 1.5)
        except Exception:
            backoff = 1.5
        retry_statuses_env = os.getenv('HEYGEN_DOWNLOAD_RETRY_STATUS')
        retry_statuses = {500, 502, 503, 504, 429}
        if retry_statuses_env:
            try:
                retry_statuses = {int(x.strip()) for x in retry_statuses_env.split(',') if x.strip()}
                if not retry_statuses:
                    retry_statuses = {500, 502, 503, 504, 429}
            except Exception:
                retry_statuses = {500, 502, 503, 504, 429}

        attempt = 0
        while attempt < max_attempts:
            attempt += 1
            resp = None
            try:
                if os.path.exists(tmp_filename):
                    try:
                        os.remove(tmp_filename)
                    except Exception:
                        pass

                _log(f"ATTEMPT {attempt}/{max_attempts}")
                resp = self._session.get(video_url, stream=True, timeout=60)

                status_code = getattr(resp, 'status_code', None)
                if status_code in retry_statuses and attempt < max_attempts:
                    _log(f"HTTP_RETRY attempt={attempt} status={status_code} headers={self._headers_snippet(resp.headers)}")
                    try:
                        resp.close()
                    except Exception:
                        pass
                    time.sleep(backoff * attempt)
                    continue

                resp.raise_for_status()

                total_size = int(resp.headers.get('content-length', 0) or 0)
                downloaded_size = 0

                with open(tmp_filename, 'wb') as f:
                    for chunk in resp.iter_content(chunk_size=8192):
                        if not chunk:
                            continue
                        try:
                            f.write(chunk)
                            f.flush()
                            try:
                                os.fsync(f.fileno())
                            except Exception:
                                pass
                        except Exception as e:
                            _log(f"WRITE_ERROR attempt={attempt} wrote={downloaded_size} err={e}")
                            raise
                        downloaded_size += len(chunk)

                        if total_size > 0:
                            progress = (downloaded_size / total_size) * 100
                            if progress_callback:
                                try:
                                    progress_callback('download', min(99, int(progress)), f"下载中 {int(progress)}%")
                                except Exception:
                                    pass
                        else:
                            if progress_callback:
                                try:
                                    progress_callback('download', None, '下载中')
                                except Exception:
                                    pass

                try:
                    os.replace(tmp_filename, filename)
                except Exception as e:
                    _log(f"RENAME_ERROR tmp={tmp_filename} -> {filename} err={e}")
                    raise

                file_size_mb = os.path.getsize(filename) / (1024 * 1024)
                _log(f"COMPLETE attempt={attempt} size_bytes={int(file_size_mb * 1024 * 1024)}")
                print(f"下载完成，大小: {file_size_mb:.2f} MB")

                try:
                    import json
                    bn = os.path.basename(filename)
                    m = None
                    try:
                        import re
                        m = re.match(r"^ai-([a-zA-Z0-9]+)-(\d+)-v(\d{3})\\.mp4$", bn)
                    except Exception:
                        m = None
                    if m:
                        lang_code = m.group(1)
                        chapter_str = m.group(2)
                        seq_s = m.group(3)
                        try:
                            seq_i = int(seq_s)
                            chapter_i = int(chapter_str)
                            reverse_map = {"cn": "zh", "en": "en", "jp": "ja", "ko": "ko"}
                            lang = reverse_map.get(lang_code, lang_code)
                            try:
                                import download_queue
                                download_queue.unreserve_seq(lang, chapter_i, seq_i)
                            except Exception:
                                pass
                        except Exception:
                            pass
                except Exception:
                    pass

                return

            except (requests.exceptions.Timeout, requests.exceptions.ConnectionError) as net_err:
                _log(f"NETWORK_ERROR attempt={attempt} err={net_err}")
                if attempt >= max_attempts:
                    raise
                time.sleep(backoff * attempt)
                continue
            except requests.exceptions.HTTPError as http_err:
                response = getattr(http_err, 'response', None)
                status_code = response.status_code if response else None
                headers_info = self._headers_snippet(response.headers if response else None)
                body_snippet = self._response_snippet(response)
                _log(f"HTTP_ERROR attempt={attempt} status={status_code} headers={headers_info} body={body_snippet}")
                if attempt >= max_attempts or (status_code is not None and status_code not in retry_statuses):
                    raise
                time.sleep(backoff * attempt)
                continue
            except Exception as e:
                tb = traceback.format_exc()
                _log(f"ERROR attempt={attempt} err={e}. TRACE: {tb}")
                try:
                    if os.path.exists(tmp_filename):
                        size = os.path.getsize(tmp_filename)
                        _log(f"PARTIAL_EXISTS {tmp_filename} size={size}")
                except Exception:
                    pass
                if attempt >= max_attempts:
                    raise
                time.sleep(backoff * attempt)
                continue
            finally:
                if resp is not None:
                    try:
                        resp.close()
                    except Exception:
                        pass

        raise RuntimeError("下载失败，超过最大重试次数")

    def generate_video(self, audio_url: str = None, text: str = None, custom_variables: dict = None,
                      lang: str = "zh", chapter: int = 1, title: str = "New Video",
                      template_id: Optional[str] = None, dimension: dict = None, progress_callback=None,
                      seq_num: Optional[int] = None) -> str:
        if not template_id:
            template_id = self.default_template_id

        if not audio_url and not text and not custom_variables:
            raise ValueError("必须提供audio_url、text或custom_variables之一")

        print("🎬 开始生成视频...")
        print(f"📋 参数: 语言={lang}, 章节={chapter}, 标题={title}")

        # 构造模板变量
        template_vars = self.get_template_variables(template_id)
        variables: Dict[str, Any] = {}
        if custom_variables:
            variables = custom_variables
            print(f"🔧 使用自定义变量: {list(custom_variables.keys())}")
        elif template_vars:
            for var_name, var_info in template_vars.items():
                var_type = var_info.get("type")
                if var_type == "text" and text:
                    variables[var_name] = {
                        "name": var_name,
                        "type": "text",
                        "properties": {"content": text}
                    }
                    print(f"📝 设置文字变量 {var_name}: {text[:50]}...")
                elif var_type == "audio" and audio_url:
                    variables[var_name] = {
                        "name": var_name,
                        "type": "audio",
                        "properties": {"url": audio_url}
                    }
                    print(f"🎵 设置音频变量 {var_name}: {audio_url}")
        else:
            variables = {}
            print("⚠️ 模板不支持变量输入，使用默认配置")

        submit_payload = {
            "lang": lang,
            "chapter": chapter,
            "title": title,
            "variables": list(variables.keys()) if variables else [],
        }
        if dimension:
            submit_payload["dimension"] = dimension

        try:
            video_id = self._create_video_from_template(template_id=template_id, title=title, variables=variables, dimension=dimension)
        except HeyGenStageError:
            raise
        except requests.exceptions.HTTPError as http_err:
            response = getattr(http_err, 'response', None)
            raise HeyGenStageError(
                "提交请求",
                f"调用模板生成接口失败: {http_err}",
                status_code=response.status_code if response else None,
                response_snippet=self._response_snippet(response),
                payload_snippet=self._payload_summary(submit_payload),
            ) from http_err
        except requests.exceptions.RequestException as req_err:
            raise HeyGenStageError(
                "提交请求",
                f"网络错误: {req_err}",
                payload_snippet=self._payload_summary(submit_payload)
            ) from req_err
        except Exception as exc:
            raise HeyGenStageError(
                "提交请求",
                f"创建任务异常: {exc}",
                payload_snippet=self._payload_summary(submit_payload)
            ) from exc

        print("⏳ 正在轮询生成状态...")
        poll_payload = {"video_id": video_id}
        try:
            video_url = self._poll_status(video_id=video_id, progress_callback=progress_callback)
        except HeyGenStageError:
            raise
        except requests.exceptions.HTTPError as http_err:
            response = getattr(http_err, 'response', None)
            raise HeyGenStageError(
                "轮询状态",
                f"轮询失败: {http_err}",
                status_code=response.status_code if response else None,
                response_snippet=self._response_snippet(response),
                payload_snippet=self._payload_summary(poll_payload),
            ) from http_err
        except Exception as exc:
            raise HeyGenStageError(
                "轮询状态",
                f"轮询异常: {exc}",
                payload_snippet=self._payload_summary(poll_payload)
            ) from exc

        if not video_url:
            raise HeyGenStageError(
                "轮询状态",
                "HeyGen 未返回下载地址",
                payload_snippet=self._payload_summary(poll_payload)
            )

        filename = self._format_filename(lang=lang, chapter=chapter, seq_num=seq_num)
        download_payload = {"video_url": video_url, "filename": filename}
        print(f"💾 正在下载视频到 {filename}...")
        try:
            self._download_video(video_url, filename, progress_callback=progress_callback)
        except HeyGenStageError:
            raise
        except requests.exceptions.HTTPError as http_err:
            response = getattr(http_err, 'response', None)
            raise HeyGenStageError(
                "下载文件",
                f"下载请求失败: {http_err}",
                status_code=response.status_code if response else None,
                response_snippet=self._response_snippet(response),
                payload_snippet=self._payload_summary(download_payload)
            ) from http_err
        except requests.exceptions.RequestException as req_err:
            response = getattr(req_err, 'response', None)
            raise HeyGenStageError(
                "下载文件",
                f"网络错误: {req_err}",
                status_code=response.status_code if response else None,
                response_snippet=self._response_snippet(response),
                payload_snippet=self._payload_summary(download_payload)
            ) from req_err
        except Exception as exc:
            raise HeyGenStageError(
                "下载文件",
                f"写入文件失败: {exc}",
                payload_snippet=self._payload_summary(download_payload)
            ) from exc

        return filename

    def generate_videos_batch(self, tasks: List[Dict], max_concurrent: int = 2) -> List[Dict]:
        """
        批量生成视频
        Args:
            tasks: 任务列表，每个任务包含生成参数
            max_concurrent: 最大并发数
        Returns:
            结果列表，每个结果包含任务信息和生成结果
        """
        import concurrent.futures
        import threading

        results = []
        lock = threading.Lock()
        submitted_titles = set()  # 防止重复提交

        def process_task(task: Dict) -> Dict:
            """处理单个任务"""
            task_result = {
                "task": task,
                "success": False,
                "filename": None,
                "error": None,
                "error_detail": None
            }

            try:
                # 从任务中提取参数
                audio_url = task.get("audio_url")
                text = task.get("text")
                custom_variables = task.get("custom_variables")
                lang = task.get("lang", "zh")
                chapter = task.get("chapter", 1)
                title = task.get("title", f"Batch Video {chapter}")
                template_id = task.get("template_id")
                seq = task.get("_seq") if isinstance(task.get("_seq"), int) else None

                # 防止同名任务重复提交
                unique_key = f"{lang}-{chapter}-{title}-{seq if seq is not None else 'auto'}"
                with lock:
                    if unique_key in submitted_titles:
                        task_result["error"] = "任务已提交，跳过重复提交"
                        return task_result
                    submitted_titles.add(unique_key)

                filename = self.generate_video(
                    audio_url=audio_url,
                    text=text,
                    custom_variables=custom_variables,
                    lang=lang,
                    chapter=chapter,
                    title=title,
                    template_id=template_id,
                    seq_num=seq
                )

                task_result["success"] = True
                task_result["filename"] = filename

            except HeyGenStageError as stage_err:
                task_result["error"] = str(stage_err)
                task_result["error_detail"] = stage_err.as_dict()
            except Exception as e:
                task_result["error"] = str(e)

            with lock:
                results.append(task_result)
                print(f"📊 任务完成: {len(results)}/{len(tasks)} - {'✅' if task_result['success'] else '❌'}")

            return task_result

        print(f"🎬 开始批量生成 {len(tasks)} 个视频 (并发数: {max_concurrent})...")

        # 使用线程池执行任务
        with concurrent.futures.ThreadPoolExecutor(max_workers=max_concurrent) as executor:
            futures = [executor.submit(process_task, task) for task in tasks]

            # 等待所有任务完成
            for future in concurrent.futures.as_completed(futures):
                try:
                    future.result()
                except Exception as e:
                    print(f"任务执行异常: {e}")

        print(f"✅ 批量生成完成! 成功: {sum(1 for r in results if r['success'])}, 失败: {sum(1 for r in results if not r['success'])}")
        return results

def main():
    parser = argparse.ArgumentParser(description="Generate video from audio, text, or custom variables using HeyGen API locally")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--audio-url", help="URL of the audio file")
    group.add_argument("--text", help="Text content to generate video from")
    group.add_argument("--custom-vars", help="JSON string of custom variables for advanced template usage")
    group.add_argument("--batch-file", help="JSON file containing batch tasks for video generation")

    parser.add_argument("--api-key", help="HeyGen API key (can also be set via HEYGEN_API_KEY environment variable)")
    parser.add_argument("--lang", default="zh", help="Language code (default: zh)")
    parser.add_argument("--chapter", type=int, default=1, help="Chapter number (default: 1)")
    parser.add_argument("--title", default="New Video", help="Video title (default: New Video)")
    parser.add_argument("--template-id", help="HeyGen template ID (optional)")
    parser.add_argument("--max-concurrent", type=int, default=2, help="Maximum concurrent tasks for batch processing (default: 2)")
    parser.add_argument("--list-vars", action="store_true", help="List variables supported by the template")
    parser.add_argument("--list-videos", action="store_true", help="List all downloaded videos organized by language and chapter")

    args = parser.parse_args()

    # Get API key from environment variable or command line
    api_key = args.api_key or os.getenv("HEYGEN_API_KEY")
    if not api_key:
        print("Error: HeyGen API key is required. Set it via --api-key argument or HEYGEN_API_KEY environment variable.")
        exit(1)

    generator = LocalHeyGenVideoGenerator(api_key=api_key)

    # Handle list variables command
    if args.list_vars:
        if not args.template_id:
            print("Error: --template-id is required when using --list-vars")
            exit(1)
        try:
            vars_info = generator.get_template_variables(args.template_id)
            if vars_info:
                print(f"📋 模板 {args.template_id} 支持的变量:")
                for var_name, var_info in vars_info.items():
                    print(f"  • {var_name}: {var_info.get('type', 'unknown')} - {var_info.get('description', 'no description')}")
            else:
                print(f"⚠️ 模板 {args.template_id} 不支持变量输入")
        except Exception as e:
            print(f"Error listing template variables: {e}")
            exit(1)
        exit(0)

    # Handle list videos command
    if args.list_videos:
        try:
            videos = generator.list_downloaded_videos()
            if not videos:
                print("📭 还没有下载任何视频。")
                exit(0)

            print("📁 已下载视频整理:")
            print()

            total_videos = 0
            total_size = 0

            for lang, chapters in videos.items():
                print(f"🌍 语言: {lang}")
                for chapter, video_list in chapters.items():
                    print(f"  📖 章节 {chapter}:")
                    for video in video_list:
                        print(f"    🎬 {video['filename']} ({video['size_mb']} MB)")
                        print(f"       路径: {video['path']}")
                        total_videos += 1
                        total_size += video['size_mb']
                    print()

            print(f"📊 统计: 共 {total_videos} 个视频，总大小 {total_size:.1f} MB")
            print(f"📂 视频存放目录: {generator.output_base_dir}")

        except Exception as e:
            print(f"Error listing videos: {e}")
            exit(1)
        exit(0)

    # Handle batch processing
    if args.batch_file:
        try:
            import json
            with open(args.batch_file, 'r', encoding='utf-8') as f:
                tasks = json.load(f)

            if not isinstance(tasks, list):
                print("Error: Batch file must contain a JSON array of tasks")
                exit(1)

            print(f"🎬 开始批量处理 {len(tasks)} 个任务...")
            results = generator.generate_videos_batch(
                tasks=tasks,
                max_concurrent=args.max_concurrent
            )

            # Print summary
            successful = [r for r in results if r['success']]
            failed = [r for r in results if not r['success']]

            print(f"\n📊 批量处理完成!")
            print(f"✅ 成功: {len(successful)}")
            print(f"❌ 失败: {len(failed)}")

            if successful:
                print("\n成功的任务:")
                for result in successful:
                    print(f"  • {result['filename']}")

            if failed:
                print("\n失败的任务:")
                for result in failed:
                    print(f"  • 错误: {result['error']}")

        except FileNotFoundError:
            print(f"Error: Batch file '{args.batch_file}' not found")
            exit(1)
        except json.JSONDecodeError as e:
            print(f"Error parsing batch file: {e}")
            exit(1)
        except Exception as e:
            print(f"Error in batch processing: {e}")
            exit(1)
        exit(0)

    # Parse custom variables if provided
    custom_variables = None
    if args.custom_vars:
        try:
            import json
            custom_variables = json.loads(args.custom_vars)
        except json.JSONDecodeError as e:
            print(f"Error parsing custom variables JSON: {e}")
            exit(1)

    try:
        filename = generator.generate_video(
            audio_url=args.audio_url,
            text=args.text,
            custom_variables=custom_variables,
            lang=args.lang,
            chapter=args.chapter,
            title=args.title,
            template_id=args.template_id
        )
        print(f"Success! Video saved as: {filename}")
    except RuntimeError as e:
        print(f"Error: {e}")
        exit(1)

if __name__ == "__main__":
    main()