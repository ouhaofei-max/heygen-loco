#!/usr/bin/env python3
"""
批量并发生成 HeyGen 视频的命令行工具

特性：
- 使用 LocalHeyGenVideoGenerator 并发提交生成任务
- 支持可选下载（--download/--no-download），超时与重试
- 输出汇总 JSON 到标准输出或文件
"""
import argparse
import json
import time
from typing import List, Dict, Any, Optional
import concurrent.futures
import threading
import os

from local_heygen import LocalHeyGenVideoGenerator, HeyGenStageError
import requests

# Preset avatar/voice pairs
# 支持三组预设：东朔老师(dongshuo)、shuhei、william
PRESET_MAP = {}

# base presets
_PRESET_DONGSHUO = {"avatar_id": "d50c222232604c349d9fd1127d1246e1", "voice_id": "a38613e06f5c439380dfbe4499941933", "label": "东朔老师"}
_PRESET_SHUHEI = {"avatar_id": "ec41a38df401475791c95ec9437e8e4d", "voice_id": "b7e9c86648b34cc49dee7b01b0e3aec7", "label": "shuhei"}
_PRESET_WILLIAM = {"avatar_id": "0c0e646bb4b34d7ca8c52b7e93fb4119", "voice_id": "4a610594bf864d7b9ce7b9ce73288ef8", "label": "william"}

# map primary keys and some common aliases (including Chinese labels)
PRESET_MAP["dongshuo"] = _PRESET_DONGSHUO
PRESET_MAP["东朔"] = _PRESET_DONGSHUO
PRESET_MAP["东朔老师"] = _PRESET_DONGSHUO
PRESET_MAP["shuhei"] = _PRESET_SHUHEI
PRESET_MAP["william"] = _PRESET_WILLIAM
PRESET_MAP["威廉"] = _PRESET_WILLIAM



def create_avatar_video(api_key: str, avatar_id: str, voice_id: Optional[str], text: Optional[str], audio_url: Optional[str], dimension: Optional[Dict[str, int]] = None, title: Optional[str] = None) -> Optional[str]:
    """
    使用 HeyGen v2 视频生成端点，基于 avatar + voice 创建视频并返回 video_id。

    注意：假设当提供 audio_url 时，API 接受 voice.type='audio' 且 payload 使用 'audio_url' 字段。
    如需使用 HeyGen 的 audio_asset_id，请在任务中提供 audio_asset_id。
    """
    url = "https://api.heygen.com/v2/video/generate"
    headers = {"X-Api-Key": api_key, "Content-Type": "application/json"}

    video_input: Dict[str, Any] = {
        "character": {"type": "avatar", "avatar_id": avatar_id, "avatar_style": "normal"}
    }

    # voice settings
    if text:
        video_input["voice"] = {"type": "text", "input_text": text}
        if voice_id:
            video_input["voice"]["voice_id"] = voice_id
    elif audio_url:
        # assume audio_url accepted
        video_input["voice"] = {"type": "audio", "audio_url": audio_url}
        if voice_id:
            # if voice_id provided for audio, include as asset id if caller intends
            video_input["voice"]["audio_asset_id"] = voice_id

    payload: Dict[str, Any] = {"video_inputs": [video_input]}
    if dimension:
        payload["dimension"] = dimension
    if title:
        payload["title"] = title

    resp = requests.post(url, headers=headers, json=payload, timeout=60)
    # Provide richer error information (include response body) to help debugging
    if resp.status_code != 200:
        raise RuntimeError(f"Avatar generate request failed: status={resp.status_code}, body={resp.text}")
    data = resp.json()
    # try common locations for video_id
    video_id = None
    if isinstance(data, dict):
        video_id = data.get("data", {}).get("video_id") or data.get("video_id")
    return video_id


