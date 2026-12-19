#!/usr/bin/env python3
"""
Shared PDF Extraction Functions
===============================

Common functions used by both single_file_extractor.py and practical_multi_extractor.py
to eliminate code duplication and ensure consistency.
"""

import logging
import os
from pathlib import Path

# Library availability flags
try:
    import fitz  # PyMuPDF
    PYMUPDF_AVAILABLE = hasattr(fitz.Page, 'get_text')
except ImportError:
    PYMUPDF_AVAILABLE = False

try:
    import pdfplumber
    PDFPLUMBER_AVAILABLE = True
except ImportError:
    PDFPLUMBER_AVAILABLE = False

try:
    import PyPDF2
    PYPDF2_AVAILABLE = True
except ImportError:
    PYPDF2_AVAILABLE = False

try:
    from pdfminer.high_level import extract_text as pdfminer_extract_text
    PDFMINER_AVAILABLE = True
except ImportError:
    PDFMINER_AVAILABLE = False

def extract_printed_page_number(text):
    """Extract printed page number from page text."""
    lines = text.strip().split('\n')
    
    # Check first and last few lines for standalone numbers
    for line in lines[:3] + lines[-3:]:
        line = line.strip()
        if line.isdigit() and 1 <= int(line) <= 999:
            return int(line)
    
    return None

def extract_with_pymupdf(pdf_path, logger, no_headers=False):
    """Extract text using PyMuPDF."""
    if not PYMUPDF_AVAILABLE:
        return ""
    
    try:
        doc = fitz.Document(str(pdf_path))
        pages_content = []
        pages_processed = 0
        
        for page_num in range(doc.page_count):
            page = doc[page_num]
            text = page.get_text("text")
            
            if text.strip():
                pdf_page = page_num + 1
                
                if not no_headers:
                    printed_page = extract_printed_page_number(text)
                    if printed_page:
                        header = f"\n{'='*60}\nPDF PAGE {pdf_page} | PRINTED PAGE {printed_page}\n{'='*60}\n"
                    else:
                        header = f"\n{'='*60}\nPDF PAGE {pdf_page}\n{'='*60}\n"
                    pages_content.append(header + text)
                else:
                    pages_content.append(text)
                
                pages_processed += 1
        
        doc.close()
        final_text = "\n".join(pages_content)
        logger.debug(f"PyMuPDF: Extracted {len(final_text)} chars from {pages_processed} pages")
        return final_text
        
    except Exception as e:
        logger.error(f"PyMuPDF extraction failed: {e}")
        return ""

def extract_with_pdfplumber(pdf_path, logger, no_headers=False):
    """Extract text using pdfplumber with simplified extraction."""
    if not PDFPLUMBER_AVAILABLE:
        return ""
    
    try:
        pages_content = []
        pages_processed = 0
        
        with pdfplumber.open(str(pdf_path)) as pdf:
            for page_num, page in enumerate(pdf.pages):
                # Use simpler extraction to avoid regex/layout issues
                try:
                    # Try simple extraction first
                    text = page.extract_text(layout=False, x_tolerance=1, y_tolerance=1)
                    if not text:
                        # Fallback to basic extraction
                        text = page.extract_text()
                except Exception as page_error:
                    logger.debug(f"pdfplumber page {page_num + 1} failed: {page_error}")
                    continue
                
                if text and text.strip():
                    pdf_page = page_num + 1
                    
                    if not no_headers:
                        printed_page = extract_printed_page_number(text)
                        if printed_page:
                            header = f"\n{'='*60}\nPDF PAGE {pdf_page} | PRINTED PAGE {printed_page}\n{'='*60}\n"
                        else:
                            header = f"\n{'='*60}\nPDF PAGE {pdf_page}\n{'='*60}\n"
                        pages_content.append(header + text)
                    else:
                        pages_content.append(text)
                        
                    pages_processed += 1
        
        final_text = "\n".join(pages_content)
        logger.debug(f"pdfplumber: Extracted {len(final_text)} chars from {pages_processed} pages")
        return final_text
        
    except Exception as e:
        logger.error(f"pdfplumber extraction failed: {e}")
        return ""

