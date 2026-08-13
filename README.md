# Image Processor

A Python image-processing CLI that applies configurable transformations to one or more images, validates transformation parameters using a JSON Schema, saves processed images, and generates CSV reports containing transformation metadata and parameter values.

## Features

- Load and process supported image files.
- Validate transformation parameters using JSON Schema.
- Apply configurable image transformations:
  - Resize
  - Zoom
  - Color adjustments
  - Grayscale
  - Brightness
  - Contrast
  - Saturation
  - Color inversion
  - Blur
  - Region-based blur
  - Text overlay
  - Rotation
  - Flip
- Save processed images in supported formats:
  - JPG
  - JPEG
  - PNG
  - WEBP
  - BMP
  - TIFF
- Generate timestamped CSV reports.
- Record input and output image metadata.
- Record transformation parameters in the CSV report.
- Process a single image using `main.py`.
- Process multiple images from a folder using `run_all.py`.
- Continue processing remaining images when an individual image fails.

## Project Structure

```text
image_processor/
│
├── src/
│   ├── main.py
│   ├── run_all.py
│   └── transformation.py
│
├── assets/
│   ├── images/
│   ├── params/
│   │   └── params.json
│   └── schema/
│       └── schema.json
│
├── output/
│   ├── images/
│   └── report/
│
├── tests/
│
├── .gitignore
├── README.md
└── requirements.txt
```

### Source Files

- `src/main.py` - CLI entry point for processing one or more specified images.
- `src/run_all.py` - Batch processing entry point for processing images from a folder.
- `src/transformation.py` - Contains the core image transformation functions.

### Configuration Files

- `assets/params/params.json` - Defines the transformation parameters.
- `assets/schema/schema.json` - Defines and validates the structure and allowed values of the transformation parameters.

### Other Directories

- `assets/images/` - Input images.
- `output/images/` - Generated processed images.
- `output/report/` - Generated CSV reports.
- `tests/` - Automated tests.

## Requirements

The project requires Python and the following packages:

- Pillow
- jsonschema
- pytest

Install the dependencies using:

```bash
python -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements.txt
```

## Usage

### Single-Image Processing

Process a specific image:

```bash
python src\main.py --input assets\images\image1.jpg --params assets\params\params.json --schema assets\schema\schema.json --output output\images
```

Multiple images can also be supplied:

```bash
python src\main.py --input assets\images\image1.jpg assets\images\image2.jpg --params assets\params\params.json --schema assets\schema\schema.json --output output\images
```

### Batch Processing

Process all supported images from the input directory:

```bash
python src\run_all.py --input assets\images --params assets\params\params.json --schema assets\schema\schema.json --output output\images
```

## Configuration

Transformation behavior is controlled by:

```text
assets/params/params.json
```

The configuration is validated against:

```text
assets/schema/schema.json
```

The supported top-level parameters are:

```text
output_extension
resize
zoom
color
blur
text
rotation
flip
quality
```

## Configuration Parameters

### `output_extension`

Defines the output image format.

Supported values:

```text
jpg
jpeg
png
webp
bmp
tif
tiff
```

Example:

```json
"output_extension": "jpg"
```

### `resize`

Changes the dimensions of the image.

Resize supports either:

- `width` + `height`
- `percentage`

#### `resize.width`

Defines the target image width in pixels.

```json
"width": 1280
```

The value must be a positive integer.

#### `resize.height`

Defines the target image height in pixels.

```json
"height": 720
```

The value must be a positive integer.

Example:

```json
"resize": {
  "width": 1280,
  "height": 720
}
```

#### `resize.percentage`

Defines the resize percentage relative to the original image dimensions.

```json
"resize": {
  "percentage": 50
}
```

For example, an image with dimensions `1920 × 1080` resized to `50%` becomes approximately `960 × 540`.

> `width` and `height` must not be used together with `percentage`.

### `zoom`

Controls the zoom applied to the image.

```json
"zoom": {
  "factor": 1.5
}
```

#### `zoom.factor`

Defines the zoom factor.

- `1.0` - Original scale.
- Greater than `1.0` - Zoom in.
- Less than `1.0` - Zoom out.

The value must be greater than `0`.

### `color`

Controls the color properties of the image.

Example:

```json
"color": {
  "grayscale": false,
  "brightness": 1.2,
  "contrast": 1.0,
  "saturation": 1.0,
  "invert": false
}
```

#### `color.grayscale`

Converts the image to grayscale.

```json
"grayscale": true
```

- `true` - Convert to grayscale.
- `false` - Keep the original color mode.

#### `color.brightness`

Controls image brightness.

```json
"brightness": 1.2
```

- `1.0` - Original brightness.
- Less than `1.0` - Darker.
- Greater than `1.0` - Brighter.

The value must be greater than `0`.

#### `color.contrast`

Controls image contrast.

```json
"contrast": 1.0
```

- `1.0` - Original contrast.
- Less than `1.0` - Lower contrast.
- Greater than `1.0` - Higher contrast.

The value must be greater than `0`.

#### `color.saturation`

Controls color saturation.

```json
"saturation": 1.0
```

- `1.0` - Original saturation.
- Less than `1.0` - Lower saturation.
- Greater than `1.0` - Higher saturation.

The value must be greater than `0`.

#### `color.invert`

Inverts the colors of the image.

```json
"invert": true
```

