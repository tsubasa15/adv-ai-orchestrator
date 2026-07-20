# シナリオ再生とスクリプト

## 概要

この領域は、NaniScript（.naniファイル）のソーステキストを解析・コンパイルして実行時データモデル（Script, Command）を生成し、ScriptPlayer がトラック上でコマンドを順次実行するまでの一連の処理を担当する。コンパイル処理は Compiler 静的ファサードを入口とし、IScriptCompiler 実装によってスクリプト全体のパースが行われ、各ラインは専用の LineCompiler によってコマンドオブジェクトに変換される。再生制御は ScriptPlayer がトラック管理と入力ハンドリングを担い、ScriptTrack が個別の実行ルーチンと状態保存・復元を実装する。拡張ポイントとしてコンパイラ実装の差し替えや実行前後タスクの追加が用意されており、エンジン上に自作基盤を構築する際の主要な改変箇所となる。

## 主要クラスと責務

| クラス | 責務 | 出典 |
|--------|------|------|
| `Compiler` | NaniScript のコンパイル・パース・フォーマット・ローカライズ設定を一元管理する静的ファサード。ScriptsConfiguration から全パーサー・コンパイラを初期化する。 | `Runtime/Script/Compilation/Compiler.cs` |
| `IScriptCompiler` | ソースシナリオテキストを Script および Command に変換するインターフェース。実装の差し替えポイントとなる。 | `Runtime/Script/Compilation/Compilers/IScriptCompiler.cs` |
| `ScriptCompiler` | IScriptCompiler の具象実装。ScriptParser および各種 LineCompiler/CommandCompiler を内蔵し、スクリプトファイルの構文解析とコンパイルを統括する。 | `Runtime/Script/Compilation/Compilers/ScriptCompiler.cs` |
| `CommandCompiler` | 構文木上のコマンドノードを実行時 Command オブジェクトにコンパイルし、パラメータマッピングと検証を行う。 | `Runtime/Script/Compilation/Compilers/CommandCompiler.cs` |
| `GenericLineCompiler` | 汎用セリフ行の構文をコマンドリスト（PrintText など）にコンパイルする。行内のインラインコマンド処理も担当。 | `Runtime/Script/Compilation/Compilers/GenericLineCompiler.cs` |
| `ScriptLineCompiler<TResult, TSyntax>` | スクリプト行を ScriptLine インスタンスにコンパイルする抽象基底クラス。派生クラスで Compile メソッドを実装する。 | `Runtime/Script/Compilation/Compilers/ScriptLineCompiler.cs` |
| `MixedValueCompiler` | MixedValue 構文ツリーを RawValue にコンパイルする。ITextIdentifier 経由でテキスト識別を委譲。 | `Runtime/Script/Compilation/Compilers/MixedValueCompiler.cs` |
| `ScriptPlayer` | スクリプト再生の管理、トラック制御、状態保存/復元、入力ハンドリングを担当。IScriptPlayer の具象実装。 | `Runtime/Script/Playback/ScriptPlayer.cs` |
| `ScriptTrack` | スクリプト再生のステート管理、コマンド実行ルーチン、セーブ/ロード、スキップ/オートプレイ制御を実装する IScriptTrack の具象実装。 | `Runtime/Script/Playback/ScriptTrack.cs` |
| `ScriptManager` | スクリプトの読み込み・管理、トランジエントスクリプトの操作、エンドポイントの解決・シリアライズを担当。 | `Runtime/Script/Manager/ScriptManager.cs` |
| `ScriptsConfiguration` | シナリオスクリプトのリソース読み込み、コンパイル、エディタ動作、ホットリロードなどの設定を管理するプロジェクト設定クラス。 | `Runtime/Script/Manager/ScriptsConfiguration.cs` |
| `CompileErrorLogger` | ICollection<CompileError> を実装し、Add 呼び出し時に即座に Engine.Err でエラーをログ出力するダミーコレクション。オブジェクトプーリング対応。 | `Runtime/Script/Compilation/Compilers/CompileErrorLogger.cs` |
| `CompileOptions` | コンパイル時の設定とエラー収集用バッファを管理する readonly struct。 | `Runtime/Script/Compilation/Compilers/CompileOptions.cs` |
| `Script` | コンパイル済みシナリオスクリプトファイルのデータモデル。ScriptableObject を継承しUnityアセットとして保存される。 | `Runtime/Script/Compilation/Models/Script.cs` |
| `ScriptTextMap` | テキスト識別子とテキスト文字列のマッピングを保持するデータモデル。 | `Runtime/Script/Compilation/Models/ScriptTextMap.cs` |
| `PlaybackSpot` | スクリプト内の再生可能要素の位置（ファイルパス、行インデックス、インラインインデックス）を表現する値型。 | `Runtime/Script/Playback/PlaybackSpot.cs` |
| `PlaybackOptions` | スクリプトトラックの再生動作に関する設定オプションを格納する構造体。 | `Runtime/Script/Playback/PlaybackOptions.cs` |
| `ScriptPlaylist` | スクリプトから抽出されたコマンドのリストを管理し、リソースのプリロード/解放、ネスト構造を考慮した再生インデックスの移動を処理。 | `Runtime/Script/Playback/ScriptPlaylist.cs` |
| `ScriptReloader` | スクリプトのホットリロード機能を実装。再生中のスクリプト変更を検知して状態の巻き戻しまたは再開を処理。 | `Runtime/Script/Playback/ScriptReloader.cs` |
| `PlayedScriptRegister` | スクリプトコマンドの再生済みインデックスを IntRange で圧縮管理・追跡。 | `Runtime/Script/Playback/PlayedScriptRegister.cs` |

