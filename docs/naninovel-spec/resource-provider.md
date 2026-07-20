好的，遵照您的指示，我将仅以提供的分析资料为根拠，为您撰写「リソース供給とAddressables」章节的内部仕様书。

# リソース供給とAddressables

## 概要

本領域は、Naninovelエンジンにおける全てのリソース（背景画像、キャラクタースプライト、BGM、スクリプト、プレハブなど）のライフサイクルを管理する基盤です。リソースの読み込み、キャッシュ、解放、および複数の供給源（Addressables、Resourcesフォルダ、ローカルファイルシステム、メモリ上）からの抽象的なアクセスを提供します (`Runtime/Resource/Provider/IResourceProvider.cs`)。コアとなるのは、リソースを非同期で読み込む`IResourceProvider`インターフェースと、それをラップし、パス解決や保持者管理を担う`IResourceLoader`の階層構造です (`Runtime/Resource/Loader/IResourceLoader.cs`)。UnityのAddressable Asset Systemは、主要なリソース供給源の一つとして、ランタイムとエディタの両方で深く統合されています。

## 主要クラスと責務

| クラス | 責務 | 出典 |
| :--- | :--- | :--- |
| `Asset` | UnityアセットをNaninovelリソースとして登録するためのメタデータ保持クラス。 | `Runtime/Resource/Asset/Asset.cs` |
| `AssetRegistry` | `Asset`キーの効率的なルックアップ（Guid/Prefix/Group辞書）を提供する。 | `Runtime/Resource/Asset/AssetRegistry.cs` |
| `Assets` | アセットの永続的なレジストリ（登録・削除・検索）への静的ファサード。 | `Runtime/Resource/Asset/Assets.cs` |
| `IResourceProvider` | リソースの読み込み・アンロード・存在確認・読み込み状態を管理するインターフェース。 | `Runtime/Resource/Provider/IResourceProvider.cs` |
| `ResourceProvider` | 非同期読み込み、キャッシュ管理、アンロードを統括する抽象ベースクラス。 | `Runtime/Resource/Provider/ResourceProvider.cs` |
| `AddressableResourceProvider` | Unity Addressablesシステムを用いてリソースの読み込みと解放を管理するプロバイダー。 | `Runtime/Resource/Provider/AddressableResourceProvider.cs` |
| `LocalResourceProvider` | ローカルファイルシステム上のリソースをスキャン・コンバート・読み込みするプロバイダー。 | `Runtime/Resource/Provider/LocalResourceProvider.cs` |
| `ProjectResourceProvider` | Unityプロジェクト内の`Resources/Naninovel`フォルダ配下のアセットを読み込むプロバイダー。 | `Runtime/Resource/Provider/ProjectResourceProvider.cs` |
| `VirtualResourceProvider` | インメモリにリソースを保持する一時記憶用プロバイダー。 | `Runtime/Resource/Provider/VirtualResourceProvider.cs` |
| `IResourceLoader` / `IResourceLoader<TResource>` | 複数の`IResourceProvider`にわたってリソース管理（パス解決、読み込み、保持/解放、更新）を行うインターフェース。 | `Runtime/Resource/Loader/IResourceLoader.cs` |
| `ResourceLoader<TResource>` | 優先度付きの`ProvisionSource`リスト経由で非同期読み込み・解放・保持者管理を行うジェネリックリソースローダー。 | `Runtime/Resource/Loader/ResourceLoader.cs` |
| `LocalizableResourceLoader<TResource>` | リソースのローカライズ版読み込みとロケール変更時の自動リロードを管理するローダー。 | `Runtime/Resource/Loader/LocalizableResourceLoader.cs` |
| `ResourceLoaderConfiguration` | シリアライズ可能なリソースローダーの構成データを保持し、ローダーインスタンスを生成するファクトリクラス。 | `Runtime/Resource/Loader/ResourceLoaderConfiguration.cs` |
| `IResourceConverter` | 生バイト列を`UnityEngine.Object`に変換するためのインターフェース。 | `Runtime/Resource/Converters/IResourceConverter.cs` |
| `IResourceProviderManager` | リソースプロバイダーの初期状態確認、取得、収集を管理するインターフェース。 | `Runtime/Resource/Manager/IResourceProviderManager.cs` |
| `ResourceProviderManager` | リソースプロバイダーのライフサイクル管理、遅延初期化、およびUnityオブジェクトの保持/解放カウント追跡を行うManager。 | `Runtime/Resource/Manager/ResourceProviderManager.cs` |
| `ResourceProviderConfiguration` | リソースプロバイダーの動作設定（`UseAddressables`等）と読み込みポリシーを管理する設定クラス。 | `Runtime/Resource/Manager/ResourceProviderConfiguration.cs` |
| `Resource<TResource>` | 特定のUnity Object型に特化した型安全なリソースラッパークラス。 | `Runtime/Resource/Resource.cs` |

