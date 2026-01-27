import csv
import os

def parse_markdown(filepath):
    with open(filepath, 'r', encoding='utf-8') as f:
        lines = [l.strip() for l in f.readlines()]
    
    parsed_data = []
    current_title_lines = []
    current_contents = []
    state = 'SEARCH' # SEARCH, TITLE, CONTENT

    # Pre-process to find blocks
    # Logic: Look for "文案版本"
    
    blocks = []
    current_block = []
    for line in lines:
        if line.startswith("文案版本"):
            if current_block:
                blocks.append(current_block)
            current_block = []
        current_block.append(line)
    if current_block:
        blocks.append(current_block)
        
    for block in blocks:
        # Extract Title: Lines after "title" until empty or "配图"
        title_lines = []
        contents = []
        capture_title = False
        capture_content = False
        
        for line in block:
            if line.lower() == 'title':
                capture_title = True
                capture_content = False
                continue
            if line.startswith("配图") or line.startswith("下方文案"):
                capture_title = False
            
            if line.lower() == 'content':
                capture_content = True
                capture_title = False
                continue
                
            if capture_title and line:
                title_lines.append(line)
            
            if capture_content and line:
                contents.append(line)
        
        # User said title is 2 lines. Join them.
        final_title = "\n".join(title_lines[:2]) # Taking first 2 lines found
        
        # Contents: Should be 5
        final_contents = contents[:5] # Take first 5
        
        if final_title and final_contents:
            parsed_data.append({"title": final_title, "contents": final_contents})
            
    return parsed_data

def update_csv():
    # Read CSV
    csv_path = 'batch.csv'
    rows = []
    try:
        with open(csv_path, 'r', encoding='gbk', newline='') as f:
            reader = csv.DictReader(f)
            fieldnames = reader.fieldnames
            rows = list(reader)
    except UnicodeDecodeError:
         with open(csv_path, 'r', encoding='utf-8', newline='') as f:
            reader = csv.DictReader(f)
            fieldnames = reader.fieldnames
            rows = list(reader)

    if not rows:
        print("No rows found in batch.csv")
        return

    # Read Markdown
    md_path = os.path.join('outputs', 'TitleandContent.md')
    parsed_data = parse_markdown(md_path)
    
    if len(parsed_data) != 5:
        print(f"Warning: Expected 5 title versions, found {len(parsed_data)}")
        # If less, we loop. If more, we take first 5? User said 5.
    
    # Distribute
    total_images = len(rows)
    # Strategy: Assign index i to (TitleGroup, ContentItem)
    
    # We want 5 equal groups of titles.
    # Inside each, 5 equal groups of contents.
    
    # Sort images? No, keep order.
    
    # Calculate group sizes
    # Group sizes might vary by 1.
    
    # Start index
    current_idx = 0
    
    for t_i in range(5): # 5 Title Types
        # Calculate size for this title block
        # Formulas to distribute N items into M buckets:
        # bucket i has size: (N // M) + (1 if i < (N % M) else 0)
        
        count_title = (total_images // 5) + (1 if t_i < (total_images % 5) else 0)
        
        current_title_data = parsed_data[t_i % len(parsed_data)]
        title_text = current_title_data['title']
        content_list = current_title_data['contents'] # list of 5 strings
        
        # Distribute 'count_title' items into 5 content buckets
        local_idx = 0
        for c_i in range(5): # 5 Content Types
            count_content = (count_title // 5) + (1 if c_i < (count_title % 5) else 0)
            
            content_text = content_list[c_i % len(content_list)]
            
            # Apply to rows
            for _ in range(count_content):
                if current_idx < total_images:
                    rows[current_idx]['title'] = title_text
                    rows[current_idx]['content'] = content_text
                    current_idx += 1
            
            local_idx += count_content
            
    # Write back
    # Use utf-8-sig for Windows/Excel compatibility
    with open(csv_path, 'w', encoding='utf-8-sig', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)
        
    print(f"Successfully updated {total_images} rows in {csv_path}")

if __name__ == "__main__":
    update_csv()
