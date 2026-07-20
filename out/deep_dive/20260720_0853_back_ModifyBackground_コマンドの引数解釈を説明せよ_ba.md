# 質問: @back(ModifyBackground)コマンドの引数解釈を説明せよ。@back TestBackground と書いた場合アクターIDとアピアランスはどう解決されるか。指定アピアランスのリソースが見つからない場合の挙動とエラーログは何か。画像1枚のアピアランスを表示する正しい書き方の要件は何か



以下に、提供されたソースコードのみに基づき回答します。

### 1. `@back(ModifyBackground)`コマンドの引数解釈
- 名無しの引数は`AppearanceAndTransition`プロパティに割り当てられる（`ModifyBackground.cs` / `AppearanceAndTransition` フィールドに`[Alias(NamelessParameterAlias)]`付与）。
- この`NamedStringParameter`型は`.Name`と`.NamedValue`に分割され、それぞれアピアランス名とトランジション名として扱われる（`ModifyBackground.cs` / `AlternativeAppearance` プロパティおよび`AssignedTransition` プロパティの実装より）。
- 明示的な`id:`パラメータは`Id`プロパティに、`pos:`や`scale:`などのパラメータは親クラスおよび`ModifyOrthoActor`の各プロパティにマッピングされる（`ModifyActor.cs` / `Id` プロパティ、`ModifyOrthoActor.cs` / `ScenePosition` プロパティ）。

### 2. `@back TestBackground` と書いた場合のActor IDとアピアランスの解決
- **Actor ID**: `ModifyBackground.AssignedId` プロパティが`base.AssignedId ?? BackgroundsConfiguration.MainActorId`を返すため、`id:`パラメータが省略された場合は`MainBackground`がデフォルトで適用される（`ModifyBackground.cs` / `AssignedId` プロパティ）。
- **アピアランス**: 親クラスの`ModifyActor.AssignedAppearance` プロパティは、明示的な`Appearance`パラメータが指定されていない場合、`AlternativeAppearance`を参照する（`ModifyActor.cs` / `AssignedAppearance` プロパティ）。`ModifyBackground`は`AlternativeAppearance`を`AppearanceAndTransition?.Name`としてオーバーライドしているため、`TestBackground`がアピアランス名として解決される（`ModifyBackground.cs` / `AlternativeAppearance` プロパティ）。

### 3. 指定アピアランスのリソースが見つからない場合の挙動とエラーログ
- **挙動**: `ModifyActor.PreloadResources` メソッド内で`loader.Load(AssignedAppearance, this)`が実行されるが、その直後に`// don't throw here - we warn on missing appearances`というコメントがあり、例外をスローせずに警告処理に委ねる設計である（`ModifyActor.cs` / `PreloadResources` メソッド）。
- **エラーログ**: 警告を出力する具体的なロジックやログメッセージは、提供されたソース範囲には該当する実装が見つからない。

### 4. 画像1枚のアピアランスを表示する正しい書き方の要件
- 名無しの引数としてアピアランス名のみを記述すればよい（例: `@back TestBackground`）。
- トランジションは指定しなくてもよく、`[Doc]`属性によると指定しない場合はデフォルトでクロスフェードが使用される（`ModifyBackground.cs` / `[Doc]` 属性）。
- Actor IDは省略可能で、省略時は`MainBackground`が自動適用される（`ModifyBackground.cs` / `AssignedId` プロパティ）。
- 位置やスケールを指定する場合は`pos:`や`scale:`パラメータを併用でき、`ModifyOrthoActor`の`ScenePosition`プロパティと`ResolveUniformScale`メソッドによってシーン座標や均一スケールに変換される（`ModifyOrthoActor.cs` / `ScenePosition` プロパティ、`ResolveUniformScale` メソッド）。

確信度: high
