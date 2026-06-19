# JPG to PDF — Scanned Image Converter

Converts scanned JPG images into an optimized single-page PDF, ready for archiving or sharing.

## Features

- **BW mode (default)** — Grayscale → sharpening → Otsu threshold → **1-bit black & white**.  
  Uses CCITT Fax compression via `img2pdf` for extremely small file sizes with crisp text. No JPEG artifacts.

- **Grayscale mode (alternative)** — Grayscale JPEG with configurable quality. Suitable for images with photos or gradients.

- **Smart scaling** — All images are resized to a target DPI on an A4 canvas and centered. Upscaling is applied for consistent page size and anti-aliasing.

- **Natural sorting** — Files are ordered by the numeric part of their name (e.g. `scan_1.jpg`, `scan_2.jpg`, … `scan_10.jpg`).

## Requirements

- Python 3.7+
- [Pillow](https://pypi.org/project/Pillow/)
- [img2pdf](https://pypi.org/project/img2pdf/)

```bash
pip install Pillow img2pdf
```

## Usage

1. Place all your `.jpg` files in the same directory as the script.
2. (Optional) Adjust `MODE` and parameters at the top of `jpg_to_pdf.py`.
3. Run:

```bash
python jpg_to_pdf.py
```

The output is saved as `output.pdf` in the same folder.

### Configuration

All settings are at the top of the script:

| Variable               | Default | Description                                      |
|------------------------|---------|--------------------------------------------------|
| `MODE`                 | `"bw"`  | `"bw"` for 1-bit CCITT Fax, `"grayscale"` for JPEG |
| `TARGET_DPI`            | `250`   | Target resolution in DPI (A4 page)               |
| `BW_SHARPEN`           | `True`  | Apply Unsharp Mask before thresholding            |
| `BW_SHARP_RADIUS`      | `1`     | Unsharp mask radius                               |
| `BW_SHARP_PERCENT`     | `80`    | Unsharp mask strength (%)                         |
| `BW_SHARP_THRESHOLD`   | `3`     | Unsharp mask threshold                            |
| `JPEG_QUALITY`         | `75`    | JPEG quality (grayscale mode only)                |

## How BW mode works

1. **Grayscale conversion** — `RGB` → `L` (luminance).
2. **Resize** — Each image is fitted to an A4 canvas at `TARGET_DPI` (upscaling is allowed for consistent sizing).
3. **Sharpening** — Unsharp Mask enhances edges before binarization.
4. **Otsu threshold** — An adaptive threshold is computed from the image histogram, separating text from background optimally.
5. **1-bit PNG** — The result is saved as a black & white PNG.
6. **PDF assembly** — `img2pdf` embeds the PNGs using CCITT Fax compression for maximum compression on text pages.

## Output

- `output.pdf` — combined PDF with one page per JPG.
- `_temp_pages/` — temporary processed images (deletable after generation).

## License

MIT
