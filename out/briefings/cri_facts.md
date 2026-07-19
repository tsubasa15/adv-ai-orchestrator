# 追加資料: CRI ADX (LE) 側の事実(公式ドキュメント由来)

収集者: Claude Lead補佐(Web検索による公式情報の抽出)。以下はCRI公式マニュアル・チュートリアルに記載の事実のみ。

## ボイスダッキング
- ADXには「REACT」機能があり、トリガカテゴリ(例: Voice)のキュー再生をきっかけに、変化カテゴリ(例: BGM)の音量を自動で下げるダッキングが可能
- プログラム側で特別な設定は不要。トリガカテゴリのキューを再生するだけで、音量変化はADX側が自動で行う
- 変化の速度・カーブ・変化後ボリューム・ホールド時間・復帰時間はすべてAtomCraft上で設定可能
- 出典: game.criware.jp/manual/native/adx2/latest/criatom_samples_category_with_react.html / game.criware.jp/manual/adx2_tool/latest/criatom_tools_atomcraft_react_dacking.html / game.criware.jp/learn/tutorial/atomcraft/atomcraft_jokyu_23/

## 圧縮フォーマット
- ADXはゲーム用途向けの低負荷・高圧縮コーデック「HCA」「HCA-MX」を持つ
- 出典: CRI公式資料(cri-mw.co.jp掲載のADX2紹介資料)

## ループ(イントロ付き含む)
- AtomCraftのループ設定でループ位置(ループ区間)を指定可能。チュートリアルに「楽曲のループ設定」の項が存在
- 注意事実: HCA-MX等一部エンコーディングではループ区間サンプルに制限があり、設定したループ位置が近似値に補正される
- 出典: game.criware.jp/manual/adx2_tool/latest/criatom_tools_atomcraft_loop_setting.html / criware.info/adx2-tutorial/

## LE版に関する事実(本プロジェクトの前提)
- ADX LEは同ツールチェーン(AtomCraft含む)の無償ライトエディション。LEのチュートリアル群にもREACTダッキングの項が含まれる
- 既知の制限: データ暗号化機能なし、バージョン更新が法人版より遅い、フル版ADXとデータ非互換
- 利用条件: 前年度年商1,000万円以下の個人・団体、売上1,000万円以内(超過時はADXへ移行)。クレジット表記義務あり
- 出典: game.criware.jp/products/adx-le/ / criware.info(ADX LE関連記事)
