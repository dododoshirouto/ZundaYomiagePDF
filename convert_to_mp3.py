from pydub import AudioSegment
import os
import io

class AudioConverter:
    def __init__(self, output_dir="outputs/"):
        self.output_dir = output_dir
        if not os.path.exists(self.output_dir):
            os.makedirs(self.output_dir)

    def merge_wavs_to_mp3_with_bgm(self, wav_infos, output_filename, gap_ms=300, bgm_dir="bgm", bgm_volume_db=-20, fade_in_ms=1000, fade_out_ms=1000):
        """
        WAVバイナリと見出しフラグのリストを受け取り、ギャップを挟んで結合する。
        BGMディレクトリから曲を選び、見出しごとに切り替えながらループ・合成する。
        wav_infos: list of {"wav": bytes, "is_heading": bool}
        フェード処理シーケンス:
        読み上げ終了 -> BGMフェードアウト開始 -> フェードアウト終了 -> 次のBGMフェードイン開始 -> フェードイン終了 -> 次の読み上げ開始
        """
        import random
        from pydub import AudioSegment
        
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
                # セクション内の文の間には通常のギャップを入れる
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
                if len(bgm_files) > 1:
                    bgm_pool.remove(bgm_path)
                    if not bgm_pool:
                        bgm_pool = bgm_files.copy()
                        
                try:
                    if bgm_path.lower().endswith('.wav'):
                        bgm_segment = AudioSegment.from_wav(bgm_path)
                    else:
                        bgm_segment = AudioSegment.from_mp3(bgm_path)
                    
                    bgm_segment = bgm_segment + bgm_volume_db
                except Exception as e:
                    print(f"Failed to load BGM {bgm_path}: {e}")
                    bgm_segment = None
            
            if bgm_segment and len(bgm_segment) > 0:
                # セクション全体の長さ = フェードイン + 音声 + フェードアウト
                voice_len = len(section_voice)
                total_section_len = fade_in_ms + voice_len + fade_out_ms
                
                # BGMを必要な長さにループさせる
                looped_bgm = bgm_segment * (total_section_len // len(bgm_segment) + 1)
                looped_bgm = looped_bgm[:total_section_len]
                
                # BGMのフェード処理
                looped_bgm = looped_bgm.fade_in(fade_in_ms).fade_out(fade_out_ms)
                
                # 音声のベースとなる無音セグメント（音声と同じ長さのBGMを切り出してくる）
                # 実際には looped_bgm 自体に音声を重ねる
                # 重ねる位置は fade_in_ms の後
                mixed_section = looped_bgm.overlay(section_voice, position=fade_in_ms)
            else:
                # BGMがない場合は、音声の前後に無音を追加して長さを合わせる（遷移の「間」を維持するため）
                prefix_silence = AudioSegment.silent(duration=fade_in_ms)
                suffix_silence = AudioSegment.silent(duration=fade_out_ms)
                mixed_section = prefix_silence + section_voice + suffix_silence
                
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