def process_task(generator: LocalHeyGenVideoGenerator, task: Dict[str, Any], download: bool,
                 timeout_seconds: int, max_retries: int, backoff_factor: float,
                 progress_callback=None, logger=None) -> Dict[str, Any]:
    result: Dict[str, Any] = {"task": task, "success": False, "video_id": None, "video_url": None,
                              "filename": None, "error": None, "error_detail": None}

    attempts = 0
    while attempts <= max_retries:
        try:
            attempts += 1
            # prepare parameters
            audio_url = task.get("audio_url")
            text = task.get("text")
            custom_variables = task.get("custom_variables")
            lang = task.get("lang", "zh")
            chapter = int(task.get("chapter", 1))
            template_id = task.get("template_id") or None
            seq = task.get('_seq') if isinstance(task.get('_seq'), int) else None
            planned_filename = None

            if custom_variables is None and text is None and audio_url is None:
                raise ValueError("任务必须至少包含 text、audio_url 或 custom_variables 之一")

            if custom_variables is None:
                # ensure whitespace stripped for consistent titles
                if text:
                    text = text.strip()

            # Pre-compute intended filename for HeyGen submission
            title_base = task.get("title")
            if not title_base:
                title_base = f"Batch Video {chapter}"

            if download:
                try:
                    if seq is None:
                        setattr(generator, '_ensure_unique_next', True)
                        planned_filename = generator._format_filename(lang=lang, chapter=chapter)
                        try:
                            import re
                            m = re.search(r"-v(\d{3})\.mp4$", planned_filename)
                            if m:
                                seq = int(m.group(1))
                                task['_seq'] = seq
                        except Exception:
                            pass
                    else:
                        planned_filename = generator._format_filename(lang=lang, chapter=chapter, seq_num=seq)
                except Exception:
                    planned_filename = None
            else:
                # 即便不下载，也希望用一致命名作为标题
                if seq is None:
                    try:
                        seq = generator.get_next_sequence(lang, chapter)
                        task['_seq'] = seq
                    except Exception:
                        seq = None
                if seq is not None:
                    planned_filename = f"ai-{lang}-{chapter}-v{int(seq):03d}.mp4"

            if planned_filename:
                basename = os.path.splitext(os.path.basename(planned_filename))[0]
                title = basename
                task['title'] = title
            else:
                title = title_base
                task['title'] = title

            # report submitted (use final title)
            if progress_callback:
                try:
                    progress_callback('submitted', 5, f"Task submitted: {title}")
                except Exception:
                    pass

            # preset support: task may include 'preset' with keys dongshuo/shuhei/william or Chinese label
            preset_key = task.get("preset")
            if preset_key:
                # normalize
                pk = str(preset_key).strip().lower()
                # accept Chinese literal or latin short keys
                if pk in PRESET_MAP:
                    p = PRESET_MAP[pk]
                else:
                    # try map by label
                    p = next((v for v in PRESET_MAP.values() if v.get("label", "").lower() == pk), None)
                if p:
                    avatar_id = task.get("avatar_id") or p.get("avatar_id")
                    voice_id = task.get("voice_id") or p.get("voice_id")
                else:
                    avatar_id = task.get("avatar_id")
                    voice_id = task.get("voice_id")
            else:
                avatar_id = task.get("avatar_id")
                voice_id = task.get("voice_id")

            # If avatar_id provided (or resolved via preset), prefer direct avatar+voice generation path
            if avatar_id:
                # support dimension fallback list
                def _fallback_dims(start_dim: Optional[Dict[str,int]]):
                    order = [ {"width":1920,"height":1080}, {"width":1280,"height":720}, {"width":854,"height":480}, {"width":640,"height":360} ]
                    # Default behavior: if caller didn't request a specific dimension, prefer 720p first
                    if not start_dim:
                        return order[1:]  # try 720 -> 480 -> 360 by default (avoid trying 360 first)
                    # find index of closest or equal
                    for i, d in enumerate(order):
                        if d.get('width') == start_dim.get('width') and d.get('height') == start_dim.get('height'):
                            return order[i:]
                    # otherwise pick from smaller than start
                    res = [d for d in order if d.get('width') <= start_dim.get('width')]
                    if not res:
                        return [order[-1]]
                    return res

                def _is_upgrade_err(msg: str) -> bool:
                    if not msg:
                        return False
                    mm = str(msg).lower()
                    keywords = ['upgrade', 'subscription', 'plan', 'higher resolution', 'not allowed', 'permission', 'limit', 'need to upgrade', 'require upgrade', '套餐']
                    return any(k in mm for k in keywords)
                # dimension optional in task
                dimension = task.get("dimension")
                # enforce free-plan maximum: if HEYGEN_API_PLAN env var is not pro/scale, clamp to 720p
                api_plan = os.getenv('HEYGEN_API_PLAN', 'free').strip().lower()
                if dimension and api_plan not in ('pro', 'scale'):
                    # if requested width > 1280 or height > 720, clamp
                    if dimension.get('width', 0) > 1280 or dimension.get('height', 0) > 720:
                        if progress_callback:
                            try:
                                progress_callback('upgrade', 5, f"Requested resolution {dimension} exceeds plan limit; auto-clamping to 1280x720")
                            except Exception:
                                pass
                        dimension = {"width": 1280, "height": 720}

                if logger:
                    logger.info(f"Submitting avatar job avatar_id={avatar_id} voice_id={voice_id} title={title}")
                if progress_callback:
                    try:
                        progress_callback('creating', 20, "Creating avatar video job")
                    except Exception:
                        pass

                # try initial dimension, if upgrade error occurs try fallback dims
                tried_dims = []
                dims_to_try = _fallback_dims(dimension)
                last_exc = None
                for dim in dims_to_try:
                    tried_dims.append(dim)
                    try:
                        if logger:
                            logger.info(f"Trying avatar generate with dimension={dim}")
                        if progress_callback:
                            try:
                                progress_callback('creating', 20, f"Submitting avatar job (dim {dim['width']}x{dim['height']})")
                            except Exception:
                                pass
                        video_id = create_avatar_video(generator.api_key, avatar_id=avatar_id, voice_id=voice_id, text=text, audio_url=audio_url, dimension=dim, title=title)
                        if video_id:
                            dimension = dim
                            break
                    except Exception as e:
                        last_exc = e
                        # use exception text (may include response body) to decide if this is an upgrade/permission issue
                        err_msg_for_check = str(e)
                        if _is_upgrade_err(err_msg_for_check):
                            if progress_callback:
                                try:
                                    progress_callback('upgrade', 10, f"权限/套餐限制: {err_msg_for_check}. 尝试更低分辨率...")
                                except Exception:
                                    pass
                            if logger:
                                logger.warning(f"Upgrade/permission detected for dim {dim}: {err_msg_for_check}")
                            # continue to next dim
                            continue
                        else:
                            # enrich the exception message if possible and re-raise
                            raise RuntimeError(f"Avatar generation error: {err_msg_for_check}") from e
                else:
                    # exhausted dims
                    if last_exc:
                        raise last_exc
                    raise RuntimeError("Failed to obtain video_id from avatar generation endpoint")
                if progress_callback:
                    try:
                        progress_callback('polling', 50, "Polling for completion")
                    except Exception:
                        pass

                video_url = generator._poll_status(video_id=video_id, timeout_seconds=timeout_seconds, progress_callback=progress_callback)
                if download:
                    # request generator to pick unique filename within target chapter dir
                    filename = planned_filename or generator._format_filename(lang=lang, chapter=chapter, seq_num=seq)

                    # If user configured to use worker, enqueue persistent download task
                    use_worker = os.getenv('HEYGEN_USE_WORKER', '0').strip() == '1'
                    if use_worker:
                        try:
                            from download_queue import enqueue
                            qid = enqueue(video_url=video_url, local_path=filename, video_id=video_id)
                            if logger:
                                logger.info(f"Enqueued download task {qid} -> {filename}")
                            result.update({"success": True, "video_id": video_id, "video_url": video_url, "filename": filename, 'queue_id': qid})
                            if progress_callback:
                                try:
                                    progress_callback('completed', 100, f"Enqueued download: {filename} (task {qid})")
                                except Exception:
                                    pass
                            return result
                        except Exception as e:
                            # fall back to immediate download
                            if logger:
                                logger.warning(f"Failed to enqueue download, falling back to immediate download: {e}")

                    # immediate download path
                    generator._download_video(video_url, filename, progress_callback=progress_callback)
                    if logger:
                        logger.info(f"Downloaded video to {filename}")
                    result.update({"success": True, "video_id": video_id, "video_url": video_url, "filename": filename})
                    if progress_callback:
                        try:
                            progress_callback('completed', 100, f"Downloaded: {filename}")
                        except Exception:
                            pass
                else:
                    result.update({"success": True, "video_id": video_id, "video_url": video_url})
                    if progress_callback:
                        try:
                            progress_callback('completed', 100, f"Ready: {video_url}")
                        except Exception:
                            pass
                return result

            # fallback: template-based generation (original behavior)
            if download:
                # generate_video will create, poll and download the file
                if logger:
                    logger.info(f"Submitting template job template_id={template_id} title={title}")
                if progress_callback:
                    try:
                        progress_callback('creating', 20, 'Creating template video job')
                    except Exception:
                        pass

                filename = generator.generate_video(
                    audio_url=audio_url,
                    text=text,
                    custom_variables=custom_variables,
                    lang=lang,
                    chapter=chapter,
                    title=title,
                    template_id=template_id,
                    seq_num=seq,
                    dimension=task.get('dimension'),
                    progress_callback=progress_callback
                )
                if logger:
                    logger.info(f"Downloaded video to {filename}")
                result.update({"success": True, "filename": filename})
                if progress_callback:
                    try:
                        progress_callback('completed', 100, f"Downloaded: {filename}")
                    except Exception:
                        pass
                return result
            else:
                # create job and poll but do not download; build variables similar to generator
                if not template_id:
                    template_id = generator.default_template_id

                template_vars = generator.get_template_variables(template_id)
                variables = {}
                if custom_variables:
                    variables = custom_variables
                elif template_vars:
                    for var_name, var_info in template_vars.items():
                        var_type = var_info.get("type")
                        if var_type == "text" and text:
                            variables[var_name] = {"name": var_name, "type": "text", "properties": {"content": text}}
                        elif var_type == "audio" and audio_url:
                            variables[var_name] = {"name": var_name, "type": "audio", "properties": {"url": audio_url}}

                if logger:
                    logger.info(f"Submitting template job (no-download) template_id={template_id} title={title}")
                if progress_callback:
                    try:
                        progress_callback('creating', 20, 'Creating template video job')
                    except Exception:
                        pass

                # template path: support fallback dims similar to avatar path
                start_dim = task.get('dimension')
                def _fallback_dims(start_dim: Optional[Dict[str,int]]):
                    order = [ {"width":1920,"height":1080}, {"width":1280,"height":720}, {"width":854,"height":480}, {"width":640,"height":360} ]
                    # Default to trying 720p first for template path as well when caller didn't request a specific size
                    if not start_dim:
                        return order[1:]
                    for i, d in enumerate(order):
                        if d.get('width') == start_dim.get('width') and d.get('height') == start_dim.get('height'):
                            return order[i:]
                    res = [d for d in order if d.get('width') <= start_dim.get('width')]
                    if not res:
                        return [order[-1]]
                    return res

                def _is_upgrade_err(msg: str) -> bool:
                    if not msg:
                        return False
                    mm = str(msg).lower()
                    keywords = ['upgrade', 'subscription', 'plan', 'higher resolution', 'not allowed', 'permission', 'limit', 'need to upgrade', 'require upgrade', '套餐']
                    return any(k in mm for k in keywords)

                last_exc = None
                for dim in _fallback_dims(start_dim):
                    try:
                        if logger:
                            logger.info(f"Trying template generate with dimension={dim}")
                        if progress_callback:
                            try:
                                progress_callback('creating', 20, f"Submitting template job (dim {dim['width']}x{dim['height']})")
                            except Exception:
                                pass
                        video_id = generator._create_video_from_template(template_id=template_id, title=title, variables=variables, dimension=dim)
                        if video_id:
                            # poll
                            if progress_callback:
                                try:
                                    progress_callback('polling', 50, 'Polling for completion')
                                except Exception:
                                    pass
                            video_url = generator._poll_status(video_id=video_id, timeout_seconds=timeout_seconds, progress_callback=progress_callback)
                            break
                    except Exception as e:
                        last_exc = e
                        err_msg_for_check = str(e)
                        if _is_upgrade_err(err_msg_for_check):
                            if progress_callback:
                                try:
                                    progress_callback('upgrade', 10, f"权限/套餐限制: {err_msg_for_check}. 尝试更低分辨率...")
                                except Exception:
                                    pass
                            if logger:
                                logger.warning(f"Upgrade/permission detected for dim {dim}: {err_msg_for_check}")
                            continue
                        else:
                            raise RuntimeError(f"Template generation error: {err_msg_for_check}") from e
                else:
                    if last_exc:
                        raise last_exc
                    raise RuntimeError("Failed to obtain video_id from template generation endpoint")
                result.update({"success": True, "video_id": video_id, "video_url": video_url})
                if progress_callback:
                    try:
                        progress_callback('completed', 100, f"Ready: {video_url}")
                    except Exception:
                        pass
                return result

        except HeyGenStageError as stage_err:
            result["error"] = str(stage_err)
            result["error_detail"] = stage_err.as_dict()
            if attempts <= max_retries:
                sleep_time = backoff_factor * (2 ** (attempts - 1))
                time.sleep(sleep_time)
                continue
            else:
                return result
        except Exception as e:
            # on failure, retry with backoff
            result["error"] = str(e)
            result["error_detail"] = None
            if attempts <= max_retries:
                sleep_time = backoff_factor * (2 ** (attempts - 1))
                time.sleep(sleep_time)
                continue
            else:
                return result