## 仕組みの流れ

1. **スクリプトの読み込みと管理**  
   `ScriptManager` が `ScriptsConfiguration` の設定に基づき `IResourceLoader<Script>` を初期化し、`.nani` ファイルをリソースとしてロードする。  
   （出典: `Runtime/Script/Manager/ScriptManager.cs` - `InitializeService`、`Loader` プロパティ）

2. **コンパイル（ソーステキスト → Scriptアセット）**  
   `Compiler` 静的ファサードが `ScriptsConfiguration.ScriptCompiler` の文字列名からリフレクションで `IScriptCompiler` のインスタンスを生成する。  
   `ScriptCompiler` は `ScriptParser` で構文解析を行い、各行を `CommentLineCompiler`、`LabelLineCompiler`、`CommandLineCompiler`、`GenericLineCompiler` に振り分けて `ScriptLine` 派生オブジェクトにコンパイルする。  
   `CommandCompiler` はリフレクションでコマンドの `ICommandParameter` フィールドを検出し、`MixedValueCompiler` で値を評価・マッピングする。  
   （出典: `Runtime/Script/Compilation/Compiler.cs` - 静的コンストラクタ、`CreateScriptCompiler`;  
    `Runtime/Script/Compilation/Compilers/ScriptCompiler.cs` - `CompileScript`;  
    `Runtime/Script/Compilation/Compilers/CommandCompiler.cs` - 反射処理）

3. **Scriptアセットの生成**  
   コンパイル結果は `Script.Create` ファクトリメソッドで `ScriptableObject` として生成され、`ScriptTextMap` も同時に構築される。  
   （出典: `Runtime/Script/Compilation/Models/Script.cs` - `Create` メソッド;  
    `Runtime/Script/Compilation/Compilers/ScriptCompiler.cs` - `CreateTextMap`）

4. **再生開始とトラック管理**  
   `ScriptPlayer` が `ScriptsConfiguration.StartGameScript` の値（未指定時は最初の利用可能スクリプト）に基づき再生スクリプトを決定する。  
   `AddTrack` で `ScriptTrack` を生成し、`MainTrack` は常に存在し削除不可。追加トラックは `@async` コマンド等で使われる。  
   （出典: `Runtime/Script/Manager/ScriptsConfiguration.cs` - `StartGameScript` ツールチップ;  
    `Runtime/Script/Playback/ScriptPlayer.cs` - `AddTrack`、`MainTrackId`）

