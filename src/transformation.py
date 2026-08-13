from __future__ import annotations

from pathlib import Path
from typing import Any

from PIL import Image, ImageEnhance, ImageFilter, ImageDraw, ImageFont, ImageOps

SUPPORTED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tif", ".tiff"}
LOSSY_QUALITY_FORMATS = {"JPEG", "WEBP"}


def load_image(image_path: str | Path) -> Image.Image:
    """
        This function loads an image from the specified path and returns it as a PIL Image object.
        Parameters:
            image_path (str | Path): The path to the image file to be loaded.
        Returns:
            Image.Image: The loaded image as a PIL Image object."""
    path = Path(image_path)

    if not path.exists():
        raise FileNotFoundError(f"Input image not found: {path}")

    if not path.is_file():
        raise ValueError(f"Input path is not a file: {path}")

    if path.suffix.lower() not in SUPPORTED_EXTENSIONS:
        raise ValueError(f"Unsupported image format: {path.suffix}")

    try:
        image = Image.open(path)
        image.load()
        return image.copy()
    except Exception as exc:
        raise ValueError(f"Unable to read image '{path}': {exc}") from exc


def _require_positive(value: Any, name: str) -> None:
    """
        This function checks if a given value is a positive number (greater than zero).
        Parameters:
            value (Any): The value to be checked.
            name (str): The name of the parameter being checked, used for error messages.
        Raises:
            ValueError: If the value is not a positive number.
    """
    if (
        not isinstance(value, (int, float))
        or isinstance(value, bool)
        or value <= 0
    ):
        raise ValueError(f"'{name}' must be a positive number.")


def resize_image(image: Image.Image, params: dict[str, Any]) -> Image.Image:
    """
        This function resizes an image based on the provided parameters, which can include width, height, or percentage.
        Parameters:
            image (Image.Image): The image to be resized.
            params (dict): A dictionary containing the resizing parameters. It can include 'width', 'height', or 'percentage'.
        Returns:
            Image.Image: The resized image.
        Raises:
            ValueError: If the parameters are invalid or insufficient for resizing.
    """
    if "width" in params or "height" in params:
        if "width" not in params or "height" not in params:
            raise ValueError("Resize requires both 'width' and 'height'.")

        width = params["width"]
        height = params["height"]

        if not isinstance(width, int) or not isinstance(height, int):
            raise ValueError("'width' and 'height' must be integers.")

        if width <= 0 or height <= 0:
            raise ValueError("'width' and 'height' must be greater than zero.")

        return image.resize((width, height), Image.Resampling.LANCZOS)

    if "percentage" in params:
        percentage = params["percentage"]
        _require_positive(percentage, "percentage")

        width = max(1, round(image.width * percentage / 100))
        height = max(1, round(image.height * percentage / 100))

        return image.resize((width, height), Image.Resampling.LANCZOS)

    raise ValueError("Resize requires width/height or percentage.")


def zoom_image(image: Image.Image, params: dict[str, Any]) -> Image.Image:
    """
        This function zooms into an image based on the provided factor.
        Parameters:
            image (Image.Image): The image to be zoomed.
            params (dict): A dictionary containing the zoom parameter 'factor'.
        Returns:
            Image.Image: The zoomed image.
        Raises:
            ValueError: If the zoom factor is not a positive number.
    """
    factor = params.get("factor")
    _require_positive(factor, "factor")

    if factor == 1:
        return image.copy()

    width, height = image.size

    if factor > 1:
        crop_width = max(1, round(width / factor))
        crop_height = max(1, round(height / factor))

        left = (width - crop_width) // 2
        top = (height - crop_height) // 2

        cropped = image.crop(
            (left, top, left + crop_width, top + crop_height)
        )

        return cropped.resize(
            (width, height),
            Image.Resampling.LANCZOS,
        )

    new_width = max(1, round(width * factor))
    new_height = max(1, round(height * factor))

    resized = image.resize(
        (new_width, new_height),
        Image.Resampling.LANCZOS,
    )

    if image.mode in ("RGBA", "LA"):
        background = Image.new(image.mode, image.size, (0, 0, 0, 0))
    else:
        background = Image.new(image.mode, image.size, "black")

    left = (width - new_width) // 2
    top = (height - new_height) // 2

    background.paste(
        resized,
        (left, top),
        resized if resized.mode == "RGBA" else None,
    )

    return background


def adjust_color(image: Image.Image, params: dict[str, Any]) -> Image.Image:
    """
        This function adjusts the color properties of an image based on the provided parameters, which can include grayscale, invert, brightness, contrast, and saturation.
        Parameters:
            image (Image.Image): The image to be adjusted.
            params (dict): A dictionary containing the color adjustment parameters.
        Returns:
            Image.Image: The color-adjusted image.
    """
    result = image.copy()

    if params.get("grayscale", False):
        result = ImageOps.grayscale(result)

    if params.get("invert", False):
        if result.mode == "RGBA":
            alpha = result.getchannel("A")
            rgb = ImageOps.invert(result.convert("RGB"))
            result = rgb.convert("RGBA")
            result.putalpha(alpha)
        else:
            result = ImageOps.invert(result.convert("RGB"))

    if "brightness" in params:
        value = params["brightness"]
        _require_positive(value, "brightness")
        result = ImageEnhance.Brightness(result).enhance(value)

    if "contrast" in params:
        value = params["contrast"]
        _require_positive(value, "contrast")
        result = ImageEnhance.Contrast(result).enhance(value)

    if "saturation" in params:
        value = params["saturation"]
        _require_positive(value, "saturation")
        result = ImageEnhance.Color(result.convert("RGB")).enhance(value)

    return result


