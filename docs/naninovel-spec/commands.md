以下は、提供された分析資料のみを根拠として執筆した「Naninovel内部仕様書」の「コマンド体系」の章です。

---

# コマンド体系

## 概要

この領域は、Naninovelエンジンにおいてスクリプト（Naniscript）の各行を解釈し、対応するアクション（アクターの表示・非表示・アニメーション、音声再生、分岐、テキスト出力、UI制御など）を実行するための命令定義とその処理機構を提供します。コマンドはすべて `Command` 基底クラスを継承し、非同期実行、プリロード、ローカライズ、ネスト制御などの共通機能を利用できます。各コマンドは、エンジンサービス（`IActorManager`、`IAudioManager`、`IScriptPlayer` など）を介して実際の処理を委譲することで、拡張性と疎結合を実現しています。

## 主要クラスと責務

| クラス | 責務 | 出典 |
|--------|------|------|
| `Command` | 全コマンドの抽象基底クラス。非同期実行、プリロード（`IPreloadable`）、ネスト制御（`INestedHost`）、ナビゲーション（`INavigator`）などの共通基盤を提供する。 | `Runtime/Commands/Actors/AnimateActor.cs`, `Runtime/Commands/Actors/ModifyActor.cs` 他 |
| `ModifyActor<TActor, ...>` | アクターの表示状態（外見、位置、回転、スケール、色、透明度）をアニメーション付きで変更する抽象基底クラス。非表示状態のアクターには即時適用する。 | `Runtime/Commands/Actors/ModifyActor.cs` |
| `ModifyOrthoActor` | 正投影カメラモードにおけるアクターのシーン座標位置と均一スケールを処理する抽象コマンドクラス。 | `Runtime/Commands/Actors/ModifyOrthoActor.cs` |
| `ModifyCharacter` | キャラクターアクターの表示・位置・向き・アバターテクスチャを修正する。`CharactersConfiguration.AutoArrangeOnAdd` などの設定に依存する。 | `Runtime/Commands/Actors/ModifyCharacter.cs` |
| `ModifyBackground` | Background actorの外観、トランジション、位置、スケール、tintを変更する。`id`未指定時は `BackgroundsConfiguration.MainActorId` を自動適用する。 | `Runtime/Commands/Actors/ModifyBackground.cs` |
| `ShowActors` / `HideActors` | 指定IDのアクターを表示/非表示にする。`ListPool` でメモリ効率を確保。同一IDが複数マネージャーに存在する場合、最初に一致したマネージャーのみ対象とする。 | `Runtime/Commands/Actors/ShowActors.cs`, `Runtime/Commands/Actors/HideActors.cs` |
| `HideAllActors` / `HideAllCharacters` | 全アクター/全キャラクターを非表示にする。`Engine.Services` から `IActorManager` 実装を動的に検出する。 | `Runtime/Commands/Actors/HideAllActors.cs`, `Runtime/Commands/Actors/HideAllCharacters.cs` |
| `ArrangeCharacters` | キャラクターのX軸位置を指定または自動配置し、Z軸順序を調整する。Tweenアニメーションで移動する。 | `Runtime/Commands/Actors/ArrangeCharacters.cs` |
| `RemoveActors` | 指定IDのアクターを削除・破棄する。`*`指定で全アクター削除モードに切り替わる。 | `Runtime/Commands/Actors/RemoveActors.cs` |
| `SlideActor` | アクターをスライドアニメーションで移動させ、表示状態や外観を変更する。`FromPosition`未指定時は現在位置または画面外ランダム位置を使用。 | `Runtime/Commands/Actors/SlideActor.cs` |
| `AudioCommand` | 音声関連コマンドの基底クラス。`IAudioManager` サービスを `Engine.GetServiceOrErr<T>()` で取得する。 | `Runtime/Commands/Audio/AudioCommand.cs` |
| `PlayBgm` | BGMの再生・変更・フェード制御。イントロクリップ付きループ再生をサポート。 | `Runtime/Commands/Audio/PlayBgm.cs` |
| `PlaySfx` / `PlaySfxFast` | SFXの再生制御。`PlaySfxFast` はセーブデータに保存されない一時的な再生用。 | `Runtime/Commands/Audio/PlaySfx.cs`, `Runtime/Commands/Audio/PlaySfxFast.cs` |
| `PlayVoice` / `StopVoice` | ボイスクリップの再生/停止。`AudioManager.VoiceLoader` と `PlayVoice` メソッドに依存。 | `Runtime/Commands/Audio/PlayVoice.cs`, `Runtime/Commands/Audio/StopVoice.cs` |
| `StopBgm` / `StopSfx` | BGM/SFXトラックの停止。`FadeOutDuration`未指定時は `AudioManager.Configuration.DefaultFadeDuration` をフォールバックする。 | `Runtime/Commands/Audio/StopBgm.cs`, `Runtime/Commands/Audio/StopSfx.cs` |
| `BeginIf` / `Else` / `EndIf` / `Unless` | 条件分岐ブロックの制御。`@unless` は `@if` の論理否定。 | `Runtime/Commands/Branching/BeginIf.cs`, `Runtime/Commands/Branching/Else.cs`, `Runtime/Commands/Branching/EndIf.cs`, `Runtime/Commands/Branching/Unless.cs` |
| `While` | 条件式がtrueの間、ネストされたスクリプトブロックをループ実行する。 | `Runtime/Commands/Branching/While.cs` |
| `AddChoice` / `RequireChoice` | 選択肢の動的追加・表示とプレイヤーの選択による分岐。`RequireChoice` は選択肢チェーンの終端を判定し自動停止する。 | `Runtime/Commands/Branching/AddChoice.cs`, `Runtime/Commands/Branching/RequireChoice.cs` |
| `SetCustomVariable` | スクリプト式の結果をカスタム変数に代入。`t_`プレフィックスは参照専用テキスト変数、`g_`プレフィックスはグローバル変数。 | `Runtime/Commands/Branching/SetCustomVariable.cs` |
| `SelectRandom` | 入れ子コマンドリストから重み付き確率で1つを選択して実行。 | `Runtime/Commands/Branching/SelectRandom.cs` |
| `PrinterCommand` | テキストプリンターを操作するコマンドの抽象基底クラス。プリンターIDの解決（`AssignedPrinterId` → `AssignedAuthorId` の `LinkedPrinter`）を定義。 | `Runtime/Commands/Text/PrinterCommand.cs` |
| `PrintText` | テキストメッセージをプリンターに表示する。オートボイス、バックログ、入力待機などの複合処理を管理。 | `Runtime/Commands/Text/PrintText.cs` |
| `AppendText` | テキストを即時追加表示（`printer.RevealProgress = 1f`）。 | `Runtime/Commands/Text/AppendText.cs` |
| `FormatText` | テキストプリンターにフォーマットテンプレートを適用・管理。 | `Runtime/Commands/Text/FormatText.cs` |
| `ShowUI` / `HideUI` | UI要素の表示/非表示。引数なしで全UIのトグル制御。 | `Runtime/Commands/UI/ShowUI.cs`, `Runtime/Commands/UI/HideUI.cs` |
| `Spawn` / `DestroySpawned` / `DestroyAllSpawned` | シーンへのプリファブインスタンス化/破棄。`IParameterized` や `IAwaitable` インターフェースによる拡張をサポート。 | `Runtime/Commands/Visuals/Spawn.cs`, `Runtime/Commands/Visuals/DestroySpawned.cs`, `Runtime/Commands/Visuals/DestroyAllSpawned.cs` |
| `SpawnEffect` | 視覚効果のスポーンを管理する抽象コマンド基底クラス。内部で `Spawn` または `DestroySpawned` に委譲。 | `Runtime/Commands/Visuals/SpawnEffect.cs` |
| `ControlTimeline` | Unity TimelineをPlayableDirector経由で制御。`TIMELINE_AVAILABLE` プリプロセッサでエラーハンドリング。 | `Runtime/Commands/Visuals/ControlTimeline.cs` |
| `TransitionScene` | シーン遷移をトランジションエフェクトで実行し、ネストされたコマンドを実行する。 | `Runtime/Commands/Visuals/TransitionScene.cs` |
| `InputCustomVariable` | ユーザーにテキスト入力フィールドを表示し、入力値を指定のカスタム変数に割り当てる。 | `Runtime/Commands/Branching/InputCustomVariable.cs` |
| `ExecuteAsync` | 非同期でネストされたスクリプト行を並列実行する。既存のトラックIDが重複する場合は停止して再利用。 | `Runtime/Commands/Playback/ExecuteAsync.cs` |
| `Goto` / `Gosub` / `Return` | シナリオの再生位置移動（Goto）と呼び出し元復帰（Gosub/Return）。`Gosub` は `GosubReturnSpots` スタックで管理。 | `Runtime/Commands/Playback/Goto.cs`, `Runtime/Commands/Playback/Gosub.cs`, `Runtime/Commands/Playback/Return.cs` |
| `Wait` / `AwaitInput` / `Await` | シナリオ再生の一時停止（入力待機、タイマー、非同期トラック完了待機）。 | `Runtime/Commands/Playback/Wait.cs`, `Runtime/Commands/Playback/AwaitInput.cs`, `Runtime/Commands/Playback/Await.cs` |
| `Cameralook` / `ModifyCamera` | メインカメラの視点オフセットモード制御や位置・回転・ズーム・投影モード変更。 | `Runtime/Commands/UI/CameraLook.cs`, `Runtime/Commands/Visuals/ModifyCamera.cs` |

