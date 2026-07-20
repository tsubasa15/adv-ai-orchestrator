# 質問: リソース登録画面のObject欄が受け付ける型(ResourcesTypeConstraint)はどこから決まるか。Implementationを変更した後、この型制約はいつどのように更新されるか。SpriteBackgroundに変更してもObject欄の型が変わらない場合にソース上で考えられる原因は何か



以下に、提供されたソースコードの記述のみを根拠に回答します。

### 1. リソース登録画面のObject欄が受け付ける型(ResourcesTypeConstraint)の決定元
`Editor/Editors/Settings/ResourcefulSettings.cs` の `ResourcesTypeConstraint` プロパティ（`protected virtual Type ResourcesTypeConstraint => null;`）で定義されます。デフォルトは `null` であり、`DrawConfigurationEditor` メソッド内で `AssetsEditor.DrawGUILayout` の引数として渡されることで、リソース登録画面のObject欄の型制約として使用されます。

### 2. Implementationを変更した後、この型制約はいつどのように更新されるか
**このソース範囲には該当する実装が見つからない**ため、`Implementation` 変更後に `ResourcesTypeConstraint` を動的に更新するロジックは提供コードに含まれていません。

代わりに、`Editor/Editors/ActorMetadata/MetadataEditor.cs` の `SetEditedMetadata` メソッドにおいて、`Metadata.Implementation` の値を取得し、`ActorImplementations.TryGetResourcesAttribute(implementation, out var a)` を実行して `a.TypeConstraint != null` を判定することで `HasResources` フィールドを更新しています。`Implementation` 変更自体は `TryDrawImplementationPopup` メソッドで `property.stringValue` を書き換えるのみであり、型制約の再評価や `ResourcesTypeConstraint` の更新処理はソース範囲内に実装されていません。

### 3. SpriteBackgroundに変更してもObject欄の型が変わらない場合にソース上で考えられる原因
提供されたソースコードのフローから、以下の原因が考えられます。

1. **`ResourcesTypeConstraint` が override されていない**
   `ResourcefulSettings` 派生クラスで `ResourcesTypeConstraint` プロパティが override されていない場合、`DrawConfigurationEditor` から `AssetsEditor.DrawGUILayout` に渡される値が常に `null` のままとなり、型制約が適用されない。
2. **`ActorImplementations.TryGetResourcesAttribute` が有効な属性を返していない**
   `MetadataEditor.SetEditedMetadata` 内で `ActorImplementations.TryGetResourcesAttribute` が `SpriteBackground` に対応する実装型に対して、`TypeConstraint` が null ではない `ResourcesAttribute` を返していない場合、`HasResources` が `false` のまま更新される。
3. **`HasResources` が false のため描画処理がスキップされている**
   `HasResources` が `false` の場合、`GetCustomDrawer` で `nameof(ActorMetadata.Loader)` に `DrawWhen(HasResources)` が返され、`DrawWhen` メソッドの条件分岐により `noneDrawer` が選択される。これによりObject欄（`Loader` プロパティ）の描画・更新処理が完全にスキップされる。
4. **`MetadataEditor.Draw` の再実行がトリガーされていない**
   `Implementation` 変更時に `MetadataEditor.Draw` メソッドが再呼び出しされず、`SetEditedMetadata` による `HasResources` の更新タイミングが逃れている場合、変更後の型制約が反映されない。
5. **`AssetsEditor.DrawGUILayout` の実装がソース範囲外である**
   `ResourcesTypeConstraint` や `HasResources` の状態は `AssetsEditor.DrawGUILayout` に渡されているが、同クラスのソースが含まれていないため、引数が正しくObject欄の型制約に適用されていない可能性。

確信度: high
