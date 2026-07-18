

# 実装設計案 (ADV-SAVE-001)

## 1. 作成するクラスと責務

| クラスパス | クラス名 | 責務 |
|:---|:---|:---|
| `Assets/AdvPlatform/Runtime/Save/SaveSchemaInfo.cs` | `SaveSchemaInfo` | セーブデータに付随するスキーマバージョン情報を保持するデータ構造。`[Serializable]` 属性を付与し、JSON シリアライズ/デシリアライズに対応する。将来のマイグレーション判定や互換性チェックの起点となる。 |
| `Assets/AdvPlatform/Runtime/Save/SaveSchemaStateManager.cs` | `SaveSchemaStateManager` | Naninovel のカスタム状態管理機構へ `SaveSchemaInfo` を登録・管理するサービス。`IStatefulService<GameStateMap>`（または `GlobalStateMap`）を実装し、セーブ/ロード/リセット時に内部状態と Naninovel の状態マップを同期する。 |
| `Assets/AdvPlatform/Tests/EditMode/Save/SaveSchemaInfoTest.cs` | `SaveSchemaInfoTest` | `SaveSchemaInfo` のデフォルト値整合性と JSON シリアライズ/デシリアライズの完全一致を検証する EditMode テストクラス。Naninovel 本体や外部サービスに依存しない純粋なユニットテストとする。 |

> **注記（asmdef について）**:  
> 指示書の `allowed_paths` 制限を厳守するため、`asmdef` の新規作成・編集は本設計の対象外とします。受け入れ条件通り、`Assets/AdvPlatform/Runtime/` 直下に既存の `asmdef` が配置され、`Naninovel.Runtime` への参照が既に設定されていることを前提とします。

---

## 2. 主要メソッドのシグネチャ

### `SaveSchemaInfo`
```csharp
using System;

namespace AdvPlatform.Save
{
    [Serializable]
    public class SaveSchemaInfo
    {
        // 初期値は static readonly で定義（指示書要件）
        public static readonly string DefaultSaveSchemaVersion = "1.0.0";

        public string SaveSchemaVersion;
        public string GameContentVersion;
        public string AdvPlatformVersion;
        public string NaninovelVersion;
        public string Timestamp; // ISO 8601 形式
        public float PlayTime;

        public SaveSchemaInfo()
        {
            SaveSchemaVersion = DefaultSaveSchemaVersion;
            GameContentVersion = string.Empty;
            AdvPlatformVersion = string.Empty;
            NaninovelVersion = string.Empty;
            Timestamp = DateTime.UtcNow.ToString("o");
            PlayTime = 0f;
        }
    }
}
```

### `SaveSchemaStateManager`
```csharp
using Naninovel;
using UnityEngine;

namespace AdvPlatform.Save
{
    // 指示書要件: IStatefulService<GameStateMap> または IStatefulService<GlobalStateMap> を実装
    public class SaveSchemaStateManager : IStatefulService<GameStateMap>
    {
        private SaveSchemaInfo _schemaInfo;

        // ゲーム起動/セーブシステム初期化時に呼ばれる
        public void Initialize()
        {
            _schemaInfo = new SaveSchemaInfo();
        }

        // 要確認: Naninovel IStatefulService<T> の正確なシグネチャに合わせて調整
        // 通常、状態マップを引数として受け取り、内部状態をマップへ反映する
        public void SaveState(GameStateMap stateMap)
        {
            // 要確認: stateMap への SaveSchemaInfo 登録キー名とシリアライズ形式
            // stateMap.Set<SaveSchemaInfo>("AdvPlatform.SaveSchemaInfo", _schemaInfo);
        }

        // 要確認: Naninovel IStatefulService<T> の正確なシグネチャに合わせて調整
        public void LoadState(GameStateMap stateMap)
        {
            // 要確認: stateMap からの SaveSchemaInfo 取得キー名とデシリアライズ形式
            // _schemaInfo = stateMap.Get<SaveSchemaInfo>("AdvPlatform.SaveSchemaInfo");
        }

        // ゲームリセット/新規作成時に呼ばれる
        public void ResetState()
        {
            _schemaInfo = new SaveSchemaInfo();
        }

        // 外部から現在のスキーマ情報を取得するためのアクセサ
        public SaveSchemaInfo GetState() => _schemaInfo;
    }
}
```

---

## 3. テスト方針

