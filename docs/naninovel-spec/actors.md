# アクター(キャラ・背景)システム

## 概要

アクターシステムは、Naninovelにおいてシーン上に配置されるキャラクター、背景、テキストプリンター、選択肢ハンドラーなどの視覚的要素を統一的に管理するための基盤である。各アクターは`IActor`インターフェースを実装し、位置・回転・スケール・可視性・外見(アピアランス)・ティントカラーの状態を保持し、同期プロパティと非同期アニメーションメソッドを併せ持つ（出典: `Runtime/Actor/Common/IActor.cs.yaml`）。アクターの生成・破棄・状態保存・リソースローダー管理はジェネリックな抽象マネージャー`ActorManager<TActor, TState, TMeta, TConfig>`が担当し、具体的なアクター種別ごとに`OrthoActorManager`や`CharacterManager`、`BackgroundManager`などの派生クラスが特殊化を行う（出典: `Runtime/Actor/Common/ActorManager.cs.yaml`, `Runtime/Actor/Common/OrthoActorManager.cs.yaml`）。アクターの実装方式は多岐にわたり、スプライト(Sprite)、汎用プレハブ(Generic)、レイヤー合成(Layered)、Live2D、Spine、動画(Video)、プレースホルダー(Placeholder)、外部ライフサイクル管理(Transient)など、ユーザーが選択可能な拡張設計となっている（出典: 各実装ファイル）。

## 主要クラスと責務

