import re

class TextPreprocessor:
    def __init__(self, char_dict=None, regex_dict=None):
        """
        char_dict: { "AI": "エーアイ", ... }
        regex_dict: { r"Fig.(\d+)": r"図\1", ... }
        """
        self.char_dict = char_dict or {}
        self.regex_dict = regex_dict or {}

    def preprocess(self, text):
        # 1. 単純置換
        for src, dst in self.char_dict.items():
            text = text.replace(src, dst)
        
        # 2. 正規表現置換
        for pattern, replacement in self.regex_dict.items():
            text = re.sub(pattern, replacement, text)
            
        return text

    @staticmethod
    def load_dict_file(file_path):
        """
        タブ区切りの辞書ファイルを読み込む
        """
        d = {}
        if not file_path or not re.match(r'.+', file_path): return d
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if not line or line.startswith("#"): continue
                    parts = line.split("\t")
                    if len(parts) >= 2:
                        d[parts[0]] = parts[1]
        except Exception as e:
            print(f"Error loading dict {file_path}: {e}")
        return d
