from pydub import AudioSegment
import os
import io

class AudioConverter:
    def __init__(self, output_dir="outputs/"):
        self.output_dir = output_dir
        if not os.path.exists(self.output_dir):
            os.makedirs(self.output_dir)

    def merge_wavs_to_mp3_with_bgm(self, wav_infos, output_filename, gap_ms=300, bgm_dir="bgm", bgm_volume_db=-20):
        """
        WAVバイナリと見出しフラグのリストを受け取り、ギャップを挟んで結合する。
        BGMディレクトリから曲を選び、見出しごとに切り替えながらループ・合成する。
        wav_infos: list of {"wav": bytes, "is_heading": bool}
        """
        import random
        from pydub import AudioSegment
        
        combined_voice = AudioSegment.empty()
        silence = AudioSegment.silent(duration=gap_ms)
        
        # BGMファイルをリストアップ
        bgm_files = []
        if os.path.exists(bgm_dir):
            for f in os.listdir(bgm_dir):
                if f.lower().endswith(('.wav', '.mp3')):
                    bgm_files.append(os.path.join(bgm_dir, f))
        
        # 見出しごとにセクションを分割する
        sections = [] # list of AudioSegment (voice only for that section)
        current_section_voice = AudioSegment.empty()
        
        for i, info in enumerate(wav_infos):
            wav_data = info["wav"]
            is_heading = info.get("is_heading", False)
            
            segment = AudioSegment.from_wav(io.BytesIO(wav_data))
            
            # 見出しで、かつ現在のセクションにすでになにか音声があれば、新しいセクションとして区切る
            if is_heading and len(current_section_voice) > 0:
                sections.append(current_section_voice)
                current_section_voice = AudioSegment.empty()
            
            current_section_voice += segment
            if i < len(wav_infos) - 1:
                current_section_voice += silence
                
        if len(current_section_voice) > 0:
            sections.append(current_section_voice)
            
        # 各セクションに対してBGMを割り当てて合成する
        final_audio = AudioSegment.empty()
        bgm_pool = bgm_files.copy()
        
        for section_voice in sections:
            # BGMを選択 (ファイルがなければ無音)
            bgm_segment = None
            if bgm_pool:
                bgm_path = random.choice(bgm_pool)
                # 同じBGMが連続しないようにプールの管理を行う簡易ロジック
                if len(bgm_files) > 1:
                    bgm_pool.remove(bgm_path)
                    if not bgm_pool:
                        bgm_pool = bgm_files.copy()
                        
                try:
                    if bgm_path.lower().endswith('.wav'):
                        bgm_segment = AudioSegment.from_wav(bgm_path)
                    else:
                        bgm_segment = AudioSegment.from_mp3(bgm_path)
                        
                    # 音量調整
                    bgm_segment = bgm_segment + bgm_volume_db
                except Exception as e:
                    print(f"Failed to load BGM {bgm_path}: {e}")
                    bgm_segment = None
            
            # BGMをセクションの長さに合うようにループ・切り取りする
            if bgm_segment and len(bgm_segment) > 0:
                # フェードイン・フェードアウト用 (2000ms)
                fade_ms = min(2000, len(section_voice) // 2)
                
                looped_bgm = bgm_segment * (len(section_voice) // len(bgm_segment) + 1)
                looped_bgm = looped_bgm[:len(section_voice)]
                
                # BGMのフェード処理
                if fade_ms > 0:
                    looped_bgm = looped_bgm.fade_in(fade_ms).fade_out(fade_ms)
                    
                # 音声とBGMを重ねる
                mixed_section = section_voice.overlay(looped_bgm)
            else:
                mixed_section = section_voice
                
            final_audio += mixed_section
            
        output_path = os.path.join(self.output_dir, output_filename)
        final_audio.export(output_path, format="mp3")
        return output_path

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
