# オーディオシステム

## 概要

本システムは、NaninovelエンジンにおけるBGM、SE（効果音）、ボイスの再生・停止・音量制御およびステート管理を担う。AudioManagerが中心的な制御クラスであり、AudioControllerによるAudioSourceのプーリング・フェード制御、AudioTrackによる個別トラックの再生状態管理、IAudioManagerインターフェースによるサービス差し替え可能な設計が特徴である。拡張ポイントとして、IAudioManager実装の差し替え、リソースローダー・AudioPlayer・オーバーラップポリシーの設定変更、virtualメソッドやイベントによるフックが用意されている。セーブデータにはループ再生中のBGM・SFXのみが保存され、スキップモードでの重複再生を防止する仕組みが組み込まれている。

---

## 主要クラスと責務

| クラス / インターフェース | 責務 | 出典 |
|---|---|---|
| `AudioManager` | BGM、SE、ボイスの再生・停止・音量制御およびステート管理。設定によるAudioPlayer/Loader/OverPolicyの差し替えが可能。IAudioManager/IStatefulService<T>実装。 | `Runtime/Audio/AudioManager.cs.yaml` |
| `IAudioManager` | BGM、SFX、ボイスの再生・停止・音量管理およびトラック状態監視の契約定義。IEngineService<AudioConfiguration>を継承。 | `Runtime/Audio/IAudioManager.cs.yaml` |
| `AudioController` | オーディオトラックの管理、再生・停止・フェード制御、AudioSourceプーリング、AudioListenerの取得・アタッチ。外部からの継承は不可（virtual/abstract/インターフェース実装なし）。 | `Runtime/Audio/AudioController.cs.yaml` |
| `AudioTrack` | 音声クリップとAudioSourceを管理し、再生・停止・フェード・ループ・ミュートなどの制御を行う。IAudioTrack実装。IntroClip対応（PlayOneShot + PlayScheduled）。 | `Runtime/Audio/AudioTrack.cs.yaml` |
| `IAudioTrack` | オーディオトラックの再生・制御・状態管理を定義するインターフェース。Loop/Mute/Volumeプロパティ、Play/Stop/Fadeメソッド、OnPlay/OnStopイベント。 | `Runtime/Audio/IAudioTrack.cs.yaml` |
| `AudioPlayer` | オーディオの再生・停止・フェード制御をAudioControllerに委譲するFacade。全メソッドが内部のAudioControllerへの委譲。 | `Runtime/Audio/AudioPlayer.cs.yaml` |
| `IAudioPlayer` | AudioClipの再生・停止・音量制御を行うAudioシステムの契約定義。フェードイン/アウト、ループ、additive再生、introClipをサポート。 | `Runtime/Audio/IAudioPlayer.cs.yaml` |
| `AudioClipState` | オーディオクリップの再生状態（パス、音量、ループ設定）をシリアライズ可能な値型として保持するstruct。Equals/GetHashCodeはPathのみで比較。 | `Runtime/Audio/AudioClipState.cs.yaml` |
| `AudioEvents` | IAudioManagerの操作APIと再生イベントをUnityEvent経由で外部公開するMonoBehaviour。エンジン初期化時にイベント購読を自動設定。 | `Runtime/Audio/AudioEvents.cs.yaml` |
| `AudioManagerExtensions` | IAudioManagerの拡張メソッド。BGM/SFX再生パスのプーリング取得とボイスシーケンスの逐次再生を簡素化する静的クラス。 | `Runtime/Audio/AudioManagerExtensions.cs.yaml` |
| `AutoVoiceMode` | 自動音声有効化時に@printコマンドと音声クリップを関連付ける方法を定義する列挙型。コードレベルでの依存関係や拡張ポイントはなし。 | `Runtime/Audio/AutoVoiceMode.cs.yaml` |
| `AutoVoiceResolver` | 自動音声機能に関連する音声クリップのローカルリソースパスを解決する静的ユーティリティクラス。外部からの拡張・差し替えは不可能。 | `Runtime/Audio/AutoVoiceResolver.cs.yaml` |
| `VoiceOverlapPolicy` | 同時再生される音声の処理ポリシーを定義する列挙型。設定値として使用される。 | `Runtime/Audio/VoiceOverlapPolicy.cs.yaml` |

---

## 仕組みの流れ

1. **サービス初期化**  
   `AudioManager.InitializeService`（virtual）が呼ばれ、設定から`AudioPlayer`/`AudioLoader`/`VoiceOverlapPolicy`が生成される。`AudioMixer`が存在しない場合は`player.Volume`をフォールバックとする（`AudioManager.cs.yaml`）。

