import re
import fitz  # PyMuPDF
from collections import Counter

class BaseExtractor:
    def split_into_sentences(self, text):
        """
        テキストを自然な読み上げの区切り（文）に分割する
        """
        # 一旦改行を取り除いて結合（ブロック結合時に挿入された改行などを文の一部として扱う）
        # ただし、元々の改行位置を文の区切りとしたい場合は別途調整が必要
        clean_text = "".join(text.split('\n'))
        
        final_sentences = []
        if not clean_text:
            return final_sentences
            
        # 連続する空白を1つにする
        clean_text = re.sub(r'[ \t]+', ' ', clean_text).strip()
        
        # 句点で分割
        parts = re.split(r'([。！？]|\.\s)', clean_text)
        
        combined = []
        for i in range(0, len(parts)-1, 2):
            combined.append(parts[i] + parts[i+1])
        if len(parts) % 2 == 1:
            combined.append(parts[-1])
        
        for s in combined:
            s = s.strip()
            if s:
                final_sentences.append(s)
        return final_sentences

class PDFExtractor(BaseExtractor):
    def __init__(self, pdf_path):
        self.pdf_path = pdf_path

    def is_heading_text(self, text):
        """
        テキストの内容から見出しの可能性が高いか判定する
        """
        text = text.strip()
        if not text:
            return False
            
        # 1. 文字数が多すぎる見出しは珍しい (30文字以内)
        if len(text) > 30:
            return False
            
        # 2. 定番の見出し語
        if text in ["はじめに", "おわりに", "まとめ", "結論", "謝辞", "参考文献", "目次"]:
            return True
            
        # 3. ナンバリングパターン
        patterns = [
            r'^[１２３４５６７８９０\d]+[．.．]',
            r'^[（(][１２３４５６７８９０\d]+[）)]',
            r'^[１２３４５６７８９０\d]+[）)]',
            r'^第[一二三四五六七八九十\d]+[章節項]',
            r'^[①②③④⑤⑥⑦⑧⑨⑩]'
        ]
        for p in patterns:
            if re.match(p, text):
                return True
                
        return False

    def extract_text(self):
        """
        PDFからテキストと見出し情報を抽出する。
        """
        doc = fitz.open(self.pdf_path)
        all_blocks = []
        
        all_sizes = []
        for page_num in range(doc.page_count):
            page = doc[page_num]
            height = page.rect.height
            margin = height * 0.15
            
            blocks = page.get_text("dict")["blocks"]
            for b in blocks:
                if b['type'] == 0:
                    text = ""
                    max_size = 0
                    for line in b.get("lines", []):
                        for span in line.get("spans", []):
                            content = span["text"].strip()
                            if content:
                                text += span["text"]
                                if span["size"] > max_size:
                                    max_size = span["size"]
                    
                    if not text.strip():
                        continue
                        
                    bbox = b["bbox"]
                    is_hf = (bbox[1] < margin) or (bbox[3] > height - margin)
                    
                    all_blocks.append({
                        "text": text.strip(),
                        "size": max_size,
                        "y": bbox[1],
                        "page": page_num,
                        "is_hf": is_hf
                    })
                    if not is_hf:
                        all_sizes.append(max_size)
                        
        if not all_sizes:
            doc.close()
            return []

        size_counts = Counter([round(s, 1) for s in all_sizes])
        most_common_size = size_counts.most_common(1)[0][0] if all_sizes else 10.0
        size_threshold = most_common_size * 1.12
        
        structured_units = []
        current_page = -1
        last_y = -1
        merged_text = ""
        is_current_heading = False
        
        for block in all_blocks:
            if block["is_hf"]:
                continue
                
            block_heading = (block["size"] >= size_threshold) or self.is_heading_text(block["text"])
            
            needs_split = (block["page"] != current_page) or \
                          (block_heading != is_current_heading) or \
                          (abs(block["y"] - last_y) > block["size"] * 2.0) or \
                          (block_heading)
            
            if needs_split and merged_text:
                structured_units.append({"text": merged_text.strip(), "is_heading": is_current_heading})
                merged_text = ""
            
            if not merged_text:
                merged_text = block["text"]
            else:
                if is_current_heading:
                    sep = "\n"
                else:
                    if ord(merged_text[-1]) > 0x7F and ord(block["text"][0]) > 0x7F:
                        sep = ""
                    else:
                        sep = " "
                merged_text += sep + block["text"]
                
            is_current_heading = block_heading
            current_page = block["page"]
            last_y = block["y"]
            
        if merged_text:
            structured_units.append({"text": merged_text.strip(), "is_heading": is_current_heading})
            
        final_units = []
        for unit in structured_units:
            if not final_units:
                final_units.append(unit)
                continue
            last = final_units[-1]
            if unit["is_heading"] and last["is_heading"]:
                last["text"] += "\n" + unit["text"]
            else:
                final_units.append(unit)
                
        sentences_with_flags = []
        for unit in final_units:
            sentences = self.split_into_sentences(unit["text"])
            if not sentences:
                continue
            if unit["is_heading"]:
                sentences_with_flags.append({"text": sentences[0], "is_heading": True})
                for s in sentences[1:]:
                    sentences_with_flags.append({"text": s, "is_heading": False})
            else:
                for s in sentences:
                    sentences_with_flags.append({"text": s, "is_heading": False})
                    
        doc.close()
        return sentences_with_flags

class TextExtractor(BaseExtractor):
    def __init__(self, file_path):
        self.file_path = file_path

    def extract_text(self):
        """
        テキストファイル (.txt, .md) からテキストと見出し情報を抽出する。
        """
        with open(self.file_path, "r", encoding="utf-8") as f:
            lines = f.readlines()
            
        ext = self.file_path.lower().split('.')[-1]
        sentences_with_flags = []
        
        for line in lines:
            line = line.strip()
            if not line:
                continue
                
            is_heading = False
            if ext == "md" and line.startswith("#"):
                # Markdownの見出し判定
                line = line.lstrip("#").strip()
                is_heading = True
            
            # 各行を文に分割
            sentences = self.split_into_sentences(line)
            if not sentences:
                continue
                
            if is_heading:
                # 見出し行なら最初の文を見出しとし、残りは本文扱い（通常は1行1見出し）
                sentences_with_flags.append({"text": sentences[0], "is_heading": True})
                for s in sentences[1:]:
                    sentences_with_flags.append({"text": s, "is_heading": False})
            else:
                # 通常の本文行
                for s in sentences:
                    sentences_with_flags.append({"text": s, "is_heading": False})
                    
        return sentences_with_flags

if __name__ == "__main__":
    # テスト
    import sys
    if len(sys.argv) > 1:
        path = sys.argv[1]
        if path.endswith(".pdf"):
            ex = PDFExtractor(path)
        else:
            ex = TextExtractor(path)
        
        res = ex.extract_text()
        for r in res[:10]:
            print(r)