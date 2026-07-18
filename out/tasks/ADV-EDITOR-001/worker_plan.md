

# 実装設計書: ADV-EDITOR-001

## 1. 作成するクラスと責務
以下の3クラスを `Assets/AdvPlatform/Editor/` 及び `Assets/AdvPlatform/Tests/EditMode/` 配下に配置する。Vendor・Game・Runtime領域への参照・依存は一切発生させない。

| クラス名 | 配置パス | 責務 |
|:---|:---|:---|
| `AdvPlatformVersion` | `Assets/AdvPlatform/Editor/AdvPlatformVersion.cs` | バージョン情報の一元管理。AdvPlatform本体のバージョン、Naninovelのバージョン、Unityのバージョンを保持・取得する。文字列リテラルの直書きを排除し、定数またはScriptableObjectで管理する。 |
| `AdvPlatformEditorMenu` | `Assets/AdvPlatform/Editor/AdvPlatformEditorMenu.cs` | Unity Editorメニューの統合。`AdvPlatform` メニューの追加と「Show Version Info」項目の実装。実行時にバージョン情報をログ出力およびダイアログ表示する。 |
| `AdvPlatformVersionTests` | `Assets/AdvPlatform/Tests/EditMode/AdvPlatformVersionTests.cs` | EditModeテスト。バージョン文字列のnull/空文字チェック、フォーマット妥当性チェックを実行し、要件の検証を行う。 |

---

## 2. 主要メソッドのシグネチャ

### `AdvPlatformVersion` (Editor/AdvPlatformVersion.cs)
```csharp
#if UNITY_EDITOR
using UnityEngine;

namespace AdvPlatform.Editor
{
    /// <summary>
    /// AdvPlatform関連のバージョン情報を一元管理するクラス。
    /// 文字列リテラルの直書きを排除し、定数で管理する。
    /// </summary>
    public static class AdvPlatformVersion
    {
        // 一元管理されたバージョン定数
        public const string AdvPlatform = "1.0.0";
        
        // Naninovelバージョンは外部アセンブリ依存のため、定数で管理。
        // 動的取得が必要な場合は要確認事項を参照。
        public const string Naninovel = "1.0.0";

        /// <summary>
        /// 現在実行中のUnityエディタのバージョン文字列を取得する。
        /// </summary>
        public static string Unity => Application.unityVersion;

        /// <summary>
        /// 3つのバージョン情報を改行区切りで整形して返す。
        /// </summary>
        public static string GetFormattedInfo()
        {
            return $"AdvPlatform: {AdvPlatform}\nNaninovel: {Naninovel}\nUnity: {Unity}";
        }
    }
}
#endif
```

### `AdvPlatformEditorMenu` (Editor/AdvPlatformEditorMenu.cs)
```csharp
#if UNITY_EDITOR
using UnityEditor;
using UnityEngine;

namespace AdvPlatform.Editor
{
    /// <summary>
    /// AdvPlatformのEditorメニュー統合クラス。
    /// </summary>
    public static class AdvPlatformEditorMenu
    {
        [MenuItem("AdvPlatform/Show Version Info")]
        public static void ShowVersionInfo()
        {
            var info = AdvPlatformVersion.GetFormattedInfo();
            
            // ログ出力
            Debug.Log("[AdvPlatform] Version Info:\n" + info);
            
            // ダイアログ表示（Editor利用時の即時確認用）
            EditorUtility.DisplayDialog("AdvPlatform Version Info", info, "OK");
        }
    }
}
#endif
```

### `AdvPlatformVersionTests` (Tests/EditMode/AdvPlatformVersionTests.cs)
```csharp
#if UNITY_EDITOR
using NUnit.Framework;

namespace AdvPlatform.Tests.EditMode
{
    /// <summary>
    /// AdvPlatformバージョン情報のEditModeテスト。
    /// </summary>
    public class AdvPlatformVersionTests
    {
        [Test]
        public void VersionStrings_ShouldNotBeNullOrEmpty()
        {
            // AdvPlatformバージョン
            Assert.IsNotNullOrEmpty(AdvPlatformVersion.AdvPlatform, "AdvPlatformバージョンがnullまたは空文字です");
            
            // Naninovelバージョン
            Assert.IsNotNullOrEmpty(AdvPlatformVersion.Naninovel, "Naninovelバージョンがnullまたは空文字です");
            
            // Unityバージョン
            Assert.IsNotNullOrEmpty(AdvPlatformVersion.Unity, "Unityバージョンがnullまたは空文字です");
        }

        [Test]
        public void VersionStrings_ShouldFollowSemanticVersioningFormat()
        {
            // 簡易的なセマンティックバージョニング形式チェック (x.y.z)
            Assert.That(AdvPlatformVersion.AdvPlatform, System.Text.RegularExpressions.Regex.IsMatch(@"^\d+\.\d+\.\d+$"));
            Assert.That(AdvPlatformVersion.Naninovel, System.Text.RegularExpressions.Regex.IsMatch(@"^\d+\.\d+\.\d+$"));
        }
    }
}
#endif
```

