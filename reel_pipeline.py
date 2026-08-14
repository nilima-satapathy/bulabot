"""
Reel → caption + frames → temporary Markdown → LLM analysis.

Pipeline:
  1. Read caption (from Telegram message or CLI arg)
  2. Extract video frames (evenly spaced samples via ffmpeg or OpenCV)
  3. Write a temporary .md file with caption + frame notes/paths
  4. LLM reads that .md and answers the user question

Usage (CLI):
  python reel_pipeline.py --video path.mp4 --caption "Goa sunset stay" --question "Is this a good weekend trip?"
  python reel_pipeline.py --video path.mp4 --out data/temp_reels/my.md

Usage (from bot):
  from reel_pipeline import process_reel_to_md, analyse_md_with_llm
"""

from __future__ import annotations

import argparse
import json
import logging
import os
import shutil
import subprocess
import tempfile
import time
import uuid
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv
from PIL import Image

load_dotenv()

logger = logging.getLogger("reel_pipeline")

# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------

REEL_TEMP_DIR = Path(os.getenv("REEL_TEMP_DIR", "data/temp_reels")).resolve()
REEL_MAX_FRAMES = int(os.getenv("REEL_MAX_FRAMES", "12"))
REEL_FRAME_MAX_SIDE = int(os.getenv("REEL_FRAME_MAX_SIDE", "640"))
REEL_KEEP_MD_SECONDS = int(os.getenv("REEL_KEEP_MD_SECONDS", "3600"))  # 1h
FFMPEG_BIN = os.getenv("FFMPEG_BIN", "ffmpeg").strip() or "ffmpeg"
FFPROBE_BIN = os.getenv("FFPROBE_BIN", "ffprobe").strip() or "ffprobe"


@dataclass
class FrameInfo:
    index: int
    path: Path
    timestamp_sec: float
    width: int
    height: int
    notes: str = ""


@dataclass
class ReelBundle:
    reel_id: str
    caption: str
    video_path: Path | None
    md_path: Path
    frames: list[FrameInfo] = field(default_factory=list)
    work_dir: Path | None = None


# ---------------------------------------------------------------------------
# Frame extraction
# ---------------------------------------------------------------------------

def _which(cmd: str) -> str | None:
    p = shutil.which(cmd)
    if p:
        return p
    # Common Windows winget ffmpeg location pattern
    if cmd.lower() in ("ffmpeg", "ffmpeg.exe"):
        candidates = list(Path(os.environ.get("LOCALAPPDATA", "")).glob(
            "Microsoft/WinGet/Packages/Gyan.FFmpeg*/ffmpeg-*/bin/ffmpeg.exe"
        ))
        if candidates:
            return str(sorted(candidates)[-1])
    if cmd.lower() in ("ffprobe", "ffprobe.exe"):
        candidates = list(Path(os.environ.get("LOCALAPPDATA", "")).glob(
            "Microsoft/WinGet/Packages/Gyan.FFmpeg*/ffmpeg-*/bin/ffprobe.exe"
        ))
        if candidates:
            return str(sorted(candidates)[-1])
    return None


def probe_duration_sec(video_path: Path) -> float | None:
    ffprobe = _which(FFPROBE_BIN) or _which("ffprobe")
    if not ffprobe:
        return None
    try:
        out = subprocess.check_output(
            [
                ffprobe,
                "-v",
                "error",
                "-show_entries",
                "format=duration",
                "-of",
                "json",
                str(video_path),
            ],
            stderr=subprocess.STDOUT,
            text=True,
            timeout=60,
        )
        data = json.loads(out)
        dur = float(data.get("format", {}).get("duration") or 0)
        return dur if dur > 0 else None
    except Exception as exc:  # noqa: BLE001
        logger.warning("ffprobe failed: %s", exc)
        return None


def extract_frames(
    video_path: Path,
    out_dir: Path,
    max_frames: int = REEL_MAX_FRAMES,
) -> list[FrameInfo]:
    """
    Extract evenly spaced frames from a video.

    Uses ffmpeg when available; falls back to OpenCV if installed.
    Not literally every frame of a long reel (that would be huge) —
    samples up to max_frames across the whole duration.
    """
    out_dir.mkdir(parents=True, exist_ok=True)
    max_frames = max(1, min(max_frames, 60))

    ffmpeg = _which(FFMPEG_BIN) or _which("ffmpeg")
    if ffmpeg:
        return _extract_frames_ffmpeg(video_path, out_dir, max_frames, ffmpeg)

    try:
        import cv2  # type: ignore
    except ImportError as exc:
        raise RuntimeError(
            "Need ffmpeg on PATH (preferred) or pip install opencv-python-headless"
        ) from exc

    return _extract_frames_cv2(video_path, out_dir, max_frames)


