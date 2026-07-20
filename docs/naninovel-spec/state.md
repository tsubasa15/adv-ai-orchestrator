# セーブ・ロードとステート管理

## 概要

この領域は、Naninovelエンジンにおけるゲーム状態の保存・読み込み、永続データ管理、および状態の巻き戻し（ロールバック）機能を提供する。`IStateManager`インターフェースを中心に、3種類の状態マップ（グローバル状態、設定状態、ゲーム状態）を管理し、非同期I/Oを実装している。セーブデータは複数のスロットマネージャー実装（ファイルシステムベース、PlayerPrefsベース、メモリベース）を通じて永続化または一時保存される。状態の巻き戻しはスナップショットスタックと述語ベースの検索をサポートし、セーブ/ロード/リセット/巻き戻しの各ライフサイクルがイベントとして公開されている。

## 主要クラスと責務

| クラス | 責務 | 出典 |
|--------|------|------|
| `IStateManager` | ゲーム状態の保存・読み込み、永続データ管理、状態巻き戻し機能を提供するエンジンサービスインターフェース | `Runtime/State/IStateManager.cs.yaml` |
| `StateManager` | ゲーム状態の保存・読み込み・リセット・ロールバックを管理するコアサービス。設定文字列から`ISaveSlotManager`を動的生成 | `Runtime/State/StateManager.cs.yaml` |
| `GameStateMap` | ゲームセッションのセーブデータ状態をシリアライズ可能なスナップショットとして保持・管理。ロールバック機能やリカバリー用のJSON/ハッシュ情報を保持 | `Runtime/State/GameStateMap.cs.yaml` |
| `GlobalStateMap` | シリアライズ可能なエンジンサービスのグローバル状態を表す。`StateMap.With`を呼び出すファクトリメソッドのみ提供 | `Runtime/State/GlobalStateMap.cs.yaml` |
| `SettingsStateMap` | エンジンのサービス設定状態をシリアライズ可能に管理するマップ。静的ファクトリメソッドのみ提供 | `Runtime/State/SettingsStateMap.cs.yaml` |
| `StateMap` | 型名をキーとしてシリアライズ可能な状態オブジェクトを管理し、Unityのシリアライズコールバックに対応するマップ | `Runtime/State/StateMap.cs.yaml` |
| `GameSaveLoadArgs` | セーブ・ロード操作に関連する引数データ。`readonly struct`として不変データキャリアを構成 | `Runtime/State/GameSaveLoadArgs.cs.yaml` |
| `SaveType` | ゲームセーブ操作のコンテキストタイプ（通常・クイック・自動）を定義する列挙型 | `Runtime/State/SaveType.cs.yaml` |
| `stateRollbackStack` | 有限サイズのドロップアウトスタックとして`GameStateMap`を管理し、ゲーム状態の巻き戻し機能を提供 | `Runtime/State/StateRollbackStack.cs.yaml` |
| `StateConfiguration` | 保存ファイルの管理、スロット名生成、ロールバック設定、シリアライズハンドラの選択に関するプロジェクト設定 | `Runtime/State/StateConfiguration.cs.yaml` |
| `IOSaveSlotManager` | ローカルファイルシステムを用いたセーブスロットのメタデータ管理とファイル操作の基底クラス | `Runtime/State/SlotManager/IOSaveSlotManager.cs.yaml` |
| `IOSaveSlotManager<TData>` | 指定されたデータ型のシリアライズ・デシリアライズを実装したセーブスロット管理クラス | `Runtime/State/SlotManager/IOSaveSlotManager.cs.yaml` |
| `IOGameStateSlotManager` | セーブデータ保存ディレクトリのパス管理、ファイル拡張子の決定、各種セーブファイルの存在確認 | `Runtime/State/SlotManager/IOGameStateSlotManager.cs.yaml` |
| `IOGlobalStateSlotManager` | グローバル状態のセーブデータを管理するスロットマネージャー | `Runtime/State/SlotManager/IOGlobalStateSlotManager.cs.yaml` |
| `IOSettingsSlotManager` | 設定状態のセーブスロット管理 | `Runtime/State/SlotManager/IOSettingsSlotManager.cs.yaml` |
| `PlayerPrefsSaveSlotManager` | PlayerPrefsを介したセーブスロットのメタデータ管理とライフサイクルイベント提供（抽象クラス） | `Runtime/State/SlotManager/PlayerPrefsSaveSlotManager.cs.yaml` |
| `PlayerPrefsGameStateSlotManager` | PlayerPrefsを使用してGameStateMapのセーブデータを管理 | `Runtime/State/SlotManager/PlayerPrefsGameStateSlotManager.cs.yaml` |
| `PlayerPrefsGlobalStateSlotManager` | GlobalStateMapのセーブデータをPlayerPrefsに保存 | `Runtime/State/SlotManager/PlayerPrefsGlobalStateSlotManager.cs.yaml` |
| `PlayerPrefsSettingsSlotManager` | SettingsStateMapのセーブデータをPlayerPrefsに保存（Binaryをfalseに固定） | `Runtime/State/SlotManager/PlayerPrefsSettingsSlotManager.cs.yaml` |
| `TransientSaveSlotManager` | メモリ上のセーブスロットデータを管理する抽象ベースクラス（永続化処理を含まない） | `Runtime/State/SlotManager/TransientSaveSlotManager.cs.yaml` |
| `TransientSaveSlotManager<TData>` | ジェネリック型TDataのデータをDictionaryで管理し、同期/非同期のセーブロードAPIを提供 | `Runtime/State/SlotManager/TransientSaveSlotManager.cs.yaml` |
| `UniversalGameStateSerializer` | プラットフォームに応じたゲーム状態のシリアライズと保存管理 | `Runtime/State/UniversalSerializationHandlers.cs.yaml` |
| `UniversalGlobalStateSerializer` | プラットフォームに応じたグローバル状態のシリアライズと保存管理 | `Runtime/State/UniversalSerializationHandlers.cs.yaml` |
| `UniversalSettingsStateSerializer` | プラットフォームに応じた設定状態のシリアライズと保存管理 | `Runtime/State/UniversalSerializationHandlers.cs.yaml` |
| `TransientGameStateSerializer` | ゲーム状態のトランジェントセーブデータを管理・シリアライズ | `Runtime/State/TransientSerializationHandlers.cs.yaml` |
| `TransientGlobalStateSerializer` | グローバル状態のトランジェントセーブデータを管理・シリアライズ | `Runtime/State/TransientSerializationHandlers.cs.yaml` |
| `TransientSettingsStateSerializer` | 設定状態のトランジェントセーブデータを管理・シリアライズ | `Runtime/State/TransientSerializationHandlers.cs.yaml` |
| `StateEvents` | IStateManagerのAPIとイベントをUnityEvent経由で外部にルーティングするコンポーネント | `Runtime/State/StateEvents.cs.yaml` |
| `ISaveSlotManager` | セーブスロットの管理・ステータス監視・ライフサイクルイベント定義の基本インターフェース | `Runtime/State/SlotManager/ISaveSlotManager.cs.yaml` |
| `ISaveSlotManager<TData>` | 指定データ型の非同期セーブ/ロード操作を定義するインターフェース | `Runtime/State/SlotManager/ISaveSlotManager.cs.yaml` |