| クラス | 責務 | 出典 |
|--------|------|------|
| `IActor` | シーン上のアクターの状態管理とアニメーション変更を提供するインターフェース。同期プロパティと非同期変更メソッドを持ち、状態変更時に`On*Changed`イベントを発火する | `Runtime/Actor/Common/IActor.cs.yaml` |
| `IActorManager` | アクターの生成・破棄・参照・状態・外観リソースローダーの管理を行うサービスインターフェース。`IEngineService`を継承 | `Runtime/Actor/Common/IActorManager.cs.yaml` |
| `IActorManager<TActor, TState, TMeta, TConfig>` | 型安全なアクター管理およびゲーム状態連携を提供するジェネリック版サービスインターフェース。`IStatefulService<GameStateMap>`を継承 | `Runtime/Actor/Common/IActorManager.cs.yaml` |
| `ActorManager<TActor, TState, TMeta, TConfig>` | アクターの生成、管理、状態保存・読み込み、外見リソースローダーの管理を行う抽象マネージャー。`ConstructActor`と`GetImplementationType`は`protected virtual`で拡張可能 | `Runtime/Actor/Common/ActorManager.cs.yaml` |
| `OrthoActorManager<TActor, TState, TMeta, TConfig>` | 正投影カメラ空間におけるアクターの生成・位置管理・Z軸深度制御を行う抽象ベースクラス。`ZOffset`や`ZStep`による深度制御を提供 | `Runtime/Actor/Common/OrthoActorManager.cs.yaml` |
| `MonoBehaviourActor` | Unity GameObjectを基盤としたアクターの抽象基底クラス。状態管理、トゥイーン処理、ライフサイクルを統括。`TMeta`版はアクターグループ名の自動生成を実装 | `Runtime/Actor/Common/MonoBehaviourActor.cs.yaml` |
| `BackgroundManager` | 背景アクターの生成・破棄・状態管理を行うマネージャー。`OrthoActorManager`を継承 | `Runtime/Actor/Common/Background/BackgroundManager.cs.yaml` |
| `CharacterManager` | キャラクターアクターの管理、アバターテクスチャの割り当て・読み込み、配置・視線制御、話者強調処理を担うマネージャー | `Runtime/Actor/Common/Character/CharacterManager.cs.yaml` |
| `ActorMetadata` | IActorの構築と初期化に必要なシリアライズ可能なデータを保持する抽象基底クラス。`Implementation`フィールドで具体的なアクター実装型を指定 | `Runtime/Actor/Common/ActorMetadata.cs.yaml` |
| `OrthoActorMetadata` | 直交座標系空間で管理されるアクターの構築・初期化に必要なシリアライズ可能な設定データを保持する抽象クラス | `Runtime/Actor/Common/OrthoActorMetadata.cs.yaml` |
| `BackgroundMetadata` | 背景アクターの構築と初期化に必要なデータを保持するメタデータクラス。コンストラクタで`Implementation`に`PlaceholderBackground`をデフォルト設定 | `Runtime/Actor/Common/Background/BackgroundMetadata.cs.yaml` |
| `CharacterMetadata` | キャラクターの構築・初期化に必要なデータ（外見、音声、表示名、ポーズ、強調演出など）を保持するメタデータクラス | `Runtime/Actor/Common/Character/CharacterMetadata.cs.yaml` |
| `ActorState` | シリアライズ可能なアクターの視覚的・位置状態を保持するデータクラス。`JsonUtility`を使用 | `Runtime/Actor/Common/ActorState.cs.yaml` |
| `CharacterState` | キャラクターの状態（外見、可視性、位置、回転、スケール、tint、視線方向）を保持するシリアライズ可能なデータクラス | `Runtime/Actor/Common/Character/CharacterState.cs.yaml` |
| `BackgroundState` | 背景アクターのシリアライズ可能な状態を保持するデータクラス | `Runtime/Actor/Common/Background/BackgroundState.cs.yaml` |
| `ActorPose<TState>` | アクターの名前付き状態を表すシリアライズ可能なデータ構造（抽象クラス） | `Runtime/Actor/Common/ActorPose.cs.yaml` |
| `IActorAnchor` | アクターの仮想参照ポイントの位置変更を通知するインターフェース | `Runtime/Actor/Common/ActorAnchor.cs.yaml` |
| `ActorAnchor` | ゲームオブジェクトにアタッチしてアクターの位置を追跡し、`ActorAnchors`マネージャーに登録・解除するMonoBehaviour | `Runtime/Actor/Common/ActorAnchor.cs.yaml` |
| `ActorAnchors` | ランタイムにおける`IActorAnchor`インスタンスの管理（登録・取得・削除）。`static`クラスで`actorId`と`anchorId`の組み合わせで管理 | `Runtime/Actor/Common/ActorAnchors.cs.yaml` |
| `ActorManagerConfiguration` | アクターマネージャーサービスのデフォルトアニメーションパラメータとメタデータ/ポーズ解決ロジックを定義する設定アセット（抽象クラス） | `Runtime/Actor/Common/ActorManagerConfiguration.cs.yaml` |
| `OrthoActorManagerConfiguration<TMeta>` | 正投影カメラ用アクターマネージャーの生成設定値を定義する抽象クラス。`ZOffset`と`ZStep`でz-fighting防止 | `Runtime/Actor/Common/OrthoActorManagerConfiguration.cs.yaml` |
| `BackgroundsConfiguration` | 背景アクターのメタデータと共有ポーズを定義する設定クラス | `Runtime/Actor/Common/Background/BackgroundsConfiguration.cs.yaml` |
| `CharactersConfiguration` | キャラクターアクターのメタデータ、配置、アバター、共有ポーズを定義する設定クラス | `Runtime/Actor/Common/Character/CharactersConfiguration.cs.yaml` |
| `SpriteActor<TMeta>` | スプライトアクターの外見テクスチャ管理、表示/非表示制御、ぼかし処理を担う抽象クラス | `Runtime/Actor/Sprite/SpriteActor.cs.yaml` |
| `SpriteBackground` | 背景をスプライトとして表現するアクターの実装。`[ActorResources(typeof(Texture2D), true)]`により`Texture2D`を受け付ける | `Runtime/Actor/Sprite/SpriteBackground.cs.yaml`, 深掘り回答`20260719_2140` |
| `SpriteCharacter` | スプライトを用いてキャラクターアクターを表現する実装 | `Runtime/Actor/Sprite/SpriteCharacter.cs.yaml` |
| `GenericActor<TBehaviour, TMeta>` | 汎用アクターの基本抽象クラス。Prefabの生成と、外観・表示状態・tint色の変更をBehaviourコンポーネントのイベント経由でルーティング。`[ActorResources(typeof(GenericBackgroundBehaviour), false)]` | `Runtime/Actor/Generic/GenericActor.cs.yaml`, `Runtime/Actor/Generic/GenericBackground.cs.yaml` |
| `GenericBackground` | `IBackgroundActor`の実装。`GenericBackgroundBehaviour`コンポーネントを介して背景アクターを表現するファサード | `Runtime/Actor/Generic/GenericBackground.cs.yaml` |
| `GenericCharacter` | `GenericCharacterBehaviour`コンポーネントを介してキャラクターの外観・視線方向・リップシンクを制御するアクター実装 | `Runtime/Actor/Generic/GenericCharacter.cs.yaml` |
| `LayeredActor<TBehaviour, TMeta>` | 階層型アクターの基本実装。外観・可視性のトランジション管理、テクスチャレンダリング、Behaviourコンポーネントのライフサイクルを制御 | `Runtime/Actor/Layered/LayeredActor.cs.yaml` |
| `LayeredBackground` | 階層化背景のアクター実装 | `Runtime/Actor/Layered/LayeredBackground.cs.yaml` |
| `LayeredCharacter` | レイヤード方式のキャラクターアクター実装 | `Runtime/Actor/Layered/LayeredCharacter.cs.yaml` |
| `PlaceholderBackground` | 外部画像リソースに依存せず、コード内で定義されたグラデーションカラー等を用いて動的に背景ビジュアルを生成するプレースホルダー実装 | `Runtime/Actor/Placeholder/PlaceholderBackground.cs.yaml` |
| `PlaceholderCharacter` | キャラクターアクターのプレースホルダー実装。ルックディレクション制御、名前表示、変数連動による名前更新を管理 | `Runtime/Actor/Placeholder/PlaceholderCharacter.cs.yaml` |
| `SceneBackground` | シーンアセットを追加読み込みし、RenderTextureへレンダリングした結果を背景アクターとして表示・トランジション制御する | `Runtime/Actor/SceneBackground.cs.yaml` |
| `VideoBackground` | VideoClipを使用して背景を表現する実装 | `Runtime/Actor/Video/VideoBackground.cs.yaml` |
| `VideoCharacter` | VideoClipを用いてキャラクターを表現する実装 | `Runtime/Actor/Video/VideoCharacter.cs.yaml` |
| `Live2DBackground` | Live2Dコントローラーを用いた背景アクターの実装（`#if NANINOVEL_ENABLE_LIVE2D`で条件コンパイル） | `Runtime/Actor/Live2D/Live2DBackground.cs.yaml` |
| `Live2DCharacter` | Live2Dモデルを用いたキャラクターアクターの表現と制御（条件コンパイルあり） | `Runtime/Actor/Live2D/Live2DCharacter.cs.yaml` |
| `SpineBackground` | SpineControllerを使用して背景を管理・表示するアクター（`#if NANINOVEL_ENABLE_SPINE`で条件コンパイル） | `Runtime/Actor/Spine/SpineBackground.cs.yaml` |
| `SpineCharacter` | Spineアニメーションキャラクターのアクター実装（条件コンパイルあり） | `Runtime/Actor/Spine/SpineCharacter.cs.yaml` |
| `DicedSpriteBackground` | SpriteDicing拡張機能を用いた背景アクターの表現（`#if SPRITE_DICING_AVAILABLE`で条件コンパイル） | `Runtime/Actor/DicedSprite/DicedSpriteBackground.cs.yaml` |
| `DicedSpriteCharacter` | SpriteDicing拡張機能を使用したキャラクターアクターの表現（条件コンパイルあり） | `Runtime/Actor/DicedSprite/DicedSpriteCharacter.cs.yaml` |
| `NarratorCharacter` | シーン上に視覚的表現を持たないナレーターキャラクターの状態管理とイベント通知を行う実装 | `Runtime/Actor/NarratorCharacter.cs.yaml` |
| `TransientBackground` | 外部でライフサイクルが管理される一時的な背景アクターの実装 | `Runtime/Actor/Transient/TransientBackground.cs.yaml` |
| `TransientCharacter` | 外部でライフサイクルが管理される一時的なキャラクターアクターの実装 | `Runtime/Actor/Transient/TransientCharacter.cs.yaml` |
| `UIChoiceHandler` | UIベースの選択肢ハンドラアクター。選択肢の表示・非表示・処理・コールバック実行を管理 | `Runtime/Actor/UIChoiceHandler.cs.yaml` |
| `TransientChoiceHandler` | 外部でライフサイクルを管理される一時的な選択肢ハンドラーアクター | `Runtime/Actor/Transient/TransientChoiceHandler.cs.yaml` |
| `UITextPrinter` | `ITextPrinterActor`インターフェースを実装し、`UITextPrinterPanel`を介してテキストメッセージの表示・管理・アニメーションを制御するアクター | `Runtime/Actor/UITextPrinter.cs.yaml` |
| `TransientUITextPrinter` | 外部でライフサイクルを管理される一時的なテキストプリンターアクター | `Runtime/Actor/Transient/TransientUITextPrinter.cs.yaml` |
| `BackgroundMatcher` | 背景スプライトのPPUをカメラサイズに合わせてスケーリングするマッチャー | `Runtime/Actor/Common/Background/BackgroundMatcher.cs.yaml` |
| `ICharacterActor` | シーン上のキャラクターアクターを表現するインターフェース。`LookDirection`プロパティと`ChangeLookDirection`メソッドを追加定義 | `Runtime/Actor/Common/Character/ICharacterActor.cs.yaml` |
| `IBackgroundActor` | シーン上の背景アクターを表すマーカーインターフェース。空のインターフェースで`IActor`の機能を継承 | `Runtime/Actor/Common/Background/IBackgroundActor.cs.yaml` |
| `IChoiceHandlerActor` | シーン上の選択肢ハンドラーアクターを表現するインターフェース | `Runtime/Actor/Common/ChoiceHandler/IChoiceHandlerActor.cs.yaml` |
| `ITextPrinterActor` | テキストメッセージの表示・フォーマット・段階的表示を制御するアクターの契約定義 | `Runtime/Actor/Common/TextPrinter/ITextPrinterActor.cs.yaml` |
| `AppearanceEvents` | 指定されたアクターに外見が適用・解除されたことをUnityイベントとして通知するコンポーネント | `Runtime/Actor/Common/AppearanceEvents.cs.yaml` |
| `BackgroundEvents` | `IBackgroundManager`のAPIと内部イベントをUnityEvent形式にラップするコンポーネント | `Runtime/Actor/Common/Background/BackgroundEvents.cs.yaml` |
| `CharacterEvents` | `ICharacterManager`のAPIをUnityEventにルーティングするMonoBehaviourコンポーネント | `Runtime/Actor/Common/Character/CharacterEvents.cs.yaml` |
| `ChoiceEvents` | `IChoiceHandlerManager`のAPIをUnityEventにルーティングするコンポーネント | `Runtime/Actor/Common/ChoiceHandler/ChoiceEvents.cs.yaml` |
| `PrinterEvents` | `ITextPrinterManager`のAPIとイベントをUnityEvent経由でルーティングするコンポーネント | `Runtime/Actor/Common/TextPrinter/PrinterEvents.cs.yaml` |

