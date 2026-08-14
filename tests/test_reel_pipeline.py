"""Unit tests for reel → MD pipeline (no live LLM required)."""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from reel_pipeline import process_reel_to_md, read_md, write_reel_markdown, FrameInfo


def _make_tiny_mp4(path: Path) -> None:
    """Create a short test video with ffmpeg if available."""
    ffmpeg = subprocess.run(["where", "ffmpeg"], capture_output=True, text=True)
    # Use full path discovery via reel_pipeline
    from reel_pipeline import _which

    bin_ffmpeg = _which("ffmpeg")
    if not bin_ffmpeg:
        pytest.skip("ffmpeg not available")
    cmd = [
        bin_ffmpeg,
        "-y",
        "-f",
        "lavfi",
        "-i",
        "color=c=blue:s=320x240:d=2",
        "-f",
        "lavfi",
        "-i",
        "sine=f=440:d=2",
        "-shortest",
        "-c:v",
        "libx264",
        "-pix_fmt",
        "yuv420p",
        "-c:a",
        "aac",
        str(path),
    ]
    subprocess.check_call(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def test_write_markdown_contains_caption(tmp_path: Path) -> None:
    frames = [
        FrameInfo(1, tmp_path / "f1.jpg", 0.0, 100, 100, "test"),
    ]
    (tmp_path / "f1.jpg").write_bytes(b"")  # path only matters for MD text
    md = tmp_path / "out.md"
    write_reel_markdown(
        reel_id="abc",
        caption="Gokarna beach cliff cafe",
        frames=frames,
        md_path=md,
        video_name="x.mp4",
    )
    text = read_md(md)
    assert "Gokarna beach cliff cafe" in text
    assert "Frame 1" in text
    assert "abc" in text


def test_process_reel_to_md_end_to_end(tmp_path: Path) -> None:
    video = tmp_path / "sample.mp4"
    _make_tiny_mp4(video)
    work = tmp_path / "work"
    bundle = process_reel_to_md(
        video,
        caption="Alleppey houseboat sunset",
        work_dir=work,
        max_frames=4,
    )
    assert bundle.md_path.is_file()
    assert bundle.caption == "Alleppey houseboat sunset"
    assert len(bundle.frames) >= 1
    body = read_md(bundle.md_path)
    assert "Alleppey houseboat sunset" in body
    assert "frame_count_sampled" in body
