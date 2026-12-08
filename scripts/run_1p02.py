"""L'Oreal 1P-02 Universal High-Fashion BTS Skill Runner (v4.0 · Single Master Skeleton × Horizontal Shot Library × Two-Beat Shutter Slam).

100% Universal 4-Step White-Box Pipeline (works for ANY male/female/mature user portrait):
  Step 1 [qwen3-vl-plus]      : Auto-analyze portrait -> gender/age pool, exact hairstyle, keep features, items to clean
  Step 2 [seedream-5.5]       : Generate ONE 16:9 3-View Couture Character Sheet [图1] (washes out messy raw photo, normalizes expression to closed-lip poise, dresses in curated wardrobe_library.json)
  Step 3 [seedance-2.5]       : Feed [图1 专属高定三视角] + [图2 永久无字光滑深正红影棚] + Single Locked Master Skeleton with horizontally sampled per-shot camera/action variants & audio style -> Direct 10s 9:16 text-free native audio-video MP4
  Step 4 [render_brand_outro] : Strict center-axis zero-animation two-beat hard-cut with real CC0 giant mechanical shutter slam WAVs (Beat 1: official gold LOGO -> Beat 2: "欧莱雅新春代言人：{signature}")
"""

from __future__ import annotations

import argparse
import json
import os
import random
import shutil
import sys
from pathlib import Path
from typing import Any, Dict, List, Tuple

SCRIPTS_DIR = Path(__file__).resolve().parent
SKILL_ROOT = SCRIPTS_DIR.parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from render_brand_outro import DEFAULT_LOGO, DEFAULT_SFX1, DEFAULT_SFX2, stamp_two_beat_titles_on_last_scene
from tokendance_client import DEFAULT_BASE_URL, TokenDanceClient, load_dotenv


def analyze_portrait_universal(client: TokenDanceClient, photo_path: Path, model: str) -> Dict[str, str]:
    """Step 1: Universal portrait visual analysis in clean Chinese via TokenDance VLM (qwen3-vl-plus)."""
    from tokendance_client import resolve_image_data_uri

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
                            "请作为专业时尚大片造型总监，分析这张人像照片，仅返回严格 JSON（不要 markdown 代码块），包含以下 6 个中文字段：\n"
                            '{"gender": "male"|"female"（仅严格依据面部骨相、喉结与胡须等生理特征判断性别，绝不受粉色衣服或帽子颜色干扰）,\n'
                            ' "age_group": "young"|"mature"（50岁及以上选mature，50岁以下选young）,\n'
                            ' "person_desc": "简明客观描述人物性别、人种肤色、真实年龄段、脸型体态与自然气质（如：白人银发老年绅士、岁月皱纹与儒雅威严气质；或年轻东亚女性等）",\n'
                            ' "hair_desc": "极其准确地描述原图发型、发长、发色（若原图戴休闲帽子遮挡头顶，则按鬓角露出的真实发色如银白色自然补全优雅得体的短发/背头造型）",\n'
                            ' "keep_features": "需要严格保留的真实面部识别特征（如银白修剪整齐的胡须/络腮胡、明显眉眼特征、常规细框光学近视眼镜等；注意：太阳镜/墨镜和休闲渔夫帽棒球帽必须摘除不保留，归入cleanup_hint）",\n'
                            ' "cleanup_hint": "原图中需要彻底清除的背景、休闲帽子、太阳镜/墨镜、日常服装与水印（如：海景游艇背景、粉色渔夫帽、茶色太阳镜、粉色休闲衬衫）"}'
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
    resp = client._http_json("POST", f"{client.base_url}/v1/chat/completions", payload, timeout=60)
    text = resp["choices"][0]["message"]["content"].strip()
    text = text.removeprefix("```json").removeprefix("```").removesuffix("```").strip()
    parsed = json.loads(text)
    gender = str(parsed.get("gender", "female")).strip().lower()
    age_group = str(parsed.get("age_group", "young")).strip().lower()
    if gender == "male":
        pool = "male"
    elif age_group == "mature":
        pool = "mature_female"
    else:
        pool = "female"
    return {
        "gender": gender,
        "age_group": age_group,
        "persona_pool": pool,
        "person_desc": parsed.get("person_desc", "参考图中的主角本人"),
        "hair_desc": parsed.get("hair_desc", "完全保持参考图原本的自然发型与发长"),
        "keep_features": parsed.get("keep_features", "无特殊配饰"),
        "cleanup_hint": parsed.get("cleanup_hint", "原图日常背景、杂物路人、原有服装与任何文字水印"),
    }


