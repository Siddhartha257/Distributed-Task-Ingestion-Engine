import os
import logging
from typing import List, Dict, Any

try:
    import fitz  # PyMuPDF
    PYMUPDF_AVAILABLE = True
except ImportError:
    PYMUPDF_AVAILABLE = False

from pypdf import PdfReader
import pdfplumber
from pptx import Presentation
from docx import Document
import pandas as pd

logger = logging.getLogger("omnidoc.services.parser")


def parse_pdf(file_path: str) -> List[Dict[str, Any]]:
    if PYMUPDF_AVAILABLE:
        try:
            pages = []
            doc = fitz.open(file_path)
            for page_num, page in enumerate(doc, start=1):
                text = page.get_text() or ""
                pages.append({"page_or_slide": page_num, "text": text.strip()})
            doc.close()
            if any(p["text"] for p in pages):
                return pages
        except Exception as e:
            logger.warning(f"PyMuPDF failed: {e}. Falling back to pypdf.")

    try:
        reader = PdfReader(file_path)
        pages = []
        for idx, page in enumerate(reader.pages, start=1):
            text = page.extract_text() or ""
            pages.append({"page_or_slide": idx, "text": text.strip()})
        return pages
    except Exception as e:
        logger.warning(f"pypdf failed: {e}. Falling back to pdfplumber.")

    try:
        pages = []
        with pdfplumber.open(file_path) as pdf:
            for idx, page in enumerate(pdf.pages, start=1):
                text = page.extract_text() or ""
                pages.append({"page_or_slide": idx, "text": text.strip()})
        return pages
    except Exception as e:
        logger.error(f"All PDF parsers failed for {file_path}: {e}")
        return []


def parse_pptx(file_path: str) -> List[Dict[str, Any]]:
    try:
        prs = Presentation(file_path)
        slides = []
        for slide_idx, slide in enumerate(prs.slides, start=1):
            slide_text_parts = []
            for shape in slide.shapes:
                if hasattr(shape, "text") and shape.text.strip():
                    slide_text_parts.append(shape.text.strip())
            
            full_text = "\n".join(slide_text_parts)
            slides.append({"page_or_slide": slide_idx, "text": full_text})
        return slides
    except Exception as e:
        logger.error(f"Failed to parse PPTX {file_path}: {e}")
        return []


def parse_docx(file_path: str) -> List[Dict[str, Any]]:
    try:
        doc = Document(file_path)
        full_text = "\n".join([p.text.strip() for p in doc.paragraphs if p.text.strip()])
        return [{"page_or_slide": 1, "text": full_text}]
    except Exception as e:
        logger.error(f"Failed to parse DOCX {file_path}: {e}")
        return []


def parse_xlsx(file_path: str) -> List[Dict[str, Any]]:
    try:
        excel_file = pd.ExcelFile(file_path)
        pages = []
        for idx, sheet_name in enumerate(excel_file.sheet_names, start=1):
            df = pd.read_excel(excel_file, sheet_name=sheet_name)
            md_table = df.to_markdown(index=False)
            pages.append({"page_or_slide": idx, "text": f"Sheet: {sheet_name}\n\n{md_table}"})
        return pages
    except Exception as e:
        logger.error(f"Failed to parse XLSX {file_path}: {e}")
        return []


def parse_document(file_path: str, file_type: str) -> List[Dict[str, Any]]:
    file_type = file_type.lower()
    if file_type == "pdf":
        return parse_pdf(file_path)
    elif file_type == "pptx":
        return parse_pptx(file_path)
    elif file_type in ("docx", "doc"):
        return parse_docx(file_path)
    elif file_type in ("xlsx", "xls"):
        return parse_xlsx(file_path)
    else:
        logger.warning(f"Unsupported file type '{file_type}'.")
        return []
