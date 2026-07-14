# Unity＋Naninovel ADV開発基盤／AI開発体制の構想

## 1. このプロジェクトで実現したいこと

Unity上でNaninovelを利用したADVゲームを個人開発します。

単にNaninovelをそのまま使って一本のゲームを作るのではなく、Naninovelを基礎エンジンとして扱い、その上に再利用可能な自作ADV開発基盤を構築したいです。

最終的には、以下を実現したいと考えています。

* Naninovelを用いたADVゲーム開発
* CRIWAREを利用した音声・BGM・SE基盤
* AssetBundleを前提にしたコンテンツ管理
* セーブ・ロード基盤の理解と拡張
* シナリオや演出を視覚的に編集・確認できる制作環境
* AIを使ったコード実装、テスト、レビュー、ドキュメント化の自動化
* ローカルLLMをプロジェクト専用の実装スタッフとして専門化
* 将来的なBGDataとの連携と、マスターデータ主導のゲーム構築

当面の目的はゲーム固有機能の実装ではなく、今後の個人ADV開発を支える「疑似自社エンジン」を作ることです。

---

## 2. 開発者の前提

開発者本人は現役のゲームプランナーです。

プログラム専業ではありませんが、AIを利用した制作経験はあります。

経験している内容は以下です。

* ChatGPTを利用した制作・技術支援
* ComfyUI
* Stable Diffusion系モデル
* 構図指定を含むイラスト生成
* LM Studio
* Gemma系の軽量ローカルモデルの実行
* Unityを用いたゲーム開発の企画・進行

AIにはゲームそのものの意思決定を任せるのではなく、設計補助、コード実装、テスト、調査、反復作業を任せたいです。

ゲームとして何を作るか、プレイヤー体験、仕様の優先順位、最終採用判断は人間が担当します。

---

## 3. 使用するPC

### Mac

* 2021年モデル
* Apple M1 Max
* 64GBユニファイドメモリ

主な担当は以下です。

* LangGraphの実行
* Claude API、Gemini API、ローカルLLMの統合
* Qwen 30B級コードモデルの推論
* ローカルモデルの追加学習・専門化
* RAG、コードインデックス、知識ベース
* Git WorktreeによるAI作業環境
* タスクキュー、ログ、評価データの管理
* macOS向けUnityビルド
* macOS向けAssetBundleビルド
* AI開発環境全体の司令塔

Macは基本的に「AIサーバー兼オーケストレーター」として使用します。

### Windows

* 高性能ゲーミングノート
* RTX 5060 Ti 16GB構成

主な担当は以下です。

* Unity Editorのメイン開発環境
* Naninovelの動作確認
* CRIWAREの動作確認
* Windows向けPlayerビルド
* Windows向けAssetBundleビルド
* ComfyUI
* イラスト生成
* ControlNet、IP-Adapter、インペイント
* アップスケール
* 画像系LoRA
* Windows環境での自動テスト

Windowsは「ゲーム制作・実行確認・CUDA画像処理環境」として使用します。

Mac上のローカルLLMをLAN内のAPIとして公開し、Windows側のコーディングエージェントやUnity作業から利用する構成も想定しています。

---

## 4. リポジトリとフォルダ境界

外部アセットと自作基盤を明確に分離します。

NaninovelやCRIWAREのファイルを、自作コードと混在させません。

想定構成は以下です。

```text
Assets/
  Vendor/
    Naninovel/
    CRIWARE/

  AdvPlatform/
    Runtime/
      Bootstrap/
      Content/
      Audio/
      Save/
      Scenario/
      Presentation/

    Editor/
      Build/
      Authoring/
      Validation/
      Preview/

    Tests/
      EditMode/
      PlayMode/
      Bundle/
      E2E/

  Game/
    Runtime/
    Scenario/
    Content/
```

各領域の責務は以下です。

### Vendor

* 外部アセット
* 原則読み取り専用
* AIによる変更禁止
* 人間も原則直接変更しない
* バージョン更新時に差し替え可能な状態を保つ

### AdvPlatform

* 自作ADV基盤
* Naninovel、CRIWARE、AssetBundleとの差分吸収
* 他作品でも再利用可能な機能
* ゲーム固有仕様を入れすぎない
* 疑似自社エンジンの中心

### Game

* 作品固有の実装
* シナリオ
* キャラクター
* 背景
* 演出
* ゲーム固有のルール

AI作業時には`allowed_paths`と`forbidden_paths`を指定し、`Assets/Vendor/`に変更があれば自動的に不合格にします。