def build_multiview_prompt(analysis: Dict[str, str], outfit: Dict[str, str]) -> str:
    """Universal anti-face-drift 16:9 3-View Couture Character Sheet prompt for seedream-5.5."""
    keep_clause = (
        f"完整保留其个人特征（{analysis['keep_features']}）。"
        if analysis.get("keep_features") and analysis["keep_features"] != "无特殊配饰"
        else ""
    )
    return (
        "16:9横屏专业时尚摄影棚多视角人物高定定妆参考图（三联并排构图，无分割线，统一干净浅中性灰无缝影棚背景，标准50mm/85mm平视专业人像镜头，彻底修正原图可能存在的广角畸变与暗黄光线）。"
        f"从左到右展示参考图中同一位{analysis['person_desc']}的3个标准高定棚拍视角："
        "左侧为正面胸口以上近景直视镜头（锁死正脸五官）；"
        "中间为45度微侧颜半身定妆、自然侧身回眸看镜头（锁死侧颜下颌线）；"
        "右侧为正面全身/七分身挺拔高定造型（符合本人自然真实头肩比与得体修身挺拔身材比例，完整展现全套穿搭垂坠质感）。"
        "【强锁脸与仪态规范】：三个视角的人物必须100%锁定参考图中本人的真实人种肤色、五官、眼型、眉型、鼻型、唇形、原本脸型轮廓与真实年龄岁月肌理，绝不改变人种或年轻化磨皮；"
        "三个视角中人物均自然优雅地闭合双唇、摘除休闲帽与墨镜露出完整清晰双眼、神态沉稳松弛自信（若原图处于张嘴说话或随手自拍状态，均自动调整为自然轻闭双唇的从容大片神态）；"
        f"三个视角均严格保留其真实发型与发色（{analysis['hair_desc']}，仅做干净精致的棚拍打理）。{keep_clause}"
        f"彻底清除原图中的{analysis['cleanup_hint']}。"
        f"三个视角统一穿着同一套高定造型：{outfit['prompt_desc']}。"
        "专业影棚高显色立体柔和布光，清晰展现真实自然的原生肤质、高级面料垂坠质感与自然真实的人类双眸。"
        "画面纯粹干净，严格无任何文字、字母、编号或水印。"
    )


def select_master_skeleton_plan(
    cine_cfg: Dict[str, Any],
    mode: str,
    rng: random.Random,
    audio_style_id: str = "auto",
) -> Tuple[Dict[str, Any], List[Dict[str, Any]]]:
    """Locks the single golden master_skeleton and selects horizontal variants per shot + audio style."""
    audio_styles = cine_cfg["audio_styles"]
    if audio_style_id != "auto":
        matches = [a for a in audio_styles if a["id"] == audio_style_id]
        if not matches:
            raise ValueError(f"Unknown --audio-style '{audio_style_id}'")
        audio_style = matches[0]
    elif mode == "master":
        audio_style = audio_styles[0]
    else:
        audio_style = rng.choice(audio_styles)

    chosen_shots: List[Dict[str, Any]] = []
    for slot in cine_cfg["master_skeleton"]["shots"]:
        variants = slot["variants"]
        variant = variants[0] if mode == "master" else rng.choice(variants)
        chosen_shots.append(
            {
                "shot": slot["shot"],
                "time": slot["time"],
                "tone": slot["tone"],
                "slot_role": slot["slot_role"],
                "variant_id": variant["id"],
                "camera_key": variant["camera_key"],
                "scale": variant["scale"],
                "body": variant["body"],
                "sound_cue": audio_style["cues"][str(slot["shot"])],
            }
        )
    return audio_style, chosen_shots


