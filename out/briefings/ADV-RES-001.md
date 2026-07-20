# ブリーフィング: ADV-RES-001

## タスクに関係するシンボルと事実

- **AddressableResourceProvider** (`Runtime/Resource/Provider/AddressableResourceProvider.cs.yaml`): Unity Addressablesシステムを用いてリソースの読み込みと解放を管理するプロバイダー。 / 状態保持：有 / 拡張ポイント：`LoadObject` (protected override), `DisposeResource` (protected override)。
- **ResourceProviderConfiguration** (`Runtime/Resource/Manager/ResourceProviderConfiguration.cs.yaml`): リソースプロバイダーの動作設定（`UseAddressables`等）と読み込みポリシーを管理する設定クラス。 / 状態保持：有 / 拡張ポイント：`MasterProvider`プロパティのオーバーライド、`EditorProvider`静的フィールドへの外部代入、`[EditInProjectSettings]`属性によるエディタ設定。
- **ResourceProviderManager** (`Runtime/Resource/Manager/ResourceProviderManager.cs.yaml`): リソースプロバイダーのライフサイクル管理、遅延初期化、およびUnityオブジェクトの保持/解放カウント追跡を担うマネージャー。 / 状態保持：有 / 拡張ポイント：`Configuration`プロパティ (virtual)、`ProviderByType` / `HoldersByObj`辞書フィールド (protected virtual)、`InitializeService` / `ResetService` / `DestroyService` (virtual)、`GetProvider` / `CollectProviders` / `IsProviderInitialized` (virtual)、`Hold` / `Release` / `CountHolders` (virtual)、`InitializeProjectProvider` / `InitializeAddressableProvider` / `InitializeLocalProvider` (protected virtual)、`InitializeProvider(string type)` (protected virtual - 文字列型名に基づくプロバイダー生成ファクトリ)、`GetHolders(Object)` (protected virtual)。
- **ResourceLoaderConfiguration** (`Runtime/Resource/Loader/ResourceLoaderConfiguration.cs.yaml`): シリアライズ可能なリソースローダーの構成データを保持し、ローダーインスタンスを生成するファクトリクラス。 / 状態保持：無 / 拡張ポイント：`ProviderTypes`フィールドによるリソースプロバイダーの順序と種類の設定、`PathPrefix`フィールドによるリソースパスプレフィックスのカスタマイズ、ジェネリックファクトリメソッド(`CreateFor`, `CreateLocalizableFor`)によるローダー生成ロジックの拡張。
- **EditorResourceProvider** (`Editor/Resource/EditorResourceProvider.cs.yaml`): エディタ環境でAssetsに登録されたリソースを読み込み、Naninovelのリソースプロバイダとして動作するクラス。 / 状態保持：有 / 拡張ポイント：`ResourceProvider.LoadObject` (override), `ResourceProvider.DisposeResource` (override), `ResourceProviderConfiguration.EditorProvider`による設定注入。
- **NullAddressables** (`Editor/Resource/Addressables/NullAddressables.cs.yaml`): `IAddressables`インターフェースのヌルオブジェクトパターン実装。Addressablesパッケージがプロジェクトに存在しない場合のフォールバック。 / 状態保持：無 / 拡張ポイント：なし。
- **AudioManager** (`Runtime/Audio/AudioManager.cs.yaml`): BGM、SE、ボイスの再生・停止・音量制御およびステート管理。 / 状態保持：有 / 拡張ポイント：`IAudioManager`実装の差し替え、`AudioConfiguration`による設定カスタマイズ（`AudioPlayer`、`AudioLoader`、`VoiceLoader`、`VoiceOverlapPolicy`の差し替え）、`IResourceLoader`プロパティでのリソース読み込みロジック差し替え、virtualメソッド・イベントのオーバーライド（`InitializeService`、`ResetService`、`OnPlayBgm`等）、`GetGroup`によるAudioMixerGroupの動的取得。
- **WavToAudioClipConverter** (`Runtime/Resource/Converters/WavToAudioClipConverter.cs.yaml`): .wavファイルの生バイトデータをAudioClipに変換するリソースコンバーター。 / 状態保持：無 / 拡張ポイント：なし。

## 指示書の受け入れ条件に直接関係する事実