## 仕組みの流れ

1. **スクリプト解釈とコマンドインスタンス生成**  
   エンジンがNaniscriptの各行を解析し、対応するコマンドクラスのインスタンスを生成する。各パラメータは `[ParameterAlias]` や `[NamedParameterAlias]` などの属性に従ってフィールドに設定される（`Runtime/Commands/Actors/ModifyBackground.cs` の `AppearanceAndTransition` フィールドなど）。

2. **コマンド実行前処理**  
   - `PreloadResources`（virtual）: 必要なリソースを非同期にプリロードする。`Command.IPreloadable` を実装するコマンドで実行。
   - `ExecutionContext` の取得: 非同期トークン、再生トラック情報などを保持するコンテキストを取得（`Runtime/Commands/Actors/ModifyActor.cs` の `Modify` メソッドなど）。

3. **コマンド実行**  
   各コマンドの `Execute` メソッドが呼び出され、処理を実行する。例として `ModifyBackground` の場合：
   - `ModifyActor<...>.Modify` が呼ばれ、`Apply*Modification` 仮想メソッド群で各属性（位置、スケール、色、外見）を変更。
   - `Tween` を使用したアニメーションが適用され、非表示状態のアクターにはアニメーション時間を0にして即時適用する（`ModifyActor.cs` の `Modify` メソッドの実装より）。
   - 外見変更は位置/回転/スケール/色の変更より最後に実行される（`ModifyActor.cs` の notes より）。