def _blur_box(
    image: Image.Image,
    box: tuple[int, int, int, int],
    radius: float,
) -> Image.Image:
    """
        This function applies a Gaussian blur to a specified region of an image.
        Parameters:
            image (Image.Image): The image to be blurred.
            box (tuple[int, int, int, int]): The bounding box of the region to be blurred.
            radius (float): The radius of the Gaussian blur.
        Returns:
            Image.Image: The image with the blurred region.
        Raises:
            ValueError: If the blur region is invalid or outside the image bounds.
    """
    x, y, width, height = box

    if width <= 0 or height <= 0:
        raise ValueError("Blur region width and height must be greater than zero.")

    left = max(0, x)
    top = max(0, y)
    right = min(image.width, x + width)
    bottom = min(image.height, y + height)

    if left >= right or top >= bottom:
        raise ValueError("Blur region is outside the image.")

    region = image.crop((left, top, right, bottom))
    region = region.filter(ImageFilter.GaussianBlur(radius=radius))
    image.paste(region, (left, top))

    return image


def apply_blur(image: Image.Image, params: dict[str, Any]) -> Image.Image:
    """
        This function applies a Gaussian blur to an image or specific regions of the image based on the provided parameters.
        Parameters:
            image (Image.Image): The image to be blurred.
            params (dict): A dictionary containing the blur parameters, which can include 'radius' and 'regions'.
        Returns:
            Image.Image: The blurred image.
        Raises:
            ValueError: If the blur parameters are invalid or if specified regions are missing required keys.
    """
    radius = params.get("radius", 5)

    if (
        not isinstance(radius, (int, float))
        or isinstance(radius, bool)
        or radius < 0
    ):
        raise ValueError("'radius' must be a non-negative number.")

    regions = params.get("regions")

    if regions:
        result = image.copy()

        for region in regions:
            required = {"x", "y", "width", "height"}
            missing = required - set(region)

            if missing:
                raise ValueError(
                    f"Blur region is missing: {', '.join(sorted(missing))}"
                )

            result = _blur_box(
                result,
                (
                    int(region["x"]),
                    int(region["y"]),
                    int(region["width"]),
                    int(region["height"]),
                ),
                radius,
            )

        return result

    return image.filter(ImageFilter.GaussianBlur(radius=radius))


def _load_font(
    font_path: str | None,
    font_size: int,
) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    """
        This function loads a font from a file or uses a default font.
        Parameters:
            font_path (str | None): The path to the font file, or None to use the default font.
            font_size (int): The size of the font.
        Returns:
            ImageFont.FreeTypeFont | ImageFont.ImageFont: The loaded font.
        Raises:
            FileNotFoundError: If the specified font file is not found.
    """
    if font_path:
        path = Path(font_path)

        if not path.exists():
            raise FileNotFoundError(f"Font file not found: {font_path}")

        return ImageFont.truetype(str(path), font_size)

    try:
        return ImageFont.truetype("DejaVuSans.ttf", font_size)
    except OSError:
        return ImageFont.load_default()


