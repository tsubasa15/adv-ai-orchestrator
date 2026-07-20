# 共通基盤とユーティリティ

## 概要

この領域は、Naninovelエンジン全体で使用される非同期処理の基盤、時間管理、トゥイーンアニメーション、コレクション操作、イベントルーティング、そして各種ユーティリティを提供する。これらはエンジンの各サブシステム（アクター、オーディオ、スクリプトプレイヤーなど）から共通の部品として利用されており、キャンセル可能な非同期実行、時間スケール対応のタイマー、拡張可能なトゥイーンシステム、シリアライズ可能な辞書などの機能を実現している。ほとんどのクラスは静的ユーティリティまたはInterface/基底クラスとして設計されており、DIコンテナ（Engineのサービスロケーター）経由での差し替えや継承による動作カスタマイズが可能である。また、WebGL環境（非スレッド）に対応するため、TaskではなくNaninovel独自のAwaitable型を用いたプラットフォーム非依存の非同期モデルを採用している。

## 主要クラスと責務

| クラス | 責務 | 出典 |
|--------|------|------|
| `Async`（静的クラス） | 非同期操作とAwaitableのユーティリティ・拡張メソッドを提供する静的ヘルパー。AwaitableCompletionSourceのプール管理、NextFrame/EndOfFrameのヒープ割り当て回避、例外処理（OperationCanceledException無視、他はEngine.Errでログ）を実装。 | `Runtime/Common/Async/Async.cs` |
| `AsyncToken`（struct） | 非同期操作の実行フロー（キャンセル・完了状態）を制御する値型。キャンセルと完了の2つのCancellationTokenを内包し、状態の区別と例外スローを一元管理。`GetShared`はIDisposableを返してメモリリーク防止。 | `Runtime/Common/Async/AsyncToken.cs` |
| `AsyncSource` / `AsyncSource<T>` | 非同期タスクの完了状態を管理し、キャンセルトークンを提供。`WaitCompletion`系は`Async.NextFrame/EndOfFrame`でループ待機。`Reset`はvirtual。 | `Runtime/Common/Async/AsyncSource.cs` |
| `CancelOnDestroy` | GameObject破棄時にCancellationTokenを自動キャンセル。OnDestroyでCancel/Disposeを呼び出しリソースリーク防止。 | `Runtime/Common/Async/CancelOnDestroy.cs` |
| `Semaphore` | Unityスケジューラ上で動作する非同期セマフォ（WebGL等非スレッド環境対応）。AwaitableCompletionSourceを用い、従来のTaskベースのSemaphoreSlimを置き換え。Disposeで保留中待機をすべてキャンセル。 | `Runtime/Common/Async/Semaphore.cs` |
| `Timer` | 非同期タイマーの管理と実行（ループ/単発/時間スケール無視/キャンセル対応）。`WaitAndComplete`と`WaitAndLoop`はprotected virtualで継承による動作差し替え可能。 | `Runtime/Common/Time/Timer.cs` |
| `ITime`（interface） / `UnityTime` | 時間関連API（UnityEngine.Timeラップ）のインターフェースとデフォルト実装。DIコンテナ経由で実装差し替え可能。 | `Runtime/Common/Time/ITime.cs`, `Runtime/Common/Time/UnityTime.cs` |
| `Tween`（struct） / `ITweenValue`（interface） | トゥイーン補間共通プロパティ（EasingType, Duration, Scaleなど）を保持する値型、およびトゥイーン値の適用契約を定義するインターフェース。 | `Runtime/Common/Tween/Tween.cs`, `Runtime/Common/Tween/ITweenValue.cs` |
| `Tweener<TTweenValue>` / `ITweener<TTweenValue>`（interface） | `ITweenValue`の値を時間経過に合わせて補間し非同期アニメーションを実行。`Engine.Time.DeltaTime/UnscaledDeltaTime`に依存、`TweenAsync`はprotected virtual。 | `Runtime/Common/Tween/Tweener.cs` |
| `ColorTween`, `FloatTween`, `QuaternionTween`, `VectorTween`（struct） | 各型の補間計算を実行しコールバックで通知するトゥイーン構造体。すべて`ITweenValue`を実装し、readonly structとして不変性保証。 | `Runtime/Common/Tween/ColorTween.cs`, `FloatTween.cs`, `QuaternionTween.cs`, `VectorTween.cs` |
| `EasingFunctions`（静的クラス） | EasingTypeに基づくイージング関数を一元管理・提供。全メソッドstaticで外部状態に依存しない。 | `Runtime/Common/Tween/EasingFunctions.cs` |
| `AsyncQueue<T>` | スレッドセーフな非同期キュー。Semaphoreを用いて待機と取得をブロック。Idisposable必須。 | `Runtime/Common/Collections/AsyncQueue.cs` |
| `SerializableMap<TKey, TValue>`（abstract） | Unityシリアライズ対応辞書の抽象ベース。`GetValue/SetValue`（protected virtual）によりシリアライズ前後の値変換をカスタマイズ可能。 | `Runtime/Common/Collections/SerializableMap.cs` |
| `LiteralMap<TValue>` / `SerializableLiteralStringMap` | 大文字小文字を区別しない文字列キー辞書。StringComparer.OrdinalIgnoreCase固定。 | `Runtime/Common/Collections/LiteralMap.cs` |
| `IntRange`（struct） | 整数の範囲（開始/終了インデックス含む）を表す値型。Unityシリアライズ対応。[SerializeField]属性有。 | `Runtime/Common/Collections/IntRange.cs` |
| `UnityEvents` | エンジンの初期化・破棄イベントをUnityEvent経由で派生クラスにルーティングする基底クラス。`HandleEngineInitialized/HandleEngineDestroyed`抽象メソッド。 | `Runtime/Common/Events/UnityEvents.cs` |
| `TriggerEvents` / `RaycastEvents` | 衝突・レイキャスト・入力・ホバーの制約条件を満たした際にUnityEventを発火するコンポーネント。物理システムとInputSystemの有無で条件コンパイル切替。 | `Runtime/Common/Events/TriggerEvents.cs`, `Runtime/Common/Events/RaycastEvents.cs` |
| `DialogueEvents` | Dialogueモード切り替えイベントをUnityEventで公開。`EnterDialogue/ExitDialogue`はvirtual。 | `Runtime/Common/Events/DialogueEvents.cs` |
| `Dialogue`（静的クラス） | Naninovelをドロップイン対話システムとして使用するためのモード制御とライフサイクル管理。`OnEntered/OnExited`イベントでフック可能。 | `Runtime/Common/Dialogue.cs` |
| `AspectMonitor` | 画面アスペクト比を監視し変更時にイベント発火。内部タイマーで定期更新、浮動小数点誤差考慮。 | `Runtime/Common/AspectMonitor.cs` |
| `EditorProxy`（静的クラス） | エディタの状態（StoryEditorFocused）をランタイムと共有。キーボード入力ミュート目的。 | `Runtime/Common/EditorProxy.cs` |
| `DefaultSwitch`（enum） / `DefaultSwitchExtensions` | ブール値スイッチの「未定義」状態を表す列挙体とbool解決拡張メソッド。 | `Runtime/Common/DefaultSwitch.cs` |
| `LookAt` | 指定ターゲットへホストTransformを向かせるヘルパー。LateUpdate毎フレーム回転適用。 | `Runtime/Common/LookAt.cs` |
| 各種Utilクラス（`AddressableUtils`, `ArrayUtils`, `ColorUtils`, `ComponentUtils`, `CryptoUtils`, `DeferAwaitable`, `EventUtils`, `GraphicUtils`, `IOUtils`, `LinqUtils`, `MaskUtils`, `MathUtils`, `ObjectUtils`, `ParseUtils`, `PathUtils`, `ReflectionUtils`, `RegexUtils`, `RenderUtils`, `SpriteUtils`, `StringUtils`, `TextureUtils`, `ThreadUtils`, `TransformUtils`, `UIUtils`, `WebUtils`） | 各ドメインに特化した静的ユーティリティ。例えばIOUtilsはWebGL同期I/O対応、ParseUtilsは不変カルチャ解析、RenderUtilsはURP/ビルトインパイプラインの差異吸収など。 | 各`Runtime/Common/Utilities/*.cs` |

