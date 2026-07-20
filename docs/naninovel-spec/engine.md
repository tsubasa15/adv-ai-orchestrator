# エンジン初期化とサービス

## 概要

この領域は、Naninovelエンジンの起動から全サービスの初期化、そして破棄までのライフサイクル全体を統括する。`Engine`クラスは静的アクセスポイントとして、初期化フックの登録、サービス管理、オブジェクト生成、設定・ログ出力を提供する。初期化フローは`RuntimeInitializer`が`InitializeAtRuntimeAttribute`に基づくトポロジカルソートでサービス順序を制御し、非同期処理（`Awaitable` / `AsyncSource`）で状態遷移を管理する。外部からは`EngineParams`を介した依存性注入（DI）により、`IEngineBehaviour`・`ITime`・`IConfigurationProvider`・`IEngineService`を差し替え可能で、自作基盤との統合を容易にする。ライフサイクルイベント（`OnInitializationStarted`・`OnInitializationFinished`・`OnDestroyed`）は`EngineEvents`コンポーネントを介してUnityイベントにもルーティングされる。

## 主要クラスと責務

| クラス | 責務 | 出典 |
|--------|------|------|
| `Engine` | エンジンコアAPIへの中央アクセスポイント。初期化、サービス管理、オブジェクト生成、設定、ログ出力、ライフサイクル統括 | `Runtime/Engine/Engine.cs` |
| `EngineEvents` | エンジンAPIをUnityEventにルーティングし、ライフサイクルイベントを外部公開するUnityコンポーネント | `Runtime/Engine/EngineEvents.cs` |
| `EngineParams` | エンジン初期化に必要な設定・サービス参照を格納するパラメータクラス。初期化順序はServicesプロパティのリスト順序に依存 | `Runtime/Engine/EngineParams.cs` |
| `EngineTypes` | 設定・コマンド・アクター・リソースプロバイダなどの型をシリアライズ・キャッシュ・解決するコンテナ | `Runtime/Engine/EngineTypes.cs` |
| `EngineVersion` | エンジンのバージョン情報とビルド番号を保持するデータコンテナ | `Runtime/Engine/EngineVersion.cs` |
| `IEngineBehaviour` | UnityのMonoBehaviourを抽象化したプロキシ責務を定義するインターフェース（Update, LateUpdate, OnDestroy, コルーチン制御） | `Runtime/Engine/IEngineBehaviour.cs` |
| `IEngineService` | エンジン基本サービスライフサイクル（初期化・リセット・破棄）を定義するインターフェース（ジェネリック版`IEngineService<TConfig>`も存在） | `Runtime/Engine/IEngineService.cs` |
| `IStatefulService<TState>` | 永続状態を保持し、StateMapを用いてセーブ/ロードを行うエンジンサービスのインターフェース | `Runtime/Engine/IStatefulService.cs` |
| `InitializeAtRuntimeAttribute` | IEngineService実装に付与し、RuntimeInitializerの初期化リストへの登録と初期化順序・差し替えを指定するカスタム属性 | `Runtime/Engine/InitializeAtRuntimeAttribute.cs` |
| `RuntimeInitializer` | ランタイム環境におけるエンジン初期化フローを管理・実行するMonoBehaviour。サービス初期化順序はトポロジカルソートで制御 | `Runtime/Engine/RuntimeInitializer.cs` |
| `RuntimeBehaviour` | エンジン動作のライフサイクル管理とイベント公開を実装（IEngineBehaviourの具象実装）。dontDestroyOnLoadフラグ対応 | `Runtime/Engine/RuntimeBehaviour.cs` |
| `ServiceInitializationData` | サービス初期化時のメタデータを格納する不変なデータ構造（コンストラクタ選択に注意） | `Runtime/Engine/ServiceInitializationData.cs` |
| `Engine`（再掲） | 初期化フック`AddPreInitializationTask`/`AddPostInitializationTask`、ロガー差し替え`UseLogger`、DI注入`Initialize`メソッドの`EngineParams` | `Runtime/Engine/Engine.cs` |
| `UnityLogger` | ILoggerを実装しUnityのDebugクラスへ委譲するアダプター（状態なし・virtualメソッドなし） | `Runtime/Engine/UnityLogger.cs` |
| `TypeCache` | EngineTypesのキャッシュアセットをリソースから読み込み、エディタ/ビルド環境に応じて解決。ビルド時はResources.LoadでJSON読み込み | `Runtime/Engine/TypeCache.cs` |
| `TitleScreen` | タイトル画面への遷移と関連コールバックの実行を管理。タイトルスクリプト欠落時はUI直接表示にフォールバック | `Runtime/Engine/TitleScreen.cs` |
| `ProjectStats` | プロジェクトの統計情報（スクリプト数、コマンド数、単語数）を保持・読み込みするデータコンテナ | `Runtime/Engine/ProjectStats.cs` |
| `TransientRootResolver` | エディタ環境のみで利用可能な一時データディレクトリのパス解決を行う静的ヘルパー（ランタイムで使用不可） | `Runtime/Engine/TransientRootResolver.cs` |
| `InstantiateOptions` | Engine.Instantiateのオプションパラメータを格納するDTO構造体（ロジックなし） | `Runtime/Engine/InstantiateOptions.cs` |

