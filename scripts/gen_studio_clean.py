"""Generate permanent 100% text-free smooth crimson L'Oreal photography studio set [图2] via seedream-5.5."""

from __future__ import annotations

import os
import sys
import time
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent
SKILL_ROOT = SCRIPTS_DIR.parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from tokendance_client import DEFAULT_BASE_URL, TokenDanceClient, load_dotenv

PROMPT_CLEAN_RED_STUDIO = (
    "9:16竖屏，巴黎高定时尚大片拍摄现场的真实空摄影棚全景（纯空场景，画面中完全没有人，墙面完全纯净没有任何文字或符号）。"
    "画面主体是一整面极其平整、光滑、紧绷、哑光质感的深正红色无缝摄影棚背景纸幕布（高级深正红，底部以流畅弧形无缝延展至平整深红影棚地面，整面红墙纯净空白无任何图案或字样）。"
    "画面最左右两侧极边缘（各占约12%宽度）对称自然露出真实大片影棚器材与暗调影棚空间：左右对称摆放专业黑色滚轮C型灯架、中下侧斜置的黑色蜂巢网格八角柔光箱与专业电影聚光灯，纵深开阔高级。"
    "影棚中央75%空间开阔整洁，中心地面与红墙中段被柔和影棚灯打亮呈通透暖红，向顶部和四角自然过渡为高级深酒红暗角层次。"
    "哈苏中画幅商业片场实拍，真实光学镜头质感与细微35mm胶片颗粒，严谨水平垂直对称构图。纯空场景，无人物，纯净空白红墙。"
)


def main() -> int:
    load_dotenv(SKILL_ROOT / ".env")
    api_key = os.getenv("TOKENDANCE_API_KEY", "").strip()
    base_url = os.getenv("TOKENDANCE_BASE_URL", DEFAULT_BASE_URL).strip()
    model = os.getenv("TOKENDANCE_IMAGE_MODEL", "seedream-5.5").strip()

    out_dir = SKILL_ROOT / "assets" / "studios"
    out_dir.mkdir(parents=True, exist_ok=True)
    client = TokenDanceClient(api_key=api_key, base_url=base_url)

    t0 = time.perf_counter()
    out_path = out_dir / "studio_red_clean_notext.png"
    print(f"Generating 100% Text-Free Smooth Crimson Studio via {model}...", flush=True)
    client.generate_image(model, PROMPT_CLEAN_RED_STUDIO, [], out_path, size="1440x2560")
    print(f"OK ({time.perf_counter() - t0:.1f}s): {out_path}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
