"""
jpg_to_pdf.py
Converte immagini JPG (testo scansionato) in PDF ottimizzato.

Modalita BW (default):
  - Scala di grigi + nitidezza + soglia Otsu → 1-bit
  - PNG lossless → CCITT Fax compression nel PDF
  - Testo nitidissimo, niente artefatti JPEG, file molto piccolo

Modalita GRAYSCALE (alternativa):
  - Scala di grigi + JPEG con bilanciamento qualità/dimensione

Per modificare: MODE = "bw" o "grayscale" + parametri sottostanti.
"""

import os
import re
from pathlib import Path
from PIL import Image, ImageFilter
import img2pdf

# ── Configurazione ──────────────────────────────────────────────────
INPUT_DIR = Path(__file__).parent
OUTPUT_PDF = INPUT_DIR / "output.pdf"
TEMP_DIR = INPUT_DIR / "_temp_pages"

# Scegli la modalita: "bw" (1-bit, Otsu) o "grayscale" (JPEG)
MODE = "bw"

# Parametri comuni
TARGET_DPI = 250         # risoluzione target (DPI su A4, >130 = upscala per anti-alias)

# Parametri per modalita BW (testo nitido, massima compressione)
BW_SHARPEN = True        # applica nitidezza prima della soglia
BW_SHARP_RADIUS = 1      # raggio UnsharpMask
BW_SHARP_PERCENT = 80    # percentuale UnsharpMask
BW_SHARP_THRESHOLD = 3   # soglia UnsharpMask

# Parametri per modalita GRAYSCALE (solo se MODE="grayscale")
JPEG_QUALITY = 75
# ────────────────────────────────────────────────────────────────────
A4_INCH = (8.2677, 11.6929)
A4_PX = (int(A4_INCH[0] * TARGET_DPI), int(A4_INCH[1] * TARGET_DPI))


def natural_sort_key(path: Path) -> int:
    """Estrae il numero dal nome file per ordinamento naturale."""
    match = re.search(r"(\d+)", path.stem)
    return int(match.group(1)) if match else 9999


def otsu_threshold(img: Image.Image) -> int:
    """Calcola la soglia Otsu per binarizzazione ottimale."""
    hist = img.histogram()  # 256 bins per immagini 'L'
    total = sum(hist)
    sum_total = sum(i * hist[i] for i in range(256))

    sum_bg = 0
    w_bg = 0
    max_var = 0
    best_th = 128

    for th in range(256):
        w_bg += hist[th]
        if w_bg == 0:
            continue
        w_fg = total - w_bg
        if w_fg == 0:
            break
        sum_bg += th * hist[th]
        m_bg = sum_bg / w_bg
        m_fg = (sum_total - sum_bg) / w_fg
        var = w_bg * w_fg * (m_bg - m_fg) ** 2
        if var > max_var:
            max_var = var
            best_th = th

    return best_th


def process_bw(jpg_files: list[Path], temp_dir: Path) -> list[str]:
    """Elabora le immagini in 1-bit BW con soglia Otsu."""
    print("  Modalita: 1-bit BW (Otsu + CCITT Fax)")
    print(f"  Dimensione: {A4_PX[0]}x{A4_PX[1]} px")
    if BW_SHARPEN:
        print(f"  Nitidezza: UnsharpMask(radius={BW_SHARP_RADIUS}, "
              f"percent={BW_SHARP_PERCENT})")
    print()

    temp_images: list[str] = []

    for i, jpg_path in enumerate(jpg_files, 1):
        print(f"  [{i:2d}/{len(jpg_files)}] {jpg_path.name} ... ", end="", flush=True)

        img = Image.open(jpg_path)

        # Scala di grigi
        if img.mode != "L":
            img = img.convert("L")

        # Ridimensiona a risoluzione target (upscale incluso per anti-alias)
        # Upscale in grayscale + soglia = bordi piu morbidi nel 1-bit finale
        ratio = min(A4_PX[0] / img.width, A4_PX[1] / img.height)
        if ratio != 1.0:
            img = img.resize(
                (int(img.width * ratio), int(img.height * ratio)), Image.LANCZOS
            )

        # Centra su canvas A4 bianco
        canvas = Image.new("L", A4_PX, 255)
        x = (A4_PX[0] - img.width) // 2
        y = (A4_PX[1] - img.height) // 2
        canvas.paste(img, (x, y))

        # Nitidezza dopo resize (migliora i bordi prima della soglia)
        if BW_SHARPEN:
            canvas = canvas.filter(
                ImageFilter.UnsharpMask(
                    radius=BW_SHARP_RADIUS,
                    percent=BW_SHARP_PERCENT,
                    threshold=BW_SHARP_THRESHOLD,
                )
            )

        # Soglia Otsu adattiva
        th = otsu_threshold(canvas)

        # Binarizzazione
        bw = canvas.point(lambda x: 255 if x > th else 0, "1")

        # Salva PNG lossless (img2pdf usera CCITT Fax nel PDF)
        tmp_path = os.path.join(temp_dir, f"page_{i:03d}.png")
        bw.save(tmp_path, "PNG", optimize=True)
        temp_images.append(tmp_path)

        orig_kb = jpg_path.stat().st_size // 1024
        new_kb = os.path.getsize(tmp_path) // 1024
        pct = (1 - new_kb / orig_kb) * 100 if orig_kb else 0
        print(f"{orig_kb}KB -> {new_kb}KB ({pct:.0f}%, soglia={th})")

    return temp_images