def _extract_frames_ffmpeg(
    video_path: Path,
    out_dir: Path,
    max_frames: int,
    ffmpeg: str,
) -> list[FrameInfo]:
    duration = probe_duration_sec(video_path)
    # fps so we get ~max_frames over the video; fallback 1 fps then trim
    if duration and duration > 0:
        fps = max(max_frames / duration, 0.05)
    else:
        fps = 0.5

    pattern = out_dir / "frame_%04d.jpg"
    cmd = [
        ffmpeg,
        "-y",
        "-i",
        str(video_path),
        "-vf",
        f"fps={fps:.4f},scale='min({REEL_FRAME_MAX_SIDE},iw)':-2",
        "-q:v",
        "5",
        str(pattern),
    ]
    subprocess.check_call(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=180)

    files = sorted(out_dir.glob("frame_*.jpg"))
    if len(files) > max_frames:
        # Keep evenly spaced subset
        step = len(files) / max_frames
        files = [files[int(i * step)] for i in range(max_frames)]

    frames: list[FrameInfo] = []
    for i, fpath in enumerate(files):
        with Image.open(fpath) as im:
            w, h = im.size
        ts = (i / max(len(files) - 1, 1)) * (duration or 0)
        frames.append(
            FrameInfo(
                index=i + 1,
                path=fpath,
                timestamp_sec=round(ts, 2),
                width=w,
                height=h,
                notes=f"Sampled frame {i + 1}/{len(files)}",
            )
        )
    return frames


def _extract_frames_cv2(
    video_path: Path,
    out_dir: Path,
    max_frames: int,
) -> list[FrameInfo]:
    import cv2  # type: ignore

    cap = cv2.VideoCapture(str(video_path))
    if not cap.isOpened():
        raise RuntimeError(f"Cannot open video: {video_path}")

    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    fps = float(cap.get(cv2.CAP_PROP_FPS) or 0) or 25.0
    if total <= 0:
        # read until end, then re-sample (rare)
        idxs = list(range(max_frames))
    else:
        if total <= max_frames:
            idxs = list(range(total))
        else:
            step = total / max_frames
            idxs = [int(i * step) for i in range(max_frames)]

    frames: list[FrameInfo] = []
    for i, frame_idx in enumerate(idxs):
        cap.set(cv2.CAP_PROP_POS_FRAMES, frame_idx)
        ok, frame = cap.read()
        if not ok or frame is None:
            continue
        # BGR → RGB
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        im = Image.fromarray(rgb)
        im.thumbnail((REEL_FRAME_MAX_SIDE, REEL_FRAME_MAX_SIDE))
        fpath = out_dir / f"frame_{i + 1:04d}.jpg"
        im.save(fpath, format="JPEG", quality=80, optimize=True)
        w, h = im.size
        ts = frame_idx / fps
        frames.append(
            FrameInfo(
                index=i + 1,
                path=fpath,
                timestamp_sec=round(ts, 2),
                width=w,
                height=h,
                notes=f"Frame index {frame_idx}/{total}",
            )
        )
    cap.release()
    return frames


# ---------------------------------------------------------------------------
# Markdown writer
# ---------------------------------------------------------------------------

