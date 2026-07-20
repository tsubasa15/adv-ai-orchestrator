# 質問: NaninovelでAddressablesのバンドルをビルドする処理はどこで実行されるか。エディタから手動でビルドを起動する導線(メニュー項目やボタン)はあるか。プレイヤービルド時に自動実行される仕組みか。ビルド成果物の出力先はどこか



提供されたソースコードに基づき、各質問に回答します。

**1. Addressablesのバンドルをビルドする処理の実行場所**
実際のバンドルビルド処理は、`UnityAddressables.cs`の`Build`メソッド内で`AddressableAssetSettings.BuildPlayerContent()`を呼び出すことで実行されます（出典: `UnityAddressables.cs` - `Build`メソッド）。
このメソッドは、`ResourcesBuilder.cs`の`Build`メソッド内で`Addressables.Build(excludeGuids)`を呼び出すことでトリガーされます（出典: `ResourcesBuilder.cs` - `Build`メソッド）。

**2. エディタから手動でビルドを起動する導線**
あります。`BuildProcessor.cs`に`[MenuItem(MenuPath.Root + "/Build Resources", priority = 4)]`属性が設定された`BuildResourcesMenu`メソッドが存在し、これによりエディタメニューから手動ビルドを起動できます（出典: `BuildProcessor.cs` - `BuildResourcesMenu`メソッド）。

**3. プレイヤービルド時に自動実行される仕組み**
あります。`BuildProcessor.cs`の`Initialize`メソッドで`BuildPlayerWindow.RegisterBuildPlayerHandler(BuildPlayer)`が登録されており（出典: `BuildProcessor.cs` - `Initialize`メソッド）、プレイヤービルド実行時に`BuildPlayer`メソッドが呼ばれます。
その中で`PreprocessBuild`→`ResourcesBuilder.Build`が実行され、`ResourcesBuilder.Build`メソッド内で`cfg.AutoBuildBundles`プロパティが有効な場合に`Addressables.Build(excludeGuids)`が呼び出される仕組みです（出典: `ResourcesBuilder.cs` - `Build`メソッド内の`if (cfg.AutoBuildBundles) Addressables.Build(excludeGuids);`）。

**4. ビルド成果物の出力先**
このソース範囲には該当する実装が見つからない。
提供された3ファイルには、`AddressableAssetSettings.BuildPlayerContent()`の呼び出し処理は記載されていますが、Addressablesのバンドルビルド成果物（アセットバンドル等）の出力先パスを指定・取得・設定する記述は一切含まれていません。出力先はAddressablesパッケージ側のデフォルト設定またはプロジェクト設定に委ねられているため、ソースコードのみでは出力先を特定できません。

確信度: high
