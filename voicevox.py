import os
from voicevox_core.blocking import Onnxruntime, OpenJtalk, Synthesizer, VoiceModelFile
from config import config

class Voicevox:
    def __init__(self):
        # 1. Synthesizerの初期化
        onnx_filename = Onnxruntime.LIB_VERSIONED_FILENAME
        voicevox_onnxruntime_path = os.path.join(config.onnx_lib_path, onnx_filename)
        
        self.synthesizer = Synthesizer(
            Onnxruntime.load_once(filename=voicevox_onnxruntime_path), 
            OpenJtalk(config.open_jtalk_dict_dir)
        )
        
        # 2. 音声モデルの読み込み (0.vvmをデフォルトとする)
        model_path = os.path.join(config.models_path, "vvms/0.vvm")
        with VoiceModelFile.open(model_path) as model:
            self.synthesizer.load_voice_model(model)
        
        # 初期パラメータ設定
        self.update_params(
            speaker_id=config.speaker_id,
            speed=config.speed,
            pitch=config.pitch,
            intonation_scale=config.intonation_scale,
            volume=config.volume
        )

    def update_params(self, speaker_id=None, speed=None, pitch=None, intonation_scale=None, volume=None):
        if speaker_id is not None: self.speaker_id = speaker_id
        if speed is not None: self.speed = speed
        if pitch is not None: self.pitch = pitch
        if intonation_scale is not None: self.intonation_scale = intonation_scale
        if volume is not None: self.volume = volume

    def generate_wav(self, text, pitch=None, intonation=None):
        """
        テキストを音声(WAV)に変換してバイナリを返す
        """
        # 1. AudioQueryの生成
        audio_query = self.synthesizer.create_audio_query(text, self.speaker_id)
        
        # 2. パラメータの適用
        audio_query.speed_scale = self.speed
        audio_query.pitch_scale = pitch if pitch is not None else self.pitch
        audio_query.intonation_scale = intonation if intonation is not None else self.intonation_scale
        audio_query.volume_scale = self.volume
        
        # 3. 音声合成
        wav = self.synthesizer.synthesis(audio_query, self.speaker_id)
        return wav