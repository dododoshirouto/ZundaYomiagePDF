import fitz  # PyMuPDF
import re

class PDFExtractor:
    def __init__(self, pdf_path):
        self.pdf_path = pdf_path

    def is_heading_text(self, text):
        """
        テキストの内容から見出しの可能性が高いか判定する
        """
        import re
        text = text.strip()
        if not text:
            return False
            
        # 1. 文字数が多すぎる見出しは珍しい (30文字以内)
        if len(text) > 30:
            return False
            
        # 2. 定番の見出し語
        if text in ["はじめに", "おわりに", "まとめ", "結論", "謝辞", "参考文献", "目次"]:
            return True
            
        # 3. ナンバリングパターン (１．, １), 第1章, 1.1 など)
        patterns = [
            r'^[１２３４５６７８９０\d]+[．.．]', # 1.
            r'^[（(][１２３４５６７８９０\d]+[）)]', # (1)
            r'^[１２３４５６７８９０\d]+[）)]', # 1)
            r'^第[一二三四五六七八九十\d]+[章節項]', # 第1章
            r'^[①②③④⑤⑥⑦⑧⑨⑩]' # ①
        ]
        for p in patterns:
            if re.match(p, text):
                return True
                
        return False

    def extract_text(self):
        """
        PDFからテキストと見出し情報を抽出する。
        """
        import fitz
        from collections import Counter
        
        doc = fitz.open(self.pdf_path)
        all_blocks = [] # list of {text, size, y, page_num, is_hf}
        
        # 1. 全ページから全ブロックを収集し、サイズ統計をとる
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
        # 明らかにサイズが大きいものは見出し
        size_threshold = most_common_size * 1.12
        
        # 2. ページごとにブロックを結合し、構造化する
        structured_units = []
        
        current_page = -1
        last_y = -1
        merged_text = ""
        is_current_heading = False
        
        for block in all_blocks:
            if block["is_hf"]:
                continue
                
            # 見出し判定: サイズが基準以上、または内容がパターンに合致
            block_heading = (block["size"] >= size_threshold) or self.is_heading_text(block["text"])
            
            # 分割が必要な条件:
            # 1. ページが変わった
            # 2. 見出し状態が変わった（本文→見出し、見出し→本文）
            # 3. 物理的な垂直距離が離れすぎている
            # 4. 見出しは常に単独のブロックとして開始したい
            needs_split = (block["page"] != current_page) or \
                          (block_heading != is_current_heading) or \
                          (abs(block["y"] - last_y) > block["size"] * 2.0) or \
                          (block_heading) # 見出しなら常に前と分ける
            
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
            
        # 3. 連続する見出しを結合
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
                
        # 4. 文分割を適用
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

    def split_into_sentences(self, text):
        """
        テキストを自然な読み上げの区切り（文）に分割する
        """
        import re
        
        # まず改行で分割する（ブロック結合時に挿入したものや元の改行を尊重）
        # lines = [l.strip() for l in text.split('\n') if l.strip()]
        lines = ["".join(text.split('\n'))]
        
        final_sentences = []
        for line in lines:
            # 各行に対して、さらに句点などで分割を試みる
            # 連続する空白を1つにする（行内のみ）
            line = re.sub(r'[ \t]+', ' ', line).strip()
            if not line:
                continue
                
            # 句点で分割
            parts = re.split(r'([。！？]|\.\s)', line)
            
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