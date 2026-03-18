import argparse
import os
import sys
from config import config
from pdf_to_texts import PDFExtractor
from text_preprocessor import TextPreprocessor
from eng_to_kana import EnglishToKana
from voicevox import Voicevox
from convert_to_mp3 import AudioConverter

def run_yomiage(pdf_path, speaker_id=None, speed=None, output_path=None):
    # 1. 初期化
    print(f"Loading PDF: {pdf_path}")
    extractor = PDFExtractor(pdf_path)
    
    word_dict = TextPreprocessor.load_dict_file("dicts/word_dict.txt")
    regex_dict = TextPreprocessor.load_dict_file("dicts/regex_dict.txt")
    preprocessor = TextPreprocessor(char_dict=word_dict, regex_dict=regex_dict)
    
    e2k = EnglishToKana()
    vv = Voicevox()
    
    # パラメータの上書き
    if speaker_id is not None: vv.speaker_id = speaker_id
    if speed is not None: vv.speed = speed
    
    converter = AudioConverter(output_dir=config.output_dir)
    
    # 2. テキスト抽出
    sentences = extractor.extract_text()
    if not sentences:
        print("No text found in PDF.")
        return

    print(f"Extracted {len(sentences)} sentences.")
    
    # 3. 前処理と音声合成
    wav_binaries = []
    pdf_file_name = os.path.splitext(os.path.basename(pdf_path))[0]
    
    for i, sentence in enumerate(sentences):
        # 置換処理
        text = preprocessor.preprocess(sentence)
        # 英語カタカナ変換
        text = e2k.convert_text(text)
        
        print(f"[{i+1}/{len(sentences)}] Processing: {text[:30]}...")
        
        try:
            wav = vv.generate_wav(text)
            wav_binaries.append(wav)
        except Exception as e:
            print(f"Skip failed sentence: {text[:20]}... Error: {e}")

    # 4. MP3変換と保存
    if not output_path:
        filename = converter.generate_filename(
            config.output_filename_pattern,
            pdf_file_name=pdf_file_name,
            speaker_id=vv.speaker_id,
            speed=vv.speed,
            index=0
        )
    else:
        filename = output_path

    final_path = converter.merge_wavs_to_mp3(wav_binaries, filename)
    print(f"Done! Saved to: {final_path}")

def main():
    parser = argparse.ArgumentParser(description="PDF Zunda Yomiage Tool")
    parser.add_argument("pdf", help="Input PDF path")
    parser.add_argument("-s", "--speaker", type=int, help="Voicevox Speaker ID")
    parser.add_argument("-v", "--speed", type=float, help="Voicevox Speed Scale")
    parser.add_argument("-o", "--output", help="Output MP3 filename")
    
    args = parser.parse_args()
    
    if not os.path.exists(args.pdf):
        print(f"Error: File not found: {args.pdf}")
        sys.exit(1)
        
    run_yomiage(args.pdf, args.speaker, args.speed, args.output)

if __name__ == "__main__":
    main()
