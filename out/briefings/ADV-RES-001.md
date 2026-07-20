# ブリーフィング: ADV-RES-001

## タスクに関係するシンボルと事実

- **AddressableResourceProvider** (`Runtime/Resource/Provider/AddressableResourceProvider.cs`): Unity Addressablesシステムを用いてリソースの読み込みと解放を管理する / 状態保持：あり / 拡張ポイント：LoadObject (protected override), DisposeResource (protected override)
- **Addressables** (`Editor/Resource/Addressables/Addressables.cs`): Unity Addressable Asset SystemのEditor用APIを抽象化・委譲するファサード / 状態保持：なし / 拡張ポイント：IAddressables インターフェースによる実装の差し替え、#if ADDRESSABLES_AVAILABLE コンパイルフラグによる実装の切り替え
- **AddressablesLabeler** (`Editor/Resource/Addressables/AddressablesLabeler.cs`): シナリオスクリプトを解析し、コマンドパラメータから参照されるリソースパスを特定してAddressablesエントリにスクリプトベースのラベルを付与する / 状態保持：なし / 拡張ポイント：なし
- **UnityAddressables** (`Editor/Resource/Addressables/UnityAddressables.cs`): Unity Addressablesパッケージ利用時のリソース登録・管理・ビルド実行クラス / 状態保持：あり / 拡張ポイント：IAddressablesインターフェースの実装（Naninovelのアドレスブル管理システムへの差し替えポイント）
- **ResourceProviderManager** (`Runtime/Resource/Manager/ResourceProviderManager.cs`): リソースプロバイダーのライフサイクル管理、遅延初期化、およびUnityオブジェクトの保持/解放カウント追跡 / 状態保持：あり / 拡張ポイント：Configuration プロパティ (virtual)、ProviderByType / HoldersByObj 辞書フィールド (protected virtual)、InitializeService / ResetService / DestroyService (virtual)、GetProvider / CollectProviders / IsProviderInitialized (virtual)、Hold / Release / CountHolders (virtual)、InitializeProjectProvider / InitializeAddressableProvider / InitializeLocalProvider (protected virtual)、InitializeProvider(string type) (protected virtual - 文字列型名に基づくプロバイダー生成ファクトリで設定からカスタム型名を指定可能)、GetHolders(Object) (protected virtual)
- **ResourceProviderConfiguration** (`Runtime/Resource/Manager/ResourceProviderConfiguration.cs`): リソースプロバイダーの動作設定と読み込みポリシーを管理する設定クラス / 状態保持：あり / 拡張ポイント：MasterProvider プロパティのオーバーライド、EditorProvider 静的フィールドへの外部代入、[EditInProjectSettings] 属性によるエディタ設定
- **ResourceLoaderConfiguration** (`Runtime/Resource/Loader/ResourceLoaderConfiguration.cs`): シリアライズ可能なリソースローダーの構成データを保持し、ResourceLoaderやLocalizableResourceLoaderのインスタンスを生成するためのファクトリクラス / 状態保持：なし / 拡張ポイント：ProviderTypesフィールドによるリソースプロバイダーの順序と種類の設定、PathPrefixフィールドによるリソースパスプレフィックスのカスタマイズ、ジェネリックファクトリメソッド(CreateFor, CreateLocalizableFor)によるローダー生成ロジックの拡張
- **BuildProcessor** (`Editor/Resource/BuildProcessor.cs`): ビルド前後のリソース準備・クリーンアップとビルドパイプラインのフック管理 / 状態保持：あり / 拡張ポイント：ResourceProviderConfiguration.EnableBuildProcessing によるビルド処理の有効/無効設定、ResourceProviderConfiguration.UseAddressables によるアドレス可能システムの使用切り替え、BuildPlayerWindow.RegisterBuildPlayerHandler によるUnity標準ビルドフローのカスタムフック
- **ResourcesBuilder** (`Editor/Resource/ResourcesBuilder.cs`): Naninovelリソースのビルド準備、処理、およびクリーンアップを管理するビルドパイプラインクラス / 状態保持：あり / 拡張ポイント：なし
- **EditorResourceProvider** (`Editor/Resource/EditorResourceProvider.cs`): エディタ環境でAssetsに登録されたリソースを読み込み、Naninovelのリソースプロバイダとして動作する / 状態保持：あり / 拡張ポイント：ResourceProvider.LoadObject (override)、ResourceProvider.DisposeResource (override)、ResourceProviderConfiguration.EditorProviderへの設定注入
- **JpgOrPngToTextureConverter** (`Runtime/Resource/Converters/JpgOrPngToTextureConverter.cs`): PNG/JPG画像ファイルをUnityのTexture2Dに変換するリソースコンバータ / 状態保持：なし / 拡張ポイント：IResourceConverterインターフェースの実装により、リソース変換パイプラインでの差し替え・登録が可能
- **WavToAudioClipConverter** (`Runtime/Resource/Converters/WavToAudioClipConverter.cs`): .wavファイルの生バイトデータをAudioClipに変換するリソースコンバーター / 状態保持：なし / 拡張ポイント：なし