外部アセット、自作コード、生成物、学習用データについても、由来と用途を区別して管理します。

---

## 5. Naninovelの扱い

Naninovelをフォークして内部を大幅改造するのではなく、交換可能な外部カーネルとして扱います。

```text
ゲーム固有実装
    ↓
AdvPlatform
    ↓
Naninovelの公開API・拡張ポイント
    ↓
Naninovel本体
```

基本方針は以下です。

* Naninovel本体には極力手を入れない
* 公開インターフェースを利用する
* カスタムエンジンサービスを利用する
* カスタムコマンドを利用する
* カスタムUIを利用する
* カスタム状態保存を利用する
* 外部機能はAdvPlatform側に実装する
* Naninovel更新時の影響をBridge層に限定する

NaninovelのAPIをすべて薄くラップし直すことは避けます。

機能を以下の3種類に分類します。

### そのまま使う機能

* キャラクター表示
* 背景表示
* テキスト表示
* 選択肢
* 基本的なシナリオ進行
* Story Editor
* 標準的なスクリプト機能

### 差し替える可能性がある機能

* オーディオバックエンド
* リソース供給方式
* 一部のセーブ関連機能
* 一部のUI
* コンテンツビルド処理

### 上に追加する機能

* 演出プリセット
* 制作プレビュー
* シナリオ検証
* AssetBundle管理
* BGData連携
* AI作業システム
* 独自制作支援ツール

---

## 6. 当面の優先順位

BGDataは後から導入します。

最初に取り組みたいのは、Naninovelを疑似自社エンジンとして安定利用するための基盤部分です。

優先したい内容は以下です。

1. 素のNaninovelプロジェクトの基準状態作成
2. 自動コンパイル・自動テスト
3. VendorとAdvPlatformの境界確立
4. AssetBundle基盤
5. CRIWARE導入
6. セーブ・ロード構造の理解
7. シナリオ制作環境の分析
8. 演出を見ながら調整できるプレビュー環境
9. LangGraphによるAI作業フロー
10. ローカルモデルの専門化
11. BGData連携

---

## 7. AssetBundle方針

ゲームのコンテンツはAssetBundle化する前提です。

現時点では、物理的な配信形式はAssetBundleとし、その管理にはAddressablesを利用する構成を第一候補としています。

```text
Game / AdvPlatform
    ↓
自作Content API
    ↓
Addressables
    ↓
AssetBundle
    ↓
ローカルまたはリモートストレージ
```

Addressablesをゲーム全体へ直接露出させず、AdvPlatform側に抽象化レイヤーを置きます。

例えば以下のようなインターフェースを想定しています。

```text
IAdvContentService
IAdvAssetHandle
IAdvContentCatalog
```

実装側を切り替えられるようにします。

```text
EditorAssetProvider
AddressablesAssetBundleProvider
TestAssetProvider
```

### プラットフォーム別ビルド

AssetBundleはプラットフォーム別に生成します。

```text
Windows PC
  ├── Windows Player
  └── Windows AssetBundles

Mac
  ├── macOS Player
  └── macOS AssetBundles
```

出力例は以下です。

```text
Artifacts/
  Content/
    0.1.0/
      Windows64/
        Bundles/
        Catalog/
        Manifest/
        BuildReport/

      macOS/
        Bundles/
        Catalog/
        Manifest/
        BuildReport/
```

### セーブデータとAssetBundle

セーブデータには物理的なBundle名やBundleハッシュを保存しません。

保存するのは論理IDです。

```text
CharacterId
AppearanceId
BackgroundId
ScenarioId
VoiceCueId
ContentSchemaVersion
```

ロード時にコンテンツカタログを通して、現在のAssetBundleやアドレスへ解決します。

これにより、Bundleの分割方法やファイル名が変わっても、既存セーブへの影響を抑えます。

---

## 8. 制作時と実Bundle確認時の分離

制作時に毎回AssetBundleをビルドすると調整速度が落ちるため、2つのモードを用意します。

### Authoring Mode

Unity Editor上の直接参照を使います。

用途は以下です。

* シナリオ編集
* キャラクター位置調整
* 表情確認
* フェード時間調整
* カメラ演出調整
* ボイス・BGM指定
* 現在行からの再生
* ノード編集

### Bundle Parity Mode

実際のAssetBundle、Catalog、CRIロード経路を使用します。

用途は以下です。

