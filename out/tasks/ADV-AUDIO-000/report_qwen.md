

# AudioFeatureGapReport

## 容量圧縮（HCA / ADX2フォーマット対応）
- **Naninovel標準**: 可否: 情報不足(要追加分析)
- **Unity標準**: 可否: 情報不足(要追加分析)
- **根拠**: 分析資料にはHCAフォーマットおよびADX2フォーマットに関する記述は存在しない。システムは`Runtime/Audio/AudioController.cs.yaml`、`Runtime/Audio/AudioManager.cs.yaml`、`Runtime/Audio/AudioTrack.cs.yaml`、`Runtime/Audio/IAudioPlayer.cs.yaml`等で示される通り、`UnityEngine.AudioClip`および`AudioSource`を使用している。コーデック対応範囲およびフォーマット変換の事実が資料内にないため、標準機能での対応可否は情報不足(要追加分析)とする。

## ボイスダッキング（ボイス再生中のBGM自動音量低減）
- **Naninovel標準**: 可否: 情報不足(要追加分析)
- **Unity標準**: 可否: 情報不足(要追加分析)
- **根拠**: `Runtime/Audio/AudioManager.cs.yaml`では`AudioMixer`が存在しない場合のフォールバック処理が記載され、`Runtime/Audio/IAudioManager.cs.yaml`では`AudioMixerGroup`によるミキサーグループ連携や`GetAuthorVolume`/`SetAuthorVolume`によるキャラクターごとのボイス音量制御がサポートされている。`Runtime/Audio/IAudioPlayer.cs.yaml`でもミキサーグループの指定サポートが記載されているが、ボイス再生時にBGMを自動で低減するダッキング機能そのものの有無に関する直接の事実は記述されていない。

## イントロ付きループBGM（イントロ区間を一度だけ再生しループ区間へ移行）
- **Naninovel標準**: 可否: 可能
- **Unity標準**: 可否: 情報不足(要追加分析)
- **根拠**: `Runtime/Audio/AudioController.cs.yaml`で`IntroClip`を実装しており、`Runtime/Audio/AudioTrack.cs.yaml`では`IntroClip`対応として`PlayOneShot`と`PlayScheduled`を組み合わせる実装が確認できる。また`Runtime/Audio/IAudioPlayer.cs.yaml`で`introClip`のサポートを含む契約定義がなされている。これによりNaninovel標準ではイントロ再生後のループ移行が可能と判断される。Unity標準の対応可否については分析資料に記述がないため情報不足(要追加分析)とする。

## 不足項目サマリ
- 容量圧縮（HCA/ADX2フォーマット対応）: 分析資料にフォーマット対応の事実がなく、標準機能での代替可否が不明。
  - CRI ADX LE代替可否: 分析資料には「CRI ADX LE」の機能仕様およびフォーマット対応に関する記載が一切ないため、代替可能かどうかの見解は情報不足(要追加分析)とする。
- ボイスダッキング（ボイス再生中のBGM自動音量低減）: 分析資料に自動音量低減機能の事実がなく、標準機能での代替可否が不明。
  - CRI ADX LE代替可否: 分析資料には「CRI ADX LE」の機能仕様および自動ダッキング機能に関する記載が一切ないため、代替可能かどうかの見解は情報不足(要追加分析)とする。
- イントロ付きループBGM: Unity標準の対応可否が不明。
  - CRI ADX LE代替可否: 分析資料には「CRI ADX LE」の機能仕様およびループ制御に関する記載が一切ないため、代替可能かどうかの見解は情報不足(要追加分析)とする。

## 結論
CRI ADX LE導入を推奨しない。
本分析では、容量圧縮フォーマット対応、ボイスダッキング機能、イントロ付きループBGMの3観点すべてにおいて、Naninovel標準およびUnity標準の対応可否が「情報不足(要追加分析)」と判断された。さらに「CRI ADX LE」の機能仕様や代替可否に関する事実資料がブリーフィングに存在しないため、導入の技術的妥当性およびコスト対効果を評価する根拠が不足している。必要な事実資料の追加分析が完了し、代替可否が明確になってから再評価を行うべきである。