## 指示書の受け入れ条件に直接関係する事実

- **背景1枚をAddressables経由のAssetBundleからロードして表示するPlayModeテスト** 
  - PNG/JPG画像をTexture2Dに変換する `JpgOrPngToTextureConverter` は、Texture2Dを2x2で初期化後に `LoadImage` で実際の画像データとサイズを適用する（`Runtime/Resource/Converters/JpgOrPngToTextureConverter.cs`）。
- **ボイス1本をAddressables経由のAssetBundleからロードして再生するPlayModeテスト** 
  - WAVファイルをAudioClipに変換する `WavToAudioClipConverter` は、コード内のWAVヘッダーサイズを444バイト（通常は44バイト）として固定して実装されており、PCM16 44100Hzステレオのみに対応している（`Runtime/Resource/Converters/WavToAudioClipConverter.cs`）。
- **ResourceProviderをAddressablesへ切り替える公式手順**
  - `ResourceProviderManager` の初期化、および `AddressableResourceProvider` のコンパイルには `ADDRESSABLES_AVAILABLE` 条件コンパイルマクロが使用されている（`Runtime/Resource/Manager/ResourceProviderManager.cs`、`Runtime/Resource/Provider/AddressableResourceProvider.cs`）。
  - `ResourceLoaderConfiguration` のリソースプロバイダー設定のデフォルト値は `ResourceProviderConfiguration.AddressableTypeName` および `ProjectTypeName` を参照している（`Runtime/Resource/Loader/ResourceLoaderConfiguration.cs`）。
  - `ResourceProviderConfiguration` は組み込みプロバイダーの型名をアセンブリ修飾文字列として定数で保持している（`Runtime/Resource/Manager/ResourceProviderConfiguration.cs`）。
- **AuthoringMode（Editor直接参照）とBundle実機動作の切替方法**
  - `ResourceProviderConfiguration` の `MasterProvider` は、エディタ実行時に `EditorProvider`（`EditorResourceProvider`）を返す設計になっている（`Runtime/Resource/Manager/ResourceProviderConfiguration.cs`、`Editor/Resource/EditorResourceProvider.cs`）。
  - `BuildProcessor` および `ResourcesBuilder` は `ResourceProviderConfiguration.UseAddressables` の設定値やAddressablesパッケージの利用可否に応じて、アドレス可能システムの使用切り替えと、未対応時のResourcesフォルダへのコピーを分岐する処理を実装している（`Editor/Resource/BuildProcessor.cs`、`Editor/Resource/ResourcesBuilder.cs`）。

## 情報が不足している領域

- **NaninovelにおけるAddressables連携の「公式手順」のドキュメントおよび仕様テキスト**（分析資料には連携に関連するクラスのメタデータは記載されているが、外部ドキュメントや移行手順書自体は含まれていない）
- **「AuthoringMode」と「Bundle実機動作」をエディタ上で明示的に切り替えるための、Unityインスペクタ上の具体的な操作手順、または対応する設定項目やチェックボックスの名称**（分析資料にはプログラム上の分岐ロジックや関連変数は定義されているが、エディタUIとしての操作手順は記載されていない）
- **PlayModeテストを実装するためのテストフレームワークの仕様、および背景・ボイスアセットのロードと表示・再生を検証するためのテストコード記述方法**（分析資料はソースコードのクラス構造解析のみであり、テスト環境やテストコードの実装に必要なヘルパークラス、アサーション方法、および具体的なフォルダ構造などは記載されていない）
- **AssetBundleビルド時の具体的なAddressablesグループ設定や、ボイスと背景を個別のバンドルに分離するための具体的な設定手順**（分析資料にはスクリプトを解析してラベルを付与する `AddressablesLabeler` の情報は存在するが、最終的なアセットバンドルのビルド設定や物理的な構成手順は記載されていない）
