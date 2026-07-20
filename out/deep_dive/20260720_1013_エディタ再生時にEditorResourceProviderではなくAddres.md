# 質問: エディタ再生時にEditorResourceProviderではなくAddressables経由でリソースをロードさせる方法(Bundle Parityの確認方法)はあるか。ResourceProviderConfigurationのどの設定値がMasterProviderとEditorProviderの選択に影響するか。エディタでBundle動作を確認できない場合、確認にはプレイヤービルドが必要か



提供されたソースコードのみを根拠に、各質問に回答します。

### 1. エディタ再生時にEditorResourceProviderではなくAddressables経由でリソースをロードさせる方法
**このソース範囲には該当する実装が見つからない**
`ResourceProviderConfiguration.cs`の`MasterProvider`プロパティは常に`EditorProvider`を返すようにハードコードされており（`public virtual IResourceProvider MasterProvider => EditorProvider;`）、エディタ実行時に`EditorResourceProvider.cs`の`InjectSelf`メソッドが`[RuntimeInitializeOnLoadMethod]`属性により自動的に`ResourceProviderConfiguration.EditorProvider`に`EditorResourceProvider`のインスタンスを代入します（`ResourceProviderConfiguration.EditorProvider = new EditorResourceProvider();`）。
Addressables経由でロードさせるための切り替えフラグや設定値はソース内に定義されておらず、エディタ再生時のProvider選択を変更する手段は提供されていません。

### 2. ResourceProviderConfigurationのどの設定値がMasterProviderとEditorProviderの選択に影響するか
**このソース範囲には該当する実装が見つからない**
`ResourceProviderConfiguration.cs`に定義されている設定値（`ResourcePolicy`、`LazyBuffer`、`EnableBuildProcessing`、`UseAddressables`、`AutoBuildBundles`、`LabelByScripts`、`LocalRootPath`、`VideoStreamExtension`、`ReloadScripts`など）は、いずれも`MasterProvider`または`EditorProvider`の選択・切り替えに影響する記述が含まれていません。`MasterProvider`は`EditorProvider`を直接参照するのみであり、設定値による動的な選択ロジックは実装されていません。

### 3. Bundle Parityの確認方法はあるか。エディタでBundle動作を確認できない場合、確認にはプレイヤービルドが必要か
**このソース範囲には該当する実装が見つからない**
ソースコード内に「Bundle Parity」やその確認方法に関する記述は一切存在しません。また、`ResourceProviderConfiguration.cs`の`AutoBuildBundles`プロパティには「ビルド時にAddressable Asset Bundleを自動構築するかどうか」の記述がありますが（`Whether to automatically build the addressable asset bundles when building the player.`）、Bundle動作の確認方法や、エディタ環境での確認可否・プレイヤービルドの必要性に関する言及はソース範囲内に含まれていません。

確信度: high