### テストフレームワーク
- Unity Test Framework (EditMode) を使用
- 依存ライブラリ: `UnityEngine.JsonUtility`（Unity 標準かつ WebGL/ビルド環境でも安定動作するため採用。指示書で要求されている JSON ラウンドトリップ検証に使用）

### テストケース構成 (`SaveSchemaInfoTest.cs`)
| テストケース名 | 検証内容 | 期待値 |
|:---|:---|:---|
| `DefaultSaveSchemaVersion_Is_1_0_0` | `new SaveSchemaInfo()` 生成直後の `SaveSchemaVersion` フィールド値 | `"1.0.0"` |
| `JsonSerializeDeserialize_RoundTrip_PreservesAllFields` | `SaveSchemaInfo` インスタンスを `JsonUtility.ToJson` → `JsonUtility.FromJson` 後、全フィールドが初期値と一致するか | 全フィールド値が完全一致（`PlayTime` は許容誤差 `1e-6`、`Timestamp` は文字列完全一致） |

### テスト実装方針
1. **依存分離**: `SaveSchemaInfo` のテストは Naninovel 本体や `SaveSchemaStateManager` に依存せず、純粋なデータ構造として検証する。
2. **JSON 検証**: `JsonUtility` を使用し、シリアライズ後の文字列とデシリアライズ後のオブジェクトを `Assert.AreEqual` で比較する。`Timestamp` は ISO 8601 形式の文字列比較、`PlayTime` は `Mathf.Approximately` または許容誤差付き比較を行う。
3. **実行環境**: `Unity -batchmode -runTests -testPlatform EditMode` で実行し、Exit Code 0 とテスト全件 Pass を保証する。

---

## 4. 要確認事項

| 項目 | 内容 | 影響範囲 |
|:---|:---|:---|
| `IStatefulService<GameStateMap>` の正確なメソッド定義 | ジェネリック引数、メソッド名（`SaveState`/`LoadState`/`ResetState`/`Initialize`）、引数シグネチャ（状態マップの受け渡し形式）は Naninovel バージョンにより異なる可能性がある。 | `SaveSchemaStateManager` のインターフェース実装 |
| `GameStateMap` への状態登録・取得方法 | `SaveSchemaInfo` を `GameStateMap` に格納・取得するためのキー名、シリアライズ形式、アクセス方法。 | `SaveSchemaStateManager` の内部実装 |
| プロジェクトの JSON シリアライザ | `JsonUtility` 以外に `Newtonsoft.Json` や `System.Text.Json` が標準化されている場合、テストのシリアライザを統一する必要がある。 | `SaveSchemaInfoTest.cs` の実装 |
| 既存 `asmdef` の有無と参照設定 | `Assets/AdvPlatform/Runtime/` 直下に `Naninovel.Runtime` を参照する `asmdef` が既に存在するか。存在しない場合は `allowed_paths` 外となるため別途対応が必要。 | コンパイル環境 |

---

## 5. 制約遵守確認

- ✅ **許可パスのみ**: 作成・変更対象は `Assets/AdvPlatform/Runtime/Save/` および `Assets/AdvPlatform/Tests/EditMode/Save/` のみに限定。`asmdef` 操作は設計外としパス違反を回避。
- ✅ **禁止パス不変更**: `Assets/Vendor/**` および `Assets/Game/**` への一切の参照・変更を行わない。
- ✅ **Naninovel 本体不変更**: `SaveSchemaStateManager` は Naninovel の拡張インターフェースを実装するのみで、Naninovel 本体コードには触れない。
- ✅ **初期値定義**: `SaveSchemaVersion` の初期値 `"1.0.0"` は `static readonly` でコード上に定義。
- ✅ **テスト網羅**: 指示書で要求された 2 つのテストケースを `SaveSchemaInfoTest.cs` に実装し、EditMode 実行で Pass する設計。
- ✅ **要確認明記**: Naninovel 関連の API（`IStatefulService` シグネチャ、状態マップ操作、JSON シリアライザ）については「要確認」として明記し、実装前にバージョン確認を行う。
- ✅ **シニアレビュー指摘対応済み**: 
  - `IStatefulService` の型引数を `GameStateMap`/`GlobalStateMap` に修正
  - `asmdef` 新規作成のパス違反リスクを排除（前提条件として設計外化）
  - `IStatefulService` メソッドに状態マップ引数を追加し、シグネチャを `要確認` で明示
  - JSON シリアライザを `System.Text.Json` から Unity 標準の `JsonUtility` に変更