5. **コマンド実行ルーチン**  
   `ScriptTrack.PlayRoutine` が `ScriptPlaylist` からコマンドを逐次取得し、`PlaybackSpot` で位置を管理しながら実行する。  
   実行前後には `PreExeTasks` / `PostExeTasks` が呼ばれ、`EventHooks` 経由で `OnExecute` / `OnExecuted` イベントが発火する。  
   非同期コマンドは `RegisterCompletion` / `Complete` で完了を管理し、Gosub/Return の戻り位置スタックも扱う。  
   （出典: `Runtime/Script/Playback/ScriptTrack.cs` - `PlayRoutine`、`EventHooks`;  
    `Runtime/Script/Playback/IScriptTrack.cs` - `RegisterCompletion`、`Complete`）

6. **エラー収集とログ出力**  
   コンパイル中に発生したエラーは `CompileErrorHandler` が収集し、`CompileErrorLogger` を通じて即時ログ出力される。  
   `CompileOptions` の `Errors` フィールドに外部からコレクションを注入することで任意のエラー収集バッファを使用可能。  
   （出典: `Runtime/Script/Compilation/Compilers/CompileErrorHandler.cs` - `HandleError`;  
    `Runtime/Script/Compilation/Compilers/CompileErrorLogger.cs` - `Add`;  
    `Runtime/Script/Compilation/Compilers/CompileOptions.cs` - `Errors` フィールド）

7. **状態保存と復元**  
   `ScriptPlayer` は `SettingsStateMap` / `GlobalStateMap` / `GameStateMap` の3層に対応した状態保存を行い、`PlayedScriptRegister` が再生済みインデックスを圧縮管理する。  
   `TransientScriptProvider` は実行時に動的に追加されたトランジエントスクリプトのシリアライズを担当する。  
   （出典: `Runtime/Script/Playback/ScriptPlayer.cs` - `SaveServiceState`、`LoadServiceState`;  
    `Runtime/Script/Playback/PlayedScriptRegister.cs`;  
    `Runtime/Script/Manager/TransientScriptProvider.cs` - `Serialize`、`Deserialize`）

## 拡張ポイント

自作基盤から差し替え・拡張できる箇所を以下に示す。

### コンパイル系

| 拡張ポイント | 詳細 | 出典 |
|-------------|------|------|
| `IScriptCompiler` インターフェース実装 | `ScriptsConfiguration.ScriptCompiler` フィールドに AssemblyQualifiedName を指定することで、任意の `IScriptCompiler` 実装に差し替え可能。 | `Runtime/Script/Manager/ScriptsConfiguration.cs`、`Runtime/Script/Compilation/Compilers/IScriptCompiler.cs` |
| `Compiler.CreateScriptCompiler` 内のリフレクション | 文字列型名から `Activator.CreateInstance` でインスタンス化するため、独自コンパイラを差し込む場合は型解決失敗に注意。 | `Runtime/Script/Compilation/Compiler.cs` |
| `ScriptCompiler` の virtual メソッド/プロパティ | `CompileScript`, `CompileCommand`, `CompileLine` など各コンパイルメソッドが virtual。また各 LineCompiler/CommandCompiler も virtual プロパティで差し替え可能。 | `Runtime/Script/Compilation/Compilers/ScriptCompiler.cs` |
| `CommandCompiler` の virtual メソッド群 | `TryGetCommandType`, `TryCreateCommand`, `AssignParameters`, `AssignField`, `TryFindSyntaxFor`, `TryCreateParameter` など、パラメータマッピングの各工程をオーバーライド可能。 | `Runtime/Script/Compilation/Compilers/CommandCompiler.cs` |
| `GenericLineCompiler` の virtual メソッド | `ResetState`, `AddAppearanceChange`, `AddContent`, `AddCommand`, `Parameterize`, `AddGenericText` など、セリフ行のコンパイル処理を細かく拡張可能。 | `Runtime/Script/Compilation/Compilers/GenericLineCompiler.cs` |
| `ScriptsConfiguration.CompilerLocalization` | `CompilerLocalization` アセットを差し替えることで、シンボル・プレフィックス・コマンド/関数/定数のロケール固有エイリアスを定義可能。 | `Runtime/Script/Compilation/Localization/CompilerLocalization.cs` |
| `CompileLine<TSyntax>` デリゲート | 行コンパイル処理のシグネチャ定義。差し替え可能なデリゲートとして公開されている。 | `Runtime/Script/Compilation/Compilers/CompileLine.cs` |