def build_seedance_prompt(
    analysis: Dict[str, str],
    outfit: Dict[str, str],
    crew_action: str,
    micro_gesture: str,
    cine_cfg: Dict[str, Any],
    audio_style: Dict[str, Any],
    chosen_shots: List[Dict[str, Any]],
) -> str:
    """Builds the 4-section white-box 10s text-free Seedance 2.5 prompt from the locked Master Skeleton."""
    cam_map = cine_cfg["camera_grammar"]
    redlines = cine_cfg["hard_redlines"]
    skel = cine_cfg["master_skeleton"]

    shot_lines: List[str] = []
    for s in chosen_shots:
        body = s["body"].format(
            crew_action=crew_action,
            detail_macro=outfit["detail_macro"],
            micro_gesture=micro_gesture,
        )
        cam_desc = cam_map.get(s["camera_key"], "")
        shot_lines.append(
            f"- [镜{s['shot']} | {s['time']}｜{s['scale']}｜运镜：{cam_desc}]\n"
            f"  {body}\n"
            f"  声音：{s['sound_cue']}"
        )

    shots_block = "\n\n".join(shot_lines)

    return f"""1. 参考图绑定
- [图1] 人物与高定造型三视角参考：100%严格继承图中这位{analysis['person_desc']}的真实正脸五官、45度侧颜轮廓、真实身材比例、原生发型（{analysis['hair_desc']}，全程保持原本发型自然顺贴）以及全套高定穿搭（{outfit['name']}：{outfit['prompt_desc']}）。全片每个镜头均为单一连贯主体画面，构图完整统一。
- [图2] 固定实体影棚空间参考：100%严格继承图中同一个极其平整、光滑、无褶皱的纯净深正红无缝摄影棚背景墙与弧形红地面，以及左右两侧对称摆放的哑光黑C型灯架与黑色蜂巢网格八角柔光箱空间关系；整面深正红无缝背景纸纯粹空白净洁，由影棚聚光灯勾勒出中心通透暖红向四周深酒红自然过渡的电影级光影层次。

2. 全局视觉、节奏与声效（黄金单骨架：{skel['name']}｜本次曲风：{audio_style['name']}）
- 统一实景空间：{redlines['single_unified_studio']}
- 纯净红幕质感：{redlines['pure_clean_red_wall']}
- 色彩与光效：全片最多仅包含2个高对比银盐黑白花絮镜头，其余镜头全部为 [图2] 同款浓郁平整光滑深正红全彩大片并以全彩对称红幕收尾；切镜重拍点可夹入真实影棚频闪闪光灯的瞬间轻白闪，{redlines['natural_eyes']} 35mm细腻胶片质感，皮肤保留真实通透光泽。
- 表情与动作准则：{redlines['anti_ai_cringe_expression']}
- 全局声音设计：{audio_style['global_desc']}

3. 高定大刊花絮分镜总谱（10 秒｜锁定单骨架 × 横向精选镜头语言）
{shots_block}

4. 硬连续性底线
1. 全片严格锁定 [图1] 同一位主角的真实五官、{analysis['hair_desc']}与同一套高定造型（{outfit['name']}），跨所有镜头衣着与容貌高度一致。
2. 全片严格处于 [图2] 同一平整光滑、纯粹空白的深正红实体影棚空间内，墙面始终保持光滑哑光无缝纸与高级明暗光影层次；镜8全程稳住对称大景别全景，头顶上方留足大片纯净深正红墙面空间。
3. 全片人物神态克制从容、嘴唇自然轻闭、双眸保持与 [图1] 一致的真实人类瞳色与自然光学质感，以松弛高级的国际大牌明星微动与结尾优雅定格或回眸收尾。
"""


