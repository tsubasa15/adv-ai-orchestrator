# ブリーフィング: ADV-AUDIO-000

## タスクに関係するシンボルと事実
- `AudioController` (Runtime/Audio/AudioController.cs.yaml): 責務: オーディオトラックの管理、再生・停止・フェード制御、AudioSourceプーリング、AudioListenerの取得・アタッチ / 状態保持の有無: 有 (stateful: true) / 拡張ポイント: なし (virtual/abstract/インターフェース実装がなく、外部からの継承・オーバーライドによる拡張は不可)
- `AudioTrack` (Runtime/Audio/AudioTrack.cs.yaml): 責務: 音声クリップとAudioSourceを管理し、再生・停止・フェードなどのオーディオ再生制御を行う / 状態保持の有無: 有 (stateful: true) / 拡張ポイント: IAudioTrackインターフェースの実装、OnPlay/OnStopイベントによる外部購読、Loop/Mute/Volumeプロパティのセッター
- `IAudioPlayer` (Runtime/Audio/IAudioPlayer.cs.yaml): 責務: AudioClipの再生・停止・音量制御を行うAudioシステムの契約定義 / 状態保持の有無: 無 (stateful: false) / 拡張ポイント: インターフェースとして実装の差し替えが可能
- `AudioManager` (Runtime/Audio/AudioManager.cs.yaml): 責務: ゲーム内のBGM、SE、ボイスの再生・停止・音量制御およびステート管理を行うオーディオマネージャー / 状態保持の有無: 有 (stateful: true) / 拡張ポイント: virtualイベント(OnPlayBgm等)、virtualプロパティ(Configuration, AudioMixer, 音量ゲッター/セッター等)、virtualメソッド(InitializeService, ResetService, DestroyService, Save/LoadServiceState, Play/Stop/Modify系, IsPlaying系, GetTrack, ModifyAudio, 音量設定ヘルパー, GetOrInstantiateAuthorSource), 設定によるAudioPlayer/Loader/OverPolicyの差し替え, IAudioManager/IStatefulService<T>インターフェース実装
- `IAudioManager` (Runtime/Audio/IAudioManager.cs.yaml): 責務: BGM、SFX、ボイスの再生・停止・音量管理およびトラック状態の監視 / 状態保持の有無: 無 (stateful: false) / 拡張ポイント: IEngineService<AudioConfiguration> 実装によるサービス差し替え、AudioConfiguration によるオーディオ設定のカスタマイズ、IResourceLoader プロパティによるリソース読み込みロジックの差し替え、イベント(OnPlayBgm等)による再生状態の監視・フック、GetGroupによるAudioMixerGroupの動的取得とルーティング制御

## 指示書の受け入れ条件に直接関係する事実
- 評価観点「容量圧縮（HCA / ADX2フォーマット対応）」の可否 → 分析資料にはHCAフォーマットおよびADX2フォーマットに関する記述は存在しない。関係する事実として、システムはUnityEngineの「AudioClip」および「AudioSource」を使用している（Runtime/Audio/AudioClipState.cs.yaml, Runtime/Audio/AudioController.cs.yaml, Runtime/Audio/AudioManager.cs.yaml, Runtime/Audio/AudioTrack.cs.yaml, Runtime/Audio/IAudioPlayer.cs.yaml）。
- 評価観点「ボイスダッキング（ボイス再生中のBGM自動音量低減）」の可否 → AudioManagerにおいて、AudioMixerが存在しない場合はplayer.Volumeをフォールバックする事実（Runtime/Audio/AudioManager.cs.yaml）、およびIAudioManagerがAudioMixerGroupによるミキサーグループ連携やキャラクターごとのボイス音量制御（GetAuthorVolume/SetAuthorVolume）をサポートしている事実（Runtime/Audio/IAudioManager.cs.yaml）、IAudioPlayerがミキサーグループの指定をサポートしている事実（Runtime/Audio/IAudioPlayer.cs.yaml）が記載されている。自動で音量を低減するダッキング機能そのものの有無に関する直接の事実は記述されていない。
- 評価観点「イントロ付きループBGM」の可否 → AudioControllerが「IntroClip」を実装している事実（Runtime/Audio/AudioController.cs.yaml）、AudioTrackのIntroClip対応では「PlayOneShotとPlayScheduledを組み合わせる」事実（Runtime/Audio/AudioTrack.cs.yaml）、IAudioPlayerが「introClipのサポート」を含む事実（Runtime/Audio/IAudioPlayer.cs.yaml）が記載されている。

