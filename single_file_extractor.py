#!/usr/bin/env python3
"""
Single File PDF Text Extractor
==============================

This script extracts text from a single specified PDF file with user-friendly prompts
and optional text cleaning. Uses multiple extraction methods and selects the best result.

Configuration:
- Set EARTHDAWN_BASE_DIR environment variable to override the base directory
- Set PDF_BOOKS_DIR environment variable to override the PDF books subdirectory (default: "reference/books/pdf-books")
- Set TEXT_BOOKS_DIR environment variable to override the text books subdirectory (default: "reference/books/text-books")
"""

import os
import sys
from pathlib import Path
import logging
from datetime import datetime

# Import shared extraction functions
from pdf_extraction_shared import (
    extract_text_best_method,
    get_available_method_names,
    get_available_methods
)

# Configuration constants for directory structure
DEFAULT_PDF_BOOKS_DIR = "reference/books/pdf-books"
DEFAULT_TEXT_BOOKS_DIR = "reference/books/text-books"

def get_base_directory():
    """Get the base directory for the project, allowing for environment configuration."""
    # Check for environment variable first
    base_dir = os.environ.get('EARTHDAWN_BASE_DIR')
    if not base_dir:
        raise SystemExit(
            "EARTHDAWN_BASE_DIR is not set. Point it at your campaign folder, e.g.\n"
            '  setx EARTHDAWN_BASE_DIR "C:\\Users\\wibb1\\OneDrive\\Documents\\Earthdawn\\Thresholds_Of_Stone"'
        )
    return Path(base_dir)

def get_pdf_books_directory():
    """Get the PDF books directory path."""
    base_dir = get_base_directory()
    pdf_dir = os.environ.get('PDF_BOOKS_DIR', DEFAULT_PDF_BOOKS_DIR)
    return base_dir / pdf_dir

def get_text_books_directory():
    """Get the text books directory path."""
    base_dir = get_base_directory()
    text_dir = os.environ.get('TEXT_BOOKS_DIR', DEFAULT_TEXT_BOOKS_DIR)
    return base_dir / text_dir

def setup_logging():
    """Setup simple logging."""
    logging.basicConfig(
        level=logging.INFO,
        format='%(levelname)s: %(message)s'
    )
    return logging.getLogger('single_extractor')

def run_text_cleaner(input_file, logger):
    """Run the text cleaner on the extracted file."""
    try:
        # Import the text cleaner
        script_dir = Path(__file__).parent
        cleaner_script = script_dir / "pdf_text_cleaner.py"
        
        if not cleaner_script.exists():
            logger.error("Text cleaner script not found: pdf_text_cleaner.py")
            return False
        
        # Run the text cleaner as a subprocess to avoid import issues
        import subprocess
        result = subprocess.run([
            sys.executable, str(cleaner_script), str(input_file)
        ], capture_output=True, text=True)
        
        if result.returncode == 0:
            logger.info("Text cleaning completed successfully")
            return True
        else:
            logger.error(f"Text cleaning failed: {result.stderr}")
            return False
            
    except Exception as e:
        logger.error(f"Failed to run text cleaner: {e}")
        return False

def get_user_input():
    """Get user inputs for file processing options."""
    print("Single File PDF Text Extractor")
    print("=" * 40)
    
    # Get PDF file path
    while True:
        pdf_input = input("\nEnter PDF file path (or just filename if in pdf-books directory): ").strip()
        if not pdf_input:
            print("Please enter a file path.")
            continue
        
        # Check if it's just a filename
        pdf_path = Path(pdf_input)
        if not pdf_path.is_absolute() and not pdf_path.exists():
            # Try in the configured pdf-books directory
            pdf_books_dir = get_pdf_books_directory()
            pdf_path = pdf_books_dir / pdf_input
        
        if pdf_path.exists() and pdf_path.suffix.lower() == '.pdf':
            break
        else:
            print(f"PDF file not found: {pdf_path}")
            continue
    
    # Get output directory (with default)
    default_output = get_text_books_directory()
    
    print(f"\nDefault output directory: {default_output}")
    output_input = input("Enter output directory (press Enter for default): ").strip()
    
    if output_input:
        output_dir = Path(output_input)
    else:
        output_dir = default_output
    
    # Create output directory if it doesn't exist
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # Get page header preference
    while True:
        page_headers = input("\nInclude page headers? (y/n) [default: y]: ").strip().lower()
        if page_headers in ['', 'y', 'yes']:
            include_headers = True
            break
        elif page_headers in ['n', 'no']:
            include_headers = False
            break
        else:
            print("Please enter 'y' or 'n'")
    
    # Get text cleaner preference
    while True:
        run_cleaner = input("Run text cleaner after extraction? (y/n) [default: n]: ").strip().lower()
        if run_cleaner in ['', 'n', 'no']:
            clean_text = False
            break
        elif run_cleaner in ['y', 'yes']:
            clean_text = True
            break
        else:
            print("Please enter 'y' or 'n'")
    
    return pdf_path, output_dir, include_headers, clean_text