def write_reel_markdown(
    *,
    reel_id: str,
    caption: str,
    frames: list[FrameInfo],
    md_path: Path,
    video_name: str = "",
    extra_meta: dict | None = None,
) -> Path:
    """Write temporary MD that the LLM will read."""
    md_path.parent.mkdir(parents=True, exist_ok=True)
    lines: list[str] = [
        f"# Temporary reel analysis — `{reel_id}`",
        "",
        f"_Generated: {time.strftime('%Y-%m-%d %H:%M:%S')}_",
        "",
        "## Caption (from Telegram / user)",
        "",
        caption.strip() if caption.strip() else "_(no caption provided)_",
        "",
        "## Video metadata",
        "",
        f"- video_file: `{video_name or 'unknown'}`",
        f"- frame_count_sampled: **{len(frames)}**",
        f"- max_frames_setting: {REEL_MAX_FRAMES}",
    ]
    if extra_meta:
        for k, v in extra_meta.items():
            lines.append(f"- {k}: {v}")
    lines += [
        "",
        "## Frames (sampled across the reel)",
        "",
        "Each block is one visual sample. Paths are local temporary files.",
        "",
    ]
    for fr in frames:
        lines += [
            f"### Frame {fr.index} @ {fr.timestamp_sec}s",
            "",
            f"- path: `{fr.path.as_posix()}`",
            f"- size: {fr.width}x{fr.height}",
            f"- notes: {fr.notes or '—'}",
            f"- image: ![]({fr.path.as_posix()})",
            "",
        ]

    lines += [
        "## Extraction summary for the LLM",
        "",
        "You are reading a temporary markdown dump of a travel reel.",
        "Use the **caption** as the primary place/vibe signal.",
        "Use **frame timestamps/count** as a weak visual signal (images may not be visible to text-only models).",
        "Infer: likely destination/place, vibe tags, activities, stay type, cost band, weekend feasibility.",
        "If unsure, say so once, then ask ALL clarifying questions in one numbered list.",
        "Do not invent live prices or availability.",
        "",
    ]
    md_path.write_text("\n".join(lines), encoding="utf-8")
    return md_path


def process_reel_to_md(
    video_path: Path | str,
    caption: str = "",
    *,
    reel_id: str | None = None,
    work_dir: Path | str | None = None,
    max_frames: int = REEL_MAX_FRAMES,
) -> ReelBundle:
    """
    Full step 1–3: caption + frames → temp MD file.
    """
    video_path = Path(video_path)
    if not video_path.is_file():
        raise FileNotFoundError(video_path)

    reel_id = reel_id or uuid.uuid4().hex[:12]
    if work_dir is None:
        work_dir = REEL_TEMP_DIR / reel_id
    else:
        work_dir = Path(work_dir)
    work_dir.mkdir(parents=True, exist_ok=True)

    frames_dir = work_dir / "frames"
    frames = extract_frames(video_path, frames_dir, max_frames=max_frames)

    # Copy/link video name only (don't always duplicate large file)
    md_path = work_dir / f"reel_{reel_id}.md"
    write_reel_markdown(
        reel_id=reel_id,
        caption=caption,
        frames=frames,
        md_path=md_path,
        video_name=video_path.name,
        extra_meta={
            "source_video": video_path.as_posix(),
            "work_dir": work_dir.as_posix(),
        },
    )

    # Also store raw caption sidecar for easy re-read
    (work_dir / "caption.txt").write_text(caption or "", encoding="utf-8")

    return ReelBundle(
        reel_id=reel_id,
        caption=caption or "",
        video_path=video_path,
        md_path=md_path,
        frames=frames,
        work_dir=work_dir,
    )


def read_md(md_path: Path | str) -> str:
    return Path(md_path).read_text(encoding="utf-8")


def cleanup_old_temp(max_age_sec: int = REEL_KEEP_MD_SECONDS) -> int:
    """Delete old temp reel folders. Returns number removed."""
    if not REEL_TEMP_DIR.exists():
        return 0
    now = time.time()
    removed = 0
    for child in REEL_TEMP_DIR.iterdir():
        try:
            age = now - child.stat().st_mtime
            if age > max_age_sec:
                if child.is_dir():
                    shutil.rmtree(child, ignore_errors=True)
                else:
                    child.unlink(missing_ok=True)
                removed += 1
        except OSError:
            continue
    return removed


# ---------------------------------------------------------------------------
# LLM analysis of MD
# ---------------------------------------------------------------------------

