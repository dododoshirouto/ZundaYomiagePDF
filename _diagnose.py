import sys
import os

print("--- Diagnostics ---")
print(f"Python: {sys.executable}")
print(f"Version: {sys.version}")
print(f"Arguments: {sys.argv}")
print(f"Current Directory: {os.getcwd()}")
print(f"Files in current dir: {os.listdir('.')[:20]}")
print("-------------------")

try:
    import main
    print("main.py loaded successfully.")
    # Here we simulate what run_yomiage does
    from pdf_to_texts import PDFExtractor
    print("PDFExtractor imported.")
    pdf_path = sys.argv[1] if len(sys.argv) > 1 else 'test_pdf_2007julonishi.pdf'
    if os.path.exists(pdf_path):
        extractor = PDFExtractor(pdf_path)
        print(f"Opening PDF: {pdf_path}")
        import fitz
        doc = fitz.open(pdf_path)
        print(f"PDF opened. Pages: {len(doc)}")
        doc.close()
    else:
        print(f"PDF not found: {pdf_path}")
except Exception as e:
    import traceback
    traceback.print_exc()
