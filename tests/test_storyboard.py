from io import BytesIO
from pathlib import Path
from unittest.mock import MagicMock

from PIL import Image

from valorant_vod_db.storyboard import (
    prepare_storyboard_frames,
    select_best_storyboard,
    slice_storyboard_frames,
)


def test_select_best_storyboard():
    formats = [
        {"format_id": "18", "vcodec": "avc1", "width": 640, "height": 360},
        {
            "format_id": "sb2",
            "vcodec": "images",
            "format_note": "storyboard",
            "width": 80,
            "height": 45,
            "fragments": [{"url": "https://example.com/sb2.jpg"}],
        },
        {
            "format_id": "sb0",
            "vcodec": "images",
            "format_note": "storyboard",
            "width": 320,
            "height": 180,
            "fragments": [{"url": "https://example.com/sb0.jpg"}],
        },
    ]
    best = select_best_storyboard(formats)
    assert best is not None
    assert best["format_id"] == "sb0"


def test_slice_storyboard_frames(tmp_path: Path, monkeypatch):
    # Create a synthetic 3x3 sprite sheet (960x540)
    sheet = Image.new("RGB", (960, 540), color=(30, 120, 200))
    buf = BytesIO()
    sheet.save(buf, format="JPEG")
    img_bytes = buf.getvalue()

    mock_resp = MagicMock()
    mock_resp.content = img_bytes
    mock_resp.raise_for_status = MagicMock()
    monkeypatch.setattr("valorant_vod_db.storyboard.requests.get", lambda *a, **kw: mock_resp)

    sb_fmt = {
        "rows": 3,
        "columns": 3,
        "fragments": [{"url": f"https://example.com/M{i}.jpg"} for i in range(6)],
    }
    frames, status = slice_storyboard_frames("vid123", sb_fmt, tmp_path, num_frames=3)
    assert status == "ok"
    assert len(frames) == 3
    for fpath in frames:
        p = Path(fpath)
        assert p.exists()
        with Image.open(p) as im:
            assert im.size == (320, 180)


def test_prepare_storyboard_unavailable(tmp_path: Path):
    frames, status = prepare_storyboard_frames(
        "vid_missing", tmp_path, cached_storyboards=[], num_frames=4
    )
    assert frames == []
    assert status.startswith("storyboard_unavailable:")