4. **非同期処理と待機制御**  
   - コマンドは `Awaitable` を用いた非同期処理を基本とし、`Wait` パラメータで完了待機の有無を制御（例：`ShowActors.cs` の `Wait` パラメータ、`Wait.cs` の `WaitMode` パラメータ）。
   - 複数の非同期タスクを並列実行する場合、`Async.Rent` と `Async.All` を使用してタスクリストをプールしリソースリークを防ぐ（`Runtime/Commands/UI/ShowUI.cs`、`Runtime/Commands/Visuals/ModifyCamera.cs` など）。

5. **エンジンサービスへの委譲**  
   実際の処理（アクター表示、音声再生など）は `IActorManager`、`IAudioManager`、`ICharacterManager`、`IScriptPlayer` などのエンジンサービスに委譲される。`Engine.GetServiceOrErr<T>()` を使用してサービスを取得する（`ModifyActor.cs`、`AudioCommand.cs` など）。
   - 例：`HideAllActors` は `Engine.Services` から `IActorManager` 実装を動的に検出し、各マネージャーの管理するアクターを非表示にする（`HideAllActors.cs`）。
   - 例：`PlayBgm` は `AudioManager.PlayOrModifyTrack` と `Play` に処理を委譲する（`PlayBgm.cs`）。

6. **後処理**  
   - `ReleaseResources`（virtual）: プリロードしたリソースを解放する。
   - シリアライズ処理: 状態を持つコマンド（`ModifyActor` は stateful: true）はセーブデータにその状態が保存される（`ModifyActor.cs` の `stateful: true` より）。

## 拡張ポイント

自作基盤から差し替え・拡張できる主な箇所は以下の通り。

