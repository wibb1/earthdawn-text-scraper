#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
Table Formatter

This script formats tables in text files extracted from PDFs.
It identifies tables, aligns columns, and formats them for better readability.

Usage:
    python table_formatter.py input_file output_file [--format {text|markdown|ascii}]
"""

import re
import sys
import os
import argparse

# Table detection patterns
TABLE_KEYWORDS = [
    "table", "chart", "step", "dice", "action", "modifier", 
    "attribute", "point cost", "distance", "weight", 
    "conversion", "damage", "wound", "recovery"
]

def is_table_header(line):
    """Check if a line appears to be a table header."""
    if not line.strip():
        return False
        
    # Check against table keywords
    line_lower = line.lower()
    for keyword in TABLE_KEYWORDS:
        if keyword in line_lower:
            return True
            
    # Look for column headers (often ALL_CAPS or Title Case)
    words = line.strip().split()
    if len(words) >= 2 and all(w.istitle() or w.isupper() for w in words):
        return True
        
    return False

def is_table_row(line):
    """Check if a line appears to be a table row."""
    if not line.strip():
        return False
        
    # Check for multiple space-separated columns
    parts = re.split(r'\s{2,}', line.strip())
    parts = [p for p in parts if p.strip()]
    if len(parts) >= 2:
        return True
        
    # Check for numeric data patterns common in tables
    if re.match(r'^\s*[\d+-]+\s*$', line):
        return True
        
    return False

def find_tables(lines):
    """Find table sections in the document."""
    tables = []
    i = 0
    
    while i < len(lines):
        # Check for common table identifiers
        is_table_section = False
        
        # Check for explicit table headers
        if i < len(lines) and "table" in lines[i].lower():
            is_table_section = True
        
        # Check for structured data that looks like a table
        elif i < len(lines) and is_table_row(lines[i]):
            # Look ahead to confirm it's a table (need at least 2 rows with similar structure)
            if i+1 < len(lines) and is_table_row(lines[i+1]):
                is_table_section = True
        
        # Check for special cases like Step/Action Dice Table
        elif i+2 < len(lines) and "step" in lines[i].lower() and "number" in lines[i+1].lower() and "action" in lines[i+2].lower():
            is_table_section = True
        
        if is_table_section:
            # Find table start (backtrack if needed)
            table_start = i
            while table_start > 0:
                if not lines[table_start-1].strip():
                    break
                if not is_table_header(lines[table_start-1]) and not is_table_row(lines[table_start-1]):
                    break
                table_start -= 1
            
            # Look ahead to see if this is the Step/Action Dice table
            is_step_table = False
            for j in range(i, min(i+5, len(lines))):
                if "step" in lines[j].lower() and "dice" in lines[j].lower():
                    is_step_table = True
                    break
            
            # Find table end
            table_end = i
            blank_count = 0
            while table_end < len(lines) - 1:
                table_end += 1
                
                # For Step tables, be more aggressive about capturing all content
                if is_step_table and re.match(r'^\s*\d+\s+D\d+', lines[table_end]):
                    blank_count = 0
                    continue
                    
                if not lines[table_end].strip():
                    blank_count += 1
                    if blank_count >= 2:
                        table_end -= 2  # Go back to before blank lines
                        break
                elif not is_table_row(lines[table_end]) and not is_table_header(lines[table_end]):
                    break
                else:
                    blank_count = 0
            
            # Get table title (if any)
            title = ""
            for j in range(max(0, table_start-2), table_start):
                if lines[j].strip() and is_table_header(lines[j]):
                    title = lines[j].strip()
                    break
            
            # Add table to results
            tables.append({
                'start': table_start,
                'end': table_end,
                'title': title,
                'content': lines[table_start:table_end+1]
            })
            
            # Skip to end of detected table
            i = table_end + 1
        else:
            i += 1
    
    return tables

def parse_table(content):
    """Parse table content into a structured format."""
    if not content:
        return [], 0
    
    # Try to determine number of columns by finding row with most columns
    max_columns = 0
    rows = []
    
    # Special handling for step/dice tables which often have paired columns
    is_step_dice_table = any("step" in line.lower() and "dice" in line.lower() for line in content)
    
    for line in content:
        if not line.strip():
            rows.append([])
            continue
        
        # Split by groups of whitespace
        parts = re.split(r'\s{2,}', line.strip())
        parts = [p.strip() for p in parts if p.strip()]
        
        # For Step/Dice tables, try to properly align paired columns
        if is_step_dice_table and len(parts) >= 2:
            # Check if this might be a row with paired columns (e.g., "1   D4-2   21   D20+2D8")
            if len(parts) >= 4 and parts[0].isdigit() and parts[2].isdigit():
                # Rearrange as two separate pairs
                rows.append([parts[0], parts[1]])
                rows.append([parts[2], parts[3]])
                max_columns = max(max_columns, 2)
                continue
        
        rows.append(parts)
        max_columns = max(max_columns, len(parts))
    
    # Normalize all rows to have same number of columns
    for i, row in enumerate(rows):
        if len(row) < max_columns:
            rows[i] = row + [''] * (max_columns - len(row))
    
    # Calculate column widths
    col_widths = [0] * max_columns
    for row in rows:
        for i, cell in enumerate(row):
            if i < max_columns:
                col_widths[i] = max(col_widths[i], len(cell))
    
    return rows, col_widths

def format_table_text(title, rows, col_widths):
    """Format table in plain text with aligned columns."""
    result = []
    
    # Add title if present
    if title:
        result.append(title)
        result.append('')
    
    # Check if this is a Step/Action Dice table and handle specially
    is_step_table = title and "step" in title.lower() and "dice" in title.lower()
    if is_step_table:
        # Find header rows
        header_indices = []
        for i, row in enumerate(rows):
            if row and any("step" in cell.lower() for cell in row):
                header_indices.append(i)
        
        # Format as a special 4-column table
        if header_indices and len(rows) > header_indices[0] + 1:
            # Extract headers
            header_row = []
            for idx in header_indices:
                if idx < len(rows):
                    header_row.extend(rows[idx])
            
            # Remove duplicate headers
            header_row = list(dict.fromkeys(header_row))
            
            # Add header
            result.append(' '.join(h.ljust(15) for h in header_row))
            result.append('-' * 60)  # Separator line
            
            # Group data by pairs to create 4 columns
            data_rows = [r for i, r in enumerate(rows) if i not in header_indices and any(r)]
            
            # Collect all numeric entries
            step_entries = []
            for row in data_rows:
                if row and row[0].strip().isdigit():
                    step_entries.append(row)
            
            # Format in pairs
            for i in range(0, len(step_entries), 2):
                if i+1 < len(step_entries):
                    left_pair = step_entries[i]
                    right_pair = step_entries[i+1]
                    line = ''
                    if len(left_pair) >= 2:
                        line += left_pair[0].ljust(10) + left_pair[1].ljust(15)
                    if len(right_pair) >= 2:
                        line += right_pair[0].ljust(10) + right_pair[1].ljust(15)
                    result.append(line.rstrip())
                else:
                    # Handle odd last row
                    left_pair = step_entries[i]
                    line = ''
                    if len(left_pair) >= 2:
                        line += left_pair[0].ljust(10) + left_pair[1].ljust(15)
                    result.append(line.rstrip())
            
            return '\n'.join(result)
    
    # Check for attribute tables which often have paired rows
    is_attr_table = title and any(keyword in title.lower() for keyword in ["attribute", "modifier", "point", "cost"])
    if is_attr_table:
        # Format as an aligned two-column table
        header_indices = []
        for i, row in enumerate(rows):
            if row and len(row) >= 2 and not row[0].isdigit() and not row[1].isdigit():
                header_indices.append(i)
        
        if header_indices:
            # Add header
            if header_indices:
                header = rows[header_indices[0]]
                if len(header) >= 2:
                    result.append(f"{header[0].ljust(15)} {header[1].ljust(15)}")
                    result.append('-' * 30)
            
            # Add data rows
            data_rows = [r for i, r in enumerate(rows) if i not in header_indices and any(r)]
            for row in data_rows:
                if len(row) >= 2:
                    result.append(f"{row[0].ljust(15)} {row[1].ljust(15)}")
            
            return '\n'.join(result)
    
    # Check for conversion tables which often have special formatting
    is_conversion_table = title and any(keyword in title.lower() for keyword in ["conversion", "distance", "weight"])
    if is_conversion_table:
        # Try to detect sections within the table
        sections = {}
        current_section = "General"
        
        for row in rows:
            if not row or not any(row):
                continue
            
            # Check if this is a section header
            if len(row) == 1 and row[0].strip() and not row[0].strip()[0].isdigit():
                current_section = row[0].strip()
                sections[current_section] = []
            else:
                if current_section not in sections:
                    sections[current_section] = []
                sections[current_section].append(row)
        
        # Format each section
        for section, section_rows in sections.items():
            if section != "General":
                result.append(section)
                result.append('-' * len(section))
            
            for row in section_rows:
                if not row or not any(row):
                    result.append('')
                    continue
                
                # Format as an aligned row
                result.append('  '.join(cell.ljust(col_widths[i]) for i, cell in enumerate(row) if cell))
            
            result.append('')
        
        return '\n'.join(result)
    
    # Standard table formatting
    for row in rows:
        if not row:
            result.append('')
            continue
        
        # Format cells with proper spacing
        line = ''
        for i, cell in enumerate(row):
            if i < len(col_widths):
                line += cell.ljust(col_widths[i] + 2)
            else:
                line += cell
        
        result.append(line.rstrip())
    
    return '\n'.join(result)

def format_table_markdown(title, rows, col_widths):
    """Format table in Markdown format."""
    result = []
    
    # Add title as heading
    if title:
        result.append(f"### {title}")
        result.append('')
    
    # Skip empty tables
    if not rows or all(not row for row in rows):
        return '\n'.join(result)
    
    # Find first non-empty row to use as header
    header_row = next((r for r in rows if r), [])
    
    # Generate markdown table
    header = '| ' + ' | '.join(cell.ljust(width) for cell, width in zip(header_row, col_widths)) + ' |'
    result.append(header)
    
    # Generate separator row
    separator = '| ' + ' | '.join('-' * width for width in col_widths) + ' |'
    result.append(separator)
    
    # Generate data rows (skip header)
    start_idx = rows.index(header_row) + 1 if header_row in rows else 0
    for row in rows[start_idx:]:
        if not row:
            continue
        data_row = '| ' + ' | '.join(cell.ljust(width) for cell, width in zip(row, col_widths)) + ' |'
        result.append(data_row)
    
    result.append('')
    return '\n'.join(result)

def format_table_ascii(title, rows, col_widths):
    """Format table with ASCII box drawing characters."""
    result = []
    
    # Add title
    if title:
        result.append(title)
        result.append('')
    
    # Skip empty tables
    if not rows or all(not row for row in rows):
        return '\n'.join(result)
    
    # Calculate total width
    total_width = sum(col_widths) + 3 * len(col_widths) + 1
    
    # Create top border
    result.append('+' + '-' * (total_width - 2) + '+')
    
    # Find first non-empty row to use as header
    header_row = next((r for r in rows if r), [])
    
    # Add header row
    header_line = '| ' + ' | '.join(cell.ljust(width) for cell, width in zip(header_row, col_widths)) + ' |'
    result.append(header_line)
    
    # Add separator
    result.append('+' + '-' * (total_width - 2) + '+')
    
    # Add data rows (skip header)
    start_idx = rows.index(header_row) + 1 if header_row in rows else 0
    for row in rows[start_idx:]:
        if not row:
            continue
        data_row = '| ' + ' | '.join(cell.ljust(width) for cell, width in zip(row, col_widths)) + ' |'
        result.append(data_row)
    
    # Add bottom border
    result.append('+' + '-' * (total_width - 2) + '+')
    result.append('')
    
    return '\n'.join(result)

def process_file(input_file, output_file=None, format_type='text'):
    """Process input file, format tables, and write to output file."""
    if output_file is None:
        output_file = input_file
    
    try:
        # Read input file
        with open(input_file, 'r', encoding='utf-8') as f:
            content = f.read()
        
        lines = content.split('\n')
        
        # Find tables
        tables = find_tables(lines)
        print(f"Found {len(tables)} potential tables in the document.")
        
        # Format tables
        formatted_tables = {}
        for i, table in enumerate(tables):
            rows, col_widths = parse_table(table['content'])
            
            if format_type == 'markdown':
                formatted_text = format_table_markdown(table['title'], rows, col_widths)
            elif format_type == 'ascii':
                formatted_text = format_table_ascii(table['title'], rows, col_widths)
            else:  # Default to text
                formatted_text = format_table_text(table['title'], rows, col_widths)
            
            formatted_tables[i] = {
                'start': table['start'],
                'end': table['end'],
                'text': formatted_text
            }
        
        # Replace tables in original content
        new_lines = lines.copy()
        
        # Process tables in reverse order to avoid offset issues
        for i in sorted(formatted_tables.keys(), reverse=True):
            table = formatted_tables[i]
            start_line = table['start']
            end_line = table['end']
            formatted_text = table['text']
            
            # Replace original table with formatted version
            formatted_lines = formatted_text.split('\n')
            new_lines[start_line:end_line+1] = formatted_lines
        
        # Write output
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write('\n'.join(new_lines))
        
        print(f"Table formatting complete! Processed {len(tables)} tables.")
        print(f"Output written to {output_file}")
        
    except Exception as e:
        print(f"Error processing file: {str(e)}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

def main():
    parser = argparse.ArgumentParser(description='Format tables in text files extracted from PDFs.')
    parser.add_argument('input_file', help='Path to the input file')
    parser.add_argument('output_file', nargs='?', help='Path to the output file (defaults to input)')
    parser.add_argument('--format', choices=['text', 'markdown', 'ascii'], default='text',
                        help='Output format (default: text)')
    
    args = parser.parse_args()
    
    # Validate input file
    if not os.path.isfile(args.input_file):
        print(f"Error: Input file '{args.input_file}' does not exist.")
        sys.exit(1)
    
    # Process file
    process_file(args.input_file, args.output_file, args.format)

if __name__ == "__main__":
    main()