* Bundleからロードできるか
* 依存アセットが欠けていないか
* Bundle解放後にメモリが戻るか
* CueSheetの寿命が正しいか
* セーブ・ロード後に再取得できるか
* Player環境と同じ挙動になるか

基本運用は以下です。

```text
作業中：
Authoring Mode

コミット前：
Bundle Parity Mode

統合時：
Player Build
```

---

## 9. CRIWARE導入方針

Naninovelの標準的なシナリオ記述を維持したまま、内部のオーディオ再生をCRIWAREへ置き換えたいです。

例えば、シナリオ側では以下を維持します。

```text
@bgm
@sfx
@voice
```

これらの内部実装を、Naninovelのオーディオサービス差し替え機構を利用してCRIWAREへ接続します。

CRI専用コマンドは、CRI固有機能だけに限定します。

例：

```text
@setAisac
@setBus
@criSnapshot
@setSelector
```

確認対象は以下です。

* BGM再生・停止
* クロスフェード
* SFX多重再生
* ボイス再生
* オートボイス
* バックログからのボイス再生
* Master/BGM/SFX/Voice音量
* アプリ停止・復帰
* セーブ・ロード後の音声状態
* ロールバック
* スキップ
* CueSheetのロード・解放
* AssetBundle経由のCRIデータ取得

特に以下の3つの寿命を一致させる必要があります。

```text
Naninovel側のリソース管理
AddressablesのHandle
CRI CueSheetの参照カウント
```

---

## 10. セーブ機能の方針

セーブ・ロードは初期段階から重点的に分析します。

単にセーブボタンが動作するかではなく、以下を理解したいです。

* ゲーム状態
* グローバル状態
* ユーザー設定
* シナリオ位置
* 表示中の背景
* 表示中のキャラクター
* 表情
* カメラ状態
* UI状態
* BGM・ボイス状態
* カスタムサービスの状態
* ロールバックとの関係
* スキップとの関係
* 既読管理
* コンテンツ更新時の互換性

自作側には、早い段階からセーブバージョン情報を持たせます。

```text
SaveSchemaVersion
GameContentVersion
ScenarioRevision
AdvPlatformVersion
NaninovelVersion
Timestamp
PlayTime
CurrentScenarioId
CurrentLineIndex
```

将来のマイグレーション入口を最初から用意します。

---

## 11. シナリオ・演出制作環境

既存のNaninovel Story Editorやノード機能をまず分析します。

最初から完全な独自ノードエディタを作るのではなく、既存機能を使って実制作を行い、不足部分だけを追加したいです。

追加候補は以下です。

### 現在行またはラベルから再生

選択中のシナリオ行やラベルから、確認に必要な状態を構築して再生します。

### 演出プリセット

例：

```text
キャラ登場・左
キャラ登場・右
驚き
画面振動・小
画面振動・大
白フラッシュ
暗転
カメラ寄り
カメラ引き
```

選択したプリセットから標準的なNaninovelコマンドを生成します。

### パラメータ調整パネル

実行中に以下を変更し、その結果をシナリオへ反映します。

```text
位置
スケール
フェード時間
イージング
色
震幅
揺れ時間
カメラズーム
```

### シーンスナップショット

以下の状態を一時保存し、演出確認の開始地点として復元します。

* 背景
* キャラクター
* 表情
* 位置
* UI
* BGM
* カメラ

独自ノードデータを最終的な唯一のマスタにはせず、可能な限り標準的な`.nani`へ出力します。

```text
視覚ツール
    ↓
標準.nani
    ↓
Naninovel
```

---

## 12. 自動テスト・ビルド基盤

AIにコードを書かせる前に、コードの正否を機械的に判定する基盤を作ります。

最低限、以下を自動化します。

```text
Compile Check
EditMode Tests
PlayMode Tests
Naninovel E2E Tests
AssetBundle Build
Bundle Load Test
Player Build
Forbidden Diff Check
Build Report
```

Unityの`-batchmode`を使用します。

AIやレビューモデルが「問題ない」と判断しても、コンパイルやテストが失敗した場合は不合格です。

ビルド入口は一本化します。

```text
AdvBuildPipeline
  ├── ValidateProject
  ├── ValidateVendorDiff
  ├── ReimportNaninovelScripts
  ├── NaninovelPreprocess
  ├── BuildContentCatalog
  ├── BuildAssetBundles
  ├── ValidateBundleDependencies
  ├── BuildPlayer
  ├── RunBundleSmokeTest
  ├── WriteBuildReport
  └── NaninovelPostprocess
```