def load_tasks_from_file(path: str) -> List[Dict[str, Any]]:
    with open(path, 'r', encoding='utf-8') as f:
        data = json.load(f)
    if isinstance(data, list):
        return data
    elif isinstance(data, dict):
        # single task -> wrap in list
        return [data]
    else:
        raise ValueError("Batch file must contain a JSON list or object")


def main():
    parser = argparse.ArgumentParser(description="Batch concurrent HeyGen video generator")
    parser.add_argument("--batch-file", required=True, help="JSON file with tasks (list of task objects)")
    parser.add_argument("--api-key", help="HeyGen API key (or set HEYGEN_API_KEY in env)")
    parser.add_argument("--max-concurrent", type=int, default=3, help="Maximum concurrent tasks (default: 3)")
    parser.add_argument("--no-download", dest="download", action="store_false", help="Don't download videos, just return URLs")
    parser.add_argument("--timeout", type=int, default=600, help="Per-video poll timeout in seconds (default: 600)")
    parser.add_argument("--retries", type=int, default=2, help="Number of retries on failure (default: 2)")
    parser.add_argument("--backoff", type=float, default=1.0, help="Backoff base seconds (default: 1.0)")
    parser.add_argument("--output-dir", help="Optional base output directory for downloaded videos (overrides default 'videos')")
    parser.add_argument("--output", help="Optional output JSON summary file")

    args = parser.parse_args()

    api_key = args.api_key or os.getenv('HEYGEN_API_KEY')
    if not api_key:
        print("Error: HeyGen API key is required via --api-key or HEYGEN_API_KEY environment variable")
        raise SystemExit(1)

    tasks = load_tasks_from_file(args.batch_file)
    generator = LocalHeyGenVideoGenerator(api_key=api_key)
    # override output directory if provided
    if args.output_dir:
        generator.set_output_directory(args.output_dir)

    results: List[Dict[str, Any]] = []
    lock = threading.Lock()

    def _worker(task: Dict[str, Any]) -> Dict[str, Any]:
        res = process_task(generator, task, download=args.download, timeout_seconds=args.timeout,
                           max_retries=args.retries, backoff_factor=args.backoff, progress_callback=None, logger=logger)
        with lock:
            results.append(res)
            done = len(results)
            total = len(tasks)
            status = '\u2705' if res.get('success') else '\u274c'
            print(f"[{done}/{total}] {status} - {res.get('task', {}).get('title', '')} - {res.get('error') or res.get('filename') or res.get('video_url')}")
        return res

    print(f"Starting batch generation: {len(tasks)} tasks, concurrency={args.max_concurrent}, download={args.download}")
    # setup logging to file
    import logging
    logs_dir = os.path.join(os.getcwd(), "logs")
    os.makedirs(logs_dir, exist_ok=True)
    logger = logging.getLogger("batch_generate")
    logger.setLevel(logging.INFO)
    fh = logging.FileHandler(os.path.join(logs_dir, f"batch_{int(time.time())}.log"), encoding="utf-8")
    fh.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
    logger.addHandler(fh)

    with concurrent.futures.ThreadPoolExecutor(max_workers=args.max_concurrent) as executor:
        futures = [executor.submit(_worker, t) for t in tasks]
        for f in concurrent.futures.as_completed(futures):
            try:
                f.result()
            except Exception as e:
                print(f"Worker exception: {e}")

    # write summary
    summary = {"total": len(tasks), "results": results}
    if args.output:
        with open(args.output, 'w', encoding='utf-8') as out_f:
            json.dump(summary, out_f, ensure_ascii=False, indent=2)
        print(f"Summary written to {args.output}")
    else:
        print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