- `true` - Invert colors.
- `false` - Keep original colors.

### `blur`

Applies blur to the image or selected regions.

Example:

```json
"blur": {
  "radius": 4,
  "regions": [
    {
      "x": 10,
      "y": 10,
      "width": 100,
      "height": 50
    }
  ]
}
```

#### `blur.radius`

Defines the blur radius.

```json
"radius": 4
```

The value must be greater than or equal to `0`.

#### `blur.regions`

Defines rectangular regions where the blur can be applied.

Each region contains:

- `x` - X-coordinate.
- `y` - Y-coordinate.
- `width` - Region width in pixels.
- `height` - Region height in pixels.

Example:

```json
"regions": [
  {
    "x": 10,
    "y": 10,
    "width": 100,
    "height": 50
  }
]
```

### `text`

Adds text to the image.

Example:

```json
"text": {
  "content": "Confidential",
  "position": "bottom-right",
  "font_size": 24,
  "color": "red"
}
```

#### `text.content`

Defines the text that will be added to the image.

```json
"content": "Confidential"
```

This parameter is required.

#### `text.position`

Defines the position of the text.

Supported named positions:

```text
top-left
top-center
top-right
center-left
center
center-right
bottom-left
bottom-center
bottom-right
```

Example:

```json
"position": "bottom-right"
```

A coordinate-based position can also be supplied:

```json
"position": [100, 200]
```

#### `text.font_size`

Defines the text size.

```json
"font_size": 24
```

The value must be a positive integer.

#### `text.color`

Defines the text color.

```json
"color": "red"
```

#### `text.font`

Specifies the font used for rendering the text.

```json
"font": "Arial.ttf"
```

This parameter is optional.

### `rotation`

Rotates the image.

Example:

```json
"rotation": {
  "angle": 45,
  "expand": true
}
```

#### `rotation.angle`

Defines the rotation angle in degrees.

```json
"angle": 45
```

Examples:

```text
0    → no rotation
45   → rotate 45 degrees
90   → rotate 90 degrees
180  → rotate 180 degrees
```

#### `rotation.expand`

Controls whether the image canvas expands after rotation.

```json
"expand": true
```

- `true` - Expand the canvas to accommodate the rotated image.
- `false` - Do not expand the canvas.

### `flip`

Flips the image.

Example:

```json
"flip": {
  "direction": "horizontal"
}
```

#### `flip.direction`

Defines the flip direction.

Supported values:

```text
horizontal
vertical
both
```

- `horizontal` - Flip horizontally.
- `vertical` - Flip vertically.
- `both` - Apply both horizontal and vertical flipping.

### `quality`

Defines the output image quality.

```json
"quality": 85
```

The value must be an integer from `0` to `100`.

```text
0    → lowest quality
85   → high quality
100  → maximum quality
```

## Example Configuration

The following configuration demonstrates the supported parameters:

```json
{
  "output_extension": "jpg",

  "resize": {
    "width": 1280,
    "height": 720
  },

  "zoom": {
    "factor": 1.5
  },

  "color": {
    "grayscale": false,
    "brightness": 1.2,
    "contrast": 1.0,
    "saturation": 1.0,
    "invert": false
  },

  "blur": {
    "radius": 4,
    "regions": [
      {
        "x": 10,
        "y": 10,
        "width": 100,
        "height": 50
      }
    ]
  },

  "text": {
    "content": "Confidential",
    "position": "bottom-right",
    "font_size": 24,
    "color": "red"
  },

  "rotation": {
    "angle": 45,
    "expand": true
  },

  "flip": {
    "direction": "horizontal"
  },

  "quality": 85
}
```

## CSV Report

After processing images, the application generates a timestamped CSV report in:

```text
output/report/
```

The report contains information about:

- Input image name
- Output image name
- Input and output formats
- Image quality
- Input and output dimensions
- Applied transformations
- Transformation parameter values

The report includes parameter columns such as:

```text
param_resize_width
param_resize_height
param_resize_percentage
Param_zoom_factor
Param_color_grayscale
param_color_brightness
param_color_contrast
param_color_saturation
param_color_invert
param_blur_radius
param_blur_regions
param_text_content
param_text_position
param_text_font_size
param_text_color
param_text_margin
param_text_stroke_width
param_text_stroke_color
param_rotation_angle
Rotation
Angle
```

Parameters that are not present in the active configuration are reported as `N/A`.

> `param_text_margin`, `param_text_stroke_width`, and `param_text_stroke_color` are report fields only. They are not currently defined as valid parameters in `schema.json` and therefore are not accepted in `params.json`.

## Output

Processed images are stored in:

```text
output/images/
```

CSV reports are stored in:

```text
output/report/
```

Reports use timestamp-based filenames to distinguish multiple processing runs.

## Error Handling

The application validates the transformation parameters before processing.

If an invalid configuration is provided, the application reports the schema validation error.

If an individual image cannot be processed, the failure is reported and processing can continue with the remaining input images.

## Testing

Run the complete test suite with:

```bash
python -m pytest -q
```

The project was verified with:

```text
60 tests passed
```

## Notes

- Output directories are created automatically when required.
- Input images must use a supported image format.
- Transformation parameters are controlled through `params.json`.
- `params.json` must conform to `schema.json`.
- The same transformation configuration can be reused for different input images.
- CSV reports are generated after processing.
- The project separates CLI/batch orchestration from the core transformation logic.