## 仕組みの流れ

### アクターの生成・初期化フロー

1. **設定の読み込み**: 各アクター種別ごとの`Configuration`（例: `BackgroundsConfiguration`, `CharactersConfiguration`）から、メタデータマップとデフォルト設定が読み込まれる（出典: `Runtime/Actor/Common/ActorManagerConfiguration.cs.yaml`）。
2. **アクターの追加要求**: シナリオコマンド（例: `@back`, `@char`）やAPIから`ActorManager.GetOrAddActor(id)`が呼び出される（出典: `Runtime/Actor/Common/ActorManager.cs.yaml`）。
3. **メタデータ解決**: `GetMetadataOrDefault`で該当アクターIDに対応するメタデータを取得。存在しない場合はデフォルトメタデータを利用（出典: `Runtime/Actor/Common/ActorManagerConfiguration.cs.yaml`）。
4. **実装型の決定**: `GetImplementationType`でメタデータの`Implementation`フィールドからアクターの具体的なクラス型を取得（出典: `Runtime/Actor/Common/ActorManager.cs.yaml`）。
5. **コンストラクタ実行**: `ConstructActor`で`Activator.CreateInstance`を用いてアクターインスタンスを生成。コンストラクタにはメタデータ、リソースローダー、設定などが注入される（出典: `Runtime/Actor/Common/ActorManager.cs.yaml`）。
6. **ゲームオブジェクトの生成**: アクターの`Initialize`メソッドで`CreateHostObject`を呼び出し、UnityのGameObjectを生成。`BuildActorGroup`でグループ名を決定し親オブジェクトを生成（出典: `Runtime/Actor/Common/MonoBehaviourActor.cs.yaml`）。
7. **リソース読み込み**: アクターの`Initialize`内で`AppearanceLoader`を使用してデフォルト外見のリソースを非同期読み込み（出典: `Runtime/Actor/Sprite/SpriteActor.cs.yaml`など）。
8. **状態の適用**: `OverwriteFromActor`でアクターの現在状態を`ActorState`に記録。保存された状態があれば`ApplyToActor`で復元（出典: `Runtime/Actor/Common/ActorState.cs.yaml`）。
9. **イベント発火**: `OnActorAdded`イベントが発行され、`AppearanceEvents`や`CharacterEvents`などの外部コンポーネントに通知（出典: `Runtime/Actor/Common/ActorManager.cs.yaml`, `Runtime/Actor/Common/AppearanceEvents.cs.yaml`）。

