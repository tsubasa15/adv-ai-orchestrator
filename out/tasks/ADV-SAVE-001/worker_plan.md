

# 実装設計書: ADV-SAVE-001

## 1. 概要
本設計は、Naninovel 本体への介入を一切行わず、`Assets/AdvPlatform/Runtime/Save` 配下に最小限のマイグレーション入口構造を構築する。`SaveSchemaVersion` を値オブジェクトとして定義し、`AdvGlobalState` を介して Naninovel の状態管理システムに統合する。将来のデータマイグレーションを想定し、拡張性を確保しつつ現時点ではバージョン情報の保持のみを責務とする。

**【CS0542 対応方針】**
C# 言語仕様により、クラス名と同名のフィールド定義は `CS0542` コンパイル警告/エラーを引き起こす。受入基準のファイル名・型名・フィールド名を厳格に遵守するため、クラス名を `SaveSchemaVersion`、フィールド名を `SaveSchemaVersion` のまま維持する。コンパイルを許可するため `#pragma warning disable CS0542` を付与し、本命名が意図的か誤記かの最終判断をステークホルダーへエスカレーションする（詳細は「6. 要確認事項」参照）。

## 2. 作成するクラスと責務

| ファイルパス | クラス名 | 責務 |
|:---|:---|:---|
| `Assets/AdvPlatform/Runtime/Save/SaveSchemaVersion.cs` | `SaveSchemaVersion` | セーブデータのスキーマバージョン情報を保持する値オブジェクト。`[System.Serializable]` 属性を付与し、`JsonUtility` による直列化/逆直列化に完全対応する。 |
| `Assets/AdvPlatform/Runtime/Save/AdvGlobalState.cs` | `AdvGlobalState` | Naninovel のグローバルセーブデータ構造に `SaveSchemaVersion` を統合するカスタム状態クラス。`Schema` フィールドを通じてバージョン情報を保持し、セーブ/ロード時に自動で永続化される。 |
| `Assets/AdvPlatform/Tests/EditMode/Save/SaveSchemaVersionTests.cs` | `SaveSchemaVersionTests` | `SaveSchemaVersion` の初期化状態と JSON ラウンドトリップの整合性を検証する EditMode テストクラス。 |

## 3. 主要メソッドのシグネチャ

### `SaveSchemaVersion`
```csharp
using System;

namespace AdvPlatform.Save
{
    // CS0542回避のためクラス名と同名フィールド定義を許可
    #pragma warning disable CS0542
    [Serializable]
    public class SaveSchemaVersion
    {
        // 受入基準指定のフィールド名を維持
        public string SaveSchemaVersion;
        public string GameContentVersion;
        public string AdvPlatformVersion;
        public string NaninovelVersion;

        // 引数なしコンストラクタ: 全フィールドを "0.0.0" に初期化
        public SaveSchemaVersion()
        {
            SaveSchemaVersion = "0.0.0";
            GameContentVersion = "0.0.0";
            AdvPlatformVersion = "0.0.0";
            NaninovelVersion = "0.0.0";
        }
    }
    #pragma warning restore CS0542
}
```

### `AdvGlobalState`
```csharp
using UnityEngine;
// 要確認: Naninovel.GlobalStateBase の正確な名前空間と継承要件
// using Naninovel;

namespace AdvPlatform.Save
{
    // 要確認: Naninovel のバージョンにより GlobalStateBase ではなく IState 実装や
    // カスタムサービス経由登録が推奨される場合がある。本設計では標準的な継承パターンを想定。
    public class AdvGlobalState : GlobalStateBase // 要確認
    {
        // 受入基準指定のフィールド名・型を維持
        public SaveSchemaVersion Schema;

        public AdvGlobalState()
        {
            Schema = new SaveSchemaVersion();
        }
    }
}
```

### `SaveSchemaVersionTests`
```csharp
using NUnit.Framework;
using UnityEngine;

namespace AdvPlatform.Tests.EditMode.Save
{
    public class SaveSchemaVersionTests
    {
        [Test]
        public void Constructor_InitializesAllFieldsToZeroDotZeroDotZero()
        {
            var target = new SaveSchemaVersion();
            Assert.AreEqual("0.0.0", target.SaveSchemaVersion);
            Assert.AreEqual("0.0.0", target.GameContentVersion);
            Assert.AreEqual("0.0.0", target.AdvPlatformVersion);
            Assert.AreEqual("0.0.0", target.NaninovelVersion);
        }

        [Test]
        public void JsonUtility_Roundtrip_PreservesAllFieldValues()
        {
            var original = new SaveSchemaVersion();
            original.SaveSchemaVersion = "1.2.3";
            original.GameContentVersion = "4.5.6";
            original.AdvPlatformVersion = "7.8.9";
            original.NaninovelVersion = "0.0.1";

            var json = JsonUtility.ToJson(original);
            var restored = JsonUtility.FromJson<SaveSchemaVersion>(json);

            Assert.AreEqual(original.SaveSchemaVersion, restored.SaveSchemaVersion);
            Assert.AreEqual(original.GameContentVersion, restored.GameContentVersion);
            Assert.AreEqual(original.AdvPlatformVersion, restored.AdvPlatformVersion);
            Assert.AreEqual(original.NaninovelVersion, restored.NaninovelVersion);
        }
    }
}
```

