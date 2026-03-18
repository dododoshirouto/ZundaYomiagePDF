import fitz  # PyMuPDF
import re

class PDFExtractor:
    def __init__(self, pdf_path):
        self.pdf_path = pdf_path

    def extract_text(self):
        """
        PDFからテキストを抽出し、一文ずつに分割したリストを返す
        """
        doc = fitz.open(self.pdf_path)
        full_text = ""
        for page in doc:
            # 各ページのテキストを取得（ブロックごとに取得して整形するのも手だが、まずはシンプルに）
            text = page.get_text("text")
            
            # ページを跨ぐ際の不自然な改行やつなぎを処理
            # 単純な改行をスペースに置換（または削除）して、文の区切りを優先する
            text = text.replace("\n", " ").replace("\r", "")
            full_text += text + " "
        doc.close()
        
        # 連続する空白を1つにする
        full_text = re.sub(r'\s+', ' ', full_text).strip()
        
        return self.split_into_sentences(full_text)

    def split_into_sentences(self, text):
        """
        テキストを自然な読み上げの区切り（文）に分割する
        句点、感嘆符、疑問符などで区切る。
        箇条書きなども考慮したいが、まずは基本的な句点分割。
        """
        # 句点(。)、感嘆符(!！)、疑問符(?？)で分割
        # 前後に引用符などがある場合の考慮は今後の課題
        sentences = re.split(r'(?<=[。！？])\s*', text)
        
        # 空の要素を除去
        sentences = [s.strip() for s in sentences if s.strip()]
        
        return sentences

if __name__ == "__main__":
    # テスト実行
    import os
    test_pdf = "test_pdf_2007julonishi.pdf"
    if os.path.exists(test_pdf):
        extractor = PDFExtractor(test_pdf)
        sentences = extractor.extract_text()
        for i, s in enumerate(sentences[:10]):
            print(f"{i+1}: {s}")
    else:
        print(f"Test PDF not found: {test_pdf}")