| 拡張カテゴリ | 具体的な拡張ポイント | 出典ファイル例 |
|-------------|----------------------|----------------|
| コマンド処理の仮想メソッド | `ModifyActor` の `Apply*Modification` メソッド群、`Modify`、`PreloadResources`、`ReleaseResources` | `ModifyActor.cs` |
| 同 | `Spawn` の `ResolvePosition`、`ResolveRotation`、`ResolveScale`、`ResolveParameters` | `Spawn.cs` |
| 同 | `PlayBgm` の `Play`、`PlayOrModifyTrack` | `PlayBgm.cs` |
| 同 | `BeginIf` の `EvaluateExpression`、`FindTruthyElse` などの分岐判定 | `BeginIf.cs` |
| 同 | `AddChoice` の `CreateChoice`、`CreateDirectiveCallback`、`CreateNestedCallback` | `AddChoice.cs` |
| 同 | `Goto` の `TryGetScriptPathAndLabel`、`NavigatePlayedScript`、`NavigateOtherScript` | `Goto.cs` |
| サービスインターフェースの差し替え | `IActorManager`、`IAudioManager`、`IScriptPlayer`、`IUIManager`、`ISpawnManager` など、`Engine.GetServiceOrErr<T>()` で取得されるサービス | 多数 |
| 同 | `IChoiceHandlerManager`、`ICustomVariableManager`、`IStateManager`、`IUnlockableManager` | `AddChoice.cs`、`SetCustomVariable.cs` など |
| 設定による動作制御 | `ActorManagerConfiguration.DefaultDuration` / `DefaultEasing` | `ShowActors.cs`、`HideActors.cs` |
| 同 | `CharactersConfiguration.AutoArrangeOnAdd`、`AutoShowOnModify` | `ModifyCharacter.cs` |
| 同 | `AudioManager.Configuration.PlaySfxWhileSkipping`、`DefaultFadeDuration` | `PlaySfx.cs`、`StopBgm.cs` |
| 同 | `ScriptsConfiguration.StartGameScript`、`AutoAddScripts`、`WatchScripts` | `Runtime/Script/Manager/ScriptsConfiguration.cs`（深掘り回答より） |
| インターフェース実装による拡張 | `IParameterized`（スパウンされたオブジェクトがパラメータを受け取る）、`IAwaitable`（非同期初期化完了を待機する） | `Spawn.cs` |
| 同 | `IReceiver`（リップシンク制御を受け付けるアクター側の仕組み） | `LipSync.cs` |
| ジェネリック制約 | `ModifyActor<TActor, TState, TMeta, TConfig, TManager>` の型パラメータを指定してカスタムアクターをサポート | `ModifyActor.cs` |
| カスタムコマンド作成 | `Command` 基底クラスの継承と`virtual`メンバーのオーバーライド | 全コマンドクラス（「extension_points」フィールドに詳細） |

## 制約・注意点

### ハードコードされた挙動・注意点
- **非推奨コマンド**: `@animate` は非推奨で、次期リリースで削除予定。`@async` を使用すべき（`AnimateActor.cs` の内部警告）。
- **アクターIDの解決順序**: `HideActors` や `ShowActors` では、同一IDのアクターが複数のマネージャーに存在する場合、最初に一致したマネージャーのみを対象とする（`HideActors.cs`、`ShowActors.cs`）。
- **デフォルト値のフォールバック**:
  - `ModifyBackground` の `id` 未指定時は `BackgroundsConfiguration.MainActorId` が自動適用（`ModifyBackground.cs`）。
  - `HidePrinter` の `Duration` 未設定時はプリンターメタデータの `ChangeVisibilityDuration` を使用（`HidePrinter.cs`）。
  - `StopBgm` の `FadeOutDuration` 未設定時は `AudioManager.Configuration.DefaultFadeDuration` を参照（`StopBgm.cs`）。
- **状態依存の注意**:
  - `ModifyActor` は `stateful: true` であり、セーブデータに状態が保存される。`AnimateActor` は `stateful: false` だが、並列実行時（`wait` false）に状態が予期せぬ変化をする可能性がある（`AnimateActor.cs` の notes）。
  - `TransitionScene` も `stateful: true`。ネストブロック内で外部シーン遷移コマンドを実行すると未定義の動作を引き起こす可能性がある（`TransitionScene.cs` の notes）。
