import fitz
import os

pdf_path = '../test_pdf_2007julonishi.pdf'
doc = fitz.open(pdf_path)

for page_num in range(min(2, doc.page_count)):
    page = doc[page_num]
    blocks = page.get_text("dict")["blocks"]
    
    for i, block in enumerate(blocks):
        if block['type'] == 0:  # text block
            text = ""
            max_size = 0
            for line in block.get("lines", []):
                for span in line.get("spans", []):
                    text += span["text"]
                    if span["size"] > max_size:
                        max_size = span["size"]
            print(f"Page {page_num+1} Block {i}: [Size: {max_size:.1f}] {text[:50].strip()}")