def extract_with_pypdf2(pdf_path, logger, no_headers=False):
    """Extract text using PyPDF2."""
    if not PYPDF2_AVAILABLE:
        return ""
    
    try:
        pages_content = []
        pages_processed = 0
        
        with open(pdf_path, 'rb') as file:
            pdf_reader = PyPDF2.PdfReader(file)
            
            for page_num, page in enumerate(pdf_reader.pages):
                text = page.extract_text()
                
                if text and text.strip():
                    pdf_page = page_num + 1
                    
                    if not no_headers:
                        printed_page = extract_printed_page_number(text)
                        if printed_page:
                            header = f"\n{'='*60}\nPDF PAGE {pdf_page} | PRINTED PAGE {printed_page}\n{'='*60}\n"
                        else:
                            header = f"\n{'='*60}\nPDF PAGE {pdf_page}\n{'='*60}\n"
                        pages_content.append(header + text)
                    else:
                        pages_content.append(text)
                        
                    pages_processed += 1
        
        final_text = "\n".join(pages_content)
        logger.debug(f"PyPDF2: Extracted {len(final_text)} chars from {pages_processed} pages")
        return final_text
        
    except Exception as e:
        logger.error(f"PyPDF2 extraction failed: {e}")
        return ""

def extract_with_pdfminer(pdf_path, logger, no_headers=False):
    """Extract text using pdfminer."""
    if not PDFMINER_AVAILABLE:
        return ""
    
    try:
        text = pdfminer_extract_text(str(pdf_path))
        if text:
            logger.debug(f"pdfminer: Extracted {len(text)} chars")
            if not no_headers:
                # Add a note that page headers aren't available with pdfminer
                text = "\n[Note: Page headers not available with pdfminer extraction]\n\n" + text
            return text
        return ""
        
    except Exception as e:
        logger.error(f"pdfminer extraction failed: {e}")
        return ""

def get_available_methods():
    """Get list of available extraction methods."""
    methods = []
    if PYMUPDF_AVAILABLE:
        methods.append(("PyMuPDF", extract_with_pymupdf))
    if PDFPLUMBER_AVAILABLE:
        methods.append(("pdfplumber", extract_with_pdfplumber))
    if PYPDF2_AVAILABLE:
        methods.append(("PyPDF2", extract_with_pypdf2))
    if PDFMINER_AVAILABLE:
        methods.append(("pdfminer", extract_with_pdfminer))
    
    return methods

def get_available_method_names():
    """Get list of available method names only."""
    return [name for name, _ in get_available_methods()]

def extract_text_best_method(pdf_path, logger, no_headers=False):
    """
    Extract text using multiple methods and return the best result.
    
    Returns:
        tuple: (best_text, best_method_name)
    """
    methods = get_available_methods()
    
    if not methods:
        logger.error("No extraction methods available!")
        return "", ""
    
    logger.info(f"Available methods: {', '.join([m[0] for m in methods])}")
    
    # Sequential extraction - keep only the best result in memory
    best_text = ""
    best_method = ""
    best_char_count = 0
    
    for method_name, method_func in methods:
        logger.info(f"  Trying {method_name}...")
        
        try:
            extracted_text = method_func(pdf_path, logger, no_headers)
            char_count = len(extracted_text.strip()) if extracted_text else 0
            
            logger.info(f"    {method_name}: {char_count:,} characters")
            
            # Keep this result if it's better than previous
            if char_count > best_char_count:
                # Replace previous best with this one (frees old memory)
                best_text = extracted_text
                best_method = method_name
                best_char_count = char_count
                logger.info(f"    + New best: {method_name}")
            
            # Clear the extracted text to free memory immediately
            del extracted_text
            
        except Exception as e:
            logger.warning(f"    {method_name} failed: {e}")
            continue
    
    if not best_text:
        logger.error(f"All extraction methods failed for {pdf_path.name}")
        return "", ""
    
    logger.info(f"Final best: {best_method} ({best_char_count:,} characters)")
    return best_text, best_method



# --- Campaign folder configuration ---------------------------------------

DEFAULT_PDF_BOOKS_DIR = "reference/books/pdf-books"
DEFAULT_TEXT_BOOKS_DIR = "reference/books/text-books"


def get_base_directory():
    """Campaign root, from EARTHDAWN_BASE_DIR (required)."""
    base_dir = os.environ.get("EARTHDAWN_BASE_DIR")
    if not base_dir:
        raise SystemExit(
            "EARTHDAWN_BASE_DIR is not set. Point it at your campaign folder, e.g.\n"
            '  setx EARTHDAWN_BASE_DIR "C:\\Users\\wibb1\\OneDrive\\Documents\\Earthdawn\\Thresholds_Of_Stone"'
        )
    return Path(base_dir)


def get_pdf_books_directory():
    pdf_dir = os.environ.get("PDF_BOOKS_DIR", DEFAULT_PDF_BOOKS_DIR)
    return get_base_directory() / pdf_dir


def get_text_books_directory():
    text_dir = os.environ.get("TEXT_BOOKS_DIR", DEFAULT_TEXT_BOOKS_DIR)
    return get_base_directory() / text_dir