### 再生系

| 拡張ポイント | 詳細 | 出典 |
|-------------|------|------|
| `IScriptPlayer` / `IScriptTrack` インターフェース実装 | DIコンテナ経由で独自のプレイヤーやトラック実装に差し替え可能。 | `Runtime/Script/Playback/IScriptPlayer.cs`、`Runtime/Script/Playback/IScriptTrack.cs` |
| `ScriptPlayer.PreExeTasks` / `PostExeTasks` | 実行前タスク/実行後タスクを `AddPreExecutionTask` / `AddPostExecutionTask` で登録可能。コマンド実行の前後に任意の処理を挿入できる。 | `Runtime/Script/Playback/ScriptPlayer.cs` |
| `ScriptPlayer` のイベント群 | `OnPlay`, `OnStop`, `OnExecute`, `OnExecuted`, `OnAwaitInput`, `OnAutoPlay`, `OnSkip` を購読可能。 | `Runtime/Script/Playback/ScriptPlayer.cs` |
| `ScriptTrack` の virtual メソッド群 | `Play`, `Resume`, `Stop`, `Rewind`, `SetAutoPlay`, `SetSkip`, `PlayRoutine`, `SelectNextCommand`, `HandleScriptFinished` など、再生ルーチンの各段階をオーバーライド可能。 | `Runtime/Script/Playback/ScriptTrack.cs` |
| `ScriptPlaylist.ReleaseResources` | virtual メソッド。リソース解放処理をカスタマイズ可能。 | `Runtime/Script/Playback/ScriptPlaylist.cs` |
| `ScriptReloader` の virtual メソッド | `Reload`, `HandlePlay`, `HandleExecute` をオーバーライド可能。ホットリロード挙動を拡張できる。 | `Runtime/Script/Playback/ScriptReloader.cs` |
| `PlaybackOptions` | `CompleteOnContinue`, `DisableSkip`, `DisableAutoPlay`, `DisableAwaitInput`, `LoopAt`, `Dispose` 等を指定可能。 | `Runtime/Script/Playback/PlaybackOptions.cs` |

### リソース管理系

| 拡張ポイント | 詳細 | 出典 |
|-------------|------|------|
| `IScriptLoader` インターフェース | `IEngineService` を継承し、プリロード/読み込み/アンロード処理を実装可能。 | `Runtime/Script/Loader/IScriptLoader.cs` |
| `ScriptsConfiguration.Loader` / `ExternalLoader` | `ResourceLoaderConfiguration` によりリソースローダーのプロバイダーとパスプレフィックスを設定可能。 | `Runtime/Script/Manager/ScriptsConfiguration.cs` |
| `ScriptManager` の virtual プロパティ/メソッド | `Configuration`, `ScriptLoader`, `Providers`, `AvailableScriptPaths`, `Resolver`, `Serializer`, `Transients` など、スクリプト管理の各コンポーネントを派生クラスで差し替え可能。 | `Runtime/Script/Manager/ScriptManager.cs` |
| `TransientScriptProvider` | `SetScriptText`, `ScriptExists`, `RemoveScript` などのメソッドにより、実行時スクリプトの動的追加・削除を制御。 | `Runtime/Script/Manager/TransientScriptProvider.cs` |
| `ICommandParameter` インターフェース | 独自パラメータ型を追加可能。`AssignRaw` メソッドを実装して値解析処理をカスタマイズする。 | `Runtime/Script/Compilation/Models/Parameter/ICommandParameter.cs` |

## 制約・注意点

### コンパイル系

