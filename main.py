import argparse
import os
import sys
import shutil
import glob
from config import config
from pdf_to_texts import PDFExtractor, TextExtractor
from text_preprocessor import TextPreprocessor
from eng_to_kana import EnglishToKana
from voicevox import Voicevox
from convert_to_mp3 import AudioConverter

def run_yomiage(pdf_path, speaker_id=None, speed=None, output_path=None):
    # 1. 初期化
    print(f"\n--- Starting processing: {pdf_path} ---")
    try:
        # 拡張子によってエキストラクターを切り替え
        ext = pdf_path.lower().split('.')[-1]
        if ext == "pdf":
            extractor = PDFExtractor(pdf_path)
        elif ext in ["txt", "md"]:
            extractor = TextExtractor(pdf_path)
        else:
            print(f"Unsupported file format: {ext}")
            return False
        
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
            print(f"No text found in {pdf_path}.")
            return False

        print(f"Extracted {len(sentences)} units.")
        
        # BGM切り替え戦略の決定
        bgm_config = config.data["default"]["bgm"]
        if bgm_config.get("enable", False):
            heading_count = sum(1 for s in sentences if s.get("is_heading"))
            min_headings = bgm_config.get("min_headings", 3)
            interval = bgm_config.get("switch_interval_sentences", 15) # config.ymlに従い15をデフォルトに
            
            if heading_count < min_headings:
                print(f"Detected only {heading_count} headings. Falling back to interval switching (every {interval} sentences).")
                for i, s in enumerate(sentences):
                    s["is_heading"] = (i % interval == 0)
        
        # 2.5 デバッグ用ディレクトリの準備
        pdf_file_name = os.path.splitext(os.path.basename(pdf_path))[0]
        debug_dir = config.output_dir
        os.makedirs(debug_dir, exist_ok=True)
        
        # 感情解析
        from emotion_analyzer import EmotionAnalyzer
        analyzer = EmotionAnalyzer()
        
        # 3. 前処理と音声合成
        wav_binaries = []
        
        # 感情パラメータの初期化
        current_pitch = vv.pitch
        current_intonation = vv.intonation_scale
        
        for i, sentence_info in enumerate(sentences):
            sentence_text = sentence_info["text"]
            is_heading = sentence_info.get("is_heading", False)
            
            # BGM切り替え（見出し）などのタイミングでパラメータをリセット
            if is_heading:
                current_pitch = vv.pitch
                current_intonation = vv.intonation_scale
                print(f"  [Reset] Parameters reset to base for heading.")

            # 置換処理
            text = preprocessor.preprocess(sentence_text)
            # 英語カタカナ変換
            text = e2k.convert_text(text)
            
            # 感情解析（スカラー成分解析）
            res = analyzer.analyze(text)
            
            if res["components"]:
                # 感情が検出された場合、累積加算
                current_pitch += res["pitch_delta"]
                current_intonation += res["intonation_delta"]
            else:
                # どの感情も閾値を超えなかった場合、初期値に向かって減衰
                decay = config.emotion_decay_rate
                current_pitch = current_pitch * decay
                # 抑揚は初期値(config.intonation_scale)に向かって減衰
                base_intl = config.intonation_scale
                current_intonation = base_intl + (current_intonation - base_intl) * decay
                print(f"  [Decay] No emotion detected. Parameters decaying towards base.")
            
            # クランプ処理
            current_pitch = max(-0.15, min(0.15, current_pitch))
            current_intonation = max(0.0, min(2.0, current_intonation))
            
            # ログ表示用の成分文字列
            comp_str = ", ".join([f"{k}:{v:.2f}" for k, v in res["components"].items()])
            if comp_str:
                print(f"  [Emotion] {comp_str} -> pitch:{current_pitch:.2f}, int:{current_intonation:.2f}")
            
            # 文情報に感情結果を付与（後のデバッグ出力用）
            sentence_info["emotion_res"] = res
            sentence_info["current_pitch"] = current_pitch
            sentence_info["current_intonation"] = current_intonation

            print(f"[{i+1}/{len(sentences)}] Processing: {text[:30]}...")
            
            try:
                wav = vv.generate_wav(text, pitch=current_pitch, intonation=current_intonation)
                wav_binaries.append({"wav": wav, "is_heading": is_heading})
            except Exception as e:
                print(f"Skip failed sentence: {text[:20]}... Error: {e}")

        # 3.5 デバッグ用テキスト出力（合成後の詳細情報を含む）
        pdf_file_name = os.path.splitext(os.path.basename(pdf_path))[0]
        debug_dir = config.output_dir
        structure_file = os.path.join(debug_dir, f"{pdf_file_name}_debug_structure.txt")
        sentences_file = os.path.join(debug_dir, f"{pdf_file_name}_debug_sentences.txt")
        
        try:
            with open(structure_file, "w", encoding="utf-8") as f1, \
                 open(sentences_file, "w", encoding="utf-8") as f2:
                for s in sentences:
                    prefix = "[HEADING] " if s.get("is_heading") else "          "
                    
                    # 感情成分のサマリー作成
                    emo_info = s.get("emotion_res", {})
                    comps = emo_info.get("components", {})
                    emo_str = ""
                    if comps:
                        emo_details = ", ".join([f"{k}:{v}" for k, v in comps.items()])
                        emo_str = f"[{emo_details}] "
                    
                    f1.write(f"{prefix}{emo_str}{s['text']}\n")
                    f2.write(f"{s['text']}\n")
            print(f"Debug info updated to {structure_file}")
        except Exception as e:
            print(f"Failed to update debug info: {e}")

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

        final_path = converter.merge_wavs_to_mp3_with_bgm(
            wav_binaries, 
            filename,
            bgm_dir=config.bgm_settings.get("path", "bgm"),
            bgm_volume_db=config.bgm_volume,
            fade_in_ms=config.bgm_fade_in_ms,
            fade_out_ms=config.bgm_fade_out_ms
        )
        print(f"Done! Saved to: {final_path}")
        return True

    except Exception as e:
        print(f"Error processing {pdf_path}: {e}")
        import traceback
        traceback.print_exc()
        return False