- **入力制御**: `InputCustomVariable` の `SkipPlayerStop` パラメータでUI表示中にスクリプト再生を一時停止するかを制御。`RequireChoice` では条件付き実行(`if:...`)は非サポート（代わりに `AddChoice` を使用）（`InputCustomVariable.cs`、`RequireChoice.cs`）。
- **リソース管理**: `ListPool` と `Async.Rent` を多用してメモリ割り当てを抑制しているが、使い終わった後の返却漏れがあるとパフォーマンスに影響する（`HideActors.cs`、`ShowActors.cs`、`SetCustomVariable.cs` など）。
- **設定の優先順位**: `Goto` コマンドのリセット動作は、設定とパラメータの優先順位で決定される（`Goto.cs`）。
- **並列トラックの制限**: `Sync` コマンドの `DisposeTrack` と `JoinTrack` は `protected` かつ `virtual` ではないため、直接のオーバーライドは不可。継承クラスを作成して拡張する必要がある（`Sync.cs`）。

### 実戦で確認された罠
- **ボイスダッキング**: 標準では実装されていない。ボイス再生時にBGM音量を自動調整する機能はソースコード上に存在しない（深掘り回答 20260719_1524 より）。
- **Addressables / Bundle Parity**: エディタ再生時に `EditorResourceProvider` から `Addressables` 経由に切り替える設定値やフラグはなく、エディタでバンドル動作を確認する公式の方法は提供されていない。プレイヤービルドが必要（深掘り回答 20260720_1013 より）。
- **リソース登録画面の型制約の動的更新**: `Implementation` 変更後に `ResourcesTypeConstraint` が自動更新されるロジックは提供コードに存在しない。型制約が変わらない場合の原因として、`HasResources` の更新タイミング問題や `MetadataEditor.Draw` の再実行トリガー漏れが考えられる（深掘り回答 20260719_2206 より）。
- **@backコマンドのアピアランス解決**: `@back TestBackground` と記述した場合、Actor ID は `BackgroundsConfiguration.MainActorId`（デフォルト MainBackground）に解決される。アピアランスが見つからない場合に出力されるエラーログの具体的なメッセージは提供ソース範囲からは特定できなかった（深掘り回答 20260720_0853 より）。

## 情報不足の領域

以下の点は、提供された分析資料からは十分な根拠が得られなかったため、追加の分析が必要です。

- **コマンドのパース・バインディングの詳細**: Naniscriptテキストからコマンドインスタンスを生成する際の、パースアルゴリズム、パラメータバインディングの内部ロジック、属性（`Alias`、`NamedParameterAlias`、`ParameterDefaultValue` など）の読み取り・適用の正確なタイミング。
- **カスタムコマンドの登録方法**: `Command` 基底クラスを継承したカスタムコマンドクラスをエンジンに認識させるための具体的な手順（アセンブリ登録、属性、設定など）。
- **全コマンドの網羅性**: 提供された分析資料に含まれていないコマンドクラス（例：`@printer`、`@sfx` の詳細な派生クラス、`@comment`、`@stop` のバリエーションなど）の定義や挙動。
- **エラーハンドリングの詳細**: `Warn` や `Err` ログ出力の具体的な実装、例外がスローされるケースとその影響（`ModifyActor` の「missing appearances on」ワーニングの具体的なログメッセージなど）。
- **プリプロセッサディレクティブ**: `TIMELINE_AVAILABLE` 以外のプリプロセッサ定義（例：`ADDRESSABLES_AVAILABLE`）の存在と、それによる挙動の変化。
- **エディタ上の設定画面との対応**: 各設定項目（`StartGameScript`、`MainActorId`、`DefaultDuration` など）が、どのエディタウィンドウのどのUI要素に対応するかの詳細なマッピング。
- **コマンド実行のトランザクション性**: 複数のコマンドが連鎖する場合のアトミック性やロールバック時の挙動（特に stateful なコマンド）。
- **`ModifyActor`の`*` ID指定**: 全可視アクターへの一括変更の仕組みの詳細な内部実装。
- **`PrintText`の多くの仮想メソッド**: `ShouldResetText`、`BuildAutoVoicePath`、`ShouldWaitForInput` など多くの仮想メソッドの具体的なデフォルト実装の内容。