2. **再生開始**  
   `IAudioManager.PlayBgm` / `PlaySfx` / `PlayVoice` が呼ばれると、`AudioManager`は`audioPlayer.Play`（`AudioPlayer.cs.yaml`）を経由して`AudioController`の再生メソッドに委譲する。`AudioController`は未使用のAudioSourceをプールから取得し、`AudioTrack`インスタンスに割り当てる。再生開始時に既存トラックをプールへ返却する処理が呼ばれる（`AudioController.cs.yaml`）。

3. **イントロ付きループ再生（BGM）**  
   `PlayBgm`メソッドの`introPath`引数で指定されたクリップが`AudioTrack.Play`内で`Source.PlayOneShot(IntroClip)`として一度だけ再生され、`Source.PlayScheduled(AudioSettings.dspTime + IntroClip.length)`でメインクリップの再生がスケジュールされる。ループ設定がtrueの場合、`stopTimer`による強制停止がスキップされる（`AudioTrack.cs.yaml`、深掘り回答20260719_1524）。

4. **フェード制御**  
   `AudioController.FadeVolume`または`AudioTrack.Fade`（Awaitable非同期）により、Tweener<FloatTween>を利用した音量のフェードイン/アウトが行われる。`CompleteAllRunners()`で既存トゥイーン/タイマーを強制終了し競合を防ぐ（`AudioTrack.cs.yaml`）。

5. **ボイス再生とキャラクター別音量**  
   `PlayVoice`では`authorId`に基づきキャラクターのAudioSourceを動的に生成・再利用する。`IAudioManager.GetAuthorVolume/SetAuthorVolume`でキャラクターごとの音量を個別制御可能。ボイス同時再生時のポリシーは`VoiceOverlapPolicy`列挙型で定義される（`AudioManager.cs.yaml`、`IAudioManager.cs.yaml`）。

6. **イベント通知**  
   再生・停止イベント（BgmStarted, BgmStopped, SfxStarted, SfxStopped, VoiceStarted, VoiceStopped）は`AudioEvents`を経由してUnityEventとして発行される。全公開メソッドは`Engine.TryGetService<IAudioManager>`でサービス取得後に実行するため、エンジン初期化前やサービス未登録時は安全に無視される（`AudioEvents.cs.yaml`）。

7. **セーブ/ロード**  
   ループ再生中のBGM・SFXのみが`SaveServiceState`で`AudioClipState`のリストとして保存される。ロード時には再生再開が行われる（`AudioManager.cs.yaml`）。

---

## 拡張ポイント

| 拡張ポイント | 説明 | 出典 |
|---|---|---|
| **IAudioManager実装の差し替え** | `IEngineService<AudioConfiguration>`を実装した独自クラスでAudioManagerを置き換え可能。 | `IAudioManager.cs.yaml` |
| **AudioConfigurationによる設定カスタマイズ** | `AudioConfiguration`のプロパティ（`AudioPlayer`、`AudioLoader`、`VoiceLoader`、`VoiceOverlapPolicy`など）を変更することで、AudioPlayerやリソースローダー、オーバーラップポリシーを差し替え可能。 | `AudioManager.cs.yaml`、`IAudioManager.cs.yaml` |
| **IResourceLoaderプロパティ** | `IAudioManager`の`AudioLoader`/`VoiceLoader`プロパティでリソース読み込みロジックを差し替え可能。 | `IAudioManager.cs.yaml` |
| **virtualイベント/メソッド** | `AudioManager`の`OnPlayBgm`等のvirtualイベント、`InitializeService`/`ResetService`/`DestroyService`/`SaveLoadServiceState`等のvirtualメソッドをオーバーライドしてフック可能。 | `AudioManager.cs.yaml` |
| **GetGroupによるAudioMixerGroup動的取得** | `IAudioManager.GetGroup`メソッドでAudioMixerGroupのルーティング制御を動的に変更可能。 | `IAudioManager.cs.yaml` |
| **AudioEventsのUnityEvent購読** | エンジン初期化時に自動設定される`BgmStarted`等のUnityEventを、シーン上のMonoBehaviourから購読可能。 | `AudioEvents.cs.yaml` |
| **AudioTrackのOnPlay/OnStopイベント** | `IAudioTrack`の`OnPlay`/`OnStop`にコールバックを登録して再生状態を監視可能。 | `IAudioTrack.cs.yaml`、`AudioTrack.cs.yaml` |
| **IAudioTrack実装の差し替え** | `IAudioTrack`インターフェースの独自実装をAudioControllerに注入可能（ただしAudioControllerは外部からの継承不可のため注入経路は情報不足）。 | `IAudioTrack.cs.yaml` |
| **導入クリップ（introClip）** | `PlayBgm`の`introPath`引数でイントロ付きループ再生が標準で可能（関連する拡張ポイント設定は確認されていないが、AudioTrackのIntroClip処理は実装済み）。 | 深掘り回答20260719_1524 |

