以下は、提供された分析資料（YAMLファイル群）のみを根拠として執筆した、Naninovel内部仕様書の「UIシステム」の章です。一般知識による補完や断定は行わず、資料に存在しない情報は「情報不足」として明記します。読者は自作基盤を安全に構築したいエンジニアを想定し、拡張ポイントと制約を重視しています。

---

# UIシステム

## 概要

本領域は、Naninovelエンジンにおけるすべてのユーザーインターフェース（UI）の生成・破棄・表示制御・モーダル管理・フォント設定・ローカライゼーション対応を統括する。`IUIManager`（`Runtime/UI/IUIManager.cs`）が中核サービスとして、`IManagedUI`インターフェース（`Runtime/UI/IManagedUI.cs`）に準拠したUIコンポーネントのライフサイクルを管理する。各UIは`CustomUI`基底クラス（`Runtime/UI/Common/CustomUI.cs`）や`ScriptableUIBehaviour`（`Runtime/UI/ScriptableUI/ScriptableUIBehaviour.cs`）を継承して実装され、表示/非表示のフェードアニメーション、フォーカス制御、セーブ/ロード時の状態シリアライズ、入力モード切替への対応を標準で備える。また、専用UI（バックログ、CGギャラリー、選択肢ハンドラー、設定メニュー、セーブ/ロード、トースト通知など）ごとに個別のインターフェースと実装クラスが用意され、DIコンテナによる差し替えが可能である。

## 主要クラスと責務

| クラス / インターフェース | 責務 | 出典 |
|---|---|---|
| `IUIManager` | UIオブジェクトの生成・破棄・表示制御・モーダル管理・フォント設定を統括する中核サービスインターフェース。`AddUI`、`RemoveUI`、`GetUI`、`SetUIVisibleWithToggle`などを定義。 | `Runtime/UI/IUIManager.cs` |
| `IManagedUI` | `IUIManager`によって管理されるUIオブジェクトの動作契約。`Initialize`、`ChangeVisibility`、`SetFont`/`SetFontSize`を定義。 | `Runtime/UI/IManagedUI.cs` |
| `CustomUI` | カスタムUIの基底実装およびランタイム管理クラス。`IManagedUI`を実装し、初期化の遅延実行（`LazyInitialize`）、セーブ/ロード時の可視性状態シリアライズ、フォント/サイズ変更対応、入力ミュート機能を提供。`HandleLocalizationChanged`はデフォルトでシリアライズ/デシリアライズを再実行するため、大規模なUIではオーバーライドして最適化を推奨。 | `Runtime/UI/Common/CustomUI.cs` |
| `ScriptableUIBehaviour` | UI要素の表示/非表示制御、フェードアニメーション、フォーカス管理、Canvasプロパティ操作を提供するUIBehaviourラッパークラス。`ChangeVisibility`、`SetVisibility`、`Show`、`Hide`、`SetFocus`などを定義。フォーカス制御は1フレーム遅延（`FocusDelayed`）を実装し、表示直後の誤入力送信を防止。 | `Runtime/UI/ScriptableUI/ScriptableUIBehaviour.cs` |
| `ScriptableUIControl<T>` | UIBehaviourを継承するUIコンポーネントのイベントバインドとアンバインドを管理する抽象基底クラス。`BindUIEvents`/`UnbindUIEvents`をサブクラスに委譲。 | `Runtime/UI/ScriptableUI/ScriptableUIControl.cs` |
| `ScriptableButton` | Unity UI ButtonをNaninovelのUIシステムに統合し、クリックイベントを公開するUIコントロール。`OnButtonClick`（protected virtual）を提供。 | `Runtime/UI/ScriptableUI/ScriptableButton.cs` |
| `ScriptableLabeledButton` | ラベル付きボタンのUI制御とクリックイベントの管理。`Interactable`プロパティと`SetInteractable`メソッドでインタラクション状態を制御。`CanvasGroup`フラグに応じて適用先を切り替え。 | `Runtime/UI/ScriptableUI/ScriptableLabeledButton.cs` |
| `ScriptableSlider` | Slider UIコンポーネントの制御と値変更イベントの公開。`OnValueChanged`（protected virtual）を提供。 | `Runtime/UI/ScriptableUI/ScriptableSlider.cs` |
| `ScriptableDropdown` | ドロップダウンUIコンポーネントの値変更イベントを管理・公開するUI制御クラス。 | `Runtime/UI/ScriptableUI/ScriptableDropdown.cs` |
| `ScriptableGrid<TSlot>` | ページネーション機能付きのグリッドUIコンポーネントを管理する抽象クラス。`BindSlot`（abstract）がサブクラスで必須実装。オブジェクトプールパターンを採用。 | `Runtime/UI/ScriptableUI/ScriptableGrid.cs` |
| `GameSettingsMenu` | ゲーム設定メニューのUI表示・タブ切替・入力処理・設定保存を担当。`SaveSettingsAndHide`（virtual）、`HandleCancelInput`/`HandleTabInput`（virtual）を提供。設定保存時に`InteractionBlocker`で入力競合を防止。 | `Runtime/UI/GameSettings/GameSettingsMenu.cs` |
| `SaveLoadMenu` | 保存・読み込み・クイックセーブ・自動セーブのUI管理とスロット操作の実装。`ShowLoad`/`ShowSave`（virtual）、`HandleLoadSlotClicked`/`HandleSaveSlotClicked`/`HandleDeleteSlotClicked`（virtual）を提供。確認ダイアログを介して操作を実行。 | `Runtime/UI/SaveLoad/SaveLoadMenu.cs` |
| `BacklogPanel` | バックログ履歴のUI表示・メッセージ管理・セーブ/ロード対応を行うパネル。`SpawnMessage`、`HandleVisibilityChanged`、`ClearMessages`（virtual）を提供。メッセージUIのオブジェクトプールと容量制限を管理。 | `Runtime/UI/Backlog/BacklogPanel.cs` |
| `ChoiceHandlerPanel` | 選択肢を表示・管理するUIビュー。ボタンの生成・破棄、フォーカス制御、ローカライズ、状態のシリアライズ/デシリアライズを担当。`IManagedUI.ChangeVisibility`をオーバーライドし、`@showUI`/`@hideUI`コマンドの使用を拒否して`@show`/`@hide`の強制を行っている。 | `Runtime/UI/ChoiceHandler/ChoiceHandlerPanel.cs` |
| `UIManager` | `IUIManager`の実装クラス。UIPrefabの生成・破棄、表示状態管理、モーダル階層制御、フォント・ローカライズ対応を行うコアサービス。UIの生成は`Engine.AddPostInitializationTask`で遅延実行される。 | `Runtime/UI/UIManager.cs` |
| `UIConfiguration` | UI関連リソースの読み込み設定、レイヤー管理、フォントオプションを定義する設定クラス。`EditInProjectSettings`属性によりプロジェクト設定アセットとして扱われる。 | `Runtime/UI/UIConfiguration.cs` |