## 仕組みの流れ

1. **エントリーポイント**: `RuntimeInitializer`の`Awake`が`initializeOnAwake`シリアライズフィールドに基づき初期化をトリガー。`EngineEvents`の`OnEnable`が`Engine.OnInitializationProgress`を購読し、UnityEventへルーティングする（`Runtime/Engine/RuntimeInitializer.cs`、`Runtime/Engine/EngineEvents.cs`）。

2. **Engine.Initializeの呼び出し**: `RuntimeInitializer`が`Engine.Initialize(EngineParams)`を実行。この際、`IEngineBehaviour`・`ITime`・`IEngineService[]`・`IConfigurationProvider`を外部から注入可能（`Runtime/Engine/Engine.cs`の拡張ポイント）。

3. **非同期初期化**: 初期化は`Awaitable`と`AsyncSource`で非同期に状態管理される。`OnInitializationStarted`→`OnInitializationProgress`→`OnInitializationFinished`のイベントが発火（`Runtime/Engine/Engine.cs`）。

4. **サービス登録と順序**: `RuntimeInitializer`は`InitializeAtRuntimeAttribute`が付与された`IEngineService`実装を収集し、依存関係に基づくトポロジカルソートで初期化順序を決定。`ServiceInitializationData`がメタデータを提供（`Runtime/Engine/RuntimeInitializer.cs`、`Runtime/Engine/ServiceInitializationData.cs`）。

5. **サービス初期化**: 各`IEngineService`の`InitializeService`が順次実行。`IStatefulService<TState>`は`SaveServiceState`/`LoadServiceState`でセーブ/ロード対応（`Runtime/Engine/IEngineService.cs`、`Runtime/Engine/IStatefulService.cs`）。

6. **タイトル画面**: 初期化完了後、`RequestFastInitialization`が有効でなければ`TitleScreen.Enter`が呼ばれ、タイトルスクリプト再生またはUI直接表示に遷移。`IScriptPlayer.ResetService()`を事前実行（`Runtime/Engine/RuntimeInitializer.cs`、`Runtime/Engine/TitleScreen.cs`）。

7. **ライフサイクル終了**: `Engine.Destroy`または`RuntimeBehaviour.OnDestroy`により破棄。`OnDestroyed`イベント発火、`objects`リストのクリーンアップ、各サービスの`DestroyService`呼び出し（`Runtime/Engine/Engine.cs`、`Runtime/Engine/RuntimeBehaviour.cs`）。

## 拡張ポイント

