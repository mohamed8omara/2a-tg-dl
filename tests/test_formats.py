from bot.formats import (
    QUALITY_LADDER,
    audio_label,
    build_options,
    estimate_audio_bytes,
    estimate_sizes,
    human_size,
    next_lower,
    size_suffix,
    video_format,
)


def test_ladder_steps_down():
    assert next_lower(1080) == 720
    assert next_lower(720) == 480
    assert next_lower(480) == 360
    assert next_lower(360) is None


def test_video_format_mentions_height():
    assert "height<=720" in video_format(720)
    assert "height<=720" in video_format(720, need_ffmpeg=False)


def test_human_size():
    assert human_size(0) == "؟"
    assert human_size(900) == "900 B"
    assert human_size(1536) == "1.5 KB"
    assert human_size(50 * 1024 * 1024) == "50.0 MB"


def test_estimate_sizes_adds_audio():
    info = {
        "formats": [
            {"height": 720, "vcodec": "avc1", "filesize": 10_000_000},
            {"height": 360, "vcodec": "avc1", "filesize": 4_000_000},
            {"height": None, "vcodec": "none", "acodec": "mp4a", "filesize": 1_000_000},
        ]
    }
    sizes = estimate_sizes(info)
    assert sizes[720] == 11_000_000
    assert sizes[480] == 5_000_000  # best stream at or below 480 is the 360 one
    assert sizes[360] == 5_000_000


def test_build_options_labels():
    options = build_options({720: 30 * 1024 * 1024})
    assert [o.height for o in options] == list(QUALITY_LADDER)
    assert options[1].label == "🎬 720p (≈ 30.0 MB)"
    assert "1080p" in options[0].label


def test_unknown_size_label():
    options = build_options({})
    assert options[0].label == "🎬 1080p (الحجم غير معروف)"
    assert size_suffix(None) == "(الحجم غير معروف)"


def test_audio_label_with_and_without_size():
    assert audio_label(4_300_000) == "🎵 MP3 صوت (≈ 4.1 MB)"
    assert audio_label(None) == "🎵 MP3 صوت (الحجم غير معروف)"


def test_estimate_audio_bytes_from_duration():
    # 200 seconds at 192 kbps = 200 * 24000 bytes
    assert estimate_audio_bytes({"duration": 200}) == 4_800_000


def test_estimate_from_bitrate_when_size_missing():
    info = {
        "duration": 10,
        "formats": [
            {"height": 720, "vcodec": "avc1", "tbr": 800},
            {"height": None, "vcodec": "none", "acodec": "mp4a", "tbr": 128},
        ],
    }
    sizes = estimate_sizes(info)
    # video: 800 kbps * 10 s / 8 = 1,000,000 bytes, audio: 128 kbps -> 160,000
    assert sizes[720] == 1_160_000
