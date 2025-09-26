#!/usr/bin/env python
"""
Page Number Cleaner

This script removes standalone page numbers from text files extracted from PDFs.
It searches for various patterns of page numbers (standalone numbers surrounded by blank lines)
and removes them, maintaining proper formatting. It carefully avoids removing numbers
that appear to be part of tables or structured content.

Usage:
    python page_number_cleaner.py input_file output_file

If output_file is not specified, it will modify the input file in place.
"""

import re
import sys
import os

def is_table_header(line):
    """
    Check if the line appears to be a table header.
    
    Args:
        line (str): Line text to check
        
    Returns:
        bool: True if the line appears to be a table header
    """
    table_header_keywords = [
        "table", "chart", "value", "step", "rating", "capacity",
        "threshold", "damage", "bonus", "penalty", "modifier",
        "stat", "score", "level", "rank"
    ]
    
    lower_line = line.lower()
    
    # Check if line contains table header keywords
    for keyword in table_header_keywords:
        if keyword in lower_line:
            return True
    
    return False

def is_likely_table_row(line):
    """
    Check if a line appears to be a table row.
    
    Args:
        line (str): Line text to check
        
    Returns:
        bool: True if the line appears to be a table row
    """
    # Check if line consists of just a number
    if re.match(r'^\s*\d+\s*$', line):
        return True
        
    # Check if line has tab-like separations or multiple whitespace chunks
    if re.search(r'\S+\s{2,}\S+', line):
        return True
        
    # Check if line has common table formatting characters
    if re.search(r'[|+\-]{3,}', line):
        return True
        
    return False

def is_page_number(line, index, lines):
    """
    Determine if a line is likely a page number rather than part of table content.
    
    Args:
        line (str): The line text to check
        index (int): Index of the line in the document
        lines (list): All lines in the document
        
    Returns:
        bool: True if the line is likely a page number
    """
    # Must be just a number to be a page number
    if not re.match(r'^\s*\d+\s*$', line):
        return False
    
    # Get the number value
    page_num = int(line.strip())
    
    # Check surrounding lines (before and after)
    prev_blank = index == 0 or not lines[index-1].strip()
    next_blank = index == len(lines)-1 or not lines[index+1].strip()
    
    # Special case: If the line following a number is a table header, and the number
    # is between 1-1000, it's almost certainly a page number and should be removed
    if index < len(lines) - 1 and is_table_header(lines[index+1].strip()) and page_num < 1000:
        return True
    
    # If the number is between blank lines, it's likely a page number
    if prev_blank and next_blank:
        return True
        
    # Page numbers are often alone at the top or bottom of a page
    # surrounded by at least one blank line
    if (prev_blank or next_blank):
        # If the number is small enough to be a page number (typically < 1000)
        if page_num < 1000:
            return True
            
    return False

def clean_page_numbers(text):
    """
    Find and remove page numbers that appear on their own line,
    while preserving actual table content.
    
    Args:
        text (str): The text content to process
        
    Returns:
        tuple: (processed text with page numbers removed, count of removals)
    """
    lines = text.split('\n')
    removal_count = 0
    result_lines = []
    skip_next = False
    i = 0
    
    while i < len(lines):
        line = lines[i].strip()
        
        # Check if this line contains just a number
        if re.match(r'^\d+$', line):
            # Determine if it's a page number (rather than table content)
            if is_page_number(line, i, lines):
                removal_count += 1
                
                # Skip any blank lines right after the page number
                next_blank = i < len(lines) - 1 and not lines[i+1].strip()
                if next_blank:
                    skip_next = True
                    
                # Don't add this line to the result
                i += 1
                continue
        
        # Handle skipping the blank line after a page number
        if skip_next and not line:
            skip_next = False
            i += 1
            continue
            
        result_lines.append(lines[i])
        i += 1
    
    return '\n'.join(result_lines), removal_count

def process_file(input_file, output_file=None):
    """
    Process the input file and write the result to the output file.
    If no output file is specified, modify the input file in place.
    
    Args:
        input_file (str): Path to the input file
        output_file (str, optional): Path to the output file
    """
    # Default to modifying in place
    if output_file is None:
        output_file = input_file
    
    try:
        # Read the entire file
        with open(input_file, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Process the content
        cleaned_content, removal_count = clean_page_numbers(content)
        
        # Write the result
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write(cleaned_content)
        
        # Report statistics
        original_lines = content.count('\n') + 1
        cleaned_lines = cleaned_content.count('\n') + 1
        
        print(f"Processing complete!")
        print(f"Original lines: {original_lines}")
        print(f"Lines after cleaning: {cleaned_lines}")
        print(f"Page numbers removed: {removal_count}")
        
    except Exception as e:
        print(f"Error processing file: {e}")
        sys.exit(1)

if __name__ == "__main__":
    # Parse command line arguments
    if len(sys.argv) < 2:
        print("Usage: python page_number_cleaner.py input_file [output_file]")
        sys.exit(1)
        
    input_file = sys.argv[1]
    
    output_file = None
    if len(sys.argv) > 2:
        output_file = sys.argv[2]
    
    # Check if input file exists
    if not os.path.isfile(input_file):
        print(f"Error: Input file '{input_file}' does not exist.")
        sys.exit(1)
    
    # Process the file
    process_file(input_file, output_file)