| 拡張ポイント | 説明 | 出典 |
|--------------|------|------|
| **ライフサイクルイベント購読** | `Engine.OnInitializationStarted`, `OnInitializationFinished`, `OnInitializationProgress`, `OnDestroyed` | `Runtime/Engine/Engine.cs` |
| **初期化フック** | `Engine.AddPreInitializationTask`, `Engine.AddPostInitializationTask`で初期化前後にタスクを注入 | `Runtime/Engine/Engine.cs` |
| **ロガー差し替え** | `Engine.UseLogger(ILogger)`メソッドでログ出力先を差し替え | `Runtime/Engine/Engine.cs` |
| **依存性注入（DI）** | `Engine.Initialize`メソッドの`EngineParams`経由でBehaviour・Time・Services・ConfigurationProviderを外部注入 | `Runtime/Engine/Engine.cs`、`Runtime/Engine/EngineParams.cs` |
| **サービス検索** | `Engine.FindService<T>()`, `Engine.FindAllServices(Predicate)`でサービス取得。Predicateでフィルタリング可能 | `Runtime/Engine/Engine.cs` |
| **リセット制御** | `Engine.Reset`メソッドで特定のサービス種別を除外してリセット | `Runtime/Engine/Engine.cs` |
| **サービス実装差し替え** | `InitializeAtRuntimeAttribute`の`Override`プロパティで組み込みサービスを差し替え可能（インターフェース型指定時は例外） | `Runtime/Engine/InitializeAtRuntimeAttribute.cs` |
| **初期化順序制御** | `InitializeAtRuntimeAttribute.InitializationPriority`でサービスの初期化順序を制御 | `Runtime/Engine/InitializeAtRuntimeAttribute.cs` |
| **ランタイム型解決** | `EngineTypes.GetOrConstruct`で型名文字列からTypeオブジェクトへ変換・キャッシュ | `Runtime/Engine/EngineTypes.cs` |
| **エディタ型解決** | `TypeCache.EditorResolver` static delegateでエディタドメイン再読み込み時の型解決を差し替え | `Runtime/Engine/TypeCache.cs` |
| **設定注入** | `RuntimeInitializer`の`IConfigurationProvider`外部注入、`EngineConfiguration`の各種設定項目（ShowInitializationUI, EnableDevelopmentConsole, SceneIndependent等） | `Runtime/Engine/RuntimeInitializer.cs` |
| **サービスの状態永続化** | `IStatefulService<TState>.SaveServiceState` / `LoadServiceState`を実装することでセーブ/ロードに対応 | `Runtime/Engine/IStatefulService.cs` |
| **IEngineBehaviour実装** | `RuntimeBehaviour`以外のプロキシ実装でUnity機能へのアクセスを差し替え | `Runtime/Engine/IEngineBehaviour.cs` |
| **タイトル画面制御** | `ScriptsConfiguration.TitleScript`によるタイトルスクリプト指定、`Engine.GetService`経由のサービス差し替え | `Runtime/Engine/TitleScreen.cs` |
| **テスト向け拡張** | E2Eテストフレームワークでは`WithConfig<TConfig>`・`WithService<TSource, TTarget>`・`With`でサービス差し替え・タスク注入が可能 | `E2E/E2E.cs` |
| **設定オーバーライド** | テスト用`Configurator.Register`（virtual）で設定のオーバーライドを型ごとに登録 | `E2E/Configurator.cs` |

## 制約・注意点