## 仕組みの流れ

1. **エンジン起動とUI初期化**: `UIManager`は`Engine.AddPostInitializationTask`を使用して、UIプレハブの生成を遅延実行する（`Runtime/UI/UIManager.cs`）。`IManagedUI.Initialize`を呼び出し、各UIコンポーネントの非同期初期化を実行する。

2. **UIの表示/非表示**: `ScriptableUIBehaviour.ChangeVisibility`が呼ばれると、`CanvasGroup`のアルファ値（`Opacity`）を`FloatTween`で補間し、可視性遷移アニメーションを実行する。アニメーション完了までメソッドがブロックされる（`Runtime/UI/ScriptableUI/ScriptableUIBehaviour.cs`）。`IManagedUI.ChangeVisibility`は即座に`Visible`プロパティを反映させる仕様。

3. **セーブ/ロード時の状態保存**: `CustomUI.SerializeState`/`DeserializeState`（`Runtime/UI/Common/CustomUI.cs`）が呼ばれ、UIの可視性状態や内部データ（バックログのメッセージリスト、選択肢の状態など）を`GameStateMap`に保存/復元する。

4. **ローカライゼーション変更**: `ILocalizableUI.HandleLocalizationChanged`が全UIに通知され、`CustomUI`のデフォルト実装ではシリアライズ/デシリアライズを再実行する。大規模なUIではオーバーライドして最適化が必要（`Runtime/UI/Common/CustomUI.cs`）。

5. **入力モード切替**: `CustomUI`は`HandleInputModeChanged`を実装し、ポインティングデバイスモードとキーボード/コントローラーモードでフォーカス管理を切り替える（`Runtime/UI/Common/CustomUI.cs`）。`ScriptableUIBehaviour`はフォーカス制御に1フレーム遅延（`FocusDelayed`）を実装し、表示直後の誤入力を防止する（`Runtime/UI/ScriptableUI/ScriptableUIBehaviour.cs`）。

6. **モーダルUI管理**: `IUIManager.AddModal`/`RemoveModal`でモーダル階層を制御。`IManagedUI`の`ModalGroup`に`'*'`を指定すると、明示的な解除までモーダル状態を維持する（`Runtime/UI/IManagedUI.cs`）。

## 拡張ポイント

