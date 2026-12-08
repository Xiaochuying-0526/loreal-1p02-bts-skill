"""Deterministic Python Brand Title Hard-Cut Renderer (v3.3 · Strict Center-Axis Symmetry + Real CC0 Mechanical Shutter Slam SFX).

Renders ZERO-ANIMATION, single-frame hard-cut cinema titles strictly centered along the vertical symmetry axis
(cx = 0.50) onto the clean upper crimson wall of any 10s Seedance 2.5 video (keeps exact 10.0s pacing):
  - Beat 1 (t1, default ~8.15s): Real CC0 mastered giant mechanical shutter + metallic cinema slam
    (assets/sfx/hit1_shutter_slam.wav) + single-frame hard-appear of the pixel-exact official champagne-gold
    L'ORÉAL PARIS 巴黎欧莱雅 transparent PNG dead-center above the subject.
  - Beat 2 (t2 = t1 + 0.85s, default ~9.00s): Real CC0 mastered crisp mechanical shutter-lock impact
    (assets/sfx/hit2_shutter_lock.wav) + single-frame hard-appear of "欧莱雅新春代言人：{signature}" in matching
    metallic champagne gold & SIL-OFL NotoSansSC editorial typography directly centered beneath the LOGO.
"""

from __future__ import annotations

import argparse
import math
import re
import subprocess
import tempfile
import wave
from pathlib import Path
from typing import Optional, Tuple

import imageio_ffmpeg
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont


SKILL_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_LOGO = SKILL_ROOT / "assets" / "brand" / "loreal_official_logo.png"
DEFAULT_SFX1 = SKILL_ROOT / "assets" / "sfx" / "hit1_shutter_slam.wav"
DEFAULT_SFX2 = SKILL_ROOT / "assets" / "sfx" / "hit2_shutter_lock.wav"
DEFAULT_CREDIT_PREFIX = "欧莱雅新春代言人："

FONT_CANDIDATES = [
    SKILL_ROOT / "assets" / "brand" / "custom_credit_font.ttf",
    SKILL_ROOT / "assets" / "brand" / "custom_credit_font.otf",
    Path(r"C:\Windows\Fonts\NotoSansSC-VF.ttf"),
    Path(r"C:\Windows\Fonts\NotoSerifSC-VF.ttf"),
    Path(r"C:\Windows\Fonts\msyhl.ttc"),
    Path(r"C:\Windows\Fonts\STSONG.TTF"),
    Path(r"C:\Windows\Fonts\msyh.ttc"),
    Path("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"),
    Path("/usr/share/fonts/truetype/noto/NotoSansSC-Regular.ttf"),
]


