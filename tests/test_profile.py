"""tests rio_cogeo.profiles."""

from concurrent.futures import ThreadPoolExecutor
from threading import Event

import pytest

from rio_cogeo.profiles import COGProfiles, DEFLATEProfile, cog_profiles


def test_profiles_jpeg():
    """Should work as expected (return jpeg profile)."""
    profile = cog_profiles.get("jpeg")
    assert profile["tiled"]
    assert profile["compress"] == "JPEG"
    assert profile["blockxsize"] == 512
    assert profile["blockysize"] == 512
    assert profile["photometric"] == "YCbCr"
    assert profile["interleave"] == "pixel"

    profile = cog_profiles.get("JPEG")
    assert profile["compress"] == "JPEG"


def test_profiles_webp():
    """Should work as expected (return webp profile)."""
    profile = cog_profiles.get("webp")
    assert profile["tiled"]
    assert profile["compress"] == "WEBP"
    assert profile["blockxsize"] == 512
    assert profile["blockysize"] == 512
    assert profile["interleave"] == "pixel"


def test_profiles_lzw():
    """Should work as expected (return lzw profile)."""
    profile = cog_profiles.get("lzw")
    assert profile["tiled"]
    assert profile["compress"] == "LZW"
    assert profile["blockxsize"] == 512
    assert profile["blockysize"] == 512
    assert profile["interleave"] == "pixel"


def test_profiles_deflate():
    """Should work as expected (return deflate profile)."""
    profile = cog_profiles.get("deflate")
    assert profile["tiled"]
    assert profile["compress"] == "DEFLATE"
    assert profile["blockxsize"] == 512
    assert profile["blockysize"] == 512
    assert profile["interleave"] == "pixel"


def test_profiles_packbits():
    """Should work as expected (return packbits profile)."""
    profile = cog_profiles.get("packbits")
    assert profile["tiled"]
    assert profile["compress"] == "PACKBITS"
    assert profile["blockxsize"] == 512
    assert profile["blockysize"] == 512
    assert profile["interleave"] == "pixel"


def test_profiles_lzma():
    """Should work as expected (return lzma profile)."""
    profile = cog_profiles.get("lzma")
    assert profile["tiled"]
    assert profile["compress"] == "LZMA"
    assert profile["blockxsize"] == 512
    assert profile["blockysize"] == 512
    assert profile["interleave"] == "pixel"


def test_profiles_lerc():
    """Should work as expected (return lerc profile)."""
    profile = cog_profiles.get("lerc")
    assert profile["tiled"]
    assert profile["compress"] == "LERC"
    assert profile["blockxsize"] == 512
    assert profile["blockysize"] == 512
    assert profile["interleave"] == "pixel"


def test_profiles_lerc_deflate():
    """Should work as expected (return lerc_deflate profile)."""
    profile = cog_profiles.get("lerc_deflate")
    assert profile["tiled"]
    assert profile["compress"] == "LERC_DEFLATE"
    assert profile["blockxsize"] == 512
    assert profile["blockysize"] == 512
    assert profile["interleave"] == "pixel"


def test_profiles_lerc_zstd():
    """Should work as expected (return lerc_deflate profile)."""
    profile = cog_profiles.get("lerc_zstd")
    assert profile["tiled"]
    assert profile["compress"] == "LERC_ZSTD"
    assert profile["blockxsize"] == 512
    assert profile["blockysize"] == 512
    assert profile["interleave"] == "pixel"


def test_profiles_raw():
    """Should work as expected (return packbits profile)."""
    profile = cog_profiles.get("raw")
    assert profile["tiled"]
    assert not profile.get("compress")
    assert profile["blockxsize"] == 512
    assert profile["blockysize"] == 512
    assert profile["interleave"] == "pixel"


def test_profiles_nonstandard():
    """Should work as expected (warns on non-standard compression)."""
    with pytest.warns(UserWarning):
        cog_profiles.get("zstd")


def test_profiles_copy():
    """'get' should perform a dict copy."""
    profile = cog_profiles.get("raw")
    profile.update({"interleave": "bands"})
    profile2 = cog_profiles.get("raw")
    assert not profile == profile2


def test_profiles_error():
    """Should raise an error on key not found."""
    with pytest.raises(KeyError):
        cog_profiles.get("something")


def test_profiles_get_keeps_the_template_visible_during_copy():
    """Copying a shared profile never changes what a concurrent reader sees."""
    started = Event()
    resume = Event()

    class ObservedDeflate(DEFLATEProfile):
        def __copy__(self):
            started.set()
            if not resume.wait(5):
                raise RuntimeError("profile reader did not release the copy")
            return super().__copy__()

    profiles = COGProfiles()
    template = ObservedDeflate()
    profiles["deflate"] = template
    expected = dict(template)
    with ThreadPoolExecutor(max_workers=1) as executor:
        pending = executor.submit(profiles.get, "DEFLATE")
        try:
            assert started.wait(5)
            visible_during_copy = dict(template)
        finally:
            resume.set()
        cloned = pending.result(timeout=5)

    assert visible_during_copy == expected
    assert type(cloned) is ObservedDeflate
    assert dict(cloned) == expected
    cloned["blockxsize"] = 256
    assert dict(template) == expected


def test_profiles_get_honors_custom_copy_and_plain_mappings():
    """Custom entries still control copying and can contain plain dictionaries."""

    class CustomProfile(DEFLATEProfile):
        def copy(self):
            return {"custom": True}

    profiles = COGProfiles()
    profiles["custom"] = CustomProfile()
    profiles["plain"] = {"blockxsize": 256}

    assert profiles.get("CUSTOM") == {"custom": True}
    clone = profiles.get("PLAIN")
    clone["blockxsize"] = 512
    assert profiles["plain"]["blockxsize"] == 256