- **IManagedUIインターフェースの実装差し替え**: `IUIManager`経由で任意の`IManagedUI`実装に差し替え可能（`Runtime/UI/IManagedUI.cs`）。`Initialize`、`ChangeVisibility`、`SetFont`/`SetFontSize`をカスタマイズできる。
- **IUIManagerの実装差し替え**: インターフェース自体がDI差し替えに対応（`Runtime/UI/IUIManager.cs`）。
- **CustomUIの仮想メソッド**: `Initialize`、`SetFont`、`SetFontSize`、`HandleLocalizationChanged`、`SerializeState`、`DeserializeState`、`HandleInputModeChanged`、`BindInput`、`FindFocusObject`などが`protected virtual`として公開（`Runtime/UI/Common/CustomUI.cs`）。
- **ScriptableUIBehaviourの仮想メンバー**: `ChangeVisibility`、`SetVisibility`、`Show`、`Hide`、`SetFocus`、`TryFocusOnNavigation`などが`protected virtual`。`FocusObject`などのプロパティも`virtual`（`Runtime/UI/ScriptableUI/ScriptableUIBehaviour.cs`）。
- **各専用UIの仮想メソッドとシリアライズフィールド**:
  - `BacklogPanel`: `SpawnMessage`、`HandleVisibilityChanged`、`DeserializeMessage`、`ClearMessages`、`FormatChoices`、`FormatChoice`、`ScrollToBottom`、`FindFocusObject`（`Runtime/UI/Backlog/BacklogPanel.cs`）
  - `ChoiceHandlerPanel`: `ChoiceButtons`、`ButtonsContainer`、`DefaultButtonPrefab`、`FocusChoiceButtons`、`AddChoiceButton`、`RemoveChoiceButton`、`LoadCustomButtonPrefab`（`Runtime/UI/ChoiceHandler/ChoiceHandlerPanel.cs`）
  - `SaveLoadMenu`: `ShowLoad`、`ShowSave`、`HandleLoadSlotClicked`、`HandleSaveSlotClicked`、`HandleDeleteSlotClicked`、`ShiftSlots`、`LoadSaveSlot`、`FindFocusObject`（`Runtime/UI/SaveLoad/SaveLoadMenu.cs`）
  - `GameSettingsMenu`: `Tabs`、`SaveSettingsAndHide`、`HandleCancelInput`、`HandleTabInput`（`Runtime/UI/GameSettings/GameSettingsMenu.cs`）
  - `ConfirmationPanel`: `Confirm`、`Notify`、`SetMessage`、`Confirmed`（`Runtime/UI/Confirmation/ConfirmationPanel.cs`）
  - `ToastUI`: `Show`、`TrySelectAppearance`（`Runtime/UI/Toast/ToastUI.cs`）
  - `VariableInputPanel`: `SetSummary`、`SetPredefinedValue`、`ParseValue`、`ResumePlayback`（`Runtime/UI/VariableInput/VariableInputPanel.cs`）
- **ScriptableGrid<TSlot>の拡張**: `InitializeSlot`（virtual）、`BindSlot`（abstract、サブクラスで必須実装）、`SelectPage`、`Paginate`（virtual）（`Runtime/UI/ScriptableUI/ScriptableGrid.cs`）。
- **FontChanger**: `ApplySelectedFont`（public virtual）、`HandleFontNameChanged`/`HandleFontSizeChanged`（protected virtual）（`Runtime/UI/Text/FontChanger.cs`）。
- **UIEvents**: `HandleVisibilityChanged`（virtual）とInspector設定可能な`UIName`フィールドで、UnityEventを介したUI状態変化の外部購読を実現（`Runtime/UI/UIEvents.cs`）。

## 制約・注意点

- **UIプレハブのルートにIManagedUIが必要**: `IUIManager.AddUI`は、プレハブのルートに`IManagedUI`コンポーネントを要求する（`Runtime/UI/IUIManager.cs`）。自作UIを追加する場合は、必ず`IManagedUI`を実装したコンポーネントをルートオブジェクトにアタッチすること。
- **CanvasGroupコンポーネント必須**: `ScriptableUIBehaviour`は、同じGameObjectに`CanvasGroup`がアタッチされていることを前提とする。存在しない場合、`Opacity`、`Interactable`、`Canvas`プロパティ操作が機能しない（`Runtime/UI/ScriptableUI/ScriptableUIBehaviour.cs`）。
- **@showUI/@hideUIの使用制限**: `UITextPrinterPanel`と`ChoiceHandlerPanel`は`IManagedUI.ChangeVisibility`を明示的に実装し、`@showUI`/`@hideUI`コマンドの使用を拒否している。代わりに`@show`/`@hidePrinter`や`@show`/`@hide`コマンドを使用する必要がある（`Runtime/UI/TextPrinter/UITextPrinterPanel.cs`、`Runtime/UI/ChoiceHandler/ChoiceHandlerPanel.cs`）。
- **初期化タイミングの注意**:
  - `ClickThroughPanel.Show`は`Awake`後に呼び出す必要がある。インスタンス生成直後の呼び出しは`NullReferenceException`を引き起こす可能性がある（`Runtime/UI/ClickThrough/ClickThroughPanel.cs`）。
  - `EngineInitializationUI`はエンジン初期化完了前に使用しないこと（`Runtime/UI/Loading/EngineInitializationUI.cs`）。
