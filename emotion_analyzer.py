import torch
from sentence_transformers import SentenceTransformer, util
from config import config

class EmotionAnalyzer:
    def __init__(self, model_name="paraphrase-multilingual-MiniLM-L12-v2"):
        # CPU/GPUの自動判定
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        print(f"EmotionAnalyzer: Using {self.device} for model '{model_name}'")
        
        # 初回実行時はダウンロードが発生するため時間がかかる
        self.model = SentenceTransformer(model_name, device=self.device)
        self.emotions = config.emotions_list
        self.threshold = config.emotion_threshold
        
        # 感情語のベクトルを事前に計算
        if self.emotions:
            self.emotion_names = [e["name"] for e in self.emotions]
            self.emotion_embeddings = self.model.encode(self.emotion_names, convert_to_tensor=True)
            print(f"EmotionAnalyzer: Initialized with {len(self.emotion_names)} emotion(s)")
        else:
            self.emotion_names = []
            self.emotion_embeddings = None
            print("EmotionAnalyzer: No emotions defined in config.")

    def analyze(self, text):
        """
        テキストの感情を解析し、各感情成分の加重合計による変化量と全成分を返す
        """
        if not text.strip() or self.emotion_embeddings is None:
            return {"pitch_delta": 0.0, "intonation_delta": 0.0, "components": {}}
            
        fixed_text = text.strip()
        text_embedding = self.model.encode(fixed_text, convert_to_tensor=True)
        cos_scores = util.cos_sim(text_embedding, self.emotion_embeddings)[0]
        
        pitch_delta = 0.0
        intonation_delta = 0.0
        components = {}
        
        for i, score in enumerate(cos_scores):
            score_val = score.item()
            if score_val >= self.threshold:
                emotion_info = self.emotions[i]
                # 類似度を重みとして変化量を加算
                weight = score_val
                pitch_delta += weight * emotion_info.get("pitch_add_rate", 0.0)
                intonation_delta += weight * emotion_info.get("intonation_add_rate", 0.0)
                components[emotion_info["name"]] = round(score_val, 3)
        
        return {
            "pitch_delta": pitch_delta,
            "intonation_delta": intonation_delta,
            "components": components
        }