## 仕組みの流れ

1.  **設定とローダーの生成**: エンジン起動時、`ResourceLoaderConfiguration`クラスが`ResourceProviderConfiguration`の設定（例: `UseAddressables`）と`IResourceProviderManager`を基に、`ResourceLoader<TResource>`または`LocalizableResourceLoader<TResource>`のインスタンスを生成します (`Runtime/Resource/Loader/ResourceLoaderConfiguration.cs`)。

2.  **リソース読み込み要求**: アクター管理やオーディオ管理などの各機能が、生成された`ResourceLoader`に対してリソースパスを指定して読み込みを要求します。

3.  **プロバイダーへの委譲**: `ResourceLoader`は、内部に持つ優先度付きの`ProvisionSource`リストを順に評価し、最初にリソースを提供できる`IResourceProvider`に非同期読み込みを委譲します (`Runtime/Resource/Loader/ResourceLoader.cs`, `ProvisionSource`)。

4.  **Providerによるリソース取得**: 各Providerは独自の方法でリソースを取得します。
    - **AddressableResourceProvider**: Addressablesシステムの`Addressables.LoadAssetAsync`を呼び出し、結果を`Resource`でラップします (`Runtime/Resource/Provider/AddressableResourceProvider.cs`)。コンストラクタで`Addressables.ResourceLocators`をスキャンし、内部マッピングを構築します。
    - **ProjectResourceProvider**: `Resources.LoadAsync`を呼び出し、`Resources/Naninovel`フォルダから非同期読み込みを行います (`Runtime/Resource/Provider/ProjectResourceProvider.cs`)。
    - **LocalResourceProvider**: ローカルファイルシステムからファイルを読み込み、登録された`IResourceConverter`を用いて生バイト列を`UnityEngine.Object`に変換します (`Runtime/Resource/Provider/LocalResourceProvider.cs`)。

5.  **キャッシュと保持者管理**: `ResourceProvider`は読み込んだリソースを内部的にキャッシュします (`Runtime/Resource/Provider/ResourceProvider.cs`)。`ResourceLoader`は`IHoldersTracker`を使用してリソースの保持者を追跡し、全ての保持者が解放された際にのみリソースのアンロードをProviderに要求します (`Runtime/Resource/Loader/ResourceLoader.cs`, `LoadedResource`クラス)。

6.  **エディタ環境**: エディタ実行時は、`ResourceProviderConfiguration.MasterProvider`が`EditorProvider`（`EditorResourceProvider`）に設定され、`AssetDatabase`経由でアセットを直接読み込みます (`Runtime/Resource/Manager/ResourceProviderConfiguration.cs`, `Editor/Resource/EditorResourceProvider.cs`)。

## 拡張ポイント

自作基盤から差し替え・拡張できる箇所は以下の通りです。