def main():
    parser = argparse.ArgumentParser(description="PDF Zunda Yomiage Tool")
    parser.add_argument("pdf", nargs="?", help="Input PDF path or directory mode")
    parser.add_argument("-s", "--speaker", type=int, help="Voicevox Speaker ID")
    parser.add_argument("-v", "--speed", type=float, help="Voicevox Speed Scale")
    parser.add_argument("-o", "--output", help="Output MP3 filename")
    
    args = parser.parse_args()
    
    input_dir = "pdf_inputs"
    complete_dir = "pdf_completed"
    
    if args.pdf:
        # 単一ファイル指定モード
        if not os.path.exists(args.pdf):
            print(f"Error: File not found: {args.pdf}")
            sys.exit(1)
        
        success = run_yomiage(args.pdf, args.speaker, args.speed, args.output)
        
        # pdf_inputs内であれば、成功時に移動
        if success and args.pdf.startswith(input_dir):
            os.makedirs(complete_dir, exist_ok=True)
            shutil.move(args.pdf, os.path.join(complete_dir, os.path.basename(args.pdf)))
    else:
        # ディレクトリ一括処理モード
        os.makedirs(input_dir, exist_ok=True)
        os.makedirs(complete_dir, exist_ok=True)
        
        # 処理対象の拡張子
        patterns = ["*.pdf", "*.txt", "*.md"]
        pdf_files = []
        for p in patterns:
            pdf_files.extend(glob.glob(os.path.join(input_dir, p)))
            
        if not pdf_files:
            print(f"No PDF, TXT, or MD files found in {input_dir}. Please put your files there.")
            return
            
        print(f"Found {len(pdf_files)} files in {input_dir}. Starting batch processing...")
        
        for pdf_file in pdf_files:
            try:
                success = run_yomiage(pdf_file, args.speaker, args.speed)
                if success:
                    print(f"Moving {pdf_file} to {complete_dir}")
                    shutil.move(pdf_file, os.path.join(complete_dir, os.path.basename(pdf_file)))
                else:
                    print(f"Skipping move for {pdf_file} due to error.")
            except Exception as e:
                print(f"Error processing {pdf_file}: {e}")
                import traceback
                traceback.print_exc()
        
        print("\nBatch processing finished!")

if __name__ == "__main__":
    main()
