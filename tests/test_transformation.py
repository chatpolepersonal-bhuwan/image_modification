from pathlib import Path

import pytest
from PIL import Image

from src.transformation import (
    SUPPORTED_EXTENSIONS,
    add_text,
    adjust_color,
    apply_blur,
    flip_image,
    load_image,
    resize_image,
    rotate_image,
    save_image,
    zoom_image,
)


@pytest.fixture
def sample_image():
    return Image.new("RGB", (100, 80), "white")


@pytest.fixture
def sample_file(tmp_path):
    path = tmp_path / "sample.jpg"
    image = Image.new("RGB", (100, 80), "white")
    image.save(path)
    return path


def test_supported_extensions():
    assert ".jpg" in SUPPORTED_EXTENSIONS
    assert ".png" in SUPPORTED_EXTENSIONS
    assert ".webp" in SUPPORTED_EXTENSIONS
    assert ".bmp" in SUPPORTED_EXTENSIONS
    assert ".tiff" in SUPPORTED_EXTENSIONS


def test_load_image(sample_file):
    image = load_image(sample_file)

    assert isinstance(image, Image.Image)
    assert image.size == (100, 80)


def test_load_image_missing_file(tmp_path):
    path = tmp_path / "missing.jpg"

    with pytest.raises(FileNotFoundError):
        load_image(path)


def test_load_image_directory(tmp_path):
    directory = tmp_path / "image.jpg"
    directory.mkdir()

    with pytest.raises(ValueError):
        load_image(directory)


def test_load_image_unsupported_format(tmp_path):
    path = tmp_path / "file.txt"
    path.write_text("test")

    with pytest.raises(ValueError):
        load_image(path)


def test_resize_by_dimensions(sample_image):
    result = resize_image(
        sample_image,
        {
            "width": 200,
            "height": 150,
        },
    )

    assert result.size == (200, 150)


def test_resize_by_percentage(sample_image):
    result = resize_image(
        sample_image,
        {
            "percentage": 50,
        },
    )

    assert result.size == (50, 40)


def test_resize_missing_dimensions(sample_image):
    with pytest.raises(ValueError):
        resize_image(
            sample_image,
            {
                "width": 200,
            },
        )


def test_resize_invalid_dimensions(sample_image):
    with pytest.raises(ValueError):
        resize_image(
            sample_image,
            {
                "width": 0,
                "height": 100,
            },
        )


def test_zoom_in(sample_image):
    result = zoom_image(
        sample_image,
        {
            "factor": 2,
        },
    )

    assert result.size == sample_image.size


def test_zoom_out(sample_image):
    result = zoom_image(
        sample_image,
        {
            "factor": 0.5,
        },
    )

    assert result.size == sample_image.size


def test_zoom_factor_one(sample_image):
    result = zoom_image(
        sample_image,
        {
            "factor": 1,
        },
    )

    assert result.size == sample_image.size


def test_zoom_invalid_factor(sample_image):
    with pytest.raises(ValueError):
        zoom_image(
            sample_image,
            {
                "factor": 0,
            },
        )


def test_grayscale(sample_image):
    result = adjust_color(
        sample_image,
        {
            "grayscale": True,
        },
    )

    assert result.mode == "L"


def test_invert(sample_image):
    result = adjust_color(
        sample_image,
        {
            "invert": True,
        },
    )

    assert result.getpixel((0, 0)) == (0, 0, 0)


def test_brightness(sample_image):
    result = adjust_color(
        sample_image,
        {
            "brightness": 0.5,
        },
    )

    assert result.size == sample_image.size


def test_contrast(sample_image):
    result = adjust_color(
        sample_image,
        {
            "contrast": 2,
        },
    )

    assert result.size == sample_image.size


def test_saturation(sample_image):
    result = adjust_color(
        sample_image,
        {
            "saturation": 0.5,
        },
    )

    assert result.size == sample_image.size


def test_invalid_brightness(sample_image):
    with pytest.raises(ValueError):
        adjust_color(
            sample_image,
            {
                "brightness": 0,
            },
        )


def test_full_image_blur(sample_image):
    result = apply_blur(
        sample_image,
        {
            "radius": 5,
        },
    )

    assert result.size == sample_image.size


def test_region_blur(sample_image):
    result = apply_blur(
        sample_image,
        {
            "radius": 5,
            "regions": [
                {
                    "x": 10,
                    "y": 10,
                    "width": 30,
                    "height": 20,
                }
            ],
        },
    )

    assert result.size == sample_image.size


def test_blur_invalid_radius(sample_image):
    with pytest.raises(ValueError):
        apply_blur(
            sample_image,
            {
                "radius": -1,
            },
        )


def test_blur_invalid_region(sample_image):
    with pytest.raises(ValueError):
        apply_blur(
            sample_image,
            {
                "radius": 5,
                "regions": [
                    {
                        "x": 10,
                        "y": 10,
                    }
                ],
            },
        )


def test_add_text(sample_image):
    result = add_text(
        sample_image,
        {
            "content": "Test",
            "font_size": 20,
            "color": "black",
            "position": "center",
        },
    )

    assert result.size == sample_image.size
    assert result.mode == "RGBA"


def test_add_text_empty_content(sample_image):
    with pytest.raises(ValueError):
        add_text(
            sample_image,
            {
                "content": "",
            },
        )


def test_rotate(sample_image):
    result = rotate_image(
        sample_image,
        {
            "angle": 45,
        },
    )

    assert result.size != sample_image.size


def test_rotate_without_expand(sample_image):
    result = rotate_image(
        sample_image,
        {
            "angle": 45,
            "expand": False,
        },
    )

    assert result.size == sample_image.size


def test_rotate_invalid_angle(sample_image):
    with pytest.raises(ValueError):
        rotate_image(
            sample_image,
            {
                "angle": "45",
            },
        )


def test_flip_horizontal(sample_image):
    result = flip_image(
        sample_image,
        {
            "direction": "horizontal",
        },
    )

    assert result.size == sample_image.size


def test_flip_vertical(sample_image):
    result = flip_image(
        sample_image,
        {
            "direction": "vertical",
        },
    )

    assert result.size == sample_image.size


def test_flip_both(sample_image):
    result = flip_image(
        sample_image,
        {
            "direction": "both",
        },
    )

    assert result.size == sample_image.size


def test_flip_invalid_direction(sample_image):
    with pytest.raises(ValueError):
        flip_image(
            sample_image,
            {
                "direction": "diagonal",
            },
        )


def test_save_jpeg(sample_image, tmp_path):
    output = tmp_path / "output.jpg"

    result = save_image(
        sample_image,
        output,
        quality=90,
    )

    assert output.exists()
    assert result["format"] == "JPEG"
    assert result["quality"] == 90


def test_save_png(sample_image, tmp_path):
    output = tmp_path / "output.png"

    result = save_image(
        sample_image,
        output,
    )

    assert output.exists()
    assert result["format"] == "PNG"
    assert result["quality"] is None


def test_save_webp(sample_image, tmp_path):
    output = tmp_path / "output.webp"

    result = save_image(
        sample_image,
        output,
        quality=80,
    )

    assert output.exists()
    assert result["format"] == "WEBP"
    assert result["quality"] == 80


def test_save_invalid_quality(sample_image, tmp_path):
    output = tmp_path / "output.jpg"

    with pytest.raises(ValueError):
        save_image(
            sample_image,
            output,
            quality=101,
        )


def test_save_invalid_extension(sample_image, tmp_path):
    output = tmp_path / "output.xyz"

    with pytest.raises(ValueError):
        save_image(
            sample_image,
            output,
        )