## 仕組みの流れ

### 非同期処理の流れ
1. 呼び出し元が`AsyncSource`（または`AsyncSource<T>`）を生成し、`AsyncToken`を取得する。
2. `AsyncToken.CancellationToken`を監視しながら非同期処理を実行。キャンセル時は`AsyncOperationCanceledException`または`AsyncOperationDestroyedException`をスロー。
3. 完了時に`AsyncSource.Complete()`を呼び出し、`Awaitable`経由で待機者に通知。
4. `CancelOnDestroy`コンポーネントがアタッチされている場合、GameObject破棄時に自動的にキャンセルされる。
5. `Semaphore`や`AsyncQueue<T>`では、同様の`AwaitableCompletionSource`と`AsyncToken`を用いて待機キュー管理を行う。

### 時間管理の流れ
- `ITime`インターフェース（デフォルト実装`UnityTime`）が`Time.deltaTime`、`unscaledDeltaTime`、`timeScale`などを提供。エンジンの各コンポーネントは`Engine.Time`を介してアクセスする。
- `Timer`は`ITime`を利用して経過時間を計算し、単発/ループの両モードで非同期待機。`WaitAndComplete`/`WaitAndLoop`（virtual）をオーバーライドすることでカスタムタイマー動作を実現。

### トゥイーンアニメーションの流れ
1. 呼び出し元が`FloatTween`等の`ITweenValue`実装構造体を作成し、`Tweener<TTweenValue>`に渡す。
2. `Tweener.TweenAsync()`（protected virtual）が経過時間を管理し、`Engine.Time.DeltaTime`（またはUnscaledDeltaTime）で進行度を更新。
3. 各フレームで`ITweenValue.Tween()`を呼び出し、補間計算（`EasingFunctions`経由）を実行、コールバックで結果を適用。
4. `AsyncToken`によりキャンセル・完了制御を行い、`Tween.Props.Instant`がtrueの場合は即時完了。

