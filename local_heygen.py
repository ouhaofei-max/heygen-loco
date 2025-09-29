import requests
import os
import time
import argparse
from typing import Optional, List, Dict
from dotenv import load_dotenv

# Load environment variables from .env.heygen file
load_dotenv('.env.heygen')

class LocalHeyGenVideoGenerator:
    def __init__(self, api_key: str):
        self.api_key = api_key
        self.video_count = 0
        self.default_template_id = "f5816b4a65764e068f0ada4f7b15162e"
        self.output_base_dir = "videos"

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

    def _format_filename(self, lang: str, chapter: int) -> str:
        """格式化文件名并返回完整路径：{base_dir}/{lang}/chapter_{chapter}/ai-{lang}-{chapter}-v{num}.mp4"""
        self.video_count += 1
        video_num = f"{self.video_count:03d}"

        # 语言代码映射
        lang_map = {
            "zh": "cn",
            "en": "en",
            "ja": "jp",
            "ko": "ko"
        }
        lang_code = lang_map.get(lang, lang)  # 如果没有映射，使用原语言代码

        # 创建文件夹结构
        import os
        dir_path = os.path.join(self.output_base_dir, lang, f"chapter_{chapter}")
        os.makedirs(dir_path, exist_ok=True)

        filename = f"ai-{lang_code}-{chapter}-v{video_num}.mp4"
        return os.path.join(dir_path, filename)

    def get_template_variables(self, template_id: str) -> dict:
        """获取模板的变量信息"""
        url = f"https://api.heygen.com/v2/template/{template_id}"
        headers = {"X-Api-Key": self.api_key, "Accept": "application/json"}

        print(f"获取模板 {template_id} 的变量信息...")
        resp = requests.get(url, headers=headers, timeout=10)
        resp.raise_for_status()

        data = resp.json()
        variables = data.get("data", {}).get("variables", {})
        print(f"模板支持的变量: {list(variables.keys()) if variables else '无'}")
        return variables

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
        resp = requests.post(url, headers=headers, json=payload, timeout=60)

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

            resp = requests.get(status_url, headers={"X-Api-Key": self.api_key}, timeout=10)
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
        """下载视频文件，支持进度显示"""
        import os

        print(f"💾 正在下载视频到 {filename}...")

        # 确保目录存在（虽然_format_filename已经创建了）
        os.makedirs(os.path.dirname(filename), exist_ok=True)

        resp = requests.get(video_url, stream=True, timeout=60)
        resp.raise_for_status()

        total_size = int(resp.headers.get('content-length', 0))
        downloaded_size = 0

        with open(filename, 'wb') as f:
            for chunk in resp.iter_content(chunk_size=8192):
                if chunk:
                    f.write(chunk)
                    downloaded_size += len(chunk)

                    # 显示下载进度并回调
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

        print()  # 换行
        file_size_mb = os.path.getsize(filename) / (1024 * 1024)
        print(".1f")

    def generate_video(self, audio_url: str = None, text: str = None, custom_variables: dict = None,
                      lang: str = "zh", chapter: int = 1, title: str = "New Video",
                      template_id: Optional[str] = None, dimension: dict = None, progress_callback=None) -> str:
        if not template_id:
            template_id = self.default_template_id

        # 检查输入参数
        if not audio_url and not text and not custom_variables:
            raise ValueError("必须提供audio_url、text或custom_variables之一")

        try:
            print(f"🎬 开始生成视频...")
            print(f"📋 参数: 语言={lang}, 章节={chapter}, 标题={title}")

            # 获取模板变量信息
            template_vars = self.get_template_variables(template_id)

            # 根据模板变量构造payload
            variables = {}

            if custom_variables:
                # 使用用户提供的自定义变量
                variables = custom_variables
                print(f"🔧 使用自定义变量: {list(custom_variables.keys())}")
            elif template_vars:
                # 根据模板变量类型自动构造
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
                # 模板不支持变量，使用空变量（向后兼容）
                variables = {}
                print("⚠️ 模板不支持变量输入，使用默认配置")

            video_id = self._create_video_from_template(template_id=template_id, title=title, variables=variables, dimension=dimension)
            print(f"⏳ 正在轮询生成状态...")
            video_url = self._poll_status(video_id=video_id, progress_callback=progress_callback)
            if not video_url:
                raise RuntimeError("视频生成失败")

            filename = self._format_filename(lang=lang, chapter=chapter)
            print(f"💾 正在下载视频到 {filename}...")
            self._download_video(video_url, filename, progress_callback=progress_callback)
            return filename

        except requests.exceptions.RequestException as e:
            raise RuntimeError(f"网络请求失败: {e}")
        except Exception as e:
            raise RuntimeError(f"未知错误: {e}")

    def generate_videos_batch(self, tasks: List[Dict], max_concurrent: int = 2) -> List[Dict]:
        """
        批量生成视频

        Args:
            tasks: 任务列表，每个任务包含生成参数
            max_concurrent: 最大并发数
            timeout_seconds: 超时时间（秒）

        Returns:
            结果列表，每个结果包含任务信息和生成结果
        """
        import concurrent.futures
        import threading

        results = []
        lock = threading.Lock()

        def process_task(task: Dict) -> Dict:
            """处理单个任务"""
            task_result = {
                "task": task,
                "success": False,
                "filename": None,
                "error": None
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

                filename = self.generate_video(
                    audio_url=audio_url,
                    text=text,
                    custom_variables=custom_variables,
                    lang=lang,
                    chapter=chapter,
                    title=title,
                    template_id=template_id
                )

                task_result["success"] = True
                task_result["filename"] = filename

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