def main():
    """Main execution function."""
    logger = setup_logging()
    
    # Check available methods
    methods = get_available_method_names()
    
    if not methods:
        logger.error("No PDF extraction libraries available!")
        logger.error("Install with: pip install PyMuPDF pdfplumber PyPDF2 pdfminer.six")
        sys.exit(1)
    
    print(f"Available extraction methods: {', '.join(methods)}")
    
    try:
        # Get user preferences
        pdf_path, output_dir, include_headers, clean_text = get_user_input()
        
        print(f"\nProcessing: {pdf_path.name}")
        print(f"Output to: {output_dir}")
        print(f"Page headers: {'Yes' if include_headers else 'No'}")
        print(f"Text cleaning: {'Yes' if clean_text else 'No'}")
        
        # Determine output filename
        base_name = pdf_path.stem
        output_file = output_dir / f"{base_name}.best-extraction.txt"
        
        # Check if file exists and ask about overwriting
        if output_file.exists():
            print(f"\nOutput file already exists: {output_file.name}")
            while True:
                overwrite = input("Overwrite? (y/n): ").strip().lower()
                if overwrite in ['y', 'yes']:
                    break
                elif overwrite in ['n', 'no']:
                    # Create timestamped version
                    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
                    output_file = output_dir / f"{base_name}.{timestamp}.best-extraction.txt"
                    print(f"Creating new file: {output_file.name}")
                    break
                else:
                    print("Please enter 'y' or 'n'")
        
        # Extract text using all methods and get the best result
        print(f"\nTesting extraction methods...")
        # Convert include_headers to no_headers for shared function
        no_headers = not include_headers
        extracted_text, best_method = extract_text_best_method(pdf_path, logger, no_headers)
        
        if not extracted_text:
            logger.error("No text extracted from any method!")
            sys.exit(1)
        
        # Create output with metadata header
        header = f"""# {pdf_path.name} - Multi-Method Text Extraction
# Best Method: {best_method.upper()}
# Extraction Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
# Total Characters: {len(extracted_text):,}
# Page Headers: {'Included' if include_headers else 'Excluded'}
#
# Methods Tested: {', '.join(methods)}
# This extraction used the method that produced the most complete text.
#
{'='*80}

"""
        
        final_text = header + extracted_text
        
        # Write output file
        try:
            with open(output_file, 'w', encoding='utf-8') as f:
                f.write(final_text)
            
            logger.info(f"Best extraction ({best_method}) saved to: {output_file.name}")
            logger.info(f"File size: {len(final_text):,} characters")
            
        except Exception as e:
            logger.error(f"Failed to write {output_file}: {e}")
            sys.exit(1)
        
        # Run text cleaner if requested
        if clean_text:
            print(f"\nRunning text cleaner...")
            if run_text_cleaner(output_file, logger):
                print("Text cleaning completed!")
            else:
                print("Text cleaning failed, but original extraction is still available.")
        
        print(f"\nSUCCESS: Text extraction complete!")
        print(f"Output file: {output_file}")
        
    except KeyboardInterrupt:
        print("\n\nOperation cancelled by user.")
        sys.exit(1)
    except Exception as e:
        logger.error(f"Unexpected error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()