### イベントルーティングの流れ
- `UnityEvents`基底クラス：`OnEnable`で`Engine`が既に初期化済みなら即時`HandleEngineInitialized`、未初期化なら完了イベントを購読。`OnDisable`で購読解除。
- `DialogueEvents`：`OnEnable/OnDisable`で`Dialogue`静的イベントの購読管理。`EnterDialogue`/`ExitDialogue`（virtual）を経由してシナリオ再生をルーティング。
- `TriggerEvents`/`RaycastEvents`：Updateループで制約条件（コライダー、レイキャスト、入力）を判定し、条件成立時にUnityEvent発火。

## 拡張ポイント

| 拡張対象 | 拡張方法 | 出典 |
|----------|----------|------|
| `AsyncSource.Reset()` | `virtual`メソッドのオーバーライド（ジェネリック版もoverride可） | `Runtime/Common/Async/AsyncSource.cs` |
| `Timer.WaitAndComplete()` / `Timer.WaitAndLoop()` | `protected virtual async Awaitable`のオーバーライド | `Runtime/Common/Time/Timer.cs` |
| `ITime` | インターフェース実装の差し替え（DIコンテナ登録） | `Runtime/Common/Time/ITime.cs` |
| `ITweener<TTweenValue>` | インターフェース実装の差し替え | `Runtime/Common/Tween/Tweener.cs` |
| `Tweener<TTweenValue>.TweenAsync()` | `protected`メソッドのオーバーライド | 同上 |
| `ITweenValue` | インターフェース実装による独自トゥイーン構造体の追加 | `Runtime/Common/Tween/ITweenValue.cs` |
| `SerializableMap<TKey,TValue>.GetValue/SetValue()` | `protected virtual`メソッドのオーバーライド（シリアライズ前後の値変換） | `Runtime/Common/Collections/SerializableMap.cs` |
| `UnityEvents.HandleEngineInitialized/HandleEngineDestroyed` | `abstract`メソッドの実装 | `Runtime/Common/Events/UnityEvents.cs` |
| `DialogueEvents.EnterDialogue/ExitDialogue` | `virtual`メソッドのオーバーライド | `Runtime/Common/Events/DialogueEvents.cs` |
| `Dialogue.OnEntered/OnExited`（イベント） | イベント購読 | `Runtime/Common/Dialogue.cs` |
| `TriggerEvents.TriggerActivated`等（UnityEvent） | Inspector上で関数割当 or コード購読 | `Runtime/Common/Events/TriggerEvents.cs` |
| `RaycastEvents`の`Raycaster`フィールド、`Position`/`Distance`フィールド | Inspectorでの外部割当 | `Runtime/Common/Events/RaycastEvents.cs` |
| `RenderUtils.FindBaseCamera`の`filter`パラメータ | デリゲートによるカメラ選択カスタマイズ | `Runtime/Common/Utilities/RenderUtils.cs` |
| `CameraBlitOptions.OnBlit`デリゲート | ブロット実行前フック | 同上 |

## 制約・注意点

