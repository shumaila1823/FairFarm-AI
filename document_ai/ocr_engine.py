"""OCR and text extraction for receipt images and PDFs."""
from __future__ import annotations

from pathlib import Path
from typing import Any

SUPPORTED_IMAGES = {".png", ".jpg", ".jpeg", ".tif", ".tiff", ".bmp", ".webp"}


class DocumentReadError(RuntimeError):
    """Raised when a document cannot be read or OCR dependencies are missing."""


def extract_text(file_path: str | Path, language: str = "eng") -> dict[str, Any]:
    path = Path(file_path)
    if not path.exists() or not path.is_file():
        raise DocumentReadError(f"File does not exist: {path}")
    suffix = path.suffix.lower()
    if suffix in SUPPORTED_IMAGES:
        return _ocr_image(path, language)
    if suffix == ".pdf":
        return _read_pdf(path, language)
    raise DocumentReadError(
        f"Unsupported file type '{suffix}'. Upload a PDF, PNG, JPG, JPEG, TIFF, BMP or WEBP file."
    )


def _ocr_image(path: Path, language: str) -> dict[str, Any]:
    try:
        from PIL import Image, ImageOps
        import pytesseract
    except ImportError as exc:
        raise DocumentReadError(
            "Image OCR dependencies are missing. Install requirements.txt (Pillow and pytesseract)."
        ) from exc
    try:
        with Image.open(path) as image:
            prepared = ImageOps.exif_transpose(image).convert("RGB")
            text = pytesseract.image_to_string(prepared, lang=language)
    except Exception as exc:
        raise DocumentReadError(
            "Could not OCR this image. Check that Tesseract OCR and the selected language data are installed."
        ) from exc
    return {"text": text.strip(), "method": "tesseract_ocr", "pages": 1}


def _read_pdf(path: Path, language: str) -> dict[str, Any]:
    try:
        import pdfplumber
    except ImportError as exc:
        raise DocumentReadError("PDF support is missing. Install pdfplumber.") from exc

    try:
        with pdfplumber.open(path) as pdf:
            pages = [(page.extract_text() or "").strip() for page in pdf.pages]
    except Exception as exc:
        raise DocumentReadError(f"Could not read PDF: {exc}") from exc

    if not pages:
        raise DocumentReadError("The PDF contains no readable pages.")

    # Preserve embedded text and OCR only pages that appear to be scanned.
    scanned_indexes = [i for i, text in enumerate(pages) if not text]
    if not scanned_indexes:
        return {"text": "\n".join(pages).strip(), "method": "pdf_text", "pages": len(pages)}

    try:
        from pdf2image import convert_from_path
        import pytesseract
        rendered = convert_from_path(str(path), first_page=1, last_page=len(pages))
        if len(rendered) != len(pages):
            raise RuntimeError("PDF renderer returned an unexpected page count.")
        for index in scanned_indexes:
            pages[index] = pytesseract.image_to_string(rendered[index], lang=language).strip()
        method = "pdf_text+page_ocr" if any(pages[i] for i in scanned_indexes) else "pdf_page_ocr"
        return {"text": "\n".join(pages).strip(), "method": method, "pages": len(pages)}
    except ImportError as exc:
        raise DocumentReadError(
            "This PDF contains scanned pages. Install pdf2image and Tesseract, plus Poppler for your operating system."
        ) from exc
    except Exception as exc:
        raise DocumentReadError(
            "Scanned PDF OCR failed. Check the Poppler installation, Tesseract executable, and language data."
        ) from exc