- **カスタムリソースプロバイダーの追加**: `IResourceProvider`インターフェースを実装し、`ResourceProviderManager`の設定（`ResourceProviderConfiguration`の型名リスト）に追加することで、新しいリソース供給源（例: ネットワークストリーミング、データベース）を統合できます (`Runtime/Resource/Provider/IResourceProvider.cs`, `Runtime/Resource/Manager/ResourceProviderManager.cs`の`InitializeProvider`メソッド)。

- **リソースローダーのカスタマイズ**: `ResourceLoader<TResource>`の多数の仮想メソッド（`Load`, `Hold`, `Release`, `Reload`等）をオーバーライドし、読み込み前後処理や独自のキャッシュ戦略を実装できます (`Runtime/Resource/Loader/ResourceLoader.cs`)。

- **リソースコンバーターの登録**: `IResourceConverter`インターフェースを実装し、`LocalResourceProvider`に登録することで、対応するファイル形式を追加できます (`Runtime/Resource/Converters/IResourceConverter.cs`, `Runtime/Resource/Provider/LocalResourceProvider.cs`の`AddConverter`メソッド)。

- **ローカライズリソースローダーの拡張**: `LocalizableResourceLoader<TResource>`の`InitializeProvisionSources()`や`HandleLocaleChanged()`をオーバーライドすることで、ローカライズリソースの供給元構築やロケール変更時の動作をカスタマイズできます (`Runtime/Resource/Loader/LocalizableResourceLoader.cs`)。

- **エディタ用Addressables管理の差し替え**: `IAddressables`インターフェースを実装し、DIコンテナで差し替えることで、Editor用のAddressables管理ロジックをカスタマイズできます (`Editor/Resource/Addressables/IAddressables.cs`)。

- **仮想リソースプロバイダーの利用**: `VirtualResourceProvider`を使用して、動的に生成したリソースをランタイムに提供できます (`Runtime/Resource/Provider/VirtualResourceProvider.cs`)。

- **ビルドパイプラインフック**: `IPreprocessBuildWithReport` / `IPostprocessBuildWithReport`インターフェースの実装、または`BuildProcessor`のフックにより、ビルド前後のリソース処理をカスタマイズできます (`Editor/Resource/ProjectResourcesBuildProcessor.cs`)。

- **アクターリソース型の制約**: `AssetsEditor`の`ResourcesTypeConstraint`プロパティをオーバーライドすることで、リソース登録画面のObject欄が受け付ける型を制御できます (`Editor/Editors/Settings/ResourcefulSettings.cs`)。

## 制約・注意点

- **Addressables未導入時のフェイルオーバー**: Addressablesパッケージがプロジェクトに存在しない場合、エディタの`IAddressables`実装は`NullAddressables`（NOP実装）にフォールバックします。また、ビルド時は`UseAddressables`が無効の場合、リソースは一時的に`Resources`フォルダにコピーされるフォールバックが実装されています (`Editor/Resource/Addressables/NullAddressables.cs`, `Editor/Resource/BuildProcessor.cs`)。

- **コンパイル条件分岐**: `AddressableResourceProvider`関連のコードは`ADDRESSABLES_AVAILABLE`マクロによる条件コンパイル対象であり、Addressablesが導入されていない環境ではコンパイルされません (`Runtime/Resource/Provider/AddressableResourceProvider.cs`)。

- **パフォーマンス上の注意点**:
    - `AssetRegistry.Unregister`の削除処理は`O(N)`の線形探索コストがかかります (`Runtime/Resource/Asset/AssetRegistry.cs`)。
    - `Assets`クラスは静的ファサードであり、内部で`ListPool`を使用してメモリ割り当てを最適化していますが、大規模なリソース操作時には注意が必要です (`Runtime/Resource/Asset/Assets.cs`)。
    - `ProjectResources`クラスは`virtual`メンバーやインターフェース実装がなく、外部からの拡張は不可能です (`Runtime/Resource/Provider/ProjectResources.cs`)。