- **`analysis.yaml` に記載する「(1) ResourceProviderをAddressablesへ切り替える公式手順」** → `ResourceProviderConfiguration.UseAddressables` 設定項目が存在し、これを有効化することで `ResourceProviderManager` サービスが Addressables プロバイダーの初期化（`InitializeAddressableProvider`）を条件コンパイル（`ADDRESSABLES_AVAILABLE`）の成否に応じて実行する。デフォルトの `ProviderTypes` 設定値は `AddressableTypeName` と `ProjectTypeName` を参照している（`Runtime/Resource/Manager/ResourceProviderConfiguration.cs.yaml`, `Runtime/Resource/Manager/ResourceProviderManager.cs.yaml`, `Runtime/Resource/Loader/ResourceLoaderConfiguration.cs.yaml`, 仕様書: resource-provider.md）。
- **`analysis.yaml` に記載する「(2) AuthoringMode（Editor直接参照）とBundle実機動作の切替方法」** → エディタ実行時は、`ResourceProviderConfiguration.MasterProvider` が常に `EditorResourceProvider` を返すようにハードコードされている。そのため、エディタ上で `AddressableResourceProvider` を強制使用しての「Bundle Parity（バンドル版との動作一致）」の動作確認は行えず、動作切替と確認にはプレイヤービルドが必要である（仕様書: engine.md 「制約・注意点」, 仕様書: resource-provider.md 「制約・注意点」）。
- **背景1枚をAddressables経由のAssetBundleからロードしてNaninovel上に表示するPlayModeテスト** → アセットの読み込み要求時、`ResourceLoader` は優先度付きの `ProvisionSource` リストを順に評価し、最初にリソースを提供できる `IResourceProvider`（Addressables有効時は `AddressableResourceProvider`）に非同期読み込みを委譲してロードする（仕様書: resource-provider.md）。
- **ボイス1本をAddressables経由のAssetBundleからロードしてNaninovel上で再生するPlayModeテスト** → ボイス再生時、`AudioManager` は `VoiceLoader` プロパティ（`IResourceLoader`）を介してリソースを非同期ロードする。また、音声コンバーターである `WavToAudioClipConverter` はPCM16 44100Hzステレオのみに対応し、WAVヘッダーサイズを444バイトとして固定処理する（仕様書: audio.md, `Runtime/Resource/Converters/WavToAudioClipConverter.cs.yaml`）。
- **Unityコンパイルが -batchmode で成功する、および Assets/Vendor/ 以下のファイルに対するGit差分が存在しない** → Addressablesパッケージがプロジェクトに存在しない場合、エディタの `IAddressables` 実装はnoop実装である `NullAddressables` にフォールバックし、`AddressableResourceProvider` 関連コードは `ADDRESSABLES_AVAILABLE` マクロによって条件コンパイル対象外となるため、エラーを発生させずにコンパイルが成功する。これにより `Assets/Vendor/` 以下の外部コードを変更する必要がない（仕様書: resource-provider.md 「制約・注意点」, `Editor/Resource/Addressables/NullAddressables.cs.yaml`）。

## 関係する制約・既知の罠

- **エディタ再生時のAddressables強制ロード不可（最大の罠）**  
  `ResourceProviderConfiguration.MasterProvider` はエディタ実行時に常に `EditorProvider` を返すようにハードコードされている。エディタ再生時に `AddressableResourceProvider` を強制的に使用することは不可能であり、動作検証にはプレイヤービルドが必須となる（仕様書: engine.md 「制約・注意点」, 仕様書: resource-provider.md 「制約・注意点」）。
- **WavToAudioClipConverterの仕様制限**  
  `WavToAudioClipConverter` はWAVヘッダーサイズを444バイトとして固定してデコードする。PCM16 44100Hzステレオのみに対応しており、外部からの拡張ポイントやオーバーライドによる動作修正は不可能（仕様書: resource-provider.md 「制約・注意点」, `Runtime/Resource/Converters/WavToAudioClipConverter.cs.yaml`）。
- **オーディオ圧縮フォーマットおよびコーデック差し替えの不可**  
  標準で読み込み可能なのはUnity標準の `AudioClip` のみ。HCA等の圧縮フォーマット対応や、コーデックを差し替えるための拡張口（インターフェースや設定項目）は提供されていない（仕様書: audio.md 「制約・注意点」, 仕様書: resource-provider.md 「情報不足の領域」）。
- **ボイスダッキング非対応**  
  ボイス再生時にBGMの音量を自動で下げるダッキング機能は、システムに実装されていない（仕様書: audio.md 「制約・注意点」, 仕様書: resource-provider.md 「情報不足の領域」）。
- **コンパイル条件分岐**  
  `AddressableResourceProvider` 関連のコードは `ADDRESSABLES_AVAILABLE` マクロによる条件コンパイル対象となっているため、マクロが定義されていない環境ではコンパイルされない（仕様書: resource-provider.md 「制約・注意点」, `Runtime/Resource/Provider/AddressableResourceProvider.cs.yaml`）。
- **禁止パスの指定**  
  タスク指示書により `Assets/Vendor/**`、`Assets/AdvPlatform/Runtime/Audio/**`、`Assets/AdvPlatform/Runtime/Save/**` などの変更が禁止されている（タスク指示書）。

## 情報が不足している領域

- **Addressablesバンドルビルドの成果物出力先**  
  Naninovelのビルドプロセスにおいて、Addressablesアセットバンドルの具体的な出力先パスは提供された資料からは特定できない。Addressablesパッケージ側のデフォルト設定に依存しているとされる（仕様書: resource-provider.md 「情報不足の領域」）。
- **エディタ再生時にEditorResourceProviderをバイパスしてAddressables経由でロードする裏手順の有無**  
  提供された仕様書やコード分析YAMLには、プレイヤービルドを行わずにエディタ上でAddressables動作（アセットバンドル経由のロード）を検証する公式手段やバイパス経路は記述されていない（仕様書: engine.md 「制約・注意点」, 仕様書: audio.md 「情報不足の領域」）。
- **ボイス再生用AudioSourceのプーリング制御詳細**  
  ボイス再生時に `authorId` に基づいて生成される `AudioSource`（`GetOrInstantiateAuthorSource`）の、具体的なプーリング上限数や不要になったソースの破棄タイミング・解放ロジックの詳細（仕様書: audio.md 「制約・注意点」）。