---

## 制約・注意点

- **AudioControllerの継承不可**  
  `AudioController`はvirtual/abstract/インターフェース実装を持たないため、外部からの継承やオーバーライドによる拡張は不可能（`AudioController.cs.yaml`）。

- **AudioPlayerは単なるFacade**  
  `AudioPlayer`の全メソッドは内部の`AudioController`への委譲であり、独自の振る舞い追加には`AudioConfiguration.AudioPlayer`を差し替える必要がある（`AudioPlayer.cs.yaml`）。

- **Engine初期化依存**  
  `AudioPlayer`は`Engine.CreateObject`でコントローラを生成するため、Engineが初期化される前の呼び出しは失敗する（`AudioPlayer.cs.yaml`）。`AudioEvents`の全公開メソッドも`Engine.TryGetService<IAudioManager>`ガードがあるため安全だが、サービス未登録時は無視される（`AudioEvents.cs.yaml`）。

- **コーデック差し替え不可**  
  標準ではUnity標準の`AudioClip`のみ読み込み可能。HCA等の圧縮フォーマット対応やコーデック差し替えの拡張口は提供されていない（深掘り回答20260719_1524）。

- **ボイスダッキング非対応**  
  ボイス再生時にBGM音量を自動で下げるダッキング機能は実装されていない（深掘り回答20260719_1524）。

- **AudioClipStateの等価性はPathのみ**  
  `AudioClipState.Equals`および`GetHashCode`は`Path`のみを比較しており、`Volume`と`Looped`の違いは同一性判定に影響しない（`AudioClipState.cs.yaml`）。セーブデータの復元時に意図しない動作を起こす可能性があるため注意。

- **キャラクター用AudioSourceの動的生成制限**  
  ボイス再生時の`GetOrInstantiateAuthorSource`はauthorIdに基づき動的に生成・再利用するが、内部のプーリング上限や破棄タイミングはソースコード内で確認できていない（情報不足）。

- **自動音声機能の拡張不可**  
  `AutoVoiceResolver`は静的ユーティリティクラスであり、外部からの拡張や差し替えは不可能（`AutoVoiceResolver.cs.yaml`）。

---

## 情報不足の領域（要追加分析）

- **AudioSourceプーリングの詳細**：`AudioController`で採用されているオブジェクトプールの具体的な実装（最大数、解放タイミング、設定項目など）が分析資料からは特定できていない。`AudioController.cs.yaml`では「AudioSourceの生成コスト削減のためオブジェクトプールを採用」と記述されるのみ。
- **Additive再生の具体的な処理**：`IAudioPlayer`と`AudioController`にadditive再生のサポートが記載されているが、どのように複数トラックを同時再生し管理するかの詳細なロジックが不明。
- **ボイスオーバーラップポリシーの挙動**：`VoiceOverlapPolicy`列挙型の各値（情報不足: 値の定義が提供されていない）が、実際の再生制御にどう反映されるかが未確認。
- **IntroClipとループの組み合わせ制限**：イントロ付きループ再生が標準で可能であることのみ確認済み。IntroClip長が0の場合やメインクリップのループ設定との整合性チェックがあるかは不明。
- **エディタでのAddressables動作確認**：エディタ再生時に`EditorResourceProvider`ではなくAddressables経由でロードする手段は提供されていない（深掘り回答20260719_1524には関連記述なし）。
- **システム全体の音量バス構造**：`AudioMixer`と`AudioMixerGroup`の具体的なルーティング構成（マスターバス、BGM/SE/Voice個別バスなど）がソース範囲からは把握できない。
- **`AudioConfiguration`の全プロパティ**：提供資料から確認できたのは`AudioPlayer`/`AudioLoader`/`VoiceLoader`/`VoiceOverlapPolicy`のみ。他にどのような設定項目があるかは`AudioConfiguration.cs`のソース自体が含まれていないため不明。
- **非同期処理のキャンセル動作**：`AsyncToken`と`Awaitable`を用いた非同期再生のキャンセル処理が記述されているが、具体的なキャンセルタイミングや挙動（例：フェード中にキャンセルした場合の状態復帰）は未確認。
