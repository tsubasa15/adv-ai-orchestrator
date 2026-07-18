

# 実装設計案：ADV-SAVE-001

## 1. 作成するクラスと責務

| クラスパス | クラス名 | 責務 |
|:---|:---|:---|
| `Assets/AdvPlatform/Runtime/Save/AdvSaveVersionState.cs` | `AdvSaveVersionState` | セーブデータに付随するメタ情報（スキーマバージョン、環境バージョン、プレイ状態）を保持する。`IEngineService`を実装せず、Naninovelの`StateManager`へカスタム状態として登録可能な構造とする。JSONシリアライズ/デシリアライズに対応し、テストおよびランタイムでの永続化を支える。 |
| `Assets/AdvPlatform/Tests/EditMode/Save/AdvSaveVersionStateTest.cs` | `AdvSaveVersionStateTest` | `AdvSaveVersionState`の初期値検証と、シリアライズ→デシリアライズ時のフィールド値保持をEditModeテストで検証する。外部依存を最小限に抑え、Batchmode環境で安定実行できるように設計する。 |

---

## 2. 主要メソッドのシグネチャ

### `AdvSaveVersionState`
```csharp
using System;
using System.Text.Json;

namespace AdvPlatform.Save
{
    // NaninovelのIEngineServiceは実装しないことを明示
    [System.Serializable]
    public class AdvSaveVersionState
    {
        // フィールド定義（Acceptance Criteria準拠）
        public string SaveSchemaVersion;
        public string GameContentVersion;
        public string ScenarioRevision;
        public string AdvPlatformVersion;
        public string NaninovelVersion;
        public DateTime Timestamp;
        public TimeSpan PlayTime;
        public string CurrentScenarioId;
        public int CurrentLineIndex;

        // コンストラクタ
        public AdvSaveVersionState();

        // シリアライズ関連
        public string Serialize();
        public static AdvSaveVersionState Deserialize(string json);

        // Naninovel StateManager登録用（拡張ポイント）
        public static void RegisterToStateManager(StateManager manager);
    }
}
```

### `AdvSaveVersionStateTest`
```csharp
using NUnit.Framework;
using System.Text.Json;

namespace AdvPlatform.Tests.EditMode.Save
{
    public class AdvSaveVersionStateTest
    {
        [Test]
        public void TestSaveSchemaVersionInitialValue();

        [Test]
        public void TestSerializeDeserializeRoundtrip();
    }
}
```

---

## 3. テスト方針

### テスト環境
- フレームワーク: Unity Test Framework (EditMode)
- 実行コマンド: `-batchmode -runTests -testPlatform EditMode`
- 依存回避: `StateManager`やNaninovelランタイムへの直接依存をテスト内で回避するため、シリアライズ検証は純粋なJSON文字列操作のみで行う。登録ロジックのユニットテストは、ランタイム統合フェーズに委ねる。

### テストケース詳細

#### ① 初期値検証テスト
- **目的**: `SaveSchemaVersion`の初期値が `"1.0.0"` であることを保証する。
- **手順**:
  1. `new AdvSaveVersionState()` でインスタンス生成。
  2. `Assert.AreEqual("1.0.0", state.SaveSchemaVersion);` でアサート。
- **期待結果**: Pass

#### ② シリアライズ/デシリアライズ一貫性テスト
- **目的**: シリアライズ→デシリアライズ後も全フィールド値が保持されることを保証する。
- **手順**:
  1. インスタンス生成後、各フィールドにテスト用の適当な値を設定（例: `Timestamp = DateTime.UtcNow`, `PlayTime = TimeSpan.FromMinutes(10)`, `CurrentLineIndex = 42` など）。
  2. `string json = JsonSerializer.Serialize(state);` でJSON文字列化。
  3. `AdvSaveVersionState restored = JsonSerializer.Deserialize<AdvSaveVersionState>(json);` で復元。
  4. 全フィールドについて `Assert.AreEqual(expected, restored.Field);` で検証。
- **期待結果**: Pass

---

## 4. 実装上の注意点・要確認事項

| 項目 | 内容 | 対応方針 |
|:---|:---|:---|
| **Naninovel カスタム状態登録API** | `StateManager`への登録方法がNaninovelバージョンにより異なる（`IState`実装、`RegisterState<T>()`、独自Attribute等）。 | 設計では `RegisterToStateManager(StateManager manager)` メソッドをスタブとして配置。実装時は **要確認** のAPIに置き換え。 |
| **シリアライズ方式** | Naninovelは独自シリアライザや `JsonUtility` を使用している場合がある。 | 現時点では `System.Text.Json` を採用。Naninovelのシリアライズ方針と整合性が取れない場合は **要確認** の後、`JsonSerializerOptions` で互換性設定またはラッパー実装へ変更。 |
| **`IEngineService` 非実装** | 指示通り `IEngineService` を実装しない。 | クラス宣言に `IEngineService` を含めない。Naninovelのサービス登録フローとは独立し、`StateManager` 経由で手動/自動登録される構造とする。 |
| **DateTime/TimeSpan シリアライズ** | JSON標準では `DateTime`/`TimeSpan` の形式が環境依存する可能性がある。 | `JsonSerializerOptions` で `DateTimeStyles = DateTimeStyles.RoundtripKind` 等を指定し、シリアライズ/デシリアライズで値が崩れないよう保証する。 |

---

## 5. 許容/禁止パスの遵守確認

- ✅ `Assets/AdvPlatform/Runtime/Save/AdvSaveVersionState.cs` を新規作成
- ✅ `Assets/AdvPlatform/Tests/EditMode/Save/AdvSaveVersionStateTest.cs` を新規作成
- ✅ `Assets/Vendor/**` および `Assets/Game/**` への一切の参照・変更・差分を排除
- ✅ Batchmode (`-batchmode -runTests -testPlatform EditMode`) 環境でコンパイルエラーが発生しないよう、`using` ディレクティブと属性はUnity標準/NET標準に限定
- ✅ 存在が不確かなNaninovel内部APIは設計書内で明確に「要確認」と記載し、実装時はバージョン依存コードを最小限に留める

---

## 6. 今後の展開（マイグレーション入口確保）
本実装で確保した `AdvSaveVersionState` は、将来のセーブデータマイグレーションにおいて以下のように活用可能である。
1. セーブロード時に `StateManager` から `AdvSaveVersionState` を取得
2. `SaveSchemaVersion` を比較し、必要に応じて `GameContentVersion` / `ScenarioRevision` に応じた変換パイプラインへルーティング
3. 変換完了後、新しいバージョン番号で上書き保存

本設計は「最小構造」かつ「改造なし」の要件を厳守し、テストと実装の境界を明確に区切ることで、Batchmode環境での安定性と将来の拡張性を両立する。