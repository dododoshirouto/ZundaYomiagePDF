from pydub import AudioSegment
import os
import io

class AudioConverter:
    def __init__(self, output_dir="outputs/"):
        self.output_dir = output_dir
        if not os.path.exists(self.output_dir):
            os.makedirs(self.output_dir)

    def merge_wavs_to_mp3(self, wav_binaries, output_filename, gap_ms=300):
        """
        WAVバイナリのリストを受け取り、ギャップを挟んで結合し、MP3として保存する
        """
        combined = AudioSegment.empty()
        silence = AudioSegment.silent(duration=gap_ms)

        for i, wav_data in enumerate(wav_binaries):
            # バイナリデータからAudioSegmentを作成
            segment = AudioSegment.from_wav(io.BytesIO(wav_data))
            combined += segment
            
            # 最後の文以外に無音を挟む
            if i < len(wav_binaries) - 1:
                combined += silence

        output_path = os.path.join(self.output_dir, output_filename)
        # MP3として書き出し
        combined.export(output_path, format="mp3")
        return output_path

    @staticmethod
    def generate_filename(pattern, **kwargs):
        """
        configのパターンに基づいてファイル名を生成する
        """
        return pattern.format(**kwargs)
