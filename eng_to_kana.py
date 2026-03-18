import pathlib
import re
import os

class EnglishToKana:
    def __init__(self):
        self.vowels = {
            'AA': '', 'AH': '', 'AE': 'a', 'AO': 'o', 'AW': 'a', 'AY': 'a',
            'EH': 'e', 'ER': 'a', 'EY': 'e', 'IH': 'i', 'IY': 'i', 'OW': 'o',
            'OY': 'o', 'UH': 'u', 'UW': 'u',
        }

        self.kana_dic = {
            'B': {'a': 'バ', 'i': 'ビ', 'u': 'ブ', 'e': 'ベ', 'o': 'ボ', '': 'ブ'},
            'CH': {'a': 'チャ', 'i': 'チ', 'u': 'チュ', 'e': 'チェ', 'o': 'チョ', '': 'チ'},
            'D': {'a': 'ダ', 'i': 'ディ', 'u': 'ドゥ', 'e': 'デ', 'o': 'ド', '': 'ド'},
            'DH': {'a': 'ザ', 'i': 'ジ', 'u': 'ズ', 'e': 'ゼ', 'o': 'ゾ', '': 'ズ'},
            'F': {'a': 'ファ', 'i': 'フィ', 'u': 'フ', 'e': 'フェ', 'o': 'フォ', '': 'フ'},
            'G': {'a': 'ガ', 'i': 'ギ', 'u': 'グ', 'e': 'ゲ', 'o': 'ゴ', '': 'グ'},
            'HH': {'a': 'ハ', 'i': 'ヒ', 'u': 'フ', 'e': 'ヘ', 'o': 'ホ', '': 'フ'},
            'JH': {'a': 'ジャ', 'i': 'ジ', 'u': 'ジュ', 'e': 'ジェ', 'o': 'ジョ', '': 'ジ'},
            'K': {'a': 'カ', 'i': 'キ', 'u': 'ク', 'e': 'ケ', 'o': 'コ', '': 'ク'},
            'L': {'a': 'ラ', 'i': 'リ', 'u': 'ル', 'e': 'レ', 'o': 'ロ', '': 'ル'},
            'M': {'a': 'マ', 'i': 'ミ', 'u': 'ム', 'e': 'メ', 'o': 'モ', '': 'ム'},
            'N': {'a': 'ナ', 'i': 'ニ', 'u': 'ヌ', 'e': 'ネ', 'o': 'ノ', '': 'ン'},
            'NG': {'a': 'ンガ', 'i': 'ンギ', 'u': 'ング', 'e': 'ンゲ', 'o': 'ンゴ', '': 'ング'},
            'P': {'a': 'パ', 'i': 'ピ', 'u': 'プ', 'e': 'ペ', 'o': 'ポ', '': 'プ'},
            'R': {'a': 'ラ', 'i': 'リ', 'u': 'ル', 'e': 'レ', 'o': 'ロ', '': 'ー'},
            'S': {'a': 'サ', 'i': 'シ', 'u': 'ス', 'e': 'セ', 'o': 'ソ', '': 'ス'},
            'SH': {'a': 'シャ', 'i': 'シ', 'u': 'シュ', 'e': 'シェ', 'o': 'ショ', '': 'シュ'},
            'T': {'a': 'タ', 'i': 'ティ', 'u': 'チュ', 'e': 'テ', 'o': 'ト', '': 'ト'},
            'TH': {'a': 'サ', 'i': 'シ', 'u': 'シュ', 'e': 'セ', 'o': 'ソ', '': 'ス'},
            'V': {'a': 'バ', 'i': 'ビ', 'u': 'ブ', 'e': 'ベ', 'o': 'ボ', '': 'ブ'},
            'W': {'a': 'ワ', 'i': 'ウィ', 'u': 'ウ', 'e': 'ウェ', 'o': 'ウォ', '': 'ウ'},
            'Y': {'a': 'ア', 'i': '', 'u': 'ュ', 'e': 'エ', 'o': 'ョ', '': 'イ'},
            'BOS_Y': {'a': 'ヤ', 'i': 'イ', 'u': 'ユ', 'e': 'イエ', 'o': 'ヨ', '': 'イ'},
            'Z': {'a': 'ザ', 'i': 'ジ', 'u': 'ズ', 'e': 'ゼ', 'o': 'ゾ', '': 'ズ'},
            'ZH': {'a': 'ジャ', 'i': 'ジ', 'u': 'ジュ', 'e': 'ジェ', 'o': 'ジョ', '': 'ジュ'},
            'T_S': {'a': 'ツァ', 'i': 'ツィ', 'u': 'ツ', 'e': 'ツェ', 'o': 'ツォ', '': 'ツ'},
        }

        self.eng_kana_dic = {}
        self.bep_dic = {}
        self.load_cmu_dict()
        self.load_bep_dict()

    def load_cmu_dict(self):
        path_to_cmu = pathlib.Path(__file__).parent / 'cmudict-0.7b_baseform'
        if not path_to_cmu.exists():
            print(f"Warning: {path_to_cmu} not found.")
            return

        with open(path_to_cmu, 'r', encoding='us-ascii', errors='ignore') as f:
            for line in f:
                line = line.strip()
                if not line: continue
                parts = line.split('\t')
                if len(parts) < 2: continue
                word, p = parts[0], parts[1]

                if not (0x41 <= ord(word[0]) <= 0x5a): continue
                if '(' in word: continue
                word = word.lower()

                sound_list = p.split(' ')
                yomi = ''
                sound_list = ['BOS'] + sound_list + ['EOS']
                for i in range(1, len(sound_list) - 1):
                    s = sound_list[i]
                    s_prev = sound_list[i - 1]
                    s_next = sound_list[i + 1]

                    if s_prev == 'BOS' and s == 'Y':
                        s = sound_list[i] = 'BOS_Y'

                    if s in self.kana_dic and s_next not in self.vowels:
                        if s_next in {'Y'}:
                            yomi += self.kana_dic[s]['i'][0]
                        elif s == 'D' and s_next == 'Z':
                            continue
                        elif s == 'T' and s_next == 'S':
                            sound_list[i + 1] = 'T_S'
                            continue
                        elif s == 'NG' and s_next in {'K', 'G'}:
                            yomi += self.kana_dic[s][''][0]
                        elif s_prev in {'EH', 'EY', 'IH', 'IY'} and s == 'R':
                            yomi += 'アー'
                        else:
                            yomi += self.kana_dic[s]['']
                    elif s in self.vowels:
                        if s in {'AA', 'AH'}:
                            v = self.find_vowel(word, i - 1, len(sound_list) - 2)
                        else:
                            v = self.vowels[s]

                        if s_prev in self.kana_dic:
                            yomi += self.kana_dic[s_prev][v]
                        else:
                            if s_prev in {'AY', 'EY', 'OY'} and s not in {'AA', 'AH'}:
                                yomi += {'a': 'ヤ', 'i': 'イ', 'u': 'ユ', 'e': 'エ', 'o': 'ヨ'}[v]
                            elif s_prev in {'AW', 'UW'}:
                                yomi += {'a': 'ワ', 'i': 'ウィ', 'u': 'ウ', 'e': 'ウェ', 'o': 'ウォ'}[v]
                            elif s_prev in {'ER'}:
                                yomi += {'a': 'ラ', 'i': 'リ', 'u': 'ル', 'e': 'レ', 'o': 'ロ'}[v]
                            else:
                                yomi += {'a': 'ア', 'i': 'イ', 'u': 'ウ', 'e': 'エ', 'o': 'オ'}[v]

                        if s in {'AY', 'EY', 'OY'}: yomi += 'イ'
                        if s_next not in self.vowels:
                            if s in {'ER', 'IY', 'OW', 'UW'}:
                                yomi += 'ー'
                            elif s in {'AW'}:
                                yomi += 'ウ'
                self.eng_kana_dic[word] = yomi

    def find_vowel(self, text, pos, length):
        p = (pos + 0.5) / length
        lengthoftext = len(text)
        distance_list = []
        vowel_list = []
        for i, s in enumerate(text):
            if s in {'a', 'i', 'u', 'e', 'o'}:
                vowel_list.append(s)
                distance_list.append(abs(p - (i + 0.5) / lengthoftext))
        if len(distance_list) == 0: return 'a'
        v = vowel_list[distance_list.index(min(distance_list))]
        if v == 'u': v = 'a'
        return v

    ing_fix_ja_dic = { 's': 'ズ', 'd': 'ド', 'es': 'ズ', 'ed': 'ド' }

    def load_bep_dict(self):
        path_to_bep = pathlib.Path(__file__).parent / 'bep-eng.dic.txt'
        if not path_to_bep.exists():
            print(f"Warning: {path_to_bep} not found.")
            return

        with open(path_to_bep, 'r', encoding='utf-8', errors='ignore') as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith('#'): continue
                parts = line.split('#') # bep-eng.dic.txt follows "WORD# KANA" format
                if len(parts) >= 2:
                    word = parts[0].strip().lower()
                    yomi = parts[1].strip()
                    self.bep_dic[word] = yomi

    def convert_word(self, word):
        word = word.lower()
        # 1. BEP Dictionary Priority
        if word in self.bep_dic:
            return self.bep_dic[word]
        
        # 2. CMU Dictionary
        if word in self.eng_kana_dic:
            return self.eng_kana_dic[word]
        
        # 3. Simple plural/past tense fallback (BEP)
        for suffix, ja in self.ing_fix_ja_dic.items():
            if word.endswith(suffix):
                prefix = word[:-len(suffix)]
                if prefix in self.bep_dic:
                    return self.bep_dic[prefix] + ja
                if prefix in self.eng_kana_dic:
                    return self.eng_kana_dic[prefix] + ja
        return word

    def convert_text(self, text):
        """英日混在テキストの英語部分のみをカナに変換"""
        tokens = re.findall(r"[a-zA-Z']+|[^a-zA-Z']+", text)
        result = []
        for token in tokens:
            if re.match(r"[a-zA-Z']+", token):
                result.append(self.convert_word(token))
            else:
                result.append(token)
        return "".join(result)

if __name__ == "__main__":
    e2k = EnglishToKana()
    print(e2k.convert_text("Hello, this is a test. Zunda is cute!"))