- **エディタとビルド環境の非対称性**: エディタ実行時は常に`EditorResourceProvider`が使用され、`AddressableResourceProvider`を強制的に使用することはできません。そのため、**Bundle Parity（バンドル版との動作一致）の確認はエディタでは行えず、プレイヤービルドが必要**です (`Runtime/Resource/Manager/ResourceProviderConfiguration.cs`, `深掘り回答: 20260720_1013`)。また、`ResourceLoader`にはエディタ環境での再読み込みをスキップする特殊な分岐が存在します (`Runtime/Resource/Loader/ResourceLoader.cs`)。

- **各コンバーターの実装上の固定値**:
    - `TxtToTextAssetConverter`はUTF-8エンコーディングが固定でハードコードされており、Shift_JIS等には対応しません (`Runtime/Resource/Converters/TxtToTextAssetConverter.cs`)。
    - `WavToAudioClipConverter`はWAVヘッダーサイズを444バイトとして固定していますが、通常は44バイトであるため、実装上の誤記または特殊フォーマット対応の可能性があります。PCM16 44100Hzステレオのみに対応し、拡張ポイントはありません (`Runtime/Resource/Converters/WavToAudioClipConverter.cs`, `深掘り回答: 20260719_1524`)。

- **アクターリソース型制約の自動更新**: `Implementation`を変更しても、リソース登録画面のObject欄の型制約（`ResourcesTypeConstraint`）は自動的には更新されません。更新には`MetadataEditor`の再評価や`AssetEditor.DrawGUILayout`の再描画が必要で、特定の条件下ではObject欄の描画がスキップされる場合があります (`Editor/Editors/ActorMetadata/MetadataEditor.cs`, `深掘り回答: 20260719_2206`)。

- **エディタツールの制約**:
    - `AssetDropHandler`は`DistinctBy`メソッドを使用しており、.NET 6以降のランタイムまたは同等の拡張メソッドが必要です (`Editor/Resource/Asset/AssetDropHandler.cs`)。
    - `AssetsEditor`は静的フィールドでオブジェクトキャッシュを保持するため、複数グループの同時編集時にキャッシュの整合性に注意が必要です (`Editor/Resource/Asset/AssetsEditor.cs`)。
    - `AssetsAutoSaver`のイベント解除処理は明示的に実装されていません (`Editor/Resource/Asset/AssetsAutoSaver.cs`)。

## 情報不足の領域

- **Audio関連の拡張**: 提供された資料には、HCA等の独自コーデックに対応するためのインターフェースや設定項目、コーデック差し替えの拡張口は記述されていません。Audioリソースの読み込みはリソースローダーを経由した`AudioClip`のロードに限定されています (`深掘り回答: 20260719_1524`)。
- **BGMダッキング**: ボイス再生時にBGM音量を自動的に下げるいわゆる「ダッキング」機能の実装は、提供されたソースコードには存在しません (`深掘り回答: 20260719_1524`)。
- **ビルド成果物の出力先**: Addressablesバンドルビルドの成果物出力先パスは、提供されたソース範囲では特定できません。Addressablesパッケージ側の設定に委ねられています (`深掘り回答: 20260720_0957`)。
- **Implementation変更時のリソース型制約自動更新**: `ActorMetadata`の`Implementation`変更に連動して、リソース登録画面の型制約（`ResourcesTypeConstraint`）が自動的に更新されるかどうかのロジックは、提供されたソース範囲では確認できません。現状は手動での操作や再描画が必要と推測されます (`深掘り回答: 20260719_2206`)。
- **その他のシステム**: 本資料は主にリソース供給とAddressablesに関するファイルをカバーしています。アクター実装（SpriteBackground等）の内部動作や、オーディオマネージャー、セーブ/ロードシステムなど、他のサブシステムの詳細なリソース読み込み連携は、本資料の範囲外です。
