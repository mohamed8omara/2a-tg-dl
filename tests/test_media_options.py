from bot.downloader import _subtitle_options, _audio_tracks, _target_url, lang_name
from bot.formats import audio_format, video_format


def test_threads_post_id():
    from bot.platforms import threads_post_id

    assert threads_post_id("https://www.threads.com/@nba/post/DdXCjhRDeEO") == "DdXCjhRDeEO"
    assert (
        threads_post_id("https://www.threads.net/@user/post/DTUE6rqAHvS/some-slug")
        == "DTUE6rqAHvS"
    )
    assert threads_post_id("https://www.threads.com/@user") is None


def test_threads_uses_embed_url():
    target, extra = _target_url("https://www.threads.com/@nba/post/DdXCjhRDeEO")
    assert target == "https://www.threads.net/@_/post/DdXCjhRDeEO/embed"
    assert extra == {"force_generic_extractor": True}


def test_youtube_url_is_untouched():
    url = "https://www.youtube.com/watch?v=dQw4w9WgXcQ"
    assert _target_url(url) == (url, {})


def test_subtitle_options_prefers_manual_and_sorts():
    info = {
        "subtitles": {"en": [{"ext": "vtt"}], "fr": [{"ext": "vtt"}]},
        "automatic_captions": {"ar": [{"ext": "vtt"}], "en": [{"ext": "vtt"}]},
    }
    subs = _subtitle_options(info)
    codes = [s.code for s in subs]
    assert codes[0] == "ar"
    assert "en" in codes
    assert len([s for s in subs if s.code == "en"]) == 1
    assert [s.auto for s in subs if s.code == "ar"] == [True]


def test_subtitle_options_skips_live_chat():
    info = {"subtitles": {"live_chat": [{"ext": "json"}]}, "automatic_captions": {}}
    assert _subtitle_options(info) == []


def test_audio_tracks_detects_multiple_languages():
    info = {
        "formats": [
            {"vcodec": "none", "acodec": "mp4a", "language": "en", "abr": 128},
            {"vcodec": "none", "acodec": "mp4a", "language": "ar", "abr": 96},
            {"vcodec": "avc1", "acodec": "none", "height": 720},
        ]
    }
    tracks = _audio_tracks(info)
    assert [t.code for t in tracks] == ["en", "ar"]
    assert tracks[0].name == "إنجليزي"


def test_audio_tracks_empty_for_single_language():
    info = {"formats": [{"vcodec": "none", "acodec": "mp4a", "language": "en"}]}
    assert _audio_tracks(info) == []


def test_lang_name_fallback():
    assert lang_name("ar") == "عربي"
    assert lang_name("pt-BR") == "برتغالي"
    assert lang_name("xx") == "xx"


def test_video_format_with_audio_language():
    fmt = video_format(720, audio_lang="ar")
    assert "ba[language=ar]" in fmt
    assert "ba[language=ar][ext=m4a]" in fmt


def test_audio_format_with_language():
    assert audio_format("en").startswith("ba[language=en]")
    assert audio_format() == "bestaudio/best"
