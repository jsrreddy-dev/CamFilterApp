import numpy as np
import pytest

import filters as f

FRAME = np.random.default_rng(0).integers(0, 256, (72, 128, 3), dtype=np.uint8)


@pytest.mark.parametrize("out", [
    f.apply_brightness_contrast(FRAME, 0.5, 1.5),
    f.apply_hdr(FRAME),
    f.apply_saturation(FRAME, 1.5),
    f.apply_sharpness(FRAME, 1.0),
    f.apply_vignette(FRAME, 0.5),
    f.apply_zoom(FRAME, 3.0, 1.0, -1.0),
    *(f.apply_color_preset(FRAME, p) for p in ("cinematic", "warm", "cool", "bw_noir")),
])
def test_filters_change_pixels_but_keep_frame_format(out):
    assert out.shape == FRAME.shape and out.dtype == np.uint8
    assert not np.array_equal(out, FRAME)


def test_neutral_settings_leave_frame_untouched():
    for out in (f.apply_brightness_contrast(FRAME), f.apply_saturation(FRAME), f.apply_sharpness(FRAME),
                f.apply_vignette(FRAME), f.apply_zoom(FRAME), f.apply_color_preset(FRAME)):
        assert out is FRAME


def test_lowering_brightness_never_brightens():
    assert (f.apply_brightness_contrast(FRAME, brightness=0.0) <= FRAME).all()


def test_pan_reaches_frame_edges():
    frame = np.zeros((90, 90, 3), np.uint8)
    frame[:, 60:] = 255
    assert f.apply_zoom(frame, 3.0, pan_x=-1.0).max() == 0
    assert f.apply_zoom(frame, 3.0, pan_x=1.0).min() == 255


def test_vignette_darkens_corners_more_than_center():
    out = f.apply_vignette(np.full((90, 160, 3), 200, np.uint8), 1.0)
    assert out[0, 0, 0] < out[45, 80, 0]


def test_cinematic_is_teal_in_shadows_orange_in_highlights():
    dark = f.apply_color_preset(np.full((4, 4, 3), 50, np.uint8), "cinematic")[0, 0].astype(int)
    light = f.apply_color_preset(np.full((4, 4, 3), 200, np.uint8), "cinematic")[0, 0].astype(int)
    assert dark[0] > dark[2]
    assert light[2] > light[0]
