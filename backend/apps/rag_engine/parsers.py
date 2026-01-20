"""
MedHelp Document Parsers
Handles PDF and image parsing with OCR support.

Adapted from EDTREX NotebookLM.
"""

from __future__ import annotations

import logging
import os
import re
import shutil
import time
from concurrent.futures import ThreadPoolExecutor, TimeoutError as FuturesTimeoutError
from dataclasses import dataclass
from functools import lru_cache
from typing import Dict, List, Optional, Tuple, Iterable

from django.conf import settings

logger = logging.getLogger(__name__)


@dataclass
class ParsedDocument:
    """Result of document parsing."""
    text: str
    metadata: Dict


class BaseParser:
    """Base class for document parsers."""
    
    def parse(
        self,
        *,
        file_path: Optional[str] = None,
        url: Optional[str] = None,
        **kwargs
    ) -> ParsedDocument:
        raise NotImplementedError


class PDFParser(BaseParser):
    """
    PDF document parser with OCR fallback.
    """
    
    def parse(
        self,
        *,
        file_path: Optional[str] = None,
        url: Optional[str] = None,
        **kwargs
    ) -> ParsedDocument:
        text = ""
        pages = []
        ocr_metadata: Dict = {
            "enabled": bool(getattr(settings, 'ENABLE_OCR', False)),
            "language": getattr(settings, 'OCR_LANGUAGE', 'eng'),
            "applied_pages": [],
            "errors": [],
        }
        
        try:
            import pdfplumber
            
            if not file_path:
                return ParsedDocument(text="", metadata={"error": "file_path required"})
            
            with pdfplumber.open(file_path) as pdf:
                for i, page in enumerate(pdf.pages):
                    page_text = page.extract_text() or ""
                    pages.append({"index": i + 1, "text": page_text})
                    text += (page_text + "\n")
            
            # Fallback to pypdf if pdfplumber extracted little text
            if len(text.strip()) < 20:
                try:
                    from pypdf import PdfReader
                    reader = PdfReader(file_path)
                    text_alt = "\n".join((p.extract_text() or "") for p in reader.pages)
                    if len(text_alt.strip()) > len(text.strip()):
                        text = text_alt
                        if not pages:
                            pages = [
                                {"index": i + 1, "text": (reader.pages[i].extract_text() or "")}
                                for i in range(len(reader.pages))
                            ]
                except Exception as e:
                    logger.debug(f"pypdf fallback failed: {e}")
            
            # Try OCR if enabled and text is sparse
            if getattr(settings, 'ENABLE_OCR', False) and len(text.strip()) < 100:
                ocr_result = self._try_ocr(file_path, pages, ocr_metadata)
                if ocr_result:
                    text = ocr_result['text']
                    pages = ocr_result['pages']
                    ocr_metadata = ocr_result['metadata']
            
        except ImportError as e:
            return ParsedDocument(
                text="",
                metadata={"error": f"PDF parsing library not available: {e}"}
            )
        except Exception as e:
            metadata = {"error": str(e), "pages": pages}
            if ocr_metadata["enabled"]:
                metadata["ocr"] = ocr_metadata
            return ParsedDocument(text=text, metadata=metadata)
        
        metadata = {"pages": pages, "page_count": len(pages)}
        if ocr_metadata["enabled"]:
            metadata["ocr"] = ocr_metadata
        
        return ParsedDocument(text=text, metadata=metadata)
    
    def _try_ocr(
        self,
        file_path: str,
        pages: List[Dict],
        ocr_metadata: Dict
    ) -> Optional[Dict]:
        """Attempt OCR on the document."""
        try:
            from pdf2image import convert_from_path
            import pytesseract
            
            language = ocr_metadata.get('language', 'eng')
            dpi = getattr(settings, 'OCR_DPI', 250)
            timeout = getattr(settings, 'OCR_PAGE_TIMEOUT_SEC', 60)
            
            images = convert_from_path(file_path, dpi=dpi)
            ocr_text = ""
            updated_pages = []
            
            for i, image in enumerate(images):
                try:
                    page_text = pytesseract.image_to_string(
                        image,
                        lang=language,
                        config="--psm 6",
                        timeout=timeout
                    )
                    ocr_text += page_text + "\n"
                    updated_pages.append({"index": i + 1, "text": page_text})
                    ocr_metadata["applied_pages"].append(i + 1)
                except Exception as e:
                    ocr_metadata["errors"].append(f"Page {i + 1}: {str(e)}")
                    updated_pages.append({"index": i + 1, "text": ""})
            
            return {
                'text': ocr_text,
                'pages': updated_pages,
                'metadata': ocr_metadata,
            }
            
        except ImportError as e:
            ocr_metadata["errors"].append(f"OCR dependencies not available: {e}")
            return None
        except Exception as e:
            ocr_metadata["errors"].append(f"OCR failed: {e}")
            return None


class ImageParser(BaseParser):
    """
    Image parser using OCR.
    """
    
    def parse(
        self,
        *,
        file_path: Optional[str] = None,
        url: Optional[str] = None,
        **kwargs
    ) -> ParsedDocument:
        if not file_path:
            return ParsedDocument(text="", metadata={"error": "file_path required"})
        
        try:
            from PIL import Image
            import pytesseract
            
            language = getattr(settings, 'OCR_LANGUAGE', 'eng')
            
            image = Image.open(file_path)
            text = pytesseract.image_to_string(
                image,
                lang=language,
                config="--psm 6"
            )
            
            return ParsedDocument(
                text=text,
                metadata={
                    "format": image.format,
                    "size": image.size,
                    "mode": image.mode,
                }
            )
            
        except ImportError as e:
            return ParsedDocument(
                text="",
                metadata={"error": f"Image/OCR libraries not available: {e}"}
            )
        except Exception as e:
            return ParsedDocument(text="", metadata={"error": str(e)})


class PlainTextParser(BaseParser):
    """
    Plain text file parser.
    """
    
    def parse(
        self,
        *,
        file_path: Optional[str] = None,
        url: Optional[str] = None,
        **kwargs
    ) -> ParsedDocument:
        if not file_path:
            return ParsedDocument(text="", metadata={"error": "file_path required"})
        
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                text = f.read()
            
            return ParsedDocument(
                text=text,
                metadata={"chars": len(text), "lines": text.count('\n') + 1}
            )
        except Exception as e:
            return ParsedDocument(text="", metadata={"error": str(e)})


# Parser registry
PARSERS = {
    'pdf': PDFParser,
    'image': ImageParser,
    'text': PlainTextParser,
}


def get_parser(source_type: str) -> BaseParser:
    """
    Get appropriate parser for source type.
    
    Args:
        source_type: Type of source ('pdf', 'image', 'text')
        
    Returns:
        Parser instance
    """
    parser_class = PARSERS.get(source_type.lower(), PlainTextParser)
    return parser_class()


def detect_file_type(file_path: str) -> str:
    """
    Detect file type from extension.
    
    Args:
        file_path: Path to file
        
    Returns:
        File type string
    """
    ext = os.path.splitext(file_path)[1].lower()
    
    if ext == '.pdf':
        return 'pdf'
    elif ext in ['.png', '.jpg', '.jpeg', '.tiff', '.tif', '.bmp']:
        return 'image'
    elif ext in ['.txt', '.text', '.md']:
        return 'text'
    else:
        return 'text'  # Default to text
