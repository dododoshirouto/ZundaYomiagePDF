import os
import sys

# 親ディレクトリ（プロジェクトルート）をパスに追加
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from config import config
from voicevox import Voicevox

def test_integration():
    print("--- Testing Config ---")
    print(f"Speaker ID: {config.speaker_id}")
    print(f"Speed: {config.speed}")
    print(f"Output Directory: {config.output_dir}")
    print(f"ONNX Lib Path: {config.onnx_lib_path}")
    
    print("\n--- Testing Voicevox ---")
    try:
        vv = Voicevox()
        print("Voicevox initialized successfully.")
        
        test_text = "これ、テスト用音声です。設定と音声合成の連動を確認していますわ。"
        wav = vv.generate_wav(test_text)
        
        output_path = os.path.join(config.output_dir, "integration_test.wav")
        with open(output_path, "wb") as f:
            f.write(wav)
        print(f"Test WAV generated at: {output_path}")
        
    except Exception as e:
        print(f"Error during Voicevox test: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_integration()
