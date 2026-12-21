"""Guards that only matter once the app leaves a laptop."""

import shutil
import subprocess

import pytest
from PIL import Image

from app.core.config import Settings
from app.services import thumbnails
from app.services.storage import bucket_cors_rules

STRONG_SECRET = "x" * 48
STRONG_PASSWORD = "a-long-admin-password"


def _settings(**overrides) -> Settings:
    # _env_file=None: judge only what the test passes, not the developer's .env.
    return Settings(_env_file=None, **overrides)


def test_production_refuses_the_shipped_jwt_secret():
    with pytest.raises(ValueError, match="JWT_SECRET"):
        _settings(
            ENV="production",
            JWT_SECRET="change-me-in-production",
            FIRST_ADMIN_PASSWORD=STRONG_PASSWORD,
        )


def test_production_refuses_a_short_jwt_secret():
    with pytest.raises(ValueError, match="JWT_SECRET"):
        _settings(ENV="production", JWT_SECRET="short", FIRST_ADMIN_PASSWORD=STRONG_PASSWORD)


def test_production_refuses_the_readme_admin_password():
    with pytest.raises(ValueError, match="FIRST_ADMIN_PASSWORD"):
        _settings(ENV="production", JWT_SECRET=STRONG_SECRET, FIRST_ADMIN_PASSWORD="changeme123")


def test_production_starts_with_real_secrets():
    settings = _settings(
        ENV="production", JWT_SECRET=STRONG_SECRET, FIRST_ADMIN_PASSWORD=STRONG_PASSWORD
    )
    assert settings.ENV == "production"


def test_local_dev_still_runs_on_defaults():
    settings = _settings(
        ENV="local", JWT_SECRET="change-me-in-production", FIRST_ADMIN_PASSWORD="changeme123"
    )
    assert settings.ENV == "local"


def test_r2_cors_exposes_etag_for_multipart_uploads():
    rule = bucket_cors_rules(["https://seva.example.in"])["CORSRules"][0]
    assert "PUT" in rule["AllowedMethods"]
    assert rule["ExposeHeaders"] == ["ETag"]
    assert rule["AllowedOrigins"] == ["https://seva.example.in"]


def test_image_thumbnail_is_small_and_respects_exif_rotation(tmp_path):
    source = tmp_path / "portrait.jpg"
    exif = Image.Exif()
    exif[0x0112] = 6  # "rotate 90 CW" - how phones store portrait photos
    Image.new("RGB", (4000, 3000), "white").save(source, exif=exif)

    thumb, width, height = thumbnails._image_thumbnail(str(source))

    assert (width, height) == (3000, 4000)  # the orientation people see
    out = tmp_path / "thumb.jpg"
    out.write_bytes(thumb)
    with Image.open(out) as img:
        assert max(img.size) <= thumbnails.THUMB_MAX_EDGE
        assert img.height > img.width


needs_ffmpeg = pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="ffmpeg not installed")


def _make_clip(path, seconds: float, pix_fmt: str = "yuv420p", size: str = "1280x720") -> None:
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-loglevel",
            "error",
            "-f",
            "lavfi",
            "-i",
            f"testsrc=duration={seconds}:size={size}:rate=10",
            "-pix_fmt",
            pix_fmt,
            str(path),
        ],
        check=True,
    )


@needs_ffmpeg
@pytest.mark.parametrize(
    "pix_fmt",
    [
        "yuv420p",  # ordinary phone video
        "yuv444p",  # screen recordings, some cameras
        "yuv422p",  # pro cameras
        "yuv420p10le",  # iPhone HDR - the JPEG encoder refuses 10-bit outright
    ],
)
async def test_video_thumbnail_handles_real_world_pixel_formats(tmp_path, pix_fmt):
    clip = tmp_path / f"{pix_fmt}.mp4"
    _make_clip(clip, 2, pix_fmt=pix_fmt, size="1920x1080")
    thumb = await thumbnails._video_thumbnail(str(clip))
    assert thumb and thumb[:2] == b"\xff\xd8", f"no thumbnail for {pix_fmt}"


@needs_ffmpeg
async def test_video_thumbnail_reads_one_frame(tmp_path):
    clip = tmp_path / "clip.mp4"
    _make_clip(clip, 3)
    thumb = await thumbnails._video_thumbnail(str(clip))
    assert thumb and thumb[:2] == b"\xff\xd8"  # JPEG magic


@needs_ffmpeg
async def test_video_shorter_than_one_second_still_gets_a_thumbnail(tmp_path):
    clip = tmp_path / "blink.mp4"
    _make_clip(clip, 0.5)
    assert await thumbnails._video_thumbnail(str(clip))


async def test_unreadable_video_returns_none_instead_of_raising(tmp_path):
    junk = tmp_path / "not-a-video.mp4"
    junk.write_bytes(b"definitely not a video")
    assert await thumbnails._video_thumbnail(str(junk)) is None
