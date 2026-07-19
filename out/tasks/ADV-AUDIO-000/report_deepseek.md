```markdown
# Audio Feature Gap Report

## 評価観点1: 容量圧縮（HCA / ADX2フォーマット対応）

### Naninovel標準
- **可否**: 不可  
- **根拠**: 分析資料にはHCAおよびADX2フォーマットに関する記述は存在しない。システムはUnityEngineの`AudioClip`および`AudioSource`を使用しており（`Runtime/Audio/AudioClipState.cs.yaml`、`AudioController.cs.yaml`、`AudioManager.cs.yaml`、`AudioTrack.cs.yaml`、`IAudioPlayer.cs.yaml`）、標準のUnityオーディオパイプラインに依存している。独自コーデックや圧縮フォーマットの差し替え機構は提供されていない。

### Unity標準
- **可否**: 不可  
- **根拠**: Unity標準の`AudioClip`はWAV、MP3、OGG、AAC等の一般的なフォーマットに対応するが、HCAやADX2はサポート対象外。これらのフォーマットを再生するにはCRI ADX等のミドルウェアが必要となる。分析資料上も当該フォーマット対応の記述はない。

---

## 評価観点2: ボイスダッキング（ボイス再生中のBGM自動音量低減）

### Naninovel標準
- **可否**: 不可  
- **根拠**: `Runtime/Audio/AudioManager.cs.yaml`において、`AudioMixer`が存在しない場合は`player.Volume`をフォールバックする記述や、`IAudioManager`が`AudioMixerGroup`によるミキサーグループ連携、`GetAuthorVolume`/`SetAuthorVolume`によるキャラクター別音量制御をサポートしている事実は確認できるが、ボイス再生をトリガーとして自動でBGM音量を低減するダッキング機能そのものの実装は存在しない。分析資料に当該機能の有無を示す直接の記述はない。

### Unity標準
- **可否**: 不可  
- **根拠**: Unity標準の`AudioMixer`にはダッキング用の「Sidechain Compression」や「Ducking」機能は用意されていない（Unity標準のミキサーは手動のパラメータ操作やスクリプト制御が必要）。自動ダッキングを実現するにはカスタムスクリプトまたはアセットストア等の外部ソリューションが必要となる。

---

## 評価観点3: イントロ付きループBGM（イントロ区間を一度だけ再生しループ区間へ移行）

### Naninovel標準
- **可否**: 可  
- **根拠**: `Runtime/Audio/AudioController.cs.yaml`に`IntroClip`が実装されている。`Runtime/Audio/AudioTrack.cs.yaml`の`Play`メソッドでは、`IntroClip`が有効な場合に`Source.PlayOneShot(IntroClip)`でイントロを再生し、`Source.PlayScheduled(AudioSettings.dspTime + IntroClip.length)`でメインクリップの再生をスケジュールしている。ループ設定がtrueの場合、イントロ終了後にメイン区間へ移行してループする動作が標準で実装されている。

### Unity標準
- **可否**: 不可  
- **根拠**: Unity標準の`AudioSource`は単一クリップのループ再生（`loop`プロパティ）のみをサポートし、イントロ区間とループ区間を自動で切り替える機能は持たない。同様の動作を実現するにはスクリプトによる手動制御が必要であり、標準機能としては提供されていない。

---

## 不足項目サマリ

- **容量圧縮（HCA / ADX2フォーマット対応）**  
  - **CRI ADX LEでの代替可能性**: 可。CRI公式資料によれば、ADXはゲーム用途向けの低負荷・高圧縮コーデック「HCA」「HCA-MX」を提供しており、ADX LE版でも同ツールチェーン（AtomCraft含む）が利用可能であるため、HCA/ADX2フォーマットのエンコード・再生が実現できる。

- **ボイスダッキング（ボイス再生中のBGM自動音量低減）**  
  - **CRI ADX LEでの代替可能性**: 可。CRI ADXの「REACT」機能により、トリガカテゴリ（例: Voice）のキュー再生をきっかけに、変化カテゴリ（例: BGM）の音量を自動で下げるダッキングが可能である。プログラム側の特別な設定は不要で、変化速度・カーブ・ホールド時間・復帰時間はAtomCraft上で設定できる。LE版のチュートリアルにもREACTダッキングの項が含まれているため、LEでも同等の機能が利用可能。

---

## 結論

**CRI ADX LE導入を推奨する。**

理由は以下の通りである。Naninovel標準およびUnity標準では、容量圧縮（HCA/ADX2）とボイスダッキングの2項目が不足している。一方、CRI ADX LEは追加資料に基づき、HCA/HCA-MXによる高圧縮コーデックとREACT機能による自動ダッキングを提供しており、これらの不足を補完できる。また、イントロ付きループBGMについては標準で既に対応しているため、CRI ADX LE導入により重複しないメリットが得られる。LE版は無償で利用可能（一定の収益条件あり）であり、本プロジェクトの規模と要件に適合する可能性が高い。
```
