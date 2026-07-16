

# 実装設計案：ADV-AUDIO-002

## 1. 作成するクラスと責務

| ファイルパス | クラス/ファイル名 | 責務 |
|:---|:---|:---|
| `Assets/AdvPlatform/Runtime/Audio/ISfxService.cs` | `ISfxService` (Interface) | SFX(効果音)の再生・停止に関する契約を定義する。外部オーディオエンジン(CRIWARE/Naninovel)への依存を一切持たず、プラットフォーム間でのオーディオ呼び出しを抽象化する。 |
| `Assets/AdvPlatform/Runtime/Audio/StubSfxService.cs` | `StubSfxService` (Class) | `ISfxService`を実装するスタブ。実際のオーディオ再生処理を行わず、呼び出し情報（メソッド名・引数）を`Debug.Log`で出力するのみ。開発中のプロトタイピング・EditModeテスト用。 |
| `Assets/AdvPlatform/Runtime/Audio/AdvPlatform.Runtime.Audio.asmdef` | `AdvPlatform.Runtime.Audio` (Assembly Definition) | 上記2クラスを所属させるアセンブリ定義ファイル。`UnityEngine`への参照を保持し、`Naninovel`・`CRIWARE`・`Assets/Vendor`への依存を明示的に排除する。 |

## 2. 主要メソッドのシグネチャ

```csharp
// ISfxService.cs
namespace AdvPlatform.Runtime.Audio
{
    public interface ISfxService
    {
        void PlaySfx(string cueId);
        void StopSfx(string cueId);
        void StopAllSfx();
    }
}

// StubSfxService.cs
using UnityEngine;

namespace AdvPlatform.Runtime.Audio
{
    public class StubSfxService : ISfxService
    {
        public void PlaySfx(string cueId)
        {
            Debug.Log($"[StubSfxService] PlaySfx: cueId={cueId}");
        }

        public void StopSfx(string cueId)
        {
            Debug.Log($"[StubSfxService] StopSfx: cueId={cueId}");
        }

        public void StopAllSfx()
        {
            Debug.Log("[StubSfxService] StopAllSfx");
        }
    }
}
```

## 3. テスト方針

- **テストフレームワーク**: Unity Test Framework (EditMode)
- **テストファイル**: `Assets/AdvPlatform/Tests/EditMode/Audio/StubSfxServiceTests.cs`
- **テストケース設計**:
  1. `PlaySfx` 呼び出しテスト：`cueId` に任意の文字列を渡して呼び出し、`System.Exception` がスローされないことを検証。
  2. `StopSfx` 呼び出しテスト：同上。
  3. `StopAllSfx` 呼び出しテスト：引数なしで呼び出し、例外が発生しないことを検証。
  4. (推奨) `Debug.Log` 出力検証：`LogAssert.Expect` を用いて、指示書通りのフォーマットでログが出力されることを確認（例外発生テストと併記）。
- **実行・検証環境**:
  - Unity Editor 上で EditMode テストを実行し、全テストが Pass することを確認。
  - `Unity -batchmode -runTests -testPlatform EditMode -projectPath <path>` でバッチモード実行し、コンパイルエラー・テスト失敗がないことを確認。
- **依存関係の静的検証**:
  - `StubSfxService.cs` に `using Naninovel` や `using CRIWARE` などの記述がないことをコードレビューおよびコンパイル段階で確認。
  - `asmdef` の `References` に外部オーディオパッケージが含まれていないことを確認。

## 4. 要確認事項（API・環境関連）

| 項目 | 内容 | 確認方法 |
|:---|:---|:---|
| `Debug.Log` のバッチモード動作 | `-batchmode` 実行時、`Debug.Log` の出力先（コンソール/ログファイル）や出力制限が指示書のフォーマットと干渉しないか | バッチモード実行時の `-logFile` 出力内容を確認 |
| `asmdef` のデフォルト参照 | Unity 2021.2以降では `UnityEngine` への参照が暗黙的に含まれるが、プロジェクト設定により明示的な参照設定が必要になる場合がある | 新規 `asmdef` 作成時のデフォルト参照リストを確認し、必要に応じて `UnityEngine` を明示追加 |
| `string` の null 許容 | 指示書では `cueId` の null/empty チェックが指定されていない。C# 8.0+ の null 許容参照型(`string?`)を有効にしている場合、シグネチャが `string` ではなく `string?` になる可能性がある | プロジェクトの `.csproj` / `Assembly-CSharp-Editor.csproj` 等の `<Nullable>` 設定を確認し、指示書通り `string` で統一するか調整 |
| `EditMode` テストのインスタンス化 | `StubSfxService` は `MonoBehaviour` 非継承クラスのため、`[Test]` メソッド内で `new` して直接実行可能。Unity Test Framework の仕様上問題なし | 標準的な EditMode テストパターンで動作確認 |

## 5. ファイル構成案

```
Assets/AdvPlatform/
├── Runtime/
│   └── Audio/
│       ├── AdvPlatform.Runtime.Audio.asmdef
│       ├── ISfxService.cs
│       └── StubSfxService.cs
└── Tests/
    └── EditMode/
        └── Audio/
            └── StubSfxServiceTests.cs
```

## 6. 実装上の注意点
- `Assets/Vendor/` 及び `Assets/Game/` への参照・変更は禁止。`asmdef` の `References` には `AdvPlatform.Runtime` などの必要最小限のモジュールのみを記載する。
- `StubSfxService` はスレッドセーフを要求されていないため、`lock` 等の同期処理は実装しない。
- 将来の `RealSfxService` 実装時に `ISfxService` を DI コンテナやシングルトンで解決できるよう、インターフェース設計は必要最小限に保つ。