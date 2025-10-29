import os
import re

def replace_text_white(file_path):
    """Replace text-white with text-gray-600, excluding dark mode styles"""
    with open(file_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    original_content = content
    changes_made = 0
    
    # Split content into lines for processing
    lines = content.split('\n')
    new_lines = []
    
    for line in lines:
        # Find all occurrences of text-white in the line
        new_line = line
        
        # Replace text-white only if not preceded by "dark:"
        # We'll do this by finding all matches and checking context
        pos = 0
        result = []
        
        while pos < len(new_line):
            idx = new_line.find('text-white', pos)
            if idx == -1:
                result.append(new_line[pos:])
                break
            
            # Add everything before this match
            result.append(new_line[pos:idx])
            
            # Check if preceded by "dark:"
            if idx >= 5 and new_line[idx-5:idx] == 'dark:':
                # Keep as text-white (it's a dark mode style)
                result.append('text-white')
            else:
                # Replace with text-gray-600
                result.append('text-gray-600')
                changes_made += 1
            
            pos = idx + 10  # len('text-white')
        
        new_lines.append(''.join(result))
    
    content = '\n'.join(new_lines)
    
    # Only write if changes were made
    if content != original_content:
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(content)
        return changes_made
    return 0

def process_templates(templates_dir):
    """Process all HTML files in templates directory"""
    changed_files = []
    total_changes = 0
    
    for root, dirs, files in os.walk(templates_dir):
        for file in files:
            if file.endswith('.html'):
                file_path = os.path.join(root, file)
                changes = replace_text_white(file_path)
                if changes > 0:
                    changed_files.append((file_path, changes))
                    total_changes += changes
                    rel_path = os.path.relpath(file_path, templates_dir)
                    print(f"✓ {rel_path} ({changes} changes)")
    
    return changed_files, total_changes

if __name__ == "__main__":
    templates_dir = r"c:\Users\Acer\Desktop\new\bim_resource_share\templates"
    
    print("=" * 60)
    print("Replacing text-white with text-gray-600")
    print("Excluding dark mode styles (dark:text-white)")
    print("=" * 60)
    print()
    
    changed_files, total_changes = process_templates(templates_dir)
    
    print()
    print("=" * 60)
    print(f"✓ Complete!")
    print(f"  Files updated: {len(changed_files)}")
    print(f"  Total changes: {total_changes}")
    print("=" * 60)
