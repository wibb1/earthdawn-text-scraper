import re
from pathlib import Path

def is_sentence_end(line):
    """Check if line ends with sentence-ending punctuation."""
    return bool(re.search(r'[.!?:]$', line.strip()))

def is_sentence_start(line):
    """Check if line starts a new sentence."""
    line = line.strip()
    if not line:
        return False
    return line[0].isupper() and not is_title(line)

def is_title(line):
    """Check if line appears to be a title based on format and context."""
    line = line.strip()
    if not line:
        return False
        
    # Check basic title characteristics
    if (line.isupper() or                                         # ALL CAPS
        bool(re.match(r'^[A-Z][a-z]+(?: [A-Z][a-z]+)*$', line)) # Title Case
       ):
        return True
        
    # Typical title characteristics
    if (len(line) < 72 and                    # Generally shorter
        not any(c in line for c in '.!?:,;')  # No punctuation
       ):
        return True
        
    return False

def is_list_or_table(line):
    """Check if line is part of a list or table."""
    line = line.strip()
    return bool(
        line.startswith('•') or
        line.startswith('-') or
        re.match(r'^\d+[.)]', line) or
        re.match(r'^[A-Za-z]+[.)]', line) or
        re.search(r'\s{3,}\S', line)  # Multiple spaces indicating table alignment
    )

def is_stats_block(line):
    """Check if line is part of a stats block."""
    return bool(
        re.match(r'^(Step|Action|Strain|Cost):', line.strip()) or
        re.match(r'^[A-Z][a-z]+:', line.strip())  # Other stat indicators
    )

def should_join_lines(current_line, next_line):
    """Determine if two lines should be joined."""
    if not current_line or not next_line:
        return False

    current = current_line.strip()
    next_text = next_line.strip()

    # Don't join if either line is empty
    if not current or not next_text:
        return False

    # Don't join if next line is a title
    if is_title(next_text):
        return False

    # Don't join if either line is a list/table entry
    if is_list_or_table(current) or is_list_or_table(next_text):
        return False

    # Don't join if either line is a stats block
    if is_stats_block(current) or is_stats_block(next_text):
        return False

    # Always join hyphenated words
    if current.endswith('-'):
        return True

    # Join unless the next line starts a new sentence
    return not is_sentence_start(next_text)

def clean_text(input_file_path, output_file_path=None):
    """Clean PDF extracted text while preserving structure."""
    
    if output_file_path is None:
        output_file_path = str(Path(input_file_path).with_suffix('')) + '_cleaned' + Path(input_file_path).suffix
    
    # Read the input file
    with open(input_file_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Remove page header blocks
    content = re.sub(r'={20,}\nPDF PAGE \d+ \| PRINTED PAGE \d+\n={20,}\n\d+\n', '', content)
    
    # Split into sections (preserve empty lines between sections)
    sections = re.split(r'\n\n+', content)
    cleaned_sections = []
    
    for section in sections:
        if not section.strip():
            cleaned_sections.append('')
            continue
        
        lines = section.split('\n')
        cleaned_lines = []
        i = 0
        
        while i < len(lines):
            current_line = lines[i].strip()
            
            # Skip empty lines
            if not current_line:
                i += 1
                continue
            
            # Keep titles on their own line
            if is_title(current_line):
                cleaned_lines.append(current_line)
                i += 1
                continue
            
            # Keep list items and table rows as is
            if is_list_or_table(current_line):
                cleaned_lines.append(current_line)
                i += 1
                continue
            
            # Keep stats blocks as is
            if is_stats_block(current_line):
                cleaned_lines.append(current_line)
                i += 1
                continue
            
            # Join lines as long as should_join_lines returns True
            joined_line = current_line
            while i < len(lines) - 1 and should_join_lines(joined_line, lines[i + 1].strip()):
                next_line = lines[i + 1].strip()
                print(repr(current_line), repr(lines[i + 1].strip()))
                if joined_line.endswith('-'):
                    joined_line = joined_line[:-1] + next_line.lstrip()
                else:
                    joined_line = joined_line + ' ' + next_line
                i += 1
            cleaned_lines.append(joined_line)
            i += 1
        
        # Join the cleaned lines appropriately
        cleaned_section = '\n'.join(line for line in cleaned_lines if line)
        if cleaned_section:
            cleaned_sections.append(cleaned_section)
    
    # Join sections with proper spacing
    cleaned_content = '\n\n'.join(cleaned_sections)
    
    # Clean up multiple consecutive empty lines
    cleaned_content = re.sub(r'\n\n\n+', '\n\n', cleaned_content)
    
    # Write the cleaned content
    with open(output_file_path, 'w', encoding='utf-8') as f:
        f.write(cleaned_content)
    
    return output_file_path

if __name__ == '__main__':
    import sys
    
    if len(sys.argv) < 2:
        print("Usage: python pdf_text_cleaner_v8.py input_file [output_file]")
        sys.exit(1)
    
    input_file = sys.argv[1]
    output_file = sys.argv[2] if len(sys.argv) > 2 else None
    
    try:
        output_path = clean_text(input_file, output_file)
        print(f"Cleaned text has been saved to: {output_path}")
    except Exception as e:
        print(f"Error: {str(e)}")
        sys.exit(1)
