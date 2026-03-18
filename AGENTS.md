PDFや長文テキストをずんだもんで読み上げ音声化するプログラム作って
自分用に論文を音声で聞くものを作りたい
RTX3060のWindows用で
mp3を出力して、読み上げ速度や読み上げキャラを設定できるようにして
英語を読み上げる変換はこのリポジトリのそれをそのまま使う想定で
https://github.com/dododoshirouto/ZundaYomiageWinNotif
それプラスで、正規表現置換と単純置換に対応した単語辞書と発音辞書も追加で生成して
使うvoicevox_coreはv0.16.4
https://github.com/VOICEVOX/voicevox_core/releases/tag/0.16.4
GPU前提で動くようにして、GPUがなければCPUで動くようにする

voicevox_core v0.16.4のusage
https://github.com/VOICEVOX/voicevox_core/blob/main/docs/guide/user/usage.md

テスト用PDF
https://www.kmsj.org/tokai/2007julonishi.pdf

# 将来的に

- なにかしらの共有サービスへの非公開アップロードまで自動化
    - 権利問題の懸念などあればGoogleDriveやFTPサーバも検討
- GUIの実装
    - 簡素でいいから、PDFをD&Dや、テキストコピペ、.txtや.md、またはURLの入力なんかもできたらいいな
- BGMの実装
    - 音量調整
    - 適度にBGM切り替え（ループ素材を、内容ベースで切り替える）
- 文章と「うれしい」「悲しい」「驚き」とかの感情語のベクトルを比較して、読み上げの抑揚やピッチをちょっと変えて行けば、長文を読み上げさせたときの単調さを自然に消す試み
    - 完全に実験的こころみ。リポジトリを分けるのも検討
    - 単語ベクトル変換にはSentenceTransformersを使う