- **AsyncTokenは構造体だが内部にIDisposableを含む**: `GetShared`メソッドは`IDisposable`を返すため、使用後は必ずDisposeを呼び出さないとメモリリークのリスクがある。（`Runtime/Common/Async/AsyncToken.cs` notes）
- **Timerの多重実行排他**: `lastRunGuid`により、同じTimerインスタンスで複数回のRunが同時に実行されるのを防止。オブジェクト破棄の検知も行う。（`Runtime/Common/Time/Timer.cs` notes）
- **Tween.Instantの比較除外**: `Tween.Equals`メソッドは`Instant`フィールドを比較対象から除外している。そのためDurationが0のTweenと非0のTweenが等値と判定される。（`Runtime/Common/Tween/Tween.cs` notes）
- **WebGL環境での同期I/Oフォールバック**: `IOUtils`はWebGLプラットフォームでは同期I/Oにフォールバックし、書き込み後に`WebGLSyncFs()`を呼び出す。`StringUtils`の非同期メソッドも同様に同期パスにフォールバックする。（`Runtime/Common/Utilities/IOUtils.cs`, `Runtime/Common/Utilities/StringUtils.cs` notes）
- **EditorProviderのハードコード**: `ResourceProviderConfiguration.MasterProvider`は常に`EditorProvider`を返し、エディタ再生時にAddressables経由に切り替える方法は本資料範囲では提供されていない。（深掘り回答 20260720_1013_エディタ再生時にEditorResourceProviderではなくAddres...）
- **UnityEventsの状態依存**: `DialogueEvents`は`OnEnable/OnDisable`で静的イベント購読を管理するため、コンポーネントの有効状態に依存してイベントがトリガーされる。（`Runtime/Common/Events/DialogueEvents.cs` notes）
- **RaycastEventsのパフォーマンス**: Updateループ内で毎フレームレイキャストを実行するため、パフォーマンスに注意が必要。（`Runtime/Common/Events/RaycastEvents.cs` notes）
- **LookAtのターゲット削除**: ターゲットがシーンから削除されると動作しなくなる。（`Runtime/Common/LookAt.cs` notes）
- **AsyncQueue.Dispose必須**: `IDisposable`実装クラスであり、使用後にDisposeを呼び出さないとリソースリーク。（`Runtime/Common/Collections/AsyncQueue.cs` notes）
- **ThreadUtilsのSynchronizationContext**: `UnitySynchronizationContext`は`private set`で外部から直接変更不可。既にUnityスレッドの場合、Postをスキップして即時実行する最適化がある。（`Runtime/Common/Utilities/ThreadUtils.cs` notes）
- **TextureUtils.ToTexture2Dの状態管理**: `RenderTexture.active`の保存・復元を行わないため、呼び出し元の状態管理に注意。（`Runtime/Common/Utilities/TextureUtils.cs` notes）
- **ComponentUtils.FindTopmostComponent**: `GetComponentsInParent`の結果から配列の末尾（最上位）を返す。（`Runtime/Common/Utilities/ComponentUtils.cs` notes）
- **MathUtils.Cropの挙動**: 名称と異なり矩形の境界を拡大する処理を行う。（`Runtime/Common/Utilities/MathUtils.cs` notes）
- **ColorTweenコンストラクタ重複代入**: `this.mode = mode;`が重複している。（`Runtime/Common/Tween/ColorTween.cs` notes）
- **LinqUtilsのEngine依存**: `TopologicalOrder`内で`Engine.Warn`を直接呼び出すため、エンジンサービスの初期化が必要。（`Runtime/Common/Utilities/LinqUtils.cs` notes）
- **AddressableUtilsの条件コンパイル**: `#if ADDRESSABLES_AVAILABLE`でガードされており、Addressablesパッケージが導入されていない環境では使用不可。（`Runtime/Common/Utilities/AddressableUtils.cs` notes）

## 情報不足の領域

- **Engineサービスロケーターの詳細**: 各拡張ポイント（ITime, ITweener等）が具体的にどのようにDIコンテナに登録・解決されるかの記述が不足している。`Engine`クラスの内部実装（サービスの取得・注入）は本資料範囲に含まれていない。
- **ResourceProviderとAddressablesの詳細**: `EditorResourceProvider`、`ResourceProviderConfiguration`におけるProviderの動的切り替えロジック、Bundleビルドの出力先パス、Bundle Parity確認方法は資料範囲外。
- **UnityEventsのシリアライズ**: 各種`XxxUnityEvent`クラス（StringUnityEvent等）は定義されているが、それらが実際にどのようにシーンやプレハブに保存されるかの動作詳細は未記述。
- **LookAtのタグ検索**: ターゲット検索に使用される`GameObjectTagAttribute`の具体的な挙動（タグ名解決・キャッシュ戦略）は資料にない。
- **Semaphoreの内部キュー**: `Release`時にキャンセル済み要素をスキップするロジックの詳細な実装（どのようにスキップするか）は資料範囲外。
- **TimerのlastRunGuid**: 同一インスタンスでの多重実行を防ぐためのGUID管理の具体的な比較・更新ロジックは資料にない（クラス内で定義されているがYAMLからは詳細不明）。
- **Dialogueのドメインリロード初期化**: `RuntimeInitializeOnLoadMethod`で状態を初期化する処理の正確な内訳（どのフィールドがリセットされるか）は資料にない。
- **すべてのUtilクラス**: 各Utilクラスの全メソッド一覧、オーバーロード、例外スローの条件は資料に列挙されておらず、詳細な動作については追加分析が必要。