def process_grayscale(jpg_files: list[Path], temp_dir: Path) -> list[str]:
    """Elabora le immagini in scala di grigi JPEG (modalita legacy)."""
    print("  Modalita: scala di grigi JPEG")
    print(f"  Dimensione: {A4_PX[0]}x{A4_PX[1]} px ({TARGET_DPI} DPI)")
    print(f"  Qualita JPEG: {JPEG_QUALITY}")
    print()

    temp_images: list[str] = []

    for i, jpg_path in enumerate(jpg_files, 1):
        print(f"  [{i:2d}/{len(jpg_files)}] {jpg_path.name} ... ", end="", flush=True)

        img = Image.open(jpg_path)

        # Scala di grigi
        if img.mode != "L":
            img = img.convert("L")

        # Ridimensiona solo se piu grande del target
        if img.width > A4_PX[0] or img.height > A4_PX[1]:
            ratio = min(A4_PX[0] / img.width, A4_PX[1] / img.height)
            img = img.resize(
                (int(img.width * ratio), int(img.height * ratio)), Image.LANCZOS
            )

        # Centra su canvas A4
        canvas = Image.new("L", A4_PX, 255)
        x = (A4_PX[0] - img.width) // 2
        y = (A4_PX[1] - img.height) // 2
        canvas.paste(img, (x, y))

        # Salva JPEG
        tmp_path = os.path.join(temp_dir, f"page_{i:03d}.jpg")
        canvas.save(tmp_path, "JPEG", quality=JPEG_QUALITY, optimize=True,
                    progressive=False)
        temp_images.append(tmp_path)

        orig_kb = jpg_path.stat().st_size // 1024
        new_kb = os.path.getsize(tmp_path) // 1024
        pct = (1 - new_kb / orig_kb) * 100 if orig_kb else 0
        print(f"{orig_kb}KB -> {new_kb}KB ({pct:.0f}%)")

    return temp_images


def main():
    # Trova e ordina i JPG
    jpg_files = sorted(
        [f for f in INPUT_DIR.glob("*.jpg") if f.is_file()
         and f.name.lower() != "output.pdf"],
        key=natural_sort_key,
    )

    if not jpg_files:
        print("Nessun file JPG trovato.")
        return

    print(f"Trovati {len(jpg_files)} file JPG.")
    print()

    TEMP_DIR.mkdir(exist_ok=True)

    # Elabora in base alla modalita
    if MODE == "bw":
        temp_images = process_bw(jpg_files, TEMP_DIR)
    else:
        temp_images = process_grayscale(jpg_files, TEMP_DIR)

    print()
    print("Generazione PDF ...")

    with open(OUTPUT_PDF, "wb") as f:
        f.write(img2pdf.convert(temp_images, pagesize="A4"))

    pdf_size = os.path.getsize(OUTPUT_PDF)
    total_orig = sum(p.stat().st_size for p in jpg_files)
    total_pct = (1 - pdf_size / total_orig) * 100

    print(f"PDF generato: {OUTPUT_PDF.name} ({pdf_size / 1024:.1f} KB)")
    print(f"Compressione: {total_orig // 1024}KB -> {pdf_size // 1024}KB "
          f"({total_pct:.0f}%)")


if __name__ == "__main__":
    main()
