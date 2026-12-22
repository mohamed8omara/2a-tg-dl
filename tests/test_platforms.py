from bot.platforms import (
    Platform,
    clean_url,
    detect_platform,
    extract_urls,
    youtube_video_id,
)


def test_detect_platform():
    cases = {
        "https://www.youtube.com/watch?v=dQw4w9WgXcQ": Platform.YOUTUBE,
        "https://youtu.be/dQw4w9WgXcQ": Platform.YOUTUBE,
        "https://m.youtube.com/shorts/dQw4w9WgXcQ": Platform.YOUTUBE,
        "https://www.tiktok.com/@user/video/123": Platform.TIKTOK,
        "https://vm.tiktok.com/abc/": Platform.TIKTOK,
        "https://www.instagram.com/reel/Chunk8-jurw/": Platform.INSTAGRAM,
        "https://www.facebook.com/reel/1195289147628387": Platform.FACEBOOK,
        "https://fb.watch/abc123/": Platform.FACEBOOK,
        "https://www.threads.com/@nba/post/DdXCjhRDeEO": Platform.THREADS,
        "https://www.threads.net/@nba/post/DdXCjhRDeEO": Platform.THREADS,
        "https://example.com/video": Platform.OTHER,
        "not a url": Platform.OTHER,
    }
    for url, expected in cases.items():
        assert detect_platform(url) is expected, url


def test_youtube_video_id():
    assert youtube_video_id("https://www.youtube.com/watch?v=dQw4w9WgXcQ") == "dQw4w9WgXcQ"
    assert youtube_video_id("https://youtu.be/dQw4w9WgXcQ?t=10") == "dQw4w9WgXcQ"
    assert youtube_video_id("https://www.youtube.com/shorts/dQw4w9WgXcQ") == "dQw4w9WgXcQ"
    assert youtube_video_id("https://www.youtube.com/@somechannel") is None


def test_clean_url_strips_tracking_keeps_needed():
    cleaned = clean_url("https://www.youtube.com/watch?v=dQw4w9WgXcQ&list=PL123&si=xyz")
    assert cleaned == "https://www.youtube.com/watch?v=dQw4w9WgXcQ"

    cleaned = clean_url("https://www.instagram.com/reel/Chunk8-jurw/?igsh=abc123&utm_source=copy")
    assert cleaned == "https://www.instagram.com/reel/Chunk8-jurw/"


def test_clean_url_rejects_junk():
    assert clean_url("javascript:alert(1)") == ""
    assert clean_url("ftp://example.com/x") == ""


def test_extract_urls_dedupes_and_trims():
    text = (
        "شوف دي https://youtu.be/dQw4w9WgXcQ. "
        "وكمان https://youtu.be/dQw4w9WgXcQ/ "
        "و https://www.tiktok.com/@user/video/123) "
    )
    urls = extract_urls(text)
    assert len(urls) == 2
    assert urls[0] == "https://www.youtube.com/watch?v=dQw4w9WgXcQ"
    assert urls[1].startswith("https://www.tiktok.com/@user/video/123")


def test_extract_urls_limit():
    text = " ".join(f"https://youtu.be/id{i}aaaaaaa" for i in range(5))
    assert len(extract_urls(text, limit=3)) == 3