コマンドラインのイメージは以下です。

```bash
Unity \
  -batchmode \
  -quit \
  -projectPath <project> \
  -executeMethod AdvPlatform.Editor.Build.AdvBuildCli.Run \
  -advTarget Windows64 \
  -advBuildBundles true \
  -advBuildPlayer true \
  -advRunTests true
```

macOSではターゲットを切り替えます。

---

## 13. 二台間のプロジェクト管理

MacとWindowsで、同じUnityプロジェクトフォルダを直接共有しません。

各PCに独立したローカルクローンを置きます。

```text
Mac:
~/Projects/AdvGame

Windows:
D:\Projects\AdvGame
```

共有するものはGit上のソースです。

共有しないものは以下です。

```text
Library/
Temp/
Logs/
Obj/
UserSettings/
BuildCache/
ローカルモデル
一時生成画像
```

大きな画像、音声、CRIデータなどはGit LFSまたは専用ストレージを利用します。

AssetBundleやPlayer Buildはソースではなく、Artifact Storageへ保存します。

---

## 14. AIチームの役割分担

AIを、人間のチームに近い役割で分担します。

### 人間：プロダクトオーナー

担当：

* ゲームとして何を作るか
* プレイヤー体験
* 仕様の優先順位
* 設計方針の承認
* 最終マージ判断
* 実機での感覚的な品質評価

### Claude：リードエンジニア

LangGraphからClaude APIを利用します。

担当：

* 要件整理
* アーキテクチャ設計
* タスク分解
* 変更範囲の指定
* 受け入れ条件の定義
* 難しい技術判断
* 最終的な設計レビュー
* 実装結果の統合判断

Claudeにはリポジトリ全体を毎回渡すのではなく、必要な仕様、関連コード、差分、テスト結果、未解決事項を渡します。

### Gemini：シニアエンジニア／レビュー担当

GoogleのAPIを利用します。

担当：

* スタッフコードのレビュー
* バグ原因の切り分け
* テスト不足の指摘
* 設計逸脱の検出
* 修正指示
* Claudeとは別視点からのレビュー

現段階は個人同人規模のため、Google APIへの情報送信リスクは許容しています。

ただしAPIキーや認証情報など、直接的な秘密情報は入力しません。

### ローカルQwen：スタッフエンジニア

Mac上で30B級コードモデルを動かします。

担当：

* 指定クラスの実装
* 小規模なリファクタ
* テスト追加
* エラー修正
* データ変換
* シナリオ関連の定型処理
* ドキュメント生成
* コードベース分析

タスクは小さく限定します。

例：

```yaml
task_id: ADV-AUDIO-001

objective:
  IAudioManagerのPlaySfx相当処理をCRIで実装する

allowed_paths:
  - Assets/AdvPlatform/Runtime/Audio/**
  - Assets/AdvPlatform/Tests/Audio/**

forbidden_paths:
  - Assets/Vendor/**

acceptance:
  - Unity compile succeeds
  - EditMode tests pass
  - PlayMode audio smoke test passes
  - no vendor files modified

max_attempts: 3
```

### 自動ビルド・QA

LLMではない機械的な判定担当です。

担当：

* Unityコンパイル
* テスト
* AssetBundleビルド
* Player Build
* 禁止フォルダ変更検知
* シナリオ構文確認
* コンテンツ参照整合性
* Git差分検査

---

## 15. LangGraphの使い方

LangGraphを、AI同士が自由に会話する会議システムとして使うのではなく、状態を持った作業ラインとして使用します。

想定フローは以下です。

```text
人間が要件を入力
    ↓
Claude Leadがタスク仕様と完了条件を作成
    ↓
Context Builderが必要な資料だけ収集
    ↓
ローカルQwenがGit Worktree上で実装
    ↓
静的検査
    ↓
Unity Batchmode
    ├── Compile
    ├── EditMode Test
    ├── PlayMode Test
    ├── AssetBundle Build
    └── Player Build
    ↓
失敗時はQwenへ修正指示
    ↓
Geminiがコードレビュー
    ↓
Claudeまたは人間が最終確認
    ↓
マージ
```

LangGraphのStateには最低限、以下を持たせます。

```text
task_id
objective
acceptance_criteria
allowed_paths
forbidden_paths
context_sources
current_patch
compile_result
test_result
bundle_result
review_result
attempt_count
model_id
status
```

AIの並列数を増やすより、失敗しても再実行できる作業キューを重視します。

---

## 16. MacとWindows間のAI作業フロー