1. **CompileErrorLogger の Enumerator は常に空**  
   `CompileErrorLogger` はオブジェクトプーリングによりインスタンス生成コストを削減しているが、`GetEnumerator` の実装は初期化後に更新されないため、コレクションとしての列挙は正しく動作しない。エラー収集目的で使用する場合は、`CompileErrorHandler` を使うか、`CompileOptions` に外部コレクションを注入すること。  
   （出典: `Runtime/Script/Compilation/Compilers/CompileErrorLogger.cs`）

2. **ScriptPlayer.Play と PlayScript.DoPlayScript の async void**  
   `PlayScript.DoPlayScript` は `async void` で `Forget()` を使用しているため、例外がキャッチされない場合がある。エラーハンドリングには注意が必要。  
   （出典: `Runtime/Script/Playback/PlayScript.cs` - `DoPlayScript`）

3. **PlaybackSpot の Z 座標が固定0でハードコード**  
   `CommandLineCompiler` の `PlaybackSpot` 生成時に Z 座標が固定で 0 に設定されている。サードパーティで Z 座標を変更する拡張が必要な場合、`CommandCompiler` プロパティを差し替える必要がある。  
   （出典: `Runtime/Script/Compilation/Compilers/CommandLineCompiler.cs`）

4. **GenericLineCompiler の行末/行内コマンド警告**  
   `GenericLineCompiler` では行末の `[.]` コマンドや行内の `[>]` コマンドに対して `Engine.Warn` で警告を出力するロジックが含まれている。これらの警告を抑制したい場合は、`AddLastWaitInput` や `AddCommand` のオーバーライドで対応する。  
   （出典: `Runtime/Script/Compilation/Compilers/GenericLineCompiler.cs`）

5. **CommandCompiler のリフレクション依存**  
   `CommandCompiler` はリフレクションを使用して `Command` クラスのフィールドから `ICommandParameter` を実装したものを抽出する。コマンド定義を動的に追加・変更する場合は、コンパイル時のメタデータ更新が必要。  
   （出典: `Runtime/Script/Compilation/Compilers/CommandCompiler.cs`、`Runtime/Script/Compilation/Models/Parameter/CommandParameter.cs` - `ExtractFields`）

6. **ScriptFormatter はスレッドセーフでない**  
   `ScriptFormatter` はインスタンスフィールドの `StringBuilder` と `List` を再利用する設計であるため、複数スレッドから同時に使用してはならない。  
   （出典: `Runtime/Script/Compilation/ScriptFormatter.cs`）

### 再生系

7. **MainTrack の削除禁止**  
   `ScriptPlayer` において、MainTrack は `AddTrack` 時に固定された ID（`MainTrackId`）で管理され、`RemoveTrack` による削除が禁止されている。サブトラックのみ動的な追加・削除が可能。  
   （出典: `Runtime/Script/Playback/ScriptPlayer.cs`）

8. **ScriptPlayer の状態保存は3層構造**  
   設定（`SettingsStateMap`）、グローバル（`GlobalStateMap`）、ゲーム（`GameStateMap`）の3層で状態保存が行われる。`PlayedScriptRegister` の `OverwriteFrom` はシャローコピーであるため、参照の共有に注意。  
   （出典: `Runtime/Script/Playback/ScriptPlayer.cs`、`Runtime/Script/Playback/PlayedScriptRegister.cs`）

9. **TransientScriptProvider の LoadObject は初回アクセス時に即時コンパイル**  
   `TransientScriptProvider.LoadObject` は初回アクセス時に `Compiler.CompileScript` を呼び出して即時コンパイルを行う。大量のトランジエントスクリプトがある場合、初回負荷に注意。  
   （出典: `Runtime/Script/Manager/TransientScriptProvider.cs`）

10. **ScriptTextIdentifier は並列実行非対応**  
    `ScriptTextIdentifier` の `Identify` / `UnIdentify` メソッドは、同一インスタンスでの並列実行を想定していない。内部状態（`existingIds`, `modifications` 等）を使用して処理を追跡するため、複数スレッドからの同時呼び出しは避けること。  
    （出典: `Runtime/Script/ScriptTextIdentifier.cs`）

