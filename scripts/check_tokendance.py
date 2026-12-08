"""Probe TokenDance gateway (/v1/models) to list all video, image, and Gemini/vision models."""

from __future__ import annotations

import json
import os
import urllib.request
from pathlib import Path

SKILL_ROOT = Path(__file__).resolve().parent.parent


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


def main() -> int:
    load_dotenv(SKILL_ROOT / ".env")
    api_key = os.getenv("TOKENDANCE_API_KEY", "").strip()
    base_url = os.getenv("TOKENDANCE_BASE_URL", "https://tokendance.space/gateway").strip().rstrip("/")
    if base_url.endswith("/v1"):
        base_url = base_url[:-3]

    print(f"Gateway: {base_url}")
    print(f"API Key configured: {bool(api_key and api_key != 'your_api_key_here')}")

    url = f"{base_url}/v1/models"
    req = urllib.request.Request(
        url,
        headers={
            "Accept": "application/json",
            "User-Agent": "TokenDance-Skill-Probe/1.0",
            **({"Authorization": f"Bearer {api_key}"} if api_key else {}),
        },
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = json.loads(resp.read().decode("utf-8", errors="replace"))

    items = data.get("data", []) if isinstance(data, dict) else []
    print(f"Total models in catalog: {len(items)}\n")

    vid_list, img_list, gemini_list = [], [], []
    for m in items:
        mid = str(m.get("id", ""))
        prots = [str(p) for p in (m.get("supported_protocols") or [])]
        p_str = " ".join(prots).lower()
        m_low = mid.lower()
        if any(k in p_str for k in ("video", "seedance", "vidu", "kling:text2video", "kling:image2video", "kling:omni-video")) or "seedance" in m_low:
            vid_list.append((mid, prots))
        if any(k in p_str for k in ("image", "imagen", "seedream", "banana", "flux")) or any(k in m_low for k in ("image", "banana", "seedream", "flux", "imagen", "jimeng")):
            img_list.append((mid, prots))
        if any(k in m_low for k in ("gemini", "banana", "doubao-seed", "gpt-4o", "gpt-5")):
            gemini_list.append((mid, prots))

    print(f"=== VIDEO MODELS ({len(vid_list)}) ===")
    for mid, prots in sorted(vid_list):
        print(f"  {mid:<36} | {', '.join(prots)}")

    print(f"\n=== IMAGE MODELS ({len(img_list)}) ===")
    for mid, prots in sorted(img_list):
        print(f"  {mid:<36} | {', '.join(prots)}")

    print(f"\n=== GEMINI / BANANA / VISION MODELS ({len(gemini_list)}) ===")
    for mid, prots in sorted(gemini_list):
        print(f"  {mid:<36} | {', '.join(prots)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