## 4. テスト方針

### 4.1 テストフレームワークと環境
- **フレームワーク**: Unity Test Framework (EditMode)
- **実行環境**: Unity バッチモード (`-batchmode -nographics -runTests`)
- **アセンブリ構成**: テストアセンブリ `AdvPlatform.Tests.EditMode.asmdef` から `AdvPlatform.Runtime` を参照し、テストコードは `UnityEngine` および `System` 名前空間のみを使用する。`UnityEditor` への依存は一切排除する。

### 4.2 テストケース設計
`SaveSchemaVersionTests.cs` に以下の 2 件のテストメソッドを実装する。

1. **コンストラクタ初期値検証テスト**
   - **目的**: 引数なしコンストラクタが指定通り全フィールドを `"0.0.0"` に設定することを保証する。
   - **実装方針**: `new SaveSchemaVersion()` を生成し、4 フィールドそれぞれを `Assert.AreEqual("0.0.0", actual)` で検証する。

2. **JSON ラウンドトリップ検証テスト**
   - **目的**: `JsonUtility` によるシリアライズ/デシリアライズでデータが破損しないことを保証する。
   - **実装方針**:
     1. 元の `SaveSchemaVersion` インスタンスを作成し、フィールドに任意の値を設定する。
     2. `JsonUtility.ToJson(original)` で JSON 文字列を取得。
     3. `JsonUtility.FromJson<SaveSchemaVersion>(json)` で復元。
     4. 復元後のインスタンスの全フィールドが元の値と一致することを `Assert.AreEqual` で検証する。
   - **注意点**: `JsonUtility` は `[Serializable]` と public フィールドのみを対象とする。ネストされたシリアライズ可能型（今回の場合）は Unity 2018.3 以降でサポートされるが、プロジェクトの Unity バージョンにより挙動が異なるため **要確認** とする。

### 4.3 バッチモード対応方針
- `UnityEngine` および `System` 名前空間のみを使用し、`UnityEditor` 名前空間への依存を排除する。
- テストクラスは `[Test]` 属性のみを付与し、エディタ拡張機能や Inspector 依存のコードを一切含まない。
- `JsonUtility` は `UnityEngine` に含まれるため、バッチモードでも問題なく動作する。

## 5. 依存関係・設定
- `Assets/AdvPlatform/Runtime/Save.asmdef`（または既存の `AdvPlatform.Runtime.asmdef`）に `Naninovel` アセンブリへの参照を追加する必要がある。
- テストアセンブリ `AdvPlatform.Tests.EditMode.asmdef` に `AdvPlatform.Runtime` への参照を追加する。
- `Assets/Vendor/` 以下のファイルは一切変更しない（指示書制約）。
- 実装・テスト対象ファイルはすべて `allowed_paths` の範囲内に収まる。

## 6. 要確認事項

| 項目 | 確認内容・エスカレーション事項 |
|:---|:---|
| **CS0542 命名衝突** | 受入基準で `SaveSchemaVersion` クラスに `SaveSchemaVersion` フィールドを定義するよう指定されているが、C# 言語仕様と衝突する。本設計では `#pragma warning disable CS0542` でコンパイルを許可するが、**フィールド名を `CurrentVersion` や `SchemaVersion` に変更する受入基準の修正が必要か**、ステークホルダーへエスカレーションする。 |
| `GlobalStateBase` | Naninovel のバージョンにより継承クラス名や登録方法が異なる可能性がある。`Naninovel` 名前空間の正確なクラス名と、`IStateManager` への自動登録メカニズムを確認する。 |
| `JsonUtility` ネスト型サポート | プロジェクトの Unity バージョンが `JsonUtility` のネストされた `[Serializable]` クラス対応範囲内か確認する。対応外の場合は `Newtonsoft.Json` への切り替えまたは独自シリアライズ実装が必要となる。 |
| `AdvPlatform.Runtime.asmdef` | 既存の有無と、`Naninovel` への参照追加権限・手順を確認する。 |
| `IStateManager` 登録方法 | `AdvGlobalState` が Naninovel 側で自動的に検出されるか、または `AdvPlatform` 側でカスタムサービス経由で登録する必要があるか確認する。 |

---
**設計完了**  
本設計は `allowed_paths` の範囲内に収まり、Naninovel 本体への干渉を排除した最小限のマイグレーション入口構造を定義している。実装時は上記「要確認事項」をプロジェクト環境に合わせて検証し、必要に応じてシグネチャや登録フローを調整する。