## 情報が不足している領域
- Naninovel標準およびUnity標準において、「HCA」および「ADX2」フォーマットに標準で対応しているかどうかの事実（分析資料には対応可否の記載がありません）。
- Naninovel標準およびUnity標準において、「ボイスダッキング（ボイス再生中に自動でBGMの音量を低減する機能）」が標準機能として実装されているかどうかの事実（分析資料には周辺機能であるミキサーグループや音量設定の記述はありますが、自動ダッキング機能自体の有無は記載されていません）。
- 「CRI ADX LE」の機能仕様、および「CRI ADX LE」が容量圧縮、ボイスダッキング、イントロ付きループBGMの各項目を代替可能かどうかの事実（分析資料にはCRI ADX LEに関する記載が一切ありません）。
- 「CRI ADX LE導入を推奨する／推奨しない」の結論を導くための、CRI ADX LEのメリット・デメリットおよび評価結果に関する事実（分析資料には推奨可否を決定するための比較情報がありません）。
# 質問: 次の3機能について、それぞれNaninovel標準で可能か答えよ。1: BGMのイントロ付きループ再生(イントロ区間を一度だけ再生しループ区間へ移行)。2: ボイスダッキング(ボイス再生中にBGM音量を自動で下げる)。3: HCA等の圧縮フォーマット対応またはコーデック差し替えの拡張口



1: BGMのイントロ付きループ再生(イントロ区間を一度だけ再生しループ区間へ移行)
**可能**です。
根拠: `Runtime/Audio/AudioManager.cs`の`PlayBgm`メソッドには`introPath`引数が定義されており、XMLコメントで「can be used as an intro before looping the main audio clip.」と明記されています。また、`Runtime/Audio/AudioTrack.cs`の`Play`メソッドでは`IntroClip`が有効な場合、`Source.PlayOneShot(IntroClip)`でイントロを再生し、`Source.PlayScheduled(AudioSettings.dspTime + IntroClip.length)`でメインクリップの再生をスケジュールしています。ループ設定(`Loop`)がtrueの場合、`stopTimer`による強制停止処理がスキップされるため、イントロ終了後にメイン区間へ移行してループする動作が標準で実装されています。

2: ボイスダッキング(ボイス再生中にBGM音量を自動で下げる)
**このソース範囲には該当する実装が見つからない**ため、標準では不可能です。
根拠: `Runtime/Audio/AudioManager.cs`の`PlayVoice`メソッドや`Runtime/Audio/AudioConfiguration.cs`の`VoiceOverlapPolicy`プロパティには、ボイス再生時のBGM音量自動調整（ダッキング）に関する記述は一切存在しません。音量制御は`Runtime/Audio/AudioManager.cs`の`BgmVolume`プロパティや`Runtime/Audio/AudioController.cs`の`FadeVolume`メソッドで手動で行う仕組みですが、ボイス再生イベントとの連動ロジックはソースコード上に確認できません。

3: HCA等の圧縮フォーマット対応またはコーデック差し替えの拡張口
**このソース範囲には該当する実装が見つからない**ため、標準では不可能です。
根拠: `Runtime/Audio/AudioConfiguration.cs`の`AudioLoader`および`VoiceLoader`プロパティ、および`Runtime/Audio/AudioManager.cs`の`audioLoader`/`voiceLoader`フィールドでは、リソースローダー経由でUnity標準の`AudioClip`をロードする処理(`LoadOrErr`)のみが実装されています。HCAや独自の圧縮フォーマット、コーデック差し替えのためのインターフェース、設定項目、または拡張ポイントに関する記述は提供された14ファイルのソースコード全体に存在しません。

確信度: high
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