def probe_video_stream(video_path: Path) -> Tuple[int, int, float, int, float]:
    """Probes width, height, fps, audio sample rate, and duration (sec) using bundled FFmpeg."""
    exe = imageio_ffmpeg.get_ffmpeg_exe()
    info = subprocess.run(
        [exe, "-i", str(video_path)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="ignore",
    ).stderr

    w, h, fps, sr, dur = 720, 1280, 24.0, 44100, 10.0
    for line in info.splitlines():
        if "Duration:" in line:
            m_dur = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", line)
            if m_dur:
                dur = int(m_dur.group(1)) * 3600 + int(m_dur.group(2)) * 60 + float(m_dur.group(3))
        elif "Video:" in line:
            m_wh = re.search(r",\s*(\d{3,4})x(\d{3,4})\b", line)
            if m_wh:
                w, h = int(m_wh.group(1)), int(m_wh.group(2))
            m_fps = re.search(r"(\d+(?:\.\d+)?)\s*fps", line)
            if m_fps:
                fps = float(m_fps.group(1))
        elif "Audio:" in line:
            m_sr = re.search(r"(\d{4,6})\s*Hz", line)
            if m_sr:
                sr = int(m_sr.group(1))
    return w, h, fps, sr, dur


def _resolve_credit_font(px_size: int, font_override: Optional[Path] = None) -> ImageFont.FreeTypeFont:
    candidates = ([font_override] if font_override else []) + FONT_CANDIDATES
    for fp in candidates:
        if fp and fp.exists():
            font = ImageFont.truetype(str(fp), size=px_size)
            try:
                axes = font.get_variation_axes()
                if axes:
                    font.set_variation_by_axes([380])
            except Exception:
                pass
            return font
    raise FileNotFoundError("No usable Chinese TrueType/OpenType font found for credit rendering.")


def _sample_tail_frames(video_path: Path, start_t: float, end_t: float, sample_fps: int = 10) -> np.ndarray:
    """Extracts lightweight 90x160 RGB frames over [start_t, end_t] for center-axis crimson wall check."""
    tw, th = 90, 160
    span_t = max(0.2, end_t - start_t)
    exe = imageio_ffmpeg.get_ffmpeg_exe()
    cmd = [
        exe, "-loglevel", "error",
        "-ss", f"{start_t:.3f}", "-t", f"{span_t:.3f}",
        "-i", str(video_path),
        "-vf", f"fps={sample_fps},scale={tw}:{th}",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-",
    ]
    res = subprocess.run(cmd, capture_output=True)
    if res.returncode != 0 or not res.stdout:
        return np.empty((0, th, tw, 3), dtype=np.uint8)
    frame_bytes = tw * th * 3
    n_frames = len(res.stdout) // frame_bytes
    if n_frames <= 0:
        return np.empty((0, th, tw, 3), dtype=np.uint8)
    return np.frombuffer(res.stdout[: n_frames * frame_bytes], dtype=np.uint8).reshape((n_frames, th, tw, 3))


def _crimson_mask(frames: np.ndarray) -> np.ndarray:
    f = frames.astype(np.float32)
    r, g, b = f[:, :, :, 0], f[:, :, :, 1], f[:, :, :, 2]
    return (r > 65.0) & (r > g * 1.65) & (r > b * 1.65) & ((r - np.maximum(g, b)) > 30.0)


def detect_center_axis_timing_and_height(
    video_path: Path,
    dur: float,
    logo_aspect: float,
    video_w: int,
    video_h: int,
    stamp_at: Optional[float] = None,
    beat_gap: float = 0.85,
    logo_width_ratio: float = 0.56,
    preferred_cy: float = 0.30,
    has_credit: bool = True,
) -> Tuple[float, float, float, float]:
    """Determines (t1, t2, cy_ratio, width_ratio) strictly locked to center-axis symmetry (cx = 0.50)."""
    sample_fps = 10
    scan_start = max(0.0, dur - 2.8)
    frames = _sample_tail_frames(video_path, scan_start, dur, sample_fps=sample_fps)

    # 1. Pick t1 (Beat 1) and t2 (Beat 2) inside the stable final wide shot
    default_t1 = max(0.0, round(dur - (beat_gap + 1.00), 2))  # ~8.15s on 10.0s clip
    if stamp_at is not None:
        t1 = max(0.0, min(float(stamp_at), max(0.0, dur - 1.10)))
    elif len(frames) >= 6:
        diffs = [0.0] + [
            float(np.abs(frames[i].astype(np.float32) - frames[i - 1].astype(np.float32)).mean())
            for i in range(1, len(frames))
        ]
        # Snap cleanly if a major cut into the final wide shot lands in [dur-2.4s, dur-1.5s]
        lo_t, hi_t = dur - 2.40, dur - 1.50
        cut_t = None
        best_diff = 15.0
        for i in range(1, len(frames) - 1):
            ti = scan_start + i / sample_fps
            if lo_t <= ti <= hi_t and diffs[i] > best_diff:
                best_diff = diffs[i]
                cut_t = ti
        if cut_t is not None and (dur - cut_t) >= 1.50:
            t1 = round(cut_t + 0.08, 2)
        else:
            t1 = default_t1
    else:
        t1 = default_t1

    t2 = round(min(t1 + beat_gap, dur - 0.78), 2)
    if t2 <= t1 + 0.45:
        t1 = max(0.0, round(dur - 1.55, 2))
        t2 = round(t1 + 0.75, 2)

    # 2. Strictly along cx = 0.50, choose the cleanest centered vertical height cy above subject's head
    if len(frames) < 2:
        return t1, t2, preferred_cy, logo_width_ratio

    idx_start = max(0, min(len(frames) - 1, int(round((t1 - scan_start) * sample_fps))))
    hold_frames = frames[idx_start:]
    safe_map = (_crimson_mask(hold_frames).mean(axis=0) >= 0.88).astype(np.float32)
    th, tw = safe_map.shape

    def eval_center_box(cy: float, w_ratio: float) -> float:
        logo_h_norm = (w_ratio * video_w / logo_aspect) / video_h
        extra_h_norm = logo_h_norm * 0.46 if has_credit else 0.0
        tot_h = logo_h_norm + extra_h_norm
        x1 = int(round((0.50 - w_ratio / 2 - 0.015) * tw))
        x2 = int(round((0.50 + w_ratio / 2 + 0.015) * tw))
        y1 = int(round((cy - logo_h_norm / 2 - 0.015) * th))
        y2 = int(round((cy - logo_h_norm / 2 + tot_h + 0.025) * th))
        if x1 < 4 or x2 > tw - 4 or y1 < 6 or y2 > th - 8:
            return -1.0
        return float(safe_map[y1:y2, x1:x2].mean())

    # Search centered vertical heights preferring aesthetic golden-upper-third (0.28..0.34), lifting if head is high
    best_cy, best_w, best_score = preferred_cy, logo_width_ratio, -1.0
    for w_try in (logo_width_ratio, max(0.48, logo_width_ratio - 0.04)):
        for cy_try in (preferred_cy, 0.32, 0.28, 0.34, 0.25, 0.22, 0.36, 0.19, 0.16):
            purity = eval_center_box(cy_try, w_try)
            if purity >= 0.96:
                return t1, t2, cy_try, w_try
            if purity > best_score:
                best_score = purity
                best_cy, best_w = cy_try, w_try

    return t1, t2, best_cy, best_w


def _load_wav_stereo(path: Path, sr: int) -> np.ndarray:
    exe = imageio_ffmpeg.get_ffmpeg_exe()
    res = subprocess.run(
        [exe, "-loglevel", "error", "-i", str(path), "-ar", str(sr), "-ac", "2", "-f", "s16le", "-"],
        capture_output=True,
        check=True,
    )
    return np.frombuffer(res.stdout, dtype=np.int16).reshape(-1, 2).astype(np.float64) / 32768.0


def build_two_beat_sfx_track(
    out_wav: Path,
    total_dur: float,
    t1: float,
    t2: Optional[float],
    sfx1_path: Path,
    sfx2_path: Path,
    sr: int = 44100,
) -> Path:
    """Places real mastered WAV SFX assets sample-accurately at t1 (Beat 1) and t2 (Beat 2)."""
    if not sfx1_path.exists():
        raise FileNotFoundError(f"Missing Beat 1 SFX WAV asset: {sfx1_path}")
    if t2 is not None and not sfx2_path.exists():
        raise FileNotFoundError(f"Missing Beat 2 SFX WAV asset: {sfx2_path}")

    n_total = int(round((total_dur + 0.15) * sr))
    mix = np.zeros((n_total, 2), dtype=np.float64)

    def place_clip(wav_path: Path, start_sec: float, gain: float) -> None:
        clip = _load_wav_stereo(wav_path, sr)
        i0 = int(round(start_sec * sr))
        m = min(len(clip), n_total - i0)
        if m > 0 and i0 >= 0:
            mix[i0 : i0 + m] += clip[:m] * gain

    place_clip(sfx1_path, t1, gain=1.00)
    if t2 is not None:
        place_clip(sfx2_path, t2, gain=0.96)

    # Gentle soft safety limit so combined resonance never digitally clips
    mix = np.tanh(mix * 1.05)
    mix = np.clip(mix, -0.98, 0.98)
    pcm = (mix * 32767.0).astype(np.int16)
    with wave.open(str(out_wav), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())
    return out_wav


def _render_gold_credit_strip(
    text: str,
    target_font_px: int,
    max_width_px: int,
    font_override: Optional[Path] = None,
) -> Image.Image:
    """Renders optically centered tracked Chinese credit text in L'Oreal's exact champagne-gold gradient."""
    px = max(12, target_font_px)
    while True:
        font = _resolve_credit_font(px, font_override)
        base_track = max(1, int(round(px * 0.18)))
        chars = list(text)
        glyphs = []
        min_top, max_bot = 9999, -9999
        for idx, ch in enumerate(chars):
            bb = font.getbbox(ch)
            cw = max(2, bb[2] - bb[0])
            # Optical horizontal symmetry for Chinese colon '：' so both sides have balanced breathing space
            extra_before = int(round(base_track * 0.5)) if ch in ("：", ":") and idx > 0 else 0
            extra_after = int(round(base_track * 0.5)) if ch in ("：", ":") and idx < len(chars) - 1 else 0
            glyphs.append((ch, cw, bb[0], extra_before, extra_after))
            min_top = min(min_top, bb[1])
            max_bot = max(max_bot, bb[3])
        total_w = sum(g[1] + g[3] + g[4] for g in glyphs) + base_track * max(0, len(glyphs) - 1)
        if total_w <= max_width_px or px <= 12:
            break
        px = max(12, int(px * 0.92))

    pad = 8
    img_w = total_w + pad * 2
    img_h = max(16, (max_bot - min_top) + pad * 2)

    mask = Image.new("L", (img_w, img_h), 0)
    draw = ImageDraw.Draw(mask)
    x_cur = pad
    for ch, cw, x_off, eb, ea in glyphs:
        x_cur += eb
        draw.text((x_cur - x_off, pad - min_top), ch, fill=255, font=font)
        x_cur += cw + ea + base_track

    # Metallic champagne-gold vertical gradient sampled to match loreal_official_logo.png
    grad = np.zeros((img_h, img_w, 4), dtype=np.uint8)
    y_norm = np.linspace(0.0, 1.0, img_h, dtype=np.float32)[:, None]
    grad[:, :, 0] = np.clip(255.0 - 28.0 * (y_norm ** 1.15), 0, 255).astype(np.uint8)
    grad[:, :, 1] = np.clip(243.0 - 62.0 * (y_norm ** 1.10), 0, 255).astype(np.uint8)
    grad[:, :, 2] = np.clip(198.0 - 102.0 * (y_norm ** 1.00), 0, 255).astype(np.uint8)
    grad[:, :, 3] = np.array(mask, dtype=np.uint8)
    return Image.fromarray(grad, mode="RGBA")


def _compose_shadowed_layer(canvas: Image.Image, fg: Image.Image, x: int, y: int, blur_r: float) -> None:
    pad = int(math.ceil(blur_r * 3)) + 4
    w_fg, h_fg = fg.size
    alpha_ch = fg.split()[3]
    shadow = Image.new("RGBA", (w_fg + pad * 2, h_fg + pad * 2), (0, 0, 0, 0))
    shadow_core = Image.new("RGBA", (w_fg, h_fg), (22, 2, 4, 138))
    shadow.paste(shadow_core, (pad, pad + max(2, int(round(blur_r * 0.45)))), mask=alpha_ch)
    shadow = shadow.filter(ImageFilter.GaussianBlur(radius=blur_r))
    canvas.alpha_composite(shadow, (x - pad, y - pad))
    canvas.alpha_composite(fg, (x, y))


def _build_centered_title_pngs(
    logo_png_out: Path,
    credit_png_out: Optional[Path],
    logo_path: Path,
    w: int,
    h: int,
    cy_ratio: float,
    logo_width_ratio: float,
    credit_text: Optional[str],
    credit_mode: str = "stack",
    font_override: Optional[Path] = None,
) -> None:
    """Builds strictly center-axis symmetric (cx = 0.50) transparent PNG overlays for single-frame hard-cut."""
    logo_src = Image.open(logo_path).convert("RGBA")
    lw = max(24, int(round(w * logo_width_ratio)))
    lh = max(16, int(round(lw * logo_src.height / logo_src.width)))
    logo_resized = logo_src.resize((lw, lh), Image.Resampling.LANCZOS)
    blur_r = max(2.5, w * 0.0075)

    # Strictly dead-center horizontal symmetry
    lx = (w - lw) // 2
    ly = int(round(h * cy_ratio - lh / 2))

    # Beat 1 PNG: Official L'Oreal Paris transparent champagne-gold LOGO
    c1 = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    _compose_shadowed_layer(c1, logo_resized, lx, ly, blur_r)
    c1.save(logo_png_out)

    # Beat 2 PNG: Strictly dead-center "欧莱雅新春代言人：{signature}"
    if credit_text and credit_png_out is not None:
        c2 = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        if credit_mode == "replace":
            font_px = max(16, int(round(w * 0.056)))
            credit_strip = _render_gold_credit_strip(credit_text, font_px, int(w * 0.82), font_override)
            tx = (w - credit_strip.width) // 2
            ty = int(round(h * cy_ratio - credit_strip.height / 2))
        else:
            font_px = max(14, int(round(w * 0.043)))
            credit_strip = _render_gold_credit_strip(credit_text, font_px, int(w * 0.80), font_override)
            gap_y = max(12, int(round(lh * 0.26)))
            tx = (w - credit_strip.width) // 2
            ty = ly + lh + gap_y
        _compose_shadowed_layer(c2, credit_strip, tx, ty, blur_r * 0.85)
        c2.save(credit_png_out)


def stamp_two_beat_titles_on_last_scene(
    input_video: Path,
    output_video: Path,
    logo_path: Path = DEFAULT_LOGO,
    signature: Optional[str] = "署名",
    credit_prefix: str = DEFAULT_CREDIT_PREFIX,
    credit_mode: str = "stack",
    stamp_at: Optional[float] = None,
    beat_gap: float = 0.85,
    logo_width_ratio: float = 0.56,
    center_y_ratio: float = 0.30,
    sfx1_path: Path = DEFAULT_SFX1,
    sfx2_path: Path = DEFAULT_SFX2,
    font_override: Optional[Path] = None,
) -> Tuple[Path, dict]:
    """Hard-cuts strictly center-axis symmetrical Beat 1 (LOGO) & Beat 2 (Credit) with real CC0 Shutter Slam SFX."""
    input_video = Path(input_video).resolve()
    output_video = Path(output_video).resolve()
    logo_path = Path(logo_path).resolve()
    sfx1_path = Path(sfx1_path).resolve()
    sfx2_path = Path(sfx2_path).resolve()
    output_video.parent.mkdir(parents=True, exist_ok=True)

    w, h, fps, sr, dur = probe_video_stream(input_video)
    logo_img = Image.open(logo_path)
    logo_aspect = logo_img.width / max(1, logo_img.height)
    credit_text = f"{credit_prefix}{signature.strip()}" if (signature and signature.strip()) else None

    t1, t2, cy_use, w_use = detect_center_axis_timing_and_height(
        video_path=input_video,
        dur=dur,
        logo_aspect=logo_aspect,
        video_w=w,
        video_h=h,
        stamp_at=stamp_at,
        beat_gap=beat_gap,
        logo_width_ratio=logo_width_ratio,
        preferred_cy=center_y_ratio,
        has_credit=(credit_text is not None and credit_mode == "stack"),
    )
    t2_active = t2 if credit_text else None
    exe = imageio_ffmpeg.get_ffmpeg_exe()

    with tempfile.TemporaryDirectory() as tmpd:
        td = Path(tmpd)
        logo_ov = td / "beat1_logo.png"
        credit_ov = td / "beat2_credit.png" if credit_text else None
        sfx_wav = td / "two_beat_shutter_slam.wav"

        _build_centered_title_pngs(
            logo_png_out=logo_ov,
            credit_png_out=credit_ov,
            logo_path=logo_path,
            w=w,
            h=h,
            cy_ratio=cy_use,
            logo_width_ratio=w_use,
            credit_text=credit_text,
            credit_mode=credit_mode,
            font_override=font_override,
        )
        build_two_beat_sfx_track(
            out_wav=sfx_wav,
            total_dur=dur,
            t1=t1,
            t2=t2_active,
            sfx1_path=sfx1_path,
            sfx2_path=sfx2_path,
            sr=sr,
        )

        # Gently duck original tail bed from t1 onward (keeps footsteps/air while letting cinema shutter slams shine)
        duck_expr = f"if(lt(t,{max(0.0, t1 - 0.04):.3f}),0.95,0.45)"

        if credit_ov is not None:
            logo_enable = f"between(t,{t1:.4f},{t2 - 0.001:.4f})" if credit_mode == "replace" else f"gte(t,{t1:.4f})"
            filter_complex = (
                f"[0:v]setsar=1[v0];"
                f"[v0][1:v]overlay=0:0:enable='{logo_enable}'[v1];"
                f"[v1][2:v]overlay=0:0:enable='gte(t,{t2:.4f})'[v];"
                f"[0:a]aformat=sample_rates={sr}:channel_layouts=stereo,volume='{duck_expr}':eval=frame[a0];"
                f"[3:a]aformat=sample_rates={sr}:channel_layouts=stereo,volume=1.08[ap];"
                f"[a0][ap]amix=inputs=2:duration=first:dropout_transition=0:normalize=0,alimiter=limit=0.96[a]"
            )
            cmd = [
                exe, "-y", "-loglevel", "error",
                "-i", str(input_video),
                "-i", str(logo_ov),
                "-i", str(credit_ov),
                "-i", str(sfx_wav),
                "-filter_complex", filter_complex,
                "-map", "[v]", "-map", "[a]",
                "-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "fast", "-crf", "17",
                "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart",
                str(output_video),
            ]
        else:
            filter_complex = (
                f"[0:v]setsar=1[v0];"
                f"[v0][1:v]overlay=0:0:enable='gte(t,{t1:.4f})'[v];"
                f"[0:a]aformat=sample_rates={sr}:channel_layouts=stereo,volume='{duck_expr}':eval=frame[a0];"
                f"[2:a]aformat=sample_rates={sr}:channel_layouts=stereo,volume=1.08[ap];"
                f"[a0][ap]amix=inputs=2:duration=first:dropout_transition=0:normalize=0,alimiter=limit=0.96[a]"
            )
            cmd = [
                exe, "-y", "-loglevel", "error",
                "-i", str(input_video),
                "-i", str(logo_ov),
                "-i", str(sfx_wav),
                "-filter_complex", filter_complex,
                "-map", "[v]", "-map", "[a]",
                "-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "fast", "-crf", "17",
                "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart",
                str(output_video),
            ]

        res = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="ignore")
        if res.returncode != 0:
            raise RuntimeError(f"FFmpeg two-beat title composite failed: {res.stderr}")

    meta = {
        "beat1_logo_sec": t1,
        "beat2_credit_sec": t2_active,
        "credit_text": credit_text,
        "credit_mode": credit_mode,
        "cx_ratio": 0.50,
        "cy_ratio": round(cy_use, 3),
        "logo_width_ratio": round(w_use, 3),
        "sfx1": sfx1_path.name,
        "sfx2": sfx2_path.name if t2_active is not None else None,
    }
    return output_video, meta


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Strict Center-Axis Two-Beat Hard-Cut Official LOGO + Spokesperson Credit with Real Mechanical Shutter Slam SFX"
    )
    parser.add_argument("--input", required=True, help="Input clean text-free MP4 from Seedance 2.5")
    parser.add_argument("--output", required=True, help="Output 10s MP4 with center-axis two-beat hard-cut titles")
    parser.add_argument("--logo", default=str(DEFAULT_LOGO), help="Transparent official logo PNG")
    parser.add_argument("--sfx1", default=str(DEFAULT_SFX1), help="Beat 1 WAV asset (default: hit1_shutter_slam.wav)")
    parser.add_argument("--sfx2", default=str(DEFAULT_SFX2), help="Beat 2 WAV asset (default: hit2_shutter_lock.wav)")
    parser.add_argument(
        "--signature",
        default="署名",
        help="User signature appended after '欧莱雅新春代言人：' (pass '' to render LOGO only)",
    )
    parser.add_argument("--credit-prefix", default=DEFAULT_CREDIT_PREFIX, help="Credit prefix (default: 欧莱雅新春代言人：)")
    parser.add_argument(
        "--credit-mode",
        default="stack",
        choices=["stack", "replace"],
        help="stack=keep LOGO above and stamp credit below on Beat 2 (default); replace=switch LOGO to credit on Beat 2",
    )
    parser.add_argument("--stamp-at", type=float, default=None, help="Exact Beat 1 timestamp (sec), default auto ~8.15s")
    parser.add_argument("--beat-gap", type=float, default=0.85, help="Seconds between Beat 1 (LOGO) and Beat 2 (Credit)")
    parser.add_argument("--logo-width", type=float, default=0.56, help="Preferred LOGO width ratio (default 0.56)")
    parser.add_argument("--center-y", type=float, default=0.30, help="Preferred LOGO vertical center ratio (default 0.30)")
    parser.add_argument("--font", default=None, help="Optional custom TrueType/OpenType Chinese font path")
    args = parser.parse_args()

    out, meta = stamp_two_beat_titles_on_last_scene(
        input_video=Path(args.input),
        output_video=Path(args.output),
        logo_path=Path(args.logo),
        signature=args.signature,
        credit_prefix=args.credit_prefix,
        credit_mode=args.credit_mode,
        stamp_at=args.stamp_at,
        beat_gap=args.beat_gap,
        logo_width_ratio=args.logo_width,
        center_y_ratio=args.center_y,
        sfx1_path=Path(args.sfx1),
        sfx2_path=Path(args.sfx2),
        font_override=Path(args.font) if args.font else None,
    )
    print(f"OK {meta}: {out}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