想定している自動化フローは以下です。

```text
1. MacのLangGraphにタスクを登録

2. Mac側でGit Worktreeを作成

3. Qwen 30Bがコードを分析・編集

4. Macで静的チェック
   - Vendor変更検査
   - ファイル形式検査
   - Git差分検査

5. 作業ブランチをGitへPush

6. Windows Runnerがブランチを取得

7. WindowsでUnity Batchmodeを実行
   - コンパイル
   - EditMode Test
   - PlayMode Test
   - Windows AssetBundle Build
   - Bundle Load Test
   - Windows Player Build

8. ログとテスト結果をMacへ返す

9. 失敗した場合はQwenが修正

10. 通過後、Windows Editorで人間が確認
```

Windowsへのリモート実行にはOpenSSHや専用Runnerを使用する想定です。

---

## 17. ローカルモデル方針

最初から30B級のコードモデルを主力にします。

小型モデルを先に導入してから乗り換える方法は取らず、30Bモデルのまま、コンテキスト長、量子化、学習規模を小さくして段階的に検証します。

主力候補はQwen系コードモデルです。

想定初期設定：

```text
Model:
Qwen 30B級コードモデル

Quantization:
Q4またはQ6

Context:
16K〜32Kから開始

Parallel generation:
1

Deployment:
Mac上のMLX-LMまたはOpenAI互換APIサーバー
```

WindowsからもLAN経由でMac上のモデルを利用します。

---

## 18. ローカルモデルの専門化

ローカルモデルを、このプロジェクトの実装スタッフとして専門化したいです。

目的は単に知識を暗記させることではなく、以下の作業様式を安定して身につけさせることです。

* Vendor領域を変更しない
* 小さな差分を作る
* 指定されたパスだけを変更する
* テストを追加する
* コンパイル結果を確認する
* エラーから修正する
* 不明なAPIを捏造しない
* AdvPlatformの境界を守る
* 指定フォーマットで作業結果を報告する
* 受け入れ条件を満たすまで反復する

知識と行動様式を分けて管理します。

### RAG・検索に入れるもの

* Naninovelの構造情報
* 公式ドキュメント
* 自作設計書
* AdvPlatform仕様
* 公開API一覧
* CRI連携仕様
* AssetBundle仕様
* セーブ仕様
* 過去のバグと修正
* バージョン情報
* ソースコードのSymbol Index

### 追加学習・専門化に使うもの

* 自作のタスク仕様
* 受け入れ条件
* 自分で承認したコード差分
* テストを通過した実装
* ローカルモデルの初回実装
* コンパイルエラー
* 修正版
* 人間のレビュー理由
* 最終採用された作業手順

クラウドモデルの出力をそのまま大量収集するのではなく、自作仕様、承認済みコード、テスト結果、ローカル作業ログを中心にデータセットを作ります。

コードモデルの追加学習はMac上で行います。

想定初期条件：

```text
Model:
30B級 Q4

Method:
QLoRA系

Batch size:
1

Sequence length:
2048〜4096

Gradient accumulation:
使用

Gradient checkpointing:
使用

Dataset:
最初は少量の高品質データ

Evaluation:
学習に使わない固定評価セット
```

---

## 19. モデル評価

モデルを改善できたかどうかを、印象ではなく固定課題で評価します。

評価課題の例：

* Naninovelカスタムコマンド追加
* CRI再生処理追加
* AssetBundleロード処理追加
* 存在しないコンテンツIDの検出
* セーブ可能なカスタム状態追加
* 指定UIの表示制御
* コンパイルエラー修正
* テスト追加
* Vendorを変更した実装の拒否
* AdvPlatformの責務違反の検出

評価指標：

```text
コンパイル成功率
テスト成功率
禁止パス変更率
人間が無修正で採用した割合
修正ループ回数
差分の小ささ
存在しないAPIの生成率
レビュー指摘数
```

---

## 20. Naninovel分析方針

最初から全ソースを無差別に要約するのではなく、システム境界を優先して分析します。

最初に分析したい対象は以下です。

1. 初期化フロー
2. エンジンサービス
3. カスタムサービス差し替え
4. セーブ・状態管理
5. Resource Provider
6. Addressables連携
7. Build Processor
8. Story Editor
9. ノード・シナリオ構造
10. スクリプトインポート
11. シナリオ実行・停止・再開
12. オーディオ管理
13. E2Eテスト

分析結果は文章だけでなく、構造化データとして保存します。

例：