def main() -> int:
    parser = argparse.ArgumentParser(
        description="L'Oreal 1P-02 Universal High-Fashion BTS Skill (v4.0 · Single Master Skeleton × Horizontal Library)"
    )
    parser.add_argument("--photo", help="Input user portrait photo (any gender/age/lighting)")
    parser.add_argument(
        "--studio",
        default=str(SKILL_ROOT / "assets" / "studios" / "studio_red_clean_notext.png"),
        help="Permanent 100%% text-free smooth crimson studio reference image [图2]",
    )
    parser.add_argument(
        "--logo",
        default=str(DEFAULT_LOGO),
        help="Official transparent L'Oreal Paris gold logo PNG stamped dead-center on final crimson wall",
    )
    parser.add_argument("--sfx1", default=str(DEFAULT_SFX1), help="Beat 1 real WAV asset (hit1_shutter_slam.wav)")
    parser.add_argument("--sfx2", default=str(DEFAULT_SFX2), help="Beat 2 real WAV asset (hit2_shutter_lock.wav)")
    parser.add_argument(
        "--signature",
        default="署名",
        help="Personalized name shown on Beat 2 as '欧莱雅新春代言人：{signature}' (pass '' to omit Beat 2 credit)",
    )
    parser.add_argument(
        "--credit-mode",
        default="stack",
        choices=["stack", "replace"],
        help="stack=keep LOGO above and stamp credit below on Beat 2 (default); replace=switch LOGO to credit on Beat 2",
    )
    parser.add_argument("--stamp-at", type=float, default=None, help="Exact Beat 1 timestamp (sec), default auto ~8.15s")
    parser.add_argument("--beat-gap", type=float, default=0.85, help="Seconds between Beat 1 (LOGO) and Beat 2 (Credit)")
    parser.add_argument("--logo-width", type=float, default=0.56, help="Preferred official LOGO width ratio (default 0.56)")
    parser.add_argument("--center-y", type=float, default=0.30, help="Preferred official LOGO vertical center ratio (default 0.30)")
    parser.add_argument("--no-outro", action="store_true", help="Skip Step 4 Python in-scene two-beat hard-cut titles")
    parser.add_argument("--gender", default="auto", choices=["auto", "female", "male", "mature_female"])
    parser.add_argument("--outfit-id", default=None, help="Explicit outfit ID from config/wardrobe_library.json")
    parser.add_argument(
        "--audio-style",
        default="auto",
        choices=["auto", "electronic_runway", "french_jazz_funk", "industrial_editorial"],
        help="Horizontal audio style on the same 4-stage energy curve (default: auto)",
    )
    parser.add_argument(
        "--mode",
        default="random",
        choices=["master", "random"],
        help="master=default variant[0] per shot + electronic_runway; random=horizontal shuffle across all shot variants & outfits",
    )
    parser.add_argument("--seed", type=int, default=None, help="Optional random seed for reproducibility")
    parser.add_argument("--step", default="all", choices=["plan", "image", "video", "all"], help="Stages to execute")
    parser.add_argument("--multiview", default=None, help="Existing [图1] 3-view image path when running --step video")
    parser.add_argument("--resolution", default="480p", choices=["480p", "720p", "1080p"])
    parser.add_argument("--duration", type=int, default=10)
    parser.add_argument("--vision-model", default=None, help="Override VLM (default: qwen3-vl-plus)")
    parser.add_argument("--image-model", default=None, help="Override image model (default: seedream-5.5)")
    parser.add_argument("--video-model", default=None, help="Override video model (default: seedance-2.5)")
    parser.add_argument("--query", default=None, help="Resume polling & download existing Seedance task_id")
    parser.add_argument("--out", default=str(SKILL_ROOT / "outputs" / "universal_run"), help="Output folder")
    args = parser.parse_args()

    load_dotenv(SKILL_ROOT / ".env")
    wardrobe_cfg = json.loads((SKILL_ROOT / "config" / "wardrobe_library.json").read_text(encoding="utf-8"))
    cine_cfg = json.loads((SKILL_ROOT / "config" / "cinematography_library.json").read_text(encoding="utf-8"))

    api_key = os.getenv("TOKENDANCE_API_KEY", "").strip()
    base_url = os.getenv("TOKENDANCE_BASE_URL", DEFAULT_BASE_URL).strip()
    vision_model = (args.vision_model or os.getenv("TOKENDANCE_VISION_MODEL", "qwen3-vl-plus")).strip()
    image_model = (args.image_model or os.getenv("TOKENDANCE_IMAGE_MODEL", "seedream-5.5")).strip()
    video_model = (args.video_model or os.getenv("TOKENDANCE_DEFAULT_MODEL", "seedance-2.5")).strip()

    out_dir = Path(args.out).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    if args.query:
        client = TokenDanceClient(api_key=api_key, base_url=base_url)
        raw_dest = out_dir / f"raw_seedance_{args.query}.mp4"
        res = client.poll_and_download_seedance(args.query, raw_dest)
        print(f"Downloaded raw: {res['saved_path']}", flush=True)
        if not args.no_outro:
            final_dest = out_dir / f"final_seedance_{args.query}_logo.mp4"
            _, meta = stamp_two_beat_titles_on_last_scene(
                raw_dest,
                final_dest,
                logo_path=Path(args.logo).resolve(),
                signature=args.signature,
                credit_mode=args.credit_mode,
                stamp_at=args.stamp_at,
                beat_gap=args.beat_gap,
                logo_width_ratio=args.logo_width,
                center_y_ratio=args.center_y,
                sfx1_path=Path(args.sfx1).resolve(),
                sfx2_path=Path(args.sfx2).resolve(),
            )
            print(f"DONE with center-axis two-beat titles ({meta}): {final_dest}", flush=True)
        return 0

    if not args.photo:
        print("ERROR: --photo is required.", file=sys.stderr)
        return 1
    photo_path = Path(args.photo).resolve()
    studio_path = Path(args.studio).resolve()
    if not photo_path.exists():
        print(f"ERROR: Photo not found: {photo_path}", file=sys.stderr)
        return 1

    client = TokenDanceClient(api_key=api_key, base_url=base_url) if api_key else None

    # Step 1: Universal portrait visual analysis (reuse cached JSON when resuming --step video)
    cached_analysis_path = out_dir / "00_portrait_analysis.json"
    if args.step == "video" and cached_analysis_path.exists():
        analysis = json.loads(cached_analysis_path.read_text(encoding="utf-8"))
        print(f"[1/4] Reusing cached portrait analysis: pool={analysis['persona_pool']}", flush=True)
    elif args.step != "plan" and args.gender == "auto" and client is not None:
        print(f"[1/4] Auto-analyzing portrait via {vision_model}...", flush=True)
        analysis = analyze_portrait_universal(client, photo_path, vision_model)
    else:
        pool_fallback = "female" if args.gender == "auto" else args.gender
        analysis = {
            "gender": "male" if pool_fallback == "male" else "female",
            "age_group": "mature" if pool_fallback == "mature_female" else "young",
            "persona_pool": pool_fallback,
            "person_desc": "参考图中的主角本人",
            "hair_desc": "完全保留参考图原本的自然发型与发长",
            "keep_features": "无特殊配饰",
            "cleanup_hint": "原图原有背景、杂物路人、日常服装与水印",
        }
        print(f"[1/4] Using profile ({args.step} mode): pool={analysis['persona_pool']}", flush=True)

    cached_analysis_path.write_text(json.dumps(analysis, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"  Analysis -> pool={analysis['persona_pool']} | hair={analysis['hair_desc']}", flush=True)

    # Locked Master Skeleton + Horizontal Per-Shot & Outfit Selection
    used_seed = args.seed if args.seed is not None else random.randint(1000, 99999)
    rng = random.Random(used_seed)

    audio_style, chosen_shots = select_master_skeleton_plan(cine_cfg, args.mode, rng, args.audio_style)

    pool_obj = wardrobe_cfg["pools"][analysis["persona_pool"]]
    outfits = pool_obj["outfits"]
    if args.outfit_id:
        matches = [o for o in outfits if o["id"] == args.outfit_id]
        if not matches:
            raise ValueError(f"Outfit ID '{args.outfit_id}' not found in pool '{analysis['persona_pool']}'")
        outfit = matches[0]
    elif args.mode == "master":
        outfit = outfits[0]
    else:
        outfit = rng.choice(outfits)

    crew_action = pool_obj["crew_bts_actions"][0] if args.mode == "master" else rng.choice(pool_obj["crew_bts_actions"])
    micro_gesture = pool_obj.get("micro_gesture", "自然微整衣领")

    variant_ids = [s["variant_id"] for s in chosen_shots]
    print(f"  Skeleton  : {cine_cfg['master_skeleton']['id']} (audio={audio_style['id']}, seed={used_seed})", flush=True)
    print(f"  Variants  : {', '.join(variant_ids)}", flush=True)
    print(f"  Wardrobe  : [{outfit['id']}] {outfit['name']}", flush=True)

    multiview_prompt = build_multiview_prompt(analysis, outfit)
    seedance_prompt = build_seedance_prompt(
        analysis, outfit, crew_action, micro_gesture, cine_cfg, audio_style, chosen_shots
    )

    (out_dir / "01_multiview_prompt.txt").write_text(multiview_prompt, encoding="utf-8")
    (out_dir / "prompt.txt").write_text(seedance_prompt, encoding="utf-8")

    # Step 2: Generate [图1] 16:9 3-View Couture Sheet via seedream-5.5
    multiview_out = out_dir / "01_multiview_wardrobe.png"
    if args.multiview:
        src_mv = Path(args.multiview).resolve()
        if src_mv != multiview_out:
            shutil.copyfile(src_mv, multiview_out)
        print(f"[2/4] Using provided [图1] multiview: {multiview_out.name}", flush=True)
    elif args.step in ("image", "all"):
        assert client is not None
        print(f"[2/4] Generating [图1] 16:9 3-View Couture Sheet via {image_model}...", flush=True)
        client.generate_image(image_model, multiview_prompt, [photo_path], multiview_out, size="2560x1440")
        print(f"  Saved: {multiview_out}", flush=True)

    studio_copy = out_dir / "02_studio_red_set.png"
    if studio_path.exists() and studio_path != studio_copy:
        shutil.copyfile(studio_path, studio_copy)

    # Step 3: Direct Seedance 2.5 10s text-free native audio-video generation
    video_info: Dict[str, Any] = {}
    final_logo_video: Path | None = None
    title_meta: Dict[str, Any] = {}
    if args.step in ("video", "all"):
        assert client is not None
        if not multiview_out.exists():
            raise FileNotFoundError(f"Missing [图1] multiview sheet: {multiview_out}")
        if not studio_copy.exists():
            raise FileNotFoundError(f"Missing [图2] studio reference: {studio_path}")

        print(
            f"[3/4] Calling {video_model} ({args.duration}s, 9:16, {args.resolution}, audio=ON, text-free, {audio_style['id']})...",
            flush=True,
        )
        raw_video_out = out_dir / f"raw_{args.duration}s_{audio_style['id']}_{args.resolution}.mp4"
        video_info = client.generate_video_seedance(
            model=video_model,
            prompt=seedance_prompt,
            reference_images=[multiview_out, studio_copy],
            out_path=raw_video_out,
            duration_sec=args.duration,
            ratio="9:16",
            resolution=args.resolution,
            audio=True,
        )
        print(f"  Raw text-free video ready: {raw_video_out}", flush=True)

        # Step 4: Deterministic Python Strict Center-Axis Two-Beat Hard-Cut Official LOGO + Spokesperson Credit
        if not args.no_outro:
            logo_path = Path(args.logo).resolve()
            if not logo_path.exists():
                raise FileNotFoundError(f"Missing official logo PNG: {logo_path}")
            final_logo_video = out_dir / f"final_{args.duration}s_{audio_style['id']}_{args.resolution}_logo.mp4"
            print("[4/4] Hard-cutting center-axis Beat 1 (LOGO) + Beat 2 (Credit) with real shutter SFX...", flush=True)
            _, title_meta = stamp_two_beat_titles_on_last_scene(
                input_video=raw_video_out,
                output_video=final_logo_video,
                logo_path=logo_path,
                signature=args.signature,
                credit_mode=args.credit_mode,
                stamp_at=args.stamp_at,
                beat_gap=args.beat_gap,
                logo_width_ratio=args.logo_width,
                center_y_ratio=args.center_y,
                sfx1_path=Path(args.sfx1).resolve(),
                sfx2_path=Path(args.sfx2).resolve(),
            )
            print(f"  DONE (Final 10s Deliverable, {title_meta}): {final_logo_video}", flush=True)

    manifest = {
        "skill_version": "4.0_single_skeleton_horizontal_library",
        "mode": args.mode,
        "seed": used_seed,
        "master_skeleton": cine_cfg["master_skeleton"]["id"],
        "audio_style": audio_style["id"],
        "selected_shot_variants": variant_ids,
        "models": {"vision": vision_model, "image": image_model, "video": video_model},
        "input_photo": str(photo_path),
        "portrait_analysis": analysis,
        "selected_outfit": {"id": outfit["id"], "name": outfit["name"]},
        "studio_reference": str(studio_path),
        "official_logo": str(Path(args.logo).resolve()) if not args.no_outro else None,
        "title_hardcut_meta": title_meta if title_meta else None,
        "outputs": {
            "multiview_01": str(multiview_out) if multiview_out.exists() else None,
            "studio_02": str(studio_copy) if studio_copy.exists() else None,
            "seedance_prompt": str(out_dir / "prompt.txt"),
            "raw_video": video_info,
            "final_with_logo": str(final_logo_video) if final_logo_video and final_logo_video.exists() else None,
        },
    }
    (out_dir / "run_manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nWhite-box run folder ready: {out_dir}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
