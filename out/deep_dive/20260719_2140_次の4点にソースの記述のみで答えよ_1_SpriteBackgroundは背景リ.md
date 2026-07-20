# 質問: 次の4点にソースの記述のみで答えよ。1: SpriteBackgroundは背景リソース(アピアランス)としてどんな型のアセットを受け付けるか。2: PlaceholderBackgroundはどういう役割・挙動の実装か。3: GenericBackgroundはリソースとして何を受け付けるか。4: 1枚の静止画像を背景として使う場合に選ぶべき実装はどれか



以下に、提供されたソースコードの記述のみに基づき回答します。

**1: SpriteBackgroundは背景リソースとしてどんな型のアセットを受け付けるか**
`Texture2D`型のアセットを受け付けます。
- 根拠：`Runtime/Actor/Sprite/SpriteBackground.cs`の`[ActorResources(typeof(Texture2D), true)]`属性、およびコンストラクタ引数`StandaloneAppearanceLoader<Texture2D> loader`

**2: PlaceholderBackgroundはどういう役割・挙動の実装か**
外部画像リソースに依存せず、コード内で定義されたグラデーションカラー配列・アニメーション速度・回転角度・ラジアル展開設定・テキスト表示パラメータを用いて、動的に背景ビジュアルを生成・表示する「プレースホルダー（代用）背景」の実装です。名前が指定されない場合や未知の名前が渡された場合、デフォルトのビジュアルパターン（`Black`、`White`、`Light`、`Dark`、`City`、`Desert`、`Snow`、`Mist`、`Cosmos`）からマッチングまたはハッシュ値に基づいて自動選択する挙動を実装しています。
- 根拠：`Runtime/Actor/Placeholder/PlaceholderBackground.cs`の`DefaultAppearances`プロパティ、`GetDefaultAppearance`メソッド / `Runtime/Actor/Placeholder/PlaceholderBackgroundAppearance.cs`の`PlaceholderBackgroundAppearance`クラス（`colors`、`speed`、`angle`、`radial`、`textSize`、`textColor`、`textSpeed`フィールド、および静的インスタンス`Black`/`White`/`Light`/`Dark`/`City`/`Desert`/`Snow`/`Mist`/`Cosmos`）

**3: GenericBackgroundはリソースとして何を受け付けるか**
`GenericBackgroundBehaviour`コンポーネントがルートオブジェクトにアタッチされた`GameObject`（Prefab）リソースを受け付けます。
- 根拠：`Runtime/Actor/Generic/GenericBackground.cs`の`[ActorResources(typeof(GenericBackgroundBehaviour), false)]`属性、コンストラクタ引数`EmbeddedAppearanceLoader<GameObject> loader`、およびXMLコメント`Resource prefab should have a <see cref="GenericBackgroundBehaviour"/> component attached to the root object.`

**4: 1枚の静止画像を背景として使う場合に選ぶべき実装はどれか**
`SpriteBackground`です。
- 根拠：`Runtime/Actor/Sprite/SpriteBackground.cs`の`[ActorResources(typeof(Texture2D), true)]`属性により、Unityにおける静止画像（スプライト）の基底データ型である`Texture2D`を直接リソースとして読み込み・表示する設計であるため。

確信度: high
