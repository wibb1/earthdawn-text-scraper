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

# Import shared extraction functions
from pdf_extraction_shared import (
    extract_text_best_method,
    get_available_method_names,
    get_available_methods
)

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

# All extraction functions are now in pdf_extraction_shared.py

def process_pdf(pdf_path, output_dir, logger, no_headers=False):
    """Process a single PDF using the shared extraction functions."""
    
    logger.info(f"Processing: {pdf_path.name}")
    
    # Use shared extraction function
    best_text, best_method = extract_text_best_method(pdf_path, logger, no_headers)
    
    if not best_text:
        logger.error(f"All extraction methods failed for {pdf_path.name}")
        return False
    
    # Get method names for metadata
    methods = get_available_method_names()
    
    # Create output with metadata header
    header = f"""# {pdf_path.name} - Multi-Method Text Extraction
# Best Method: {best_method.upper()}
# Extraction Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
# Total Characters: {len(best_text):,}
#
# Methods Tested: {', '.join(methods)}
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
    methods = get_available_method_names()
    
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