- **Engineは静的クラス**: `Engine`は静的クラスとして実装されており、インスタンス化不可。`Engine.Initialize`の二重実行は`E2E`の`InitializeOnApplicationLoad`フラグチェックで抑止されるが、自作基盤から直接呼ぶ場合は注意（`Runtime/Engine/Engine.cs`、`E2E/E2E.cs`）。
- **初期化順序依存**: `EngineParams.Services`のリスト順が初期化順序に影響する。`RuntimeInitializer`は`InitializeAtRuntimeAttribute`の`InitializationPriority`とトポロジカルソートで制御するが、`ServiceInitializationData`のコンストラクタ選択は`First()`による危険性がある（複数コンストラクタ存在時、予期せぬコンストラクタ選択や例外の可能性）（`Runtime/Engine/EngineParams.cs`、`Runtime/Engine/ServiceInitializationData.cs`）。
- **InitializeAtRuntimeAttributeの継承制限**: `Inherited=false`のため、継承先クラスには自動付与されない。派生クラスで初期化登録が必要な場合は明示的に属性を付与する必要がある（`Runtime/Engine/InitializeAtRuntimeAttribute.cs`）。
- **Overrideにインターフェース型指定不可**: `InitializeAtRuntimeAttribute.Override`にインターフェース型を指定すると`ArgumentException`がスローされる。具象クラス型のみ指定可能（`Runtime/Engine/InitializeAtRuntimeAttribute.cs`）。
- **エディタ専用ヘルパー**: `TransientRootResolver.Resolve()`はエディタ以外のビルド環境で例外をスローする。ランタイムでの使用禁止（`Runtime/Engine/TransientRootResolver.cs`）。
- **タイトルスクリプト欠落時のフォールバック**: タイトルスクリプトが存在しない場合、`TitleScreen.Enter`はUI直接表示にフォールバックする。この動作は設定で変更不可（`Runtime/Engine/TitleScreen.cs`）。
- **IL2CPPストリップ対策**: アセンブリレベルでIL2CPPストリップ防止属性が付与されている。自作基盤でリフレクションを使用する型は同様の対策が必要（`Runtime/Engine/Engine.cs`）。
- **ResourceProviderのエディタ固定**: `ResourceProviderConfiguration.MasterProvider`はエディタ実行時に常に`EditorProvider`を返すハードコード。Addressables経由のロードに切り替え不可。プレイヤービルドが必要（深掘り回答 `20260720_1013_エディタ再生時にEditorResourceProviderではなくAddressables経由でリソースをロードさせる方法.Bundle Parityの確認方法`.md 参照）。
- **非同期処理の状態管理**: `Awaitable`と`AsyncSource`で非同期初期化が管理されるが、`EngineEvents.InitializeEngine`は`Forget()`で非ブロッキング実行。初期化完了を待機したい場合は`Engine.OnInitializationFinished`イベントを購読する（`Runtime/Engine/EngineEvents.cs`）。

## 情報不足の領域

- **サービス間の詳細な依存関係グラフ**: `RuntimeInitializer`はトポロジカルソートと記載されているが、具体的な依存関係解決ロジック（どのように依存関係を検出・グラフ構築するか）の詳細が分析資料から読み取れない。`RuntimeInitializer.cs`の内部実装のさらなる分析が必要。
- **エンジン初期化中のエラーハンドリング詳細**: `Engine.Initialize`中の例外発生時の挙動（ロールバック、部分初期化状態の後処理など）に関する記述が不足。`Engine.cs`の`AsyncSource`によるエラー伝播の詳細を調査すべき。
- **複数Engineインスタンスの可否**: `Engine`が静的クラスであるため、複数インスタンスは原則不可と考えられるが、明示的な制限やマルチシーンでの挙動に関する記述なし。
- **カスタムILogger実装の推奨パターン**: `UnityLogger`がvirtualメソッドを持たず、外部拡張は`ILogger`インターフェース経由のDI注入に依存する。具体的な実装例や注意点のドキュメントが不足。
- **RuntimeInitializerのinitializeOnAwake以外のトリガー**: `initializeOnAwake`以外に、スクリプトから明示的に初期化を呼び出す方法の詳細が不足。`RuntimeInitializer`のMonoBehaviourライフサイクルを利用しない起動方法の解析が必要。
- **パフォーマンス影響**: 初期化中のリソースロード量や、`TypeCache`による型解決のパフォーマンス特性に関するデータ不足。
- **E2Eテストフレームワークとの統合詳細**: `E2E.cs`で`WithService<TSource, TTarget>`が`IEngineService`の実装差し替えを行うが、どのように`EngineParams.Services`に注入されるかの具体的なメカニズムが分析範囲外。