def analyse_md_with_llm(
    md_path: Path | str,
    question: str,
    *,
    system_extra: str = "",
) -> str:
    """
    Step 4–5: load temporary MD and ask the configured LLM.
    Uses same provider env vars as bot.py.
    """
    from openai import OpenAI

    md_text = read_md(md_path)
    # Cap size so we don't blow context
    if len(md_text) > 24000:
        md_text = md_text[:24000] + "\n\n…[truncated for length]…"

    provider = (os.getenv("LLM_PROVIDER") or "groq").strip().lower()
    if provider == "xai":
        provider = "grok"

    system = (
        "You are TravelBot, a couple weekend trip planner.\n"
        "You will be given a TEMPORARY markdown dump of a travel reel "
        "(caption + sampled video frames metadata).\n"
        "Answer the user using that content. Be concise and practical.\n"
        "Extract place, vibe, activities, cost band, weekend fit when possible.\n"
        "When you need more info, ask ALL questions in ONE message as a numbered list "
        "(home city, budget, dates, max travel hours, vibe, transport, deal-breakers). "
        "Do not ask only one question at a time.\n"
        "Never invent live hotel prices.\n"
        + (system_extra or "")
    )
    user_msg = (
        f"## User question\n{question.strip()}\n\n"
        f"## Reel markdown dump\n```markdown\n{md_text}\n```"
    )

    if provider == "gemini":
        import google.generativeai as genai

        key = os.getenv("GEMINI_API_KEY", "").strip()
        model_name = os.getenv("GEMINI_MODEL", "gemini-2.0-flash").strip()
        genai.configure(api_key=key)
        model = genai.GenerativeModel(model_name, system_instruction=system)
        resp = model.generate_content(user_msg)
        return (resp.text or "").strip() or "(empty Gemini reply)"

    # OpenAI-compatible: openai / groq / grok / custom
    if provider == "openai":
        key = os.getenv("OPENAI_API_KEY", "").strip()
        base = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1").strip()
        model = os.getenv("OPENAI_MODEL", "gpt-4o-mini").strip()
    elif provider == "groq":
        key = os.getenv("GROQ_API_KEY", "").strip()
        base = os.getenv("GROQ_BASE_URL", "https://api.groq.com/openai/v1").strip()
        model = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile").strip()
    elif provider == "grok":
        key = os.getenv("XAI_API_KEY", "").strip()
        base = os.getenv("XAI_BASE_URL", "https://api.x.ai/v1").strip()
        model = os.getenv("XAI_MODEL", "grok-4.3").strip()
    elif provider == "custom":
        key = os.getenv("LLM_API_KEY", "").strip()
        base = os.getenv("LLM_BASE_URL", "").strip()
        model = os.getenv("LLM_MODEL", "").strip()
    else:
        raise ValueError(f"Unknown LLM_PROVIDER={provider}")

    client = OpenAI(api_key=key, base_url=base)
    resp = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": user_msg},
        ],
        temperature=0.5,
        max_tokens=900,
    )
    return (resp.choices[0].message.content or "").strip() or "(empty reply)"


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main(argv: list[str] | None = None) -> int:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s | %(message)s")
    parser = argparse.ArgumentParser(description="Reel → MD → LLM travel analysis")
    parser.add_argument("--video", required=True, help="Path to reel/video file")
    parser.add_argument("--caption", default="", help="Caption text from Telegram")
    parser.add_argument(
        "--question",
        default=(
            "Analyse this travel reel. Extract place, vibe, activities, "
            "cost band, weekend feasibility. Then ask ALL planning questions "
            "in one numbered list (home city, budget, dates, max hours, vibe, "
            "transport, deal-breakers)."
        ),
    )
    parser.add_argument("--out", default="", help="Optional MD output path")
    parser.add_argument("--max-frames", type=int, default=REEL_MAX_FRAMES)
    parser.add_argument("--no-llm", action="store_true", help="Only build MD, skip LLM")
    args = parser.parse_args(argv)

    cleanup_old_temp()
    work = None
    if args.out:
        out_path = Path(args.out)
        work = out_path.parent
    bundle = process_reel_to_md(
        args.video,
        caption=args.caption,
        work_dir=work,
        max_frames=args.max_frames,
    )
    if args.out:
        # copy/write to requested path
        target = Path(args.out)
        target.write_text(bundle.md_path.read_text(encoding="utf-8"), encoding="utf-8")
        bundle.md_path = target

    print(f"MD written: {bundle.md_path}")
    print(f"Frames: {len(bundle.frames)}")
    print(f"Caption: {(bundle.caption or '')[:120]!r}")

    if args.no_llm:
        return 0

    answer = analyse_md_with_llm(bundle.md_path, args.question)
    print("\n=== LLM answer ===\n")
    print(answer)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
