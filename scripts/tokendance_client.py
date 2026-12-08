"""TokenDance (词元跳动) Unified Client for L'Oreal 1P-02 BTS Direct Skill.

Uses the exact battle-tested TokenDance gateway protocols:
  - Base URL          : https://tokendance.space/gateway
  - Vision (optional) : POST /v1/chat/completions
  - Image (Seedream)  : POST /ark/v3/images/generations  (fallback /v1/images/generations)
  - Video (Seedance)  : POST /ark/v3/generations/tasks + GET /ark/v3/generations/tasks/{task_id}

Zero FFmpeg / zero post-processing video edits.
"""

from __future__ import annotations

import base64
import io
import json
import mimetypes
import os
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Optional

from PIL import Image


DEFAULT_BASE_URL = "https://tokendance.space/gateway"

DOMESTIC_DIRECT_SUFFIXES = (
    ".volces.com",
    ".volccdn.com",
    ".byteimg.com",
    ".aliyuncs.com",
    ".myqcloud.com",
    ".bcebos.com",
    ".klingai.com",
)


def load_dotenv(env_path: Path) -> None:
    if not env_path.is_file():
        return
    for raw in env_path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        k, v = k.strip(), v.strip().strip('"').strip("'")
        if k and k not in os.environ:
            os.environ[k] = v


def resolve_image_data_uri(image_ref: str | Path) -> str:
    """Converts local image to data URI, auto-scaling into [320..4096]px in memory if needed."""
    ref_str = str(image_ref)
    if ref_str.startswith(("http://", "https://", "data:")):
        return ref_str
    path = Path(ref_str).expanduser()
    if not path.is_file():
        raise FileNotFoundError(f"Image not found: {path}")

    mime, _ = mimetypes.guess_type(str(path))
    if not mime or not mime.startswith("image/"):
        mime = "image/jpeg"

    raw_bytes = path.read_bytes()
    with Image.open(io.BytesIO(raw_bytes)) as img:
        w, h = img.size
        new_w, new_h = w, h
        if min(w, h) < 320:
            scale = 360.0 / float(min(w, h))
            new_w, new_h = max(360, round(w * scale)), max(360, round(h * scale))
        elif max(w, h) > 4096:
            scale = 4096.0 / float(max(w, h))
            new_w, new_h = max(360, round(w * scale)), max(360, round(h * scale))
        if (new_w, new_h) != (w, h):
            resized = img.resize((new_w, new_h), Image.Resampling.LANCZOS)
            buf = io.BytesIO()
            fmt = "PNG" if mime == "image/png" else "JPEG"
            if fmt == "JPEG" and resized.mode != "RGB":
                resized = resized.convert("RGB")
            resized.save(buf, format=fmt, quality=95)
            raw_bytes = buf.getvalue()
            mime = "image/png" if fmt == "PNG" else "image/jpeg"

    b64 = base64.b64encode(raw_bytes).decode("ascii")
    return f"data:{mime};base64,{b64}"


def _should_direct_download(url: str) -> bool:
    host = (urllib.parse.urlparse(url).hostname or "").lower()
    return any(host == s.lstrip(".") or host.endswith(s) for s in DOMESTIC_DIRECT_SUFFIXES)