11. **PlaybackSpot.LineNumber のオーバーフロー可能性**  
    `PlaybackSpot.LineNumber` は `lineIndex + 1` で算出されるため、`lineIndex` が `int.MaxValue` の場合にオーバーフローする可能性がある。通常の運用では問題ないが、極端に長いスクリプトでは注意。  
    （出典: `Runtime/Script/Playback/PlaybackSpot.cs`）

### 設定系

12. **ScriptsConfiguration.StartGameScript 未指定時の動作**  
    ツールチップの記述によると、未指定の場合は「最初に利用可能なスクリプト」が自動選択されるが、その具体的な選択アルゴリズムはソースコードからは確認できない。  
    （出典: `Runtime/Script/Manager/ScriptsConfiguration.cs` - `StartGameScript` ツールチップ）

13. **ScriptCompiler 変更時のアセット再import必要**  
    `ScriptsConfiguration.ScriptCompiler` の値を変更した後は、全ての `.nani` スクリプトアセットの再importが必要となる。  
    （出典: `Runtime/Script/Manager/ScriptsConfiguration.cs` - `ScriptCompiler` ツールチップ）

14. **DebugInfoGUI への依存**  
    `ScriptPlayer` は `DebugInfoGUI` に依存してデバッグ情報を表示しているが、このクラスの詳細は提供されたソース範囲外である。  
    （出典: `Runtime/Script/Playback/ScriptPlayer.cs` - 依存関係）

## 情報不足の領域

以下は、提供された分析資料では十分な根拠が得られなかった項目である。実際の実装を確認するには、該当ファイルの追加分析が必要。

### コンパイル系

- **`Compiler` 静的コンストラクタ内の詳細な初期化順序**  
  静的コンストラクタで `ScriptsConfiguration` から全パーサー・コンパイラ・フォーマッターを初期化すると記載されているが、具体的な初期化手順や依存解決の順序が不明。  
  （出典: `Runtime/Script/Compilation/Compiler.cs` - 静的コンストラクタ）

- **`CompileErrorLogger` のオブジェクトプーリング詳細**  
  プール管理の実装（`Stack<CompileErrorLogger>` を使用）が確認できるが、プールサイズの上限やリセット条件は記述なし。  
  （出典: `Runtime/Script/Compilation/Compilers/CompileErrorLogger.cs`）

- **`Command.INestedHost` とネスト構造の詳細**  
  `ScriptPlaylist` が `Command.IPreloadable` と `Command.INestedHost` を扱うとあるが、ネストのホストがどのように決定され、`GetNextPlaybackIndex` がどのようなロジックで次のインデックスを返すかは、提供資料からは不明。  
  （出典: `Runtime/Script/Playback/ScriptPlaylist.cs`）

### 再生系

- **`PlaybackSpot` のシリアライズ詳細**  
  `[SerializeField]` 属性がフィールドに付与されているが、Unity のシリアライズシステム（SerializeField は private フィールドに付ける）との整合性が不明。実際のシリアライズ動作はコード外の設定に依存する可能性がある。  
  （出典: `Runtime/Script/Playback/PlaybackSpot.cs`）

- **`ScriptPlayer` の入力ハンドルバインドと解除タイミング**  
  `InitializeService` で入力ハンドルをバインドし、`DestroyService` で解除するとあるが、具体的な入力ハンドルの種類や、バインド解除の完全性（例えば `HandleEngineDestroyed` 内での明示的な解除記述がない）が不明。  
  （出典: `Runtime/Script/Playback/ScriptPlayer.cs`; `Runtime/Script/Playback/PlaybackEvents.cs`）

- **`ScriptReloader` のハッシュ比較と状態巻き戻しの具体的な手順**  
  再生中のスクリプト行ハッシュを保持し、変更箇所を検知して `IStateManager.Rollback` で状態を巻き戻すとあるが、ハッシュの生成方法やロールバック対象の特定ロジックは提供資料からは読み取れない。  
  （出典: `Runtime/Script/Playback/ScriptReloader.cs`）

