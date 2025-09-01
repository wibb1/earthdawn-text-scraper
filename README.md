# Earthdawn PDF Text Extractor

This directory contains Python scripts to extract text from Earthdawn 4th Edition PDF rulebooks, solving the issues encountered with Microsoft Word conversion where background images interfere with text extraction.

## Files

- **`practical_multi_extractor.py`** - Main extraction script with multiple PDF processing methods
- **`requirements.txt`** - Python package dependencies
- **`extract.bat`** - Windows batch file for easy setup and execution
- **`extract.ps1`** - PowerShell script for easy setup and execution
- **`README.md`** - This file

## Quick Start (Windows)

### Option 1: Batch File
1. **Double-click `extract.bat`** - This will:
   - Check Python installation
   - Create a virtual environment
   - Install required packages
   - Run the extraction automatically

### Option 2: PowerShell (Recommended)
1. **Right-click `extract.ps1` → Run with PowerShell** - This will:
   - Check Python installation with better error handling
   - Create a virtual environment
   - Install required packages
   - Run the extraction with detailed progress

## Manual Setup

If you prefer manual setup or are on a non-Windows system:

```bash
# Create virtual environment
python -m venv venv

# Activate virtual environment
# Windows:
venv\Scripts\activate.bat
# Linux/Mac:
source venv/bin/activate

# Install requirements
pip install -r requirements.txt

# Run extraction
python practical_multi_extractor.py
```

## How It Works

The script uses multiple PDF extraction libraries to ensure the best possible text extraction:

1. **PyMuPDF (fitz)** - Primary method, excellent with complex layouts and background images
2. **pdfplumber** - Table-aware extraction, handles tabular data well (with timeout protection)
3. **PyPDF2** - Basic fallback extraction method
4. **pdfminer.six** - Layout-preserving extraction, good for structured content

The script processes files sequentially (memory-optimized) and uses the method that extracts the most text, ensuring you get the most complete extraction possible.

## Input and Output

- **Input**: PDF files from `../reference/books/pdf-books/`
- **Output**: Text files in `../reference/books/text-books/` with `.best-extraction.txt` suffix
- **Timestamping**: Files are timestamped to prevent overwrites when re-running extraction
- **Log**: Detailed log in `pdf_extraction.log`

## Command Line Options

```bash
# Process all PDFs (default)
python practical_multi_extractor.py

# The script automatically processes all PDFs found in the input directory
# Output files use the format: [filename].[timestamp].best-extraction.txt
```

## Expected Results

The extracted text files will:
- Have complete text without gaps from background images
- Be named with timestamps: `filename.YYYYMMDD_HHMMSS.best-extraction.txt`
- Include page structure with proper text flow
- Have proper headers with extraction metadata
- Use the best extraction method automatically selected by the system

## Recent Improvements

- **Memory Optimization**: Sequential processing prevents CPU strain on large files
- **Unicode Compatibility**: Windows console-compatible logging (no checkmark/emoji issues)
- **Error Handling**: Improved timeout protection for problematic extraction methods
- **Automatic Method Selection**: Uses the extraction method that provides the most complete text

## Troubleshooting

1. **"No PDF extraction libraries available"** - Run `pip install -r requirements.txt`
2. **Permission errors** - Run command prompt as administrator
3. **Import errors** - Make sure you're in the activated virtual environment
4. **Empty output** - Check that PDF files aren't password protected or corrupted

## Comparison with Word Conversion

This method should provide superior results compared to Microsoft Word conversion because:
- Handles background images properly without text occlusion
- Preserves text layering and reading order
- Extracts hidden or overlapped text that Word might miss
- Maintains better formatting and structure
- Processes all content programmatically without layout engine interference
