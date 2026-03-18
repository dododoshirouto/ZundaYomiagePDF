import os
import sys
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from config import config
from pdf_to_texts import PDFExtractor
from text_preprocessor import TextPreprocessor
from eng_to_kana import EnglishToKana
from voicevox import Voicevox
from convert_to_mp3 import AudioConverter

def test_bgm_integration():
    sentences = [
        {"text": "これはテスト用の見出しです。", "is_heading": True},
        {"text": "本文の第一文です。", "is_heading": False},
        {"text": "本文の第二文ですね。", "is_heading": False},
        {"text": "これも見出しにしてみます。", "is_heading": True},
        {"text": "最後の本文ですわ。", "is_heading": False}
    ]
    
    word_dict = TextPreprocessor.load_dict_file("dicts/word_dict.txt")
    regex_dict = TextPreprocessor.load_dict_file("dicts/regex_dict.txt")
    preprocessor = TextPreprocessor(char_dict=word_dict, regex_dict=regex_dict)
    e2k = EnglishToKana()
    vv = Voicevox()
    converter = AudioConverter(output_dir="outputs")
    
    wav_binaries = []
    
    for i, sentence_info in enumerate(sentences):
        sentence_text = sentence_info["text"]
        is_heading = sentence_info["is_heading"]
        
        text = preprocessor.preprocess(sentence_text)
        text = e2k.convert_text(text)
        
        print(f"[{i+1}/{len(sentences)}] Processing: {text[:30]}...")
        
        try:
            wav = vv.generate_wav(text)
            wav_binaries.append({"wav": wav, "is_heading": is_heading})
        except Exception as e:
            print(f"Error: {e}")

    filename = "integration_test_bgm.mp3"
    final_path = converter.merge_wavs_to_mp3_with_bgm(wav_binaries, filename)
    print(f"Done! Saved to: {final_path}")

if __name__ == "__main__":
    test_bgm_integration()