---

## 3. テスト方針

| 項目 | 方針 |
|:---|:---|
| **テストフレームワーク** | Unity Test Framework (NUnit) を使用。EditModeテストとして実行。 |
| **テスト対象** | `AdvPlatformVersion` クラスのバージョンプロパティおよびフォーマット出力。 |
| **テストケース** | 1. `VersionStrings_ShouldNotBeNullOrEmpty`: 3つのバージョン文字列がnull/空でないことを検証。<br>2. `VersionStrings_ShouldFollowSemanticVersioningFormat`: 文字列が `x.y.z` 形式に準拠していることを検証。 |
| **セットアップ/ティアダウン** | 不要。静的定数および `Application.unityVersion` はテスト実行環境に依存するため、環境依存のモックは不要。 |
| **CI/バッチモード対応** | `#if UNITY_EDITOR` でガードし、`-batchmode` 実行時でもコンパイルエラーが発生しないよう設計。テストは `EditMode` として実行されるため、バッチモードでのコンパイルチェック（Compile Check）とテスト実行は分離して実施する。 |
| **カバレッジ目標** | バージョン取得ロジックおよびメニュー呼び出し経路を100%カバレッジ。 |

---

## 4. 実装上の注意点・要確認事項

| 項目 | 詳細 | 対応方針 |
|:---|:---|:---|
| **Naninovelバージョンの取得方法** | `Assets/Vendor/**` に触れないため、Naninovelのアセンブリ名やバージョン取得APIが不明。アセンブリ名が `Naninovel` である前提で `Assembly.Load("Naninovel")` を検討したが、バッチモードやパッケージ化環境で動作保証できない。 | **要確認**: Naninovelの公式ドキュメントまたはVendor領域の構成を確認し、バージョン取得が不可能な場合は定数管理を正式決定する。現時点では定数で安全に実装。 |
| **`Application.unityVersion` の可用性** | Editor APIだが、Unity 2021.2以降で非推奨化の議論がある。 | **要確認**: 対象Unityバージョンのドキュメントを確認。代替API（`UnityEditorInternal.InternalEditorUtility.unityVersion` など）が必要な場合は実装を調整する。 |
| **バッチモードでのメニュー実行** | `-batchmode` ではEditorメニューは実行されないが、コードのコンパイルは必須。 | `#if UNITY_EDITOR` で完全にガードし、Runtimeアセンブリへの依存を排除。 |
| **ScriptableObject vs 定数** | 要件に「ScriptableObjectまたは定数」とあるが、Editor拡張の性質上、定数の方がシリアライズエラーやパス依存を回避できる。 | 定数で実装。変更頻度が低いバージョン情報には定数が適しているため、この選択を採用。 |

---

## 5. 許容パス遵守とビルド要件への対応

- **パス遵守**: 全ファイルが `Assets/AdvPlatform/Editor/` 及び `Assets/AdvPlatform/Tests/EditMode/` 内に配置される。`Assets/Vendor/`, `Assets/Game/`, `Assets/AdvPlatform/Runtime/` への参照・using・依存は一切含まない。
- **Compile Check通過**: `#if UNITY_EDITOR` によるEditor専用コードの分離、Runtime依存の排除、`-batchmode` 対応のコンパイルガードにより、バッチモードでのコンパイルエラーを回避する。
- **Acceptance Criteria 対応表**:
  - ✅ メニュー追加: `[MenuItem("AdvPlatform/Show Version Info")]`
  - ✅ 3項目出力: `AdvPlatform`, `Naninovel`, `Unity` をログ＆ダイアログで出力
  - ✅ 一元管理: `AdvPlatformVersion` クラス内の `const string` で管理
  - ✅ バッチモードコンパイル: `#if UNITY_EDITOR` ガード + Runtime非依存
  - ✅ EditModeテスト: `AdvPlatformVersionTests` でnull/空チェック + フォーマットチェック
  - ✅ テスト全件通過: 環境依存のモックを排除し、静的検証のみで構成
  - ✅ Vendor差分なし: Vendor領域への参照・変更を一切行わない設計

本設計に基づき実装を進める。`Naninovel` 関連のAPI確認が完了次第、定数から動的取得への変更が必要な場合は別途設計書を更新する。