def _resolve_text_position(
    image: Image.Image,
    text: str,
    position: str | list[int] | tuple[int, int],
    font: ImageFont.ImageFont,
    margin: int = 10,
) -> tuple[int, int]:
    """
        This function calculates the position for placing text on an image based on the specified position string or coordinates.
        Parameters:
            image (Image.Image): The image on which the text will be placed.
            text (str): The text to be placed on the image.
            position (str | list[int] | tuple[int, int]): The desired position for the text, either as a string (e.g., "top-left") or as coordinates [x, y].
            font (ImageFont.ImageFont): The font to be used for the text.
            margin (int): The margin to be applied when using position strings. Default is 10 pixels.
        Returns:
            tuple[int, int]: The (x, y) coordinates for placing the text on the image.
        Raises:
            ValueError: If the position is invalid or if the text position is not supported.
    """
    if isinstance(position, (list, tuple)):
        if len(position) != 2:
            raise ValueError("Text position must contain [x, y].")

        return int(position[0]), int(position[1])

    draw = ImageDraw.Draw(image)
    bbox = draw.textbbox((0, 0), text, font=font)

    text_width = bbox[2] - bbox[0]
    text_height = bbox[3] - bbox[1]

    positions = {
        "top-left": (margin, margin),
        "top-center": ((image.width - text_width) // 2, margin),
        "top-right": (image.width - text_width - margin, margin),
        "center-left": (margin, (image.height - text_height) // 2),
        "center": (
            (image.width - text_width) // 2,
            (image.height - text_height) // 2,
        ),
        "center-right": (
            image.width - text_width - margin,
            (image.height - text_height) // 2,
        ),
        "bottom-left": (margin, image.height - text_height - margin),
        "bottom-center": (
            (image.width - text_width) // 2,
            image.height - text_height - margin,
        ),
        "bottom-right": (
            image.width - text_width - margin,
            image.height - text_height - margin,
        ),
    }

    if position not in positions:
        raise ValueError(
            "Unsupported text position. Use: "
            + ", ".join(positions.keys())
        )

    return positions[position]


def add_text(image: Image.Image, params: dict[str, Any]) -> Image.Image:
    """
        This function adds text to an image based on the provided parameters, which can include content, font size, color, position, and font path.
        Parameters:
            image (Image.Image): The image to which the text will be added.
            params (dict): A dictionary containing the text parameters, which can include 'content', 'font_size', 'color', 'position', and 'font'.
        Returns:
            Image.Image: The image with the added text.
        Raises:
            ValueError: If the text parameters are invalid or if required parameters are missing.
    """
    content = params.get("content")

    if not isinstance(content, str) or not content:
        raise ValueError("'text.content' must be a non-empty string.")

    font_size = params.get("font_size", 24)

    if not isinstance(font_size, int) or font_size <= 0:
        raise ValueError("'font_size' must be a positive integer.")

    color = params.get("color", "white")
    position = params.get("position", "top-left")
    font_path = params.get("font")

    result = image.convert("RGBA")
    draw = ImageDraw.Draw(result)

    font = _load_font(font_path, font_size)
    x, y = _resolve_text_position(
        result,
        content,
        position,
        font,
    )

    draw.text(
        (x, y),
        content,
        font=font,
        fill=color,
    )

    return result


def rotate_image(image: Image.Image, params: dict[str, Any]) -> Image.Image:
    """
        This function rotates an image based on the provided parameters, which can include angle and expand.
        Parameters:
            image (Image.Image): The image to be rotated.
            params (dict): A dictionary containing the rotation parameters, which can include 'angle' and 'expand'.
        Returns:
            Image.Image: The rotated image.
        Raises:
            ValueError: If the rotation parameters are invalid.
    """
    angle = params.get("angle", 0)

    if not isinstance(angle, (int, float)) or isinstance(angle, bool):
        raise ValueError("'rotation.angle' must be a number.")

    expand = params.get("expand", True)

    if not isinstance(expand, bool):
        raise ValueError("'rotation.expand' must be true or false.")

    return image.rotate(
        angle,
        expand=expand,
        resample=Image.Resampling.BICUBIC,
    )


def flip_image(image: Image.Image, params: dict[str, Any]) -> Image.Image:
    """
        This function flips an image based on the provided parameters, which can include direction.
        Parameters:
            image (Image.Image): The image to be flipped.
            params (dict): A dictionary containing the flip parameters, which can include 'direction'.
        Returns:
            Image.Image: The flipped image.
        Raises:
            ValueError: If the flip parameters are invalid.
    """
    direction = params.get("direction", "horizontal")

    if direction == "horizontal":
        return ImageOps.mirror(image)

    if direction == "vertical":
        return ImageOps.flip(image)

    if direction == "both":
        return ImageOps.flip(ImageOps.mirror(image))

    raise ValueError(
        "'flip.direction' must be horizontal, vertical, or both."
    )


def save_image(
    image: Image.Image,
    output_path: str | Path,
    quality: int | None = None,
) -> dict[str, Any]:
    """
        This function saves an image to the specified output path with the given quality settings.
        Parameters:
            image (Image.Image): The image to be saved.
            output_path (str | Path): The path where the image will be saved.
            quality (int | None): The quality setting for lossy formats (0-100). If None, defaults to 85 for lossy formats.
        Returns:
            dict[str, Any]: A dictionary containing the saved image format and quality settings.
    """
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    extension = output_path.suffix.lower()

    if extension == ".jpeg":
        extension = ".jpg"

    format_map = {
        ".jpg": "JPEG",
        ".png": "PNG",
        ".webp": "WEBP",
        ".bmp": "BMP",
        ".tif": "TIFF",
        ".tiff": "TIFF",
    }

    if extension not in format_map:
        raise ValueError(f"Unsupported output extension: {extension}")

    output_format = format_map[extension]
    image_to_save = image

    if output_format in {"JPEG", "BMP"} and image_to_save.mode in (
        "RGBA",
        "LA",
        "P",
    ):
        image_to_save = image_to_save.convert("RGB")

    save_kwargs = {}

    if output_format in LOSSY_QUALITY_FORMATS:
        effective_quality = 85 if quality is None else int(quality)

        if not 0 <= effective_quality <= 100:
            raise ValueError("'quality' must be between 0 and 100.")

        save_kwargs["quality"] = effective_quality
        save_kwargs["optimize"] = True
    else:
        effective_quality = None

    image_to_save.save(
        output_path,
        format=output_format,
        **save_kwargs,
    )

    return {
        "format": output_format,
        "quality": effective_quality,
    }