### アクターの状態変更フロー

1. **変更要求**: シナリオコマンドやAPIから`ChangeAppearance(id, appearance)`や`ChangePosition(pos)`などが呼び出される。
2. **リソースプリロード**: `ModifyActor.PreloadResources`で外見リソースの事前読み込みを試みる。リソースが見つからない場合でも例外はスローせず、警告に委ねる設計（出典: `Runtime/Actor/Common/ActorManager.cs.yaml`の該当箇所）。
3. **非同期アニメーション実行**: 各アクターの`Change*`メソッドが`Tween`と`AsyncToken`を受け取り、トゥイーンアニメーションを非同期的に実行（出典: `Runtime/Actor/Common/MonoBehaviourActor.cs.yaml`）。
4. **イベント発火**: 変更が適用されると`OnAppearanceChanged`、`OnPositionChanged`などの対応イベントが発火（出典: `Runtime/Actor/Common/IActor.cs.yaml`）。
5. **外部連携**: `AppearanceEvents`などが`previousAppearance`と現在の外見を比較し、`Enter`/`Exit`状態遷移を判定してUnityEventを発火（出典: `Runtime/Actor/Common/AppearanceEvents.cs.yaml`）。

### セーブ/ロードフロー

1. **セーブ時**: `ActorManager`の`SaveServiceState`が呼び出され、`GetActorState`で各アクターの状態を`ActorState`に保存。`CharacterManager`の場合はアバターパスのマッピングも保存（出典: `Runtime/Actor/Common/Character/CharacterManager.cs.yaml`）。
2. **ロード時**: `LoadServiceState`が呼び出され、保存された`ActorState`を`ApplyToActor`で各アクターに適用。`GameStateMap`経由で状態が復元される（出典: `Runtime/Actor/Common/ActorManager.cs.yaml`）。