- **非同期処理のエラーハンドリング**:
  - `ControlPanelQuickSaveButton`と`ControlPanelQuickLoadButton`は`async void`で実装されており、エラー発生時に`UIComponent.interactable`が`true`のまま固定される可能性がある（`Runtime/UI/ControlPanel/ControlPanelQuickSaveButton.cs`、`Runtime/UI/ControlPanel/ControlPanelQuickLoadButton.cs`）。
  - `TitleExitButton`も`async void`であり、エラーハンドリングや完了保証に注意が必要（`Runtime/UI/Title/TitleExitButton.cs`）。
- **フォーカス管理のモード依存**: `ScriptableUIBehaviour.FindFocusObject`は、ポインティングデバイスモードでは`null`を返し、キーボード/コントローラーモードのみフォーカスオブジェクトを返す（`Runtime/UI/ScriptableUI/ScriptableUIBehaviour.cs`）。同様に、`ScrollOnFocus`はゲームパッドまたはキーボード入力モード時のみスクロール処理を実行する（`Runtime/UI/Common/ScrollOnFocus.cs`）。
- **Engine.GetServiceOrErrの使用**: 多くのUIクラスが`Engine.GetServiceOrErr<T>()`でサービスを取得する。サービスが未登録の場合、実行時エラーが発生する。特に`IUIManager`、`IStateManager`、`IAudioManager`などは、エンジン起動時に必ず登録されている必要がある（各UIファイルのdependenciesに記載）。
- **UIの親階層依存**: `BacklogCloseButton`、`CGGalleryReturnButton`、`ExternalScriptsBrowserReturnButton`、`SaveLoadMenuReturnButton`、`TipsReturnButton`などは`GetComponentInParent`で対象UIパネルを取得する。シーン階層構造に依存する実装であるため、UIプレハブの階層を変更する場合は注意が必要。
- **大規模UIでのHandleLocalizationChanged最適化**: `CustomUI.HandleLocalizationChanged`のデフォルト実装はシリアライズ/デシリアライズを再実行するため、大規模なUIではオーバーライドして最適化を推奨（`Runtime/UI/Common/CustomUI.cs`）。
- **セーブ/ロード時の状態整合性**: `ChoiceHandlerPanel`は`removeAllButtonsPending`を状態保存しない。これはロード時のテキスト解決エラーを防ぐための設計（`Runtime/UI/ChoiceHandler/ChoiceHandlerPanel.cs`）。

## 情報不足の領域

- **RevealableTextPrinterPanelの詳細**: `Runtime/UI/TextPrinter/RevealableTextPrinterPanel.cs.yaml`の内容が空であり、内部構造、拡張ポイント、制約が分析資料から読み取れない。`FloatingTextPrinterPanel`がこれを継承していること、`RevealableTextPrinterPanel`が`UITextPrinterPanel`を継承していることは他のYAMLから推測できるが、詳細は不明。
- **CGスロットのグリッド配置ロジック**: `CGGalleryGridSlot`と`CGGalleryPanel`の詳細な配置ロジック（グリッドの列数、スロットサイズ、ページネーションの動作）が、資料からは完全に理解できない。`ScriptableGrid`の抽象実装に依存していることは分かるが、具体的なレイアウトパラメータは`UIConfiguration`や各パネルのシリアライズフィールドに依存する可能性が高い。
- **UIManagerの完全な初期化フロー**: `UIManager.cs`のYAMLが不完全であり（`Engine.AddPostInitializat ... zationTask`で途切れている）、UI生成の正確な遅延実行タイミングや、`AddUI`の内部処理の詳細が不明。
- **カスタムUIの具体的な登録手順**: `IUIManager.AddUI`の呼び出し方法や、独自の`IManagedUI`実装をエンジンに登録するための具体的なコードパターンが、分析資料からは読み取れない。エンジンのサービスロケーターにどのように登録するか、あるいは自動生成される仕組みかは、更なる分析が必要。
- **Addressablesバンドルビルドの出力先**: 深掘り回答から、Addressablesバンドルビルドの出力先パスは分析資料に記載がないと判明している。`UIConfiguration`にその設定があるかどうかも資料からは判断できない。