def download_file(url: str, dest: Path, retries: int = 4) -> Path:
    """Reliable downloader with domestic CDN direct-connect + proxy fallback."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = dest.with_suffix(dest.suffix + ".part")
    use_direct = _should_direct_download(url)
    direct_opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    default_opener = urllib.request.build_opener()
    last_err: Optional[Exception] = None

    for attempt in range(1, retries + 1):
        try:
            host = urllib.parse.urlparse(url).hostname or ""
            print(f"  [Download] attempt {attempt} ({'direct' if use_direct else 'proxy'}) <- {host}", flush=True)
            req = urllib.request.Request(url, headers={"User-Agent": "TokenDance-Skill/1.0"}, method="GET")
            opener = direct_opener if use_direct else default_opener
            with opener.open(req, timeout=35) as resp:
                with tmp_path.open("wb") as f:
                    while True:
                        chunk = resp.read(1024 * 256)
                        if not chunk:
                            break
                        f.write(chunk)
            tmp_path.replace(dest)
            return dest
        except Exception as exc:
            last_err = exc
            print(f"  [Download] retry needed ({exc})", flush=True)
            use_direct = not use_direct
            time.sleep(2)
    raise RuntimeError(f"Download failed after {retries} retries ({url}): {last_err}")


class TokenDanceClient:
    def __init__(self, api_key: str, base_url: str = DEFAULT_BASE_URL) -> None:
        self.api_key = api_key.strip()
        b = base_url.strip().rstrip("/")
        if b.endswith("/v1"):
            b = b[:-3]
        self.base_url = b

    def _http_json(
        self, method: str, url: str, payload: Optional[Dict[str, Any]] = None, timeout: int = 120
    ) -> Any:
        headers = {
            "Accept": "application/json",
            "User-Agent": "TokenDance-Skill/1.0",
            "Authorization": f"Bearer {self.api_key}",
        }
        data = None
        if payload is not None:
            headers["Content-Type"] = "application/json"
            data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        req = urllib.request.Request(url, data=data, headers=headers, method=method.upper())
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                raw = resp.read().decode("utf-8", errors="replace")
                return json.loads(raw) if raw.strip() else {}
        except urllib.error.HTTPError as e:
            body = e.read().decode("utf-8", errors="replace")
            raise RuntimeError(f"HTTP {e.code} {e.reason} ({url})\n{body}") from e

    def analyze_portrait(self, photo_path: Path, model: str) -> Dict[str, str]:
        """Step 1: Read gender pool and exact hairstyle from input photo."""
        payload = {
            "model": model,
            "temperature": 0.1,
            "messages": [
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "text",
                            "text": (
                                "Analyze this portrait for fashion styling. Return STRICT JSON only: "
                                '{"gender_pool": "female"|"male"|"mature_female", '
                                '"hair_desc": "concise English description of exact hairstyle, length, color, bangs"}.'
                            ),
                        },
                        {
                            "type": "image_url",
                            "image_url": {"url": resolve_image_data_uri(photo_path)},
                        },
                    ],
                }
            ],
        }
        resp = self._http_json("POST", f"{self.base_url}/v1/chat/completions", payload, timeout=60)
        text = resp["choices"][0]["message"]["content"].strip()
        text = text.removeprefix("```json").removeprefix("```").removesuffix("```").strip()
        parsed = json.loads(text)
        pool = parsed.get("gender_pool", "female")
        if pool not in ("female", "male", "mature_female"):
            pool = "female"
        return {
            "gender_pool": pool,
            "hair_desc": parsed.get("hair_desc", "exact original hairstyle preserved from reference photo"),
        }

    def generate_image(
        self,
        model: str,
        prompt: str,
        ref_images: List[Path],
        out_path: Path,
        size: str = "1440x2560",
    ) -> Path:
        """Step 2: Generate studio base image via TokenDance (Seedream 5.5 / 5.0-pro / ark or openai protocol)."""
        out_path.parent.mkdir(parents=True, exist_ok=True)
        uris = [resolve_image_data_uri(p) for p in ref_images]

        # Seedream on Ark protocol supports single or list of reference images in "image"
        # Use b64_json to return image bytes directly through TokenDance (avoids CDN proxy stalls)
        payload: Dict[str, Any] = {
            "model": model,
            "prompt": prompt,
            "size": size,
            "response_format": "b64_json",
            "watermark": False,
        }
        if len(uris) == 1:
            payload["image"] = uris[0]
        elif len(uris) > 1:
            payload["image"] = uris

        endpoints = (
            [f"{self.base_url}/ark/v3/images/generations", f"{self.base_url}/v1/images/generations"]
            if "seedream" in model.lower()
            else [f"{self.base_url}/v1/images/generations", f"{self.base_url}/ark/v3/images/generations"]
        )

        last_err: Optional[Exception] = None
        body: Dict[str, Any] = {}
        for ep in endpoints:
            try:
                print(f"  [Image] POST {ep} (model={model}, size={size})", flush=True)
                body = self._http_json("POST", ep, payload, timeout=120)
                break
            except Exception as exc:
                print(f"  [Image] Endpoint failed ({ep}): {exc}", flush=True)
                last_err = exc
        else:
            raise RuntimeError(f"Image generation failed on all endpoints: {last_err}")

        items = body.get("data") or []
        if not items:
            raise RuntimeError(f"Unexpected image response: {body}")
        item = items[0]
        if item.get("b64_json"):
            out_path.write_bytes(base64.b64decode(item["b64_json"]))
            return out_path
        if item.get("url"):
            return download_file(item["url"], out_path)
        raise RuntimeError(f"Image response missing url/b64_json: {body}")

    def generate_video_seedance(
        self,
        model: str,
        prompt: str,
        reference_images: List[Path],
        out_path: Path,
        duration_sec: int = 10,
        ratio: str = "9:16",
        resolution: str = "720p",
        first_frame: Optional[Path] = None,
        audio: bool = True,
        poll_interval: int = 8,
        poll_timeout: int = 480,
    ) -> Dict[str, Any]:
        """Step 3: Direct Seedance 2.5 native audio-video generation via /ark/v3/generations/tasks."""
        out_path.parent.mkdir(parents=True, exist_ok=True)
        content: List[Dict[str, Any]] = [{"type": "text", "text": prompt}]

        if first_frame is not None:
            content.append(
                {
                    "type": "image_url",
                    "image_url": {"url": resolve_image_data_uri(first_frame)},
                    "role": "first_frame",
                }
            )
        for img in reference_images:
            content.append(
                {
                    "type": "image_url",
                    "image_url": {"url": resolve_image_data_uri(img)},
                    "role": "reference_image",
                }
            )

        payload: Dict[str, Any] = {
            "model": model,
            "content": content,
            "resolution": resolution.lower(),
            "ratio": ratio,
            "duration": duration_sec,
            "generate_audio": audio,
        }
        if model.lower().startswith("seedance-2.5"):
            if reference_images and first_frame is None:
                payload["omni_reference_task_type"] = "reference"
            payload["output_format"] = "mp4"

        submit_url = f"{self.base_url}/ark/v3/generations/tasks"
        created = self._http_json("POST", submit_url, payload, timeout=90)
        task_id = created.get("id") or created.get("task_id") or (created.get("data") or {}).get("id")
        if not task_id:
            raise RuntimeError(f"Seedance submit missing task_id: {created}")
        print(f"  [Seedance] Submitted task_id={task_id} (model={model}, {duration_sec}s, {resolution}, {ratio})", flush=True)

        # Persist task_id immediately so interrupted runs can resume without re-billing
        (out_path.parent / ".last_task.json").write_text(
            json.dumps({"task_id": task_id, "model": model, "submitted_at": time.time()}, indent=2),
            encoding="utf-8",
        )

        return self.poll_and_download_seedance(task_id, out_path, poll_interval=poll_interval, poll_timeout=poll_timeout)

    def poll_and_download_seedance(
        self, task_id: str, out_path: Path, poll_interval: int = 8, poll_timeout: int = 480
    ) -> Dict[str, Any]:
        poll_url = f"{self.base_url}/ark/v3/generations/tasks/{task_id}"
        t0 = time.time()
        while True:
            elapsed = int(time.time() - t0)
            resp = self._http_json("GET", poll_url, timeout=45)
            status = str(resp.get("status", "")).lower()
            if status in ("succeeded", "success", "completed"):
                video_url = (resp.get("content") or {}).get("video_url") or resp.get("video_url")
                if not video_url:
                    raise RuntimeError(f"Task succeeded without video_url: {resp}")
                print(f"  [Seedance] Completed in {elapsed}s! Downloading MP4...", flush=True)
                download_file(video_url, out_path)
                return {"task_id": task_id, "video_url": video_url, "saved_path": str(out_path), "elapsed_sec": elapsed}
            if status in ("failed", "error", "cancelled", "canceled", "expired"):
                raise RuntimeError(f"Seedance task {task_id} failed: {resp}")
            if elapsed >= poll_timeout:
                raise TimeoutError(f"Seedance task {task_id} timed out after {poll_timeout}s. Resume with --query {task_id}")
            print(f"  [Seedance] [{elapsed:>3}s] status={status or 'running'}...", flush=True)
            time.sleep(poll_interval)