```yaml
symbol: IAudioManager
assembly: Naninovel.Runtime
namespace: Naninovel
purpose: オーディオ再生管理
stateful: true

dependencies:
  - IStateManager
  - IResourceProviderManager

extension_strategy:
  - custom service implementation
  - runtime override

related_commands:
  - bgm
  - sfx
  - voice

tests:
  - play_bgm
  - stop_bgm
  - save_restore_bgm

source_version: "<Naninovel version>"
source_reference: "<file or document>"
confidence: high
```

目的は「完全な要約集」ではなく、出典とバージョンを持った検索可能な知識ベースを作ることです。

---

## 21. BGDataについて

BGDataは将来的にゲームデータのマスタとして導入しますが、現時点では後回しです。

先に以下を安定させます。

* Naninovel基盤
* AssetBundle
* CRI
* セーブ
* 制作ツール
* 自動テスト
* AI作業フロー

その後、BGDataから以下を生成・連携する構成を検討します。

```text
BGData
  ↓
Validator
  ↓
中間データ
  ↓
.nani
コンテンツマニフェスト
ローカライズキー
テストデータ
```

BGData導入時も、物理AssetBundle名ではなく、安定した論理IDを中心に設計します。

---

## 22. 最初のマイルストーン

最初の完成地点を`AdvPlatform 0.1`とします。

完了条件は以下です。

```text
1. Naninovel本体への変更がない

2. Vendor、AdvPlatform、Gameが分離されている

3. AdvPlatform用asmdefが存在する

4. Batchmodeでコンパイルできる

5. EditMode Testが通る

6. PlayMode Testが通る

7. Windows向けAssetBundleを生成できる

8. macOS向けAssetBundleを生成できる

9. AssetBundleからリソースを読み込める

10. CRIでBGM、SFX、Voiceを再生できる

11. 標準的なNaninovelシナリオ記述からCRIを操作できる

12. セーブ・ロード後にシナリオ状態を復元できる

13. セーブ・ロード後に必要な音声状態を復元できる

14. シナリオを任意の位置付近から確認できる

15. Vendor領域の変更を自動検出できる

16. Qwenが限定されたフォルダ内で修正できる

17. MacからWindowsのUnity検証を起動できる

18. 実装、テスト、レビューのログを保存できる
```

---

## 23. 現時点でClaude Leadに期待すること

この構想を前提として、リードエンジニアとして以下を整理してほしいです。

1. 全体アーキテクチャのレビュー
2. NaninovelとAdvPlatformの責務境界
3. AssetBundle／Addressables抽象化の設計
4. CRIWARE統合の進め方
5. セーブ・ロード調査の進め方
6. Story Editorおよび制作プレビュー拡張の方針
7. リポジトリ・asmdef・パッケージ構成
8. WindowsとMacのビルド分担
9. LangGraphのState設計
10. Claude、Gemini、Qwenの役割分担
11. Unity Batchmodeによる検証フロー
12. 最初に作る契約テスト
13. AdvPlatform 0.1までのマイルストーン
14. 各マイルストーンをAIへ振れる粒度へのタスク分解
15. 技術的に危険な箇所と、先に検証すべき仮説
16. 現段階で決定せず保留した方がよい項目

設計では、将来の理想形を一度に作るのではなく、まず小さな実装で技術的な仮説を検証し、その結果をもとに基盤を固定してください。

また、NaninovelやCRIWAREの既存機能を不用意に再実装せず、公開された拡張ポイントを利用することを優先してください。

最終的な目標は、AIが大量のコードを書くことではなく、以下のループを安定して回せる開発環境を作ることです。

```text
人間が目的を決める
    ↓
リードが実装可能なタスクへ分解する
    ↓
ローカルスタッフが実装する
    ↓
機械的なテストで判定する
    ↓
シニアがレビューする
    ↓
人間が体験として確認する
    ↓
成功した作業を次の自動化へ利用する
```

---

Claudeへ最初に依頼する文としては、最後に以下を付けると進めやすいです。

> 上記の構想について、まず実装を始めずにアーキテクチャレビューを行ってください。
> 「確定してよい方針」「小さく技術検証すべき方針」「現時点では保留すべき方針」に分けて整理し、AdvPlatform 0.1までの推奨実装順、各段階の完了条件、最初の10タスクを提示してください。
> 特に、Naninovel本体を変更しないこと、AssetBundle前提であること、WindowsとMacの二台構成、Unity Batchmodeによる自動判定を重要な制約として扱ってください。