## 仕組みの流れ

### ゲームセーブの流れ

1. **ユーザー操作または自動セーブトリガー**: `SaveType`（通常/クイック/自動）によりセーブ操作の文脈が区別される（`Runtime/State/SaveType.cs.yaml`）。
2. **`StateManager.SaveGame`の呼び出し**: `IStateManager`の`SaveGame`メソッドが起動される。これは`StateManager`の`virtual`メソッドとして実装されている（`Runtime/State/StateManager.cs.yaml`）。
3. **カスタムシリアライズタスクの実行**: `PerformOnGameSerializeTasks`が呼び出され、`AddOnGameSerializeTask`で登録された外部タスクが順次実行される（`Runtime/State/IStateManager.cs.yaml`、`Runtime/State/StateManager.cs.yaml`）。
4. **状態マップの収集**: `IStatefulService`から各サービスが自身の状態を`GameStateMap`に書き込む（`Runtime/State/StateManager.cs.yaml`）。
5. **スロットマネージャーによる書き込み**: `ISaveSlotManager<GameStateMap>`の`Save`メソッドが呼び出される。具体的な実装（`IOSaveSlotManager<TData>`または`PlayerPrefsSaveSlotManager<TData>`）により非同期でファイルまたはPlayerPrefsに書き込まれる（`Runtime/State/SlotManager/IOSaveSlotManager.cs.yaml`、`Runtime/State/SlotManager/PlayerPrefsSaveSlotManager.cs.yaml`）。
6. **イベントの発火**: `OnBeforeSave`→シリアライズ→`OnSaved`の順でイベントが発火される（`Runtime/State/SlotManager/IOSaveSlotManager.cs.yaml`）。

### ゲームロードの流れ

1. **`StateManager.LoadGame`の呼び出し**: `IStateManager`の`LoadGame`メソッドが起動される（`Runtime/State/StateManager.cs.yaml`）。
2. **カスタムデシリアライズタスクの実行**: `PerformOnGameDeserializeTasks`が呼び出され、`AddOnGameDeserializeTask`で登録された外部タスクが順次実行される（`Runtime/State/IStateManager.cs.yaml`、`Runtime/State/StateManager.cs.yaml`）。
3. **スロットマネージャーからの読み込み**: `ISaveSlotManager<GameStateMap>`の`Load`メソッドが呼び出され、非同期でデータが読み込まれる（`Runtime/State/SlotManager/IOSaveSlotManager.cs.yaml`）。
4. **状態マップの復元**: `StateManager`が`GameStateMap`から各サービスの状態を復元する（`Runtime/State/StateManager.cs.yaml`）。
5. **イベントの発火**: `OnBeforeLoad`→デシリアライズ→`OnLoaded`の順でイベントが発火される（`Runtime/State/SlotManager/IOSaveSlotManager.cs.yaml`）。

### ロールバックの流れ

1. **スナップショットのプッシュ**: `StateManager.PushRollbackSnapshot`が呼び出され、現在の`GameStateMap`が`stateRollbackStack`にプッシュされる。`allowPlayerRollback`フラグでプレイヤーによる巻き戻し権限を制御可能（`Runtime/State/IStateManager.cs.yaml`、`Runtime/State/StateRollbackStack.cs.yaml`）。
2. **ロールバックの実行**: `StateManager.Rollback`が呼び出され、`predicate`パラメータによるカスタム巻き戻し条件の指定が可能。スタックから該当するスナップショットをポップし、状態を復元する（`Runtime/State/IStateManager.cs.yaml`、`Runtime/State/StateRollbackStack.cs.yaml`）。
3. **ドロップアウト処理**: スタックが容量を超えた場合、`onDrop`コールバックが呼び出される（`Runtime/State/StateRollbackStack.cs.yaml`）。

### 初期化時の流れ

1. `Engine.AddPostInitializationTask`により、設定状態とグローバル状態の読み込みが他のサービスより先に実行されることが保証されている（`Runtime/State/StateManager.cs.yaml`）。

## 拡張ポイント

### IStateManagerの拡張ポイント

- **カスタムシリアライズタスクの登録**: `AddOnGameSerializeTask`/`RemoveOnGameSerializeTask`で、セーブ時に実行されるカスタム処理を追加可能（`Runtime/State/IStateManager.cs.yaml`）
- **カスタムデシリアライズタスクの登録**: `AddOnGameDeserializeTask`/`RemoveOnGameDeserializeTask`で、ロード時に実行されるカスタム処理を追加可能（`Runtime/State/IStateManager.cs.yaml`）
- **リセット対象のカスタマイズ**: `ResetState`の`exclude`パラメータで、リセット対象外のサービスを指定可能（`Runtime/State/IStateManager.cs.yaml`）
- **巻き戻し権限の制御**: `PushRollbackSnapshot`の`allowPlayerRollback`フラグで、プレイヤーによる巻き戻しを許可するか制御可能（`Runtime/State/IStateManager.cs.yaml`）
- **カスタム巻き戻し条件**: `Rollback`の`predicate`パラメータで、巻き戻し対象のスナップショットを条件指定可能（`Runtime/State/IStateManager.cs.yaml`）

### StateManagerの拡張ポイント

- **virtualメソッド群**: `InitializeService`、`SaveGame`、`LoadGame`、`Rollback`、`ResetState`、`PerformOnGameSerializeTasks`、`PerformOnGameDeserializeTasks`、`HandleApplicationQuit`などがoverride可能（`Runtime/State/StateManager.cs.yaml`）
- **イベント**: `OnGameLoadStarted`、`OnGameSaveStarted`、`OnResetStarted`、`OnRollbackStarted`などが購読可能（`Runtime/State/StateManager.cs.yaml`）
- **外部タスク登録API**: `AddOnGameSerializeTask`、`AddOnGameDeserializeTask`で外部タスクを追加可能（`Runtime/State/StateManager.cs.yaml`）

### スロットマネージャーの拡張ポイント

- **`IOSaveSlotManager`の仮想メソッド**: `GameDataPath`、`SaveDataPath`、`SlotIdToFilePath`、`FilePathToSlotId`、`GetGameDataPath`がoverride可能。`OnBeforeSave`、`OnSaved`、`OnBeforeLoad`、`OnLoaded`、`OnBeforeDelete`、`OnDeleted`、`OnBeforeRename`、`OnRenamed`の各イベントが購読可能（`Runtime/State/SlotManager/IOSaveSlotManager.cs.yaml`）
- **`IOSaveSlotManager<TData>`の仮想メソッド**: `SerializeData`、`DeserializeData`がoverride可能（`Runtime/State/SlotManager/IOSaveSlotManager.cs.yaml`）
- **`PlayerPrefsSaveSlotManager`の仮想メソッド**: `KeyPrefix`、`IndexKey`、`IndexDelimiter`、`SaveSlotExists`、`AnySaveExists`、`CollectSlotIds`、`DeleteSaveSlot`、`RenameSaveSlot`、`SlotIdToKey`、`KeyToSlotId`、`AddKeyIndexIfNotExist`がoverride可能（`Runtime/State/SlotManager/PlayerPrefsSaveSlotManager.cs.yaml`）
- **`IOGlobalStateSlotManager`**: `SaveDataPath`、`Extension`、`Binary`、`AnySaveExists`がoverride可能（`Runtime/State/SlotManager/IOGlobalStateSlotManager.cs.yaml`）
- **`IOGameStateSlotManager`**: `SaveDataPath`、`Binary`、`AnySaveExists`がoverride可能。ただし`Extension`プロパティは`sealed override`で固定されており派生クラスで拡張不可（`Runtime/State/SlotManager/IOGameStateSlotManager.cs.yaml`）
- **`IOGlobalStateSlotManager`**: `SaveDataPath`、`Extension`、`Binary`、`AnySaveExists`がoverride可能（`Runtime/State/SlotManager/IOGlobalStateSlotManager.cs.yaml`）
- **`IOSettingsSlotManager`**: `SaveDataPath`、`Extension`、`Binary`、`AnySaveExists`がoverride可能（`Runtime/State/SlotManager/IOSettingsSlotManager.cs.yaml`）
- **`PlayerPrefsGameStateSlotManager`**: `KeyPrefix`、`Binary`がoverride可能（`Runtime/State/SlotManager/PlayerPrefsGameStateSlotManager.cs.yaml`）
- **`PlayerPrefsGlobalStateSlotManager`**: `KeyPrefix`、`Binary`がoverride可能（`Runtime/State/SlotManager/PlayerPrefsGlobalStateSlotManager.cs.yaml`）
- **`PlayerPrefsSettingsSlotManager`**: `KeyPrefix`、`Binary`がoverride可能（`Runtime/State/SlotManager/PlayerPrefsSettingsSlotManager.cs.yaml`）
- **`TransientSaveSlotManager`**: `Loading`、`Saving`プロパティ、イベント呼び出しメソッド（`InvokeOnBeforeSave`など）がvirtual。`SaveSlotExists`、`AnySaveExists`、`CollectSlotIds`、`DeleteSaveSlot`、`RenameSaveSlot`がabstractで必ず実装が必要（`Runtime/State/SlotManager/TransientSaveSlotManager.cs.yaml`）
- **`TransientSaveSlotManager<TData>`**: `DefaultFactory`プロパティ（setter公開）でデータ生成ロジックを外部から差し替え可能。`DataBySlotId`がvirtual（`Runtime/State/SlotManager/TransientSaveSlotManager.cs.yaml`）

### 設定ベースの拡張ポイント

- **カスタムシリアライズハンドラ**: `StateConfiguration`の`GameStateHandler`、`GlobalStateHandler`、`SettingsStateHandler`フィールドで、アセンブリ完全名を指定してカスタムハンドラを差し替え可能。実行時に型解決される（`Runtime/State/StateConfiguration.cs.yaml`）

### その他の拡張ポイント

- **`StateMap`のシリアライズコールバック**: `OnBeforeSerialize`、`OnAfterDeserialize`がvirtualで、サブクラス化によるカスタマイズが可能（`Runtime/State/StateMap.cs.yaml`）
- **`GameStateMap`のシリアライズコールバック**: `OnBeforeSerialize`、`OnAfterDeserialize`がextension_pointsとして指定されている（`Runtime/State/GameStateMap.cs.yaml`）
- **`ISaveSlotManager`の実装**: 独自のスロットマネージャーを実装可能（`Runtime/State/SlotManager/ISaveSlotManager.cs.yaml`）
- **`StateRollbackStack`の拡張**: コンストラクタの`onDrop`コールバック、`ToJson`の`filter`引数、`OverrideFromJson`の`@foreach`引数、`Pop`/`PopExhaustive`の`predicate`引数によるカスタマイズ（`Runtime/State/StateRollbackStack.cs.yaml`）
- **`StateEvents`の拡張**: `HandleLoadStarted`、`HandleLoadFinished`、`HandleSaveStarted`、`HandleSaveFinished`、`HandleGameDeleted`がprotected virtualでoverride可能（`Runtime/State/StateEvents.cs.yaml`）

## 制約・注意点

### アーキテクチャ上の制約

1. **`GameSaveLoadArgs`はreadonly struct**: 不変データキャリアとして設計されているため、インスタンス生成後に値を変更することはできない（`Runtime/State/GameSaveLoadArgs.cs.yaml`）。
2. **`IOGameStateSlotManager.Extension`はsealed override**: ファイル拡張子が固定されており、派生クラスで変更できない（`Runtime/State/SlotManager/IOGameStateSlotManager.cs.yaml`）。
3. **`IOGlobalStateSlotManager.AnySaveExists`の検索範囲**: デフォルトスロットIDのファイルのみを最上位ディレクトリで検索する（`Runtime/State/SlotManager/IOGlobalStateSlotManager.cs.yaml`）。
4. **ファイル検索パターンの固定**: `IOGameStateSlotManager`では、ファイル検索パターンがコンストラクタ時に`StateConfiguration`のマスク設定から生成され、実行時に変更されない（`Runtime/State/SlotManager/IOGameStateSlotManager.cs.yaml`）。
5. **`PlayerPrefsSettingsSlotManager.Binary`はfalse固定**: PlayerPrefsにはテキスト形式でデータが保存される（`Runtime/State/SlotManager/PlayerPrefsSettingsSlotManager.cs.yaml`）。
6. **`IOSaveSlotManager`のセーブ競合防止**: `saveInProgress`フラグと`Async.NextFrame()`による待機でセーブ中の競合を防いでいる（`Runtime/State/SlotManager/IOSaveSlotManager.cs.yaml`）。

### シリアライズに関する制約

1. **`JsonUtility`の制約**: `StateMap`は`JsonUtility`を使用しているため、インターフェースや抽象クラスはシリアライズ対象外となる（`Runtime/State/StateMap.cs.yaml`）。
2. **型解決失敗時のスキップ**: `OnAfterDeserialize`では、型解決失敗時にnullチェックで安全にスキップする（`Runtime/State/StateMap.cs.yaml`）。
3. **キー形式**: `StateMap`のキーは`AssemblyQualifiedName`に`InstanceID`を付加する形式で生成される（`Runtime/State/StateMap.cs.yaml`）。

### ロールバックに関する制約

1. **エディタでの挙動**: `StateConfiguration.EnableStateRollback`を`false`に設定しても、Unityエディタ上ではホットリロードのために常に有効になる（`Runtime/State/StateConfiguration.cs.yaml`）。
2. **`StateRollbackStack`の計算量**: `LinkedList`を使用しているため、`Predicate`による`Pop`処理は先頭から順に要素を削除するまでループするため、大量のスナップショットがある場合は計算量に注意が必要（`Runtime/State/StateRollbackStack.cs.yaml`）。
3. **`JSONシリアライズの依存**: `StateRollbackStack`のシリアライズはUnityの`JsonUtility`に依存している（`Runtime/State/StateRollbackStack.cs.yaml`）。

### 初期化と終了時の制約

1. **設定/グローバル状態の読み込み順序**: `Engine.AddPostInitializationTask`により、設定状態とグローバル状態の読み込みが他サービスより先に実行されることが保証されている（`Runtime/State/StateManager.cs.yaml`）。
2. **アプリケーション終了時の自動セーブ**: タイトル画面でない場合のみ`AutoSave`を実行する（`Runtime/State/StateManager.cs.yaml`）。

### トランジェントスロットマネージャーに関する注意点

1. **永続化なし**: `TransientSaveSlotManager`はメモリ上の`Dictionary`のみでデータを保持し、ファイルI/Oや永続化を行わない。ユニットテストや一時データ管理に特化している（`Runtime/State/SlotManager/TransientSaveSlotManager.cs.yaml`）。
2. **疑似非同期**: 非同期APIは同期処理をラップして即時完了する`Awaitable`を返す（`Runtime/State/SlotManager/TransientSaveSlotManager.cs.yaml`）。
3. **`RenameSaveSlot`のイベント発火順序**: 内部で`Save`と`Delete`を呼び出すため、関連イベントが連続して発火する点に注意が必要（`Runtime/State/SlotManager/TransientSaveSlotManager.cs.yaml`）。

### イベントに関する注意点

1. **`StateEvents`の非同期ハンドリング**: 非同期メソッドの呼び出しに`Forget()`を使用しており、Naninovelの非同期処理基盤に依存している（`Runtime/State/StateEvents.cs.yaml`）。
2. **`AnySaveExists`の再評価**: `StateEvents`では、セーブ完了時とゲーム削除時に`AnySaveExists`が再評価される（`Runtime/State/StateEvents.cs.yaml`）。

### プラットフォーム依存

1. **Universalシリアライザのフォールバック**: 対象プラットフォーム（Switch/PS4/PS5/XboxOne/GameCore）以外ではIOシリアライザを使用し、それらではPlayerPrefsにフォールバックする。`IO_SERIALIZER_SUPPORTED`プリプロセッサで継承先が切り替わる（`Runtime/State/UniversalSerializationHandlers.cs.yaml`）。

## 情報不足の領域

以下の点については、提供された分析資料だけでは情報が不足しているため、追加の分析が必要である。

1. **`ISaveSlotManager`の動的生成の詳細**: `StateManager`のコンストラクタ内で設定文字列から`ISaveSlotManager`を動的生成しているが、その具体的な生成ロジックと設定マッピングの詳細は不明（`Runtime/State/StateManager.cs.yaml`）。
2. **`IStatefulService`インターフェースの詳細**: 各サービスが`GameStateMap`に状態を書き込む際に使用する`IStatefulService`の正確な定義と契約が提供資料に含まれていない。
3. **リソースローダーの型制約とハンドラ選択の連携**: `ResourcesTypeConstraint`が`Implementation`変更後に動的に更新されるロジックが存在するかどうか、またその更新タイミングについての詳細が不足している（深掘り回答`20260719_2206`より）。
4. **ロールバック時の具体的な状態復元ロジック**: `StateManager.Rollback`がスタックからポップしたスナップショットをどのように各サービスに適用するか、その具体的な処理の詳細。
5. **セーブデータの暗号化・圧縮**: `CryptoUtils`の使用が`IOSaveSlotManager`の依存関係に記載されているが、具体的な暗号化・圧縮の適用有無と設定方法の詳細が不明（`Runtime/State/SlotManager/IOSaveSlotManager.cs.yaml`）。
6. **`AnySaveExists`の完全な実装ロジック**: 特に`IOGlobalStateSlotManager`と`IOSettingsSlotManager`の`AnySaveExists`の正確な検索範囲とロジックの詳細。
