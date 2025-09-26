#!/usr/bin/env python3
"""
Practical Multi-Method PDF Text Extractor
==========================================

This script uses multiple PDF extraction methods, compares results,
and keeps the best extraction. Includes reasonable logging and progress tracking.
"""

import os
import sys
import argparse
from pathlib import Path
import logging
from datetime import datetime

try:
    import fitz  # PyMuPDF
    # Confirm we have the version that supports the functions we use
    if hasattr(fitz.Page, 'get_text'):
        PYMUPDF_AVAILABLE = True
    else:
        PYMUPDF_AVAILABLE = False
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

def setup_logging():
    """Setup logging with reasonable verbosity."""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    log_dir = Path(__file__).parent / "logs"
    log_dir.mkdir(exist_ok=True)
    
    # Create logger
    logger = logging.getLogger('pdf_extractor')
    logger.setLevel(logging.INFO)
    
    # File handler (detailed)
    log_file = log_dir / f"extraction_{timestamp}.log"
    file_handler = logging.FileHandler(log_file)
    file_handler.setLevel(logging.DEBUG)
    file_formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
    file_handler.setFormatter(file_formatter)
    
    # Console handler (less verbose)
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO)
    console_formatter = logging.Formatter('%(levelname)s: %(message)s')
    console_handler.setFormatter(console_formatter)
    
    logger.addHandler(file_handler)
    logger.addHandler(console_handler)
    
    return logger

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
        doc = fitz.Document(str(pdf_path))  # Use Document instead of open
        pages_content = []
        pages_processed = 0
        
        for page_num in range(doc.page_count):
            page = doc[page_num]
            text = page.get_text("text") # type: ignore
            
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

def extract_with_pdfminer(pdf_path, logger):
    """Extract text using pdfminer."""
    if not PDFMINER_AVAILABLE:
        return ""
    
    try:
        text = pdfminer_extract_text(str(pdf_path))
        if text:
            logger.debug(f"pdfminer: Extracted {len(text)} chars")
            return text
        return ""
        
    except Exception as e:
        logger.error(f"pdfminer extraction failed: {e}")
        return ""

def process_pdf(pdf_path, output_dir, logger, no_headers=False):
    """Process a single PDF with sequential extraction and comparison to minimize memory usage."""
    
    logger.info(f"Processing: {pdf_path.name}")
    
    # Available methods in order of preference (PyMuPDF usually best)
    methods = []
    if PYMUPDF_AVAILABLE:
        methods.append(("PyMuPDF", extract_with_pymupdf))
    if PDFPLUMBER_AVAILABLE:
        methods.append(("pdfplumber", extract_with_pdfplumber))
    if PYPDF2_AVAILABLE:
        methods.append(("PyPDF2", extract_with_pypdf2))
    if PDFMINER_AVAILABLE:
        methods.append(("pdfminer", extract_with_pdfminer))
    
    if not methods:
        logger.error("No extraction methods available!")
        return False
    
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
        return False
    
    logger.info(f"Final best: {best_method} ({best_char_count:,} characters)")
    
    # Create output with metadata header
    header = f"""# {pdf_path.name} - Multi-Method Text Extraction
# Best Method: {best_method.upper()}
# Extraction Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
# Total Characters: {len(best_text):,}
#
# Methods Tested: {', '.join([m[0] for m in methods])}
# This extraction used the method that produced the most complete text.
#
{'='*80}

"""
    
    final_text = header + best_text
    
    # Clear best_text to free memory before writing
    del best_text
    
    # Write output file with timestamp if file exists
    base_output_file = output_dir / f"{pdf_path.name}.best-extraction.txt"
    
    if base_output_file.exists():
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        output_file = output_dir / f"{pdf_path.stem}.{timestamp}.best-extraction.txt"
        logger.info(f"File exists, creating timestamped version: {output_file.name}")
    else:
        output_file = base_output_file
    
    try:
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write(final_text)
        
        logger.info(f"+ Best extraction ({best_method}) saved to {output_file.name}")
        logger.info(f"  Final size: {len(final_text):,} characters")
        
        # Clear final_text to free memory
        del final_text
        
        return True
        
    except Exception as e:
        logger.error(f"Failed to write {output_file}: {e}")
        return False

def main():
    """Main execution function."""
    
    # Parse command-line arguments
    parser = argparse.ArgumentParser(description="Multi-Method PDF Text Extractor")
    parser.add_argument("--no-headers", action="store_true", 
                        help="Exclude page headers (PDF page numbers and separators) from output")
    args = parser.parse_args()
    
    # Setup logging
    logger = setup_logging()
    
    print("Multi-Method Earthdawn PDF Text Extractor")
    print("="*50)
    
    # Check available methods
    methods = []
    if PYMUPDF_AVAILABLE:
        methods.append("PyMuPDF")
    if PDFPLUMBER_AVAILABLE:
        methods.append("pdfplumber") 
    if PYPDF2_AVAILABLE:
        methods.append("PyPDF2")
    if PDFMINER_AVAILABLE:
        methods.append("pdfminer")
    
    if not methods:
        logger.error("No PDF extraction libraries available!")
        logger.error("Install with: pip install PyMuPDF pdfplumber PyPDF2 pdfminer.six")
        sys.exit(1)
    
    print(f"Available methods: {', '.join(methods)}")
    if args.no_headers:
        print("Running in no-headers mode: Page headers will be excluded")
    print()
    
    # Setup paths
    script_dir = Path(__file__).parent
    pdf_dir = script_dir.parent / "reference" / "books" / "pdf-books"
    output_dir = script_dir.parent / "reference" / "books" / "text-books"
    
    logger.info(f"PDF Source: {pdf_dir}")
    logger.info(f"Output Dir: {output_dir}")
    
    # Validate directories
    if not pdf_dir.exists():
        logger.error(f"PDF directory not found: {pdf_dir}")
        sys.exit(1)
    
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # Find PDFs
    pdf_files = [f for f in pdf_dir.glob("*.pdf") if not f.name.startswith("~$")]
    
    if not pdf_files:
        logger.error("No PDF files found!")
        sys.exit(1)
    
    logger.info(f"Found {len(pdf_files)} PDF files to process")
    
    # Process each PDF
    successful = 0
    for pdf_file in pdf_files:
        if process_pdf(pdf_file, output_dir, logger, args.no_headers):
            successful += 1
        print()  # Spacing between files
    
    # Summary
    logger.info(f"Processing complete: {successful}/{len(pdf_files)} files successful")
    
    if successful == len(pdf_files):
        print(f"SUCCESS: All {successful} files processed successfully!")
        print(f"Best extractions saved with '.best-extraction.txt' extension")
    else:
        print(f"WARNING: {len(pdf_files) - successful} files failed to process")

if __name__ == "__main__":
    main()