- **`ScriptTrack.FastForwardRoutine` の実装詳細**  
  強制スキップモードでコマンドを高速実行し、指定ラインに到達するまでループするとあるが、高速実行の具体的な速度やスキップ条件、エラー時の動作は不明。  
  （出典: `Runtime/Script/Playback/ScriptTrack.cs`）

### 設定・管理系

- **`ScriptsConfiguration.StartGameScript` 未指定時の「最初に利用可能なスクリプト」選択アルゴリズム**  
  ツールチップで言及されているが、ソースコード内に具体的な実装（例えばスクリプトのソート順やフィルタ条件）は見つからなかった。  
  （出典: `Runtime/Script/Manager/ScriptsConfiguration.cs` - `StartGameScript` ツールチップ）

- **`ScriptsConfiguration.AutoAddScripts` および `WatchScripts` の詳細な動作**  
  自動追加やファイル監視のトリガー条件、リソースへの反映タイミング、重複処理などが不明。  
  （出典: `Runtime/Script/Manager/ScriptsConfiguration.cs` - `AutoAddScripts`, `WatchScripts` ツールチップ）

- **`ScriptManager` の `ExternalScriptLoader` 使用条件**  
  `ScriptsConfiguration.EnableCommunityModding` が有効な場合にコミュニティMOD用として使用されるとあるが、具体的な MOD スクリプトの読み込みパスやセキュリティチェックは本資料範囲外。  
  （出典: `Runtime/Script/Manager/IScriptManager.cs`; `Runtime/Script/Manager/ScriptManager.cs`）

- **`Compiler.Localization` の動的設定方法**  
  `Commands/Functions/Constants` のローカライズ辞書を `ScriptsConfiguration` から動的設定するとあるが、Runtime での変更が反映されるタイミングや、カスタムロケールの追加手順が不明。  
  （出典: `Runtime/Script/Compilation/Compiler.cs`）

- **`ScriptAssets` の `EnsureCached` におけるキャッシュ自動クリア条件**  
  `Assets.OnModified` イベント購読によりキャッシュを自動クリアするとあるが、どのような変更イベントがトリガーになるか、キャッシュの有効期間は指定されていない。  
  （出典: `Runtime/Script/ScriptAssets.cs`）

- **`PlayScript` の `{arg}` プレースホルダー注入機能の詳細**  
  引数注入機能の実装（置換ロジック、引数の型、デフォルト値の扱い）については、提供資料からは具体的な方法が読み取れない。  
  （出典: `Runtime/Script/Playback/PlayScript.cs`）

### その他

- **`ScriptLoader.cs` の内容が空**  
  提供された `Runtime/Script/Loader/ScriptLoader.cs` の YAML にはシンボル情報が含まれておらず、`ScriptLoader` クラスの実装詳細は不明。  
  （出典: `Runtime/Script/Loader/ScriptLoader.cs.yaml`）

- **`Command.cs` の内容が空**  
  提供された `Runtime/Script/Compilation/Models/Command.cs` の YAML にはシンボル情報が含まれておらず、`Command` 基底クラスの実装詳細（プロパティ、メソッド）は不明。  
  （出典: `Runtime/Script/Compilation/Models/Command.cs.yaml`）

- **`ExpressionEvaluator` と `ParseUtils` の実装詳細**  
  `CommandParameter<TValue>` が依存する `ExpressionEvaluator` や `ParseUtils` の具体的な実装は本資料範囲外。動的値評価や各パース処理の詳細を拡張する場合は、別途ソース解析が必要。  
  （出典: `Runtime/Script/Compilation/Models/Parameter/CommandParameter.cs`）

- **`CryptoUtils` のハッシュ生成アルゴリズム**  
  `ScriptLineCompiler` や `ScriptTrackExtensions` で `CryptoUtils` を使用してハッシュ生成を行っているが、具体的なアルゴリズム（SHA256 等）は提供資料からは不明。  
  （出典: `Runtime/Script/Compilation/Compilers/ScriptLineCompiler.cs`; `Runtime/Script/Playback/ScriptTrackExtensions.cs`）
