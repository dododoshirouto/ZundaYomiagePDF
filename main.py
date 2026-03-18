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

    print(f"Extracted {len(sentences)} units.")
    
    # BGM切り替え戦略の決定
    # config.ymlの内容は config.data で保持されている
    bgm_config = config.data["default"]["bgm"]
    if bgm_config.get("enable", False):
        heading_count = sum(1 for s in sentences if s.get("is_heading"))
        min_headings = bgm_config.get("min_headings", 3)
        interval = bgm_config.get("switch_interval_sentences", 20)
        
        if heading_count < min_headings:
            print(f"Detected only {heading_count} headings. Falling back to interval switching (every {interval} sentences).")
            # 既存のフラグを一度クリアし、一定間隔で立て直す
            for i, s in enumerate(sentences):
                # 最初の文、または interval ごとにフラグを立てる
                s["is_heading"] = (i % interval == 0)
    
    # 2.5 デバッグ用テキスト出力
    pdf_file_name = os.path.splitext(os.path.basename(pdf_path))[0]
    debug_dir = config.output_dir
    os.makedirs(debug_dir, exist_ok=True)
    
    structure_file = os.path.join(debug_dir, f"{pdf_file_name}_debug_structure.txt")
    sentences_file = os.path.join(debug_dir, f"{pdf_file_name}_debug_sentences.txt")
    
    try:
        with open(structure_file, "w", encoding="utf-8") as f1, \
             open(sentences_file, "w", encoding="utf-8") as f2:
            for s in sentences:
                prefix = "[HEADING] " if s.get("is_heading") else "          "
                f1.write(f"{prefix}{s['text']}\n")
                f2.write(f"{s['text']}\n")
        print(f"Debug info saved to {structure_file} and {sentences_file}")
    except Exception as e:
        print(f"Failed to save debug info: {e}")
    
    # 3. 前処理と音声合成
    wav_binaries = []
    pdf_file_name = os.path.splitext(os.path.basename(pdf_path))[0]
    
    for i, sentence_info in enumerate(sentences):
        # 辞書型（見出し対応）か文字列（以前の対応）で処理を分岐
        if isinstance(sentence_info, dict):
            sentence_text = sentence_info["text"]
            is_heading = sentence_info.get("is_heading", False)
        else:
            sentence_text = sentence_info
            is_heading = False
            
        # 置換処理
        text = preprocessor.preprocess(sentence_text)
        # 英語カタカナ変換
        text = e2k.convert_text(text)
        
        print(f"[{i+1}/{len(sentences)}] Processing: {text[:30]}...")
        
        try:
            wav = vv.generate_wav(text)
            wav_binaries.append({"wav": wav, "is_heading": is_heading})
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

    # 見出し対応のBGM合成メソッドを呼び出す
    final_path = converter.merge_wavs_to_mp3_with_bgm(wav_binaries, filename)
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
