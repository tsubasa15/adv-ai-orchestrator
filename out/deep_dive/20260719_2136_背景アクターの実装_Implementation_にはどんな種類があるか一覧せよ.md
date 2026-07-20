# 質問: 背景アクターの実装(Implementation)にはどんな種類があるか一覧せよ。新規プロジェクトのMainBackgroundのデフォルト実装は何か。GenericBackgroundとは何で、リソースとして受け付ける型は何か。ユーザーが1枚の画像を背景として使いたい場合はどの実装を選ぶべきで、その実装が受け付けるリソースの型は何か。実装を切り替える設定項目の名前も答えよ



提供されたソースコードに基づき、各質問に回答します。

- **背景アクターの実装(Implementation)の種類一覧**
  このソース範囲には該当する実装が見つからない。

- **新規プロジェクトのMainBackgroundのデフォルト実装**
  `PlaceholderBackground`
  根拠: `BackgroundMetadata.cs` コンストラクタ内 `Implementation = typeof(PlaceholderBackground).AssemblyQualifiedName;`

- **GenericBackgroundとは何で、リソースとして受け付ける型は何か**
  このソース範囲には該当する実装が見つからない。

- **ユーザーが1枚の画像を背景として使いたい場合の実装と、その実装が受け付けるリソースの型**
  このソース範囲には該当する実装が見つからない。

- **実装を切り替える設定項目の名前**
  `Implementation`
  根拠: `BackgroundMetadata.cs` コンストラクタ内 `Implementation = typeof(PlaceholderBackground).AssemblyQualifiedName;`

確信度: high
