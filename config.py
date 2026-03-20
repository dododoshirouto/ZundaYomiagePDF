import yaml
import os

class Config:
    def __init__(self, config_path="config.yml"):
        with open(config_path, "r", encoding="utf-8") as f:
            self.data = yaml.safe_load(f)
        
        # Default settings
        self.voicevox_settings = self.data.get("default", {}).get("voicevox", {})
        self.speaker_id = self.voicevox_settings.get("speaker_id", 3)
        self.speed = self.voicevox_settings.get("speed", 1.2)
        self.pitch = self.voicevox_settings.get("pitch", 0.0)
        self.intonation_scale = self.voicevox_settings.get("intonation_scale", 1.0)
        self.volume = self.voicevox_settings.get("volume", 1.0)
        
        self.output_settings = self.data.get("default", {}).get("output", {})
        self.output_dir = self.output_settings.get("dir", "outputs/")
        self.output_filename_pattern = self.output_settings.get("filename", "{pdf_file_name}_speak-{speaker_id}_x{speed}_{index}.mp3")
        
        self.gap_duration_s = self.data.get("default", {}).get("gap_duration_s", {})

        self.bgm_settings = self.data.get("default", {}).get("bgm", {})
        self.bgm_enabled = self.bgm_settings.get("enable", False)
        self.bgm_volume = self.bgm_settings.get("volume", -20)
        self.bgm_fade_in_ms = self.bgm_settings.get("fade_in_ms", 1000)
        self.bgm_fade_out_ms = self.bgm_settings.get("fade_out_ms", 1000)
        self.bgm_switch_interval = self.bgm_settings.get("switch_interval_sentences", 15)
        
        # Emotions
        self.emotion_settings = self.data.get("default", {}).get("emotions", {})
        self.emotion_threshold = self.emotion_settings.get("threshold", 0.3)
        self.emotion_decay_rate = self.emotion_settings.get("decay_rate", 0.5)
        self.emotions_list = self.emotion_settings.get("list", [])

        # Core paths
        self.vv_core_settings = self.data.get("vv_core", {})
        self.onnx_lib_path = self.vv_core_settings.get("path", {}).get("onnx_lib", "voicevox_core/onnxruntime/lib/")
        self.models_path = self.vv_core_settings.get("path", {}).get("models", "voicevox_core/models/")
        self.open_jtalk_dict_dir = self.vv_core_settings.get("path", {}).get("open_jtalk_dict_dir", "voicevox_core/dict/open_jtalk_dic_utf_8-1.11")

        # Create output dir if not exists
        if not os.path.exists(self.output_dir):
            os.makedirs(self.output_dir)

config = Config()