## 拡張ポイント

### アクターのカスタム実装

| 拡張ポイント | 説明 | 出典 |
|-------------|------|------|
| `IActor`インターフェースの実装 | 独自アクターの型を定義可能 | `Runtime/Actor/Common/IActor.cs.yaml` |
| `ICharacterActor`、`IBackgroundActor`等の実装 | キャラクター、背景の個別契約 | 各インターフェースファイル |
| `MonoBehaviourActor`継承 | Unity GameObjectベースのアクターを拡張。`GetBehaviourTintColor`/`SetBehaviourTintColor`はabstractで実装必須 | `Runtime/Actor/Common/MonoBehaviourActor.cs.yaml` |
| `ActorManager.ConstructActor`（protected virtual） | カスタムアクターの生成ロジックをサブクラスで上書き可能 | `Runtime/Actor/Common/ActorManager.cs.yaml` |
| `ActorManager.GetImplementationType`（protected virtual） | メタデータから実装型を解決するロジックを拡張可能 | `Runtime/Actor/Common/ActorManager.cs.yaml` |
| アクター実装固有のvirtualメソッド | `SpriteActor.SetAppearance`、`GenericActor.SetAppearance`、`LayeredActor.RenderAppearance`、`Live2DActor.DrawLive2D`、`SpineActor.DrawSpine`、`VideoActor.SetAppearance`、`PlaceholderActor.SetAppearance`、`SceneBackground.GetOrLoadScene` など | 各実装ファイル |

### マネージャーと設定の拡張

| 拡張ポイント | 説明 | 出典 |
|-------------|------|------|
| `IActorManager<TActor, TState, TMeta, TConfig>`の実装 | ジェネリックパラメータ(TActor/TState/TMeta/TConfig)の差し替えにより完全なカスタム管理を実現 | `Runtime/Actor/Common/IActorManager.cs.yaml` |
| `ActorManagerConfiguration`の`MetadataMap`（abstract） | メタデータのID解決ロジックを拡張可能 | `Runtime/Actor/Common/ActorManagerConfiguration.cs.yaml` |
| `OrthoActorManager.GlobalSceneOrigin`（virtual） | シーン原点をカスタマイズ可能 | `Runtime/Actor/Common/OrthoActorManager.cs.yaml` |
| `OrthoActorManager.ZOffset`、`TopmostZPosition`（virtual） | Z軸深度制御のカスタマイズ | `Runtime/Actor/Common/OrthoActorManager.cs.yaml` |
| `CharacterManager.ArrangeCharacters`（virtual） | キャラクター配置アルゴリズムの差し替え | `Runtime/Actor/Common/Character/CharacterManager.cs.yaml` |
| `CharacterManager.HandleAuthorHighlighting`（virtual） | 話者強調処理のカスタマイズ | `Runtime/Actor/Common/Character/CharacterManager.cs.yaml` |
| `CharacterManager.InitializeAnchors`（virtual） | アンカー初期化ロジックの拡張 | `Runtime/Actor/Common/Character/CharacterManager.cs.yaml` |
| `CharacterManager.ConstructActor`（override可能） | キャラクター生成のカスタマイズ | `Runtime/Actor/Common/Character/CharacterManager.cs.yaml` |
| `ChoiceHandlerManager.PushSelectedChoice` / `PopSelectedChoice`（virtual） | 選択肢選択フローのカスタマイズ | `Runtime/Actor/Common/ChoiceHandler/ChoiceHandlerManager.cs.yaml` |
| `TextPrinterManager.Print`（virtual） | テキスト表示処理のカスタマイズ | `Runtime/Actor/Common/TextPrinter/TextPrinterManager.cs.yaml` |

### エディタと設定の拡張

| 拡張ポイント | 説明 | 出典 |
|-------------|------|------|
| `CustomMetadata<TActor>`の継承 | アクターエディタにカスタムデータコンテナを追加可能。`ActorMetadata.GetCustomData<TData>`でランタイムアクセス | `Runtime/Actor/Common/CustomMetadata.cs.yaml` |
| `ActorMetadata.Implementation`フィールド | アクターの実装型を動的に切り替え可能（設定画面から変更） | `Runtime/Actor/Common/ActorMetadata.cs.yaml`、深掘り回答`20260719_2156` |
| `BackgroundMetadata`/`CharacterMetadata`の`Poses`リスト | ジェネリック`GetPose<TState>`によりポーズ定義を拡張可能 | `Runtime/Actor/Common/Background/BackgroundMetadata.cs.yaml`、`Runtime/Actor/Common/Character/CharacterMetadata.cs.yaml` |
| 各Configurationのオーバーライド可能なプロパティ | `DefaultActorMetadata`、`ActorMetadataMap`、`GetSharedPose<TState>` | 各Configurationファイル |

### イベントシステムの拡張

| 拡張ポイント | 説明 | 出典 |
|-------------|------|------|
| `IActorManager.OnActorAdded`/`OnActorRemoved` | アクターライフサイクルの外部監視 | `Runtime/Actor/Common/IActorManager.cs.yaml` |
| 各アクターの`On*Changed`イベント | プロパティ変更の外部購読 | 各アクターインターフェース |
| `AppearanceEvents.HandleActorAdded`/`HandleAppearanceChanged`（public virtual） | 外見変更通知ロジックの置換 | `Runtime/Actor/Common/AppearanceEvents.cs.yaml` |
| `BackgroundEvents`、`CharacterEvents`、`ChoiceEvents`、`PrinterEvents`のvirtualメソッド | UnityEventルーティングのカスタマイズ | 各Eventsファイル |

### その他の拡張ポイント

| 拡張ポイント | 説明 | 出典 |
|-------------|------|------|
| `IActorAnchor`インターフェース実装 | 独自のアンカーポイント追跡ロジック | `Runtime/Actor/Common/ActorAnchor.cs.yaml` |
| `GenericActorBehaviour`の継承 | 汎用アクターのビヘイビアイベントを拡張 | `Runtime/Actor/Generic/GenericActorBehaviour.cs.yaml` |
| `LayeredActorBehaviour`の`CreateDrawer`（protected virtual） | レイヤー描画のカスタマイズ | `Runtime/Actor/Layered/LayeredActorBehaviour.cs.yaml` |
| `Live2DController`、`SpineController`のvirtualメソッド | Live2D/Spine固有の制御ロジック拡張 | 各コントローラーファイル |
| `TransientActor.InitializeTransientActor` / `DeinitializeTransientActor`（virtual） | 外部ライフサイクル管理アクターの初期化/終了処理拡張 | `Runtime/Actor/Transient/TransientActor.cs.yaml` |

## 制約・注意点

### アクター実装の制約

1. **アクター実装クラスのコンストラクタ署名に厳密な制約**: `ActorManager.GetAppearanceLoader`はリフレクションでコンストラクタ引数から`IResourceLoader`の型を推定し`Activator.CreateInstance`で生成するため、アクター実装クラスのコンストラクタは特定の引数パターンに従う必要がある（出典: `Runtime/Actor/Common/ActorManager.cs.yaml`）。

2. **Engineの初期化完了後に呼び出す必要**: `ActorManager`は`Engine.GetServiceOrErr`を使用しているため、Engineの初期化が完了していないと例外が発生する（出典: `Runtime/Actor/Common/ActorManager.cs.yaml`）。

3. **`ActorState`のシリアライズ制限**: `JsonUtility`を使用しているため、カスタムシリアライズ属性や複雑な型には非対応（出典: `Runtime/Actor/Common/ActorState.cs.yaml`）。

4. **`ActorPose<TState>`がデータ構造のみ**: 抽象クラスとして定義されているが、具体的なポーズ機能は継承先で実装が必要。`ChoiceHandlerMetadata.GetPose`と`TextPrinterMetadata.GetPose`は常に`null`を返す（出典: `Runtime/Actor/Common/ChoiceHandler/ChoiceHandlerMetadata.cs.yaml`、`Runtime/Actor/Common/TextPrinter/TextPrinterMetadata.cs.yaml`）。

### キャラクター固有の制約

5. **アバターテクスチャは初期化時に全ロード**: 非同期読み込みが不可能なため、`CharacterManager`初期化時に全てのアバターテクスチャが読み込まれる。多くのキャラクターがいる場合、メモリ消費と起動時間に注意（出典: `Runtime/Actor/Common/Character/CharacterManager.cs.yaml`）。

6. **話者強調処理の自動購読**: `CharacterManager.HandleAuthorHighlighting`は印刷イベントに自動購読され、話者に応じてポーズ変更とZ位置の入れ替えを行う。カスタム動作の場合はこのメソッドをオーバーライドするか、イベント購読を解除する必要がある（出典: `Runtime/Actor/Common/Character/CharacterManager.cs.yaml`）。

7. **GameStateに保存されるのはアバターパスのマッピングのみ**: キャラクターの状態は`ActorState`として保存されるが、アバターテクスチャ自体は毎回再読み込みが必要（出典: `Runtime/Actor/Common/Character/CharacterManager.cs.yaml`）。

### 背景固有の制約

8. **デフォルト実装は`PlaceholderBackground`**: `BackgroundMetadata`のコンストラクタで`Implementation = typeof(PlaceholderBackground)`が設定されるため、特に設定を変更しなければプレースホルダー背景が使用される（出典: `Runtime/Actor/Common/Background/BackgroundMetadata.cs.yaml`）。

9. **`SceneBackground`はビルド設定への追加が必須**: シーンアセットを追加読み込みするため、対象シーンをビルド設定に追加しておく必要がある。リソースプロバイダーは非対応（出典: `Runtime/Actor/SceneBackground.cs.yaml`）。

### レイヤーアクターの制約

10. **`LayeredActorBehaviour`の描画ロジックは委譲**: 実際の描画は`Drawer`と`Compositor`に委譲されており、`LayeredActorBehaviour`自体は状態管理とイベント通知が主責務（出典: `Runtime/Actor/Layered/LayeredActorBehaviour.cs.yaml`）。

11. **LayeredDrawerはカメラモードとレンダラーモードを分岐**: カメラモードではCulling Layerを動的に確保・解放し、static辞書で管理。`[RuntimeInitializeOnLoadMethod]`によりCulling Layerの借用状態をリセットする仕組みがある（出典: `Runtime/Actor/Layered/LayeredDrawer.cs.yaml`）。

### 条件コンパイル依存の実装

12. **Spine、Live2D、SpriteDicingは条件コンパイル**: これらの実装は`#if NANINOVEL_ENABLE_SPINE`、`#if NANINOVEL_ENABLE_LIVE2D`、`#if SPRITE_DICING_AVAILABLE`で制御されており、対応するパッケージがインストールされていないと使用不可（出典: 各実装ファイル）。

### 非同期処理の注意点

13. **プロパティセッターから非同期メソッドが`Forget()`で呼ばれる場合がある**: `SceneBackground`や`Live2DActor`では、プロパティに値を設定すると内部的に非同期の`Change*`メソッドが`Forget()`で呼ばれる。これにより同期的に見えて内部は非同期で動作するため、タイミングに注意（出典: `Runtime/Actor/SceneBackground.cs.yaml`、`Runtime/Actor/Live2D/Live2DActor.cs.yaml`）。

14. **同時変更時の競合防止**: `SpriteActor.ChangeAppearance`では`base.Appearance`の値をチェックし、古いリソースを`Release`してから新しい外見をロードする競合防止策が実装されている（出典: `Runtime/Actor/Sprite/SpriteActor.cs.yaml`）。

### その他の制約

15. **`NarratorCharacter`はアニメーションを処理しない**: コンストラクタの`CharacterMetadata`引数と`Change*`メソッドの`Tween`/`Transition`/`AsyncToken`引数がコード上で未使用。状態変更は即時反映と同期イベント通知のみを行う（出典: `Runtime/Actor/NarratorCharacter.cs.yaml`）。

16. **`TransientActor`は標準のアクター管理システムとは独立**: ライフサイクルが外部で管理され、`IActor.Initialize()`は`Obsolete`化されており`InitializeTransientActor`を使用する必要がある（出典: `Runtime/Actor/Transient/TransientActor.cs.yaml`）。

17. **`ActorAnchors`は`static`クラスで拡張不可**: 外部からの拡張ポイント（virtual/abstract/インターフェース）は定義されていない（出典: `Runtime/Actor/Common/ActorAnchors.cs.yaml`）。

## 情報不足の領域

1. **アクター実装の完全な種類一覧**: 提供された資料から確認できる実装は上記の通りだが、他にどのような実装が存在するかは資料外。特に「GenericBackgroundとは何で、リソースとして受け付ける型は何か」の問いに対しては、`GenericBackground.cs.yaml`の`[ActorResources(typeof(GenericBackgroundBehaviour), false)]`から`GameObject`（ルートに`GenericBackgroundBehaviour`がアタッチされたPrefab）を受け付けることが確認できるが、汎用性の全容は不明（深掘り回答`20260719_2140`より）。

2. **`@back`コマンドのリソース不足時のエラーログ**: `ModifyActor.PreloadResources`で`// don't throw here - we warn on missing appearances`とコメントされているが、具体的な警告ログの内容やログ出力箇所は資料に記載されていない（深掘り回答`20260720_0853`より）。

3. **アクター管理画面のエディタ実装**: `Naninovel/Resources/Backgrounds`などの専用エディタ画面の構造は、`AssetsEditor.cs`の汎用実装から推測できるが、具体的なレイアウトや操作手順の詳細な記述は不足（深掘り回答`20260719_2112`より）。

4. **Implementation変更時の型制約更新タイミング**: リソース登録画面の`ResourcesTypeConstraint`が`Implementation`変更後に動的に更新される仕組みが資料から確認できない。`MetadataEditor.SetEditedMetadata`で`HasResources`の更新は行われるが、`ResourcesTypeConstraint`の再評価ロジックは不明（深掘り回答`20260720_2206`より）。

5. **Bundle Parityの確認方法**: Addressables経由でのリソースローディングをエディタで確認する方法や、`Bundle Parity`（バンドル一致確認）の実装・手順に関する記述が資料に見つからない（深掘り回答`20260720_1013`より）。

6. **`ChoiceHandlerManager`の選択履歴管理の詳細**: `PickedChoices`辞書のシリアライズ方法や、`PlaybackSpot`単位の選択履歴管理の具体的な永続化戦略について、資料からは詳細が不明（`Runtime/Actor/Common/ChoiceHandler/ChoiceHandlerManager.cs.yaml`より）。

7. **アクターのレンダリングパイプライン互換性**: `OrthoActorMetadata`の`CustomTextureMaterial`と`CustomSpriteMaterial`が特定のシェーダープロパティを前提としている点、またURPとビルトインのPropertyID条件分岐が`LayeredRendererLayer`で行われている点は確認できるが、全アクター実装のレンダリングパイプライン互換性の総合的な情報は不足（`Runtime/Actor/Common/OrthoActorMetadata.cs.yaml`、`Runtime/Actor/Layered/LayeredRendererLayer.cs.yaml`より）。
