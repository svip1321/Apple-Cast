<p align="center"><img src="apple_cast_logo_n.png" alt="Apple Cast" width="112"></p>

# Apple Cast · Windows 用ワイヤレス画面ミラーリング

[简体中文](README.md) · [English](README.en.md) · [Deutsch](README.de.md) · [Español](README.es.md) · [Français](README.fr.md) · [日本語](README.ja.md) · [한국어](README.ko.md)

Windows 向けの AirPlay 画面ミラーリング・オーディオ受信アプリ。オプションで実験的な双方向 AirDrop ファイル転送を利用できます。

> 現在の正式版 **v2.0.5**、旧版 v2.0.3, v2.0.2 および v1.0.1（旧タグ v2026.12.04）。 [v2.0.5 Release](https://github.com/svip1321/Apple-Cast/releases/tag/v2.0.5)

### v2.0.5 · Windows 11 互換性ホットフィックス（2026-12-30）

- Windows 11 上でウィンドウは表示されるもののマウス・キーボード操作が反応しない問題に対応。入力やフォーカスを妨げる可能性のあるレイヤード角丸実装を戻し、ウィンドウボタンとアニメーションを維持。
- 画面スリープ後の再接続時に GStreamer デコーダーの出力を復旧。透明なドラッグ層によるボタンの遮蔽を修正し、通常の矢印カーソルを使用。四隅からのサイズ変更は維持。
- v2.0.1–v2.0.4 と既存のインストール先を検出し、旧プログラム・ミラーリングプロセスと既存のオプション AirDrop サービスを停止して更新。ユーザーデータを保持し、ドライバーを自動インストールしない。
- 画質、音声・映像の遅延設定、AirDrop の改善は変更なし。開発者報告では H.265 起動15回、H.264 起動6回、スリープ模擬復帰2回（各60フレーム）成功。MSI は67件の回帰テスト、ローカルサービス6サイクル、1,131ファイルの検証に合格。Windows 11/iPhone 実機検証は引き続き確認が必要。

### v2.0.3 · ウィンドウ、AirPlay、AirDrop の更新（2026-12-30）

- **ウィンドウ：** 現在の `main.pyw` を Python、pywebview（WebView2）、C++ ネイティブウィンドウ部品とともにパッケージ化し、既存の HTML/CSS/JS を維持。従来のタイトルバーの代わりに、右上に閉じる・最小化・最大化/復元の独自ボタンとホバー反応を配置。移動、サイズ変更、テーマ、高 DPI を維持し、Windows 10 では互換処理を使用。
- **AirPlay：** 現行の UxPlay/GStreamer エンジンと更新されたネイティブ投影ウィンドウ制御を統合。CPU/GPU デコード、1080p/1440p/2160p、H.264/H.265、WASAPI、ロスレス音声を維持。起動/停止、ローカル RTSP 応答、デバイス列挙、プロセス終了を検証。画質や遅延は機器・ネットワークに依存。
- **AirDrop：** NekoDrop エンジンを維持し、継続的な検出、更新、BLE/リンク復旧、送受信タイムアウト、遅延した受信確認、キャンセル、タスク解放の関連ロジックを修正。オプションのドライバーとサービスは別途設定し、MSI で自動導入しない。ハードウェアによって互換性は異なる。
- **インストールと検証：** 7 言語（未対応時は英語）、デスクトップ/スタートメニュー、アンインストール、インストール先、ユーザーデータの分離を維持。31 インターフェース、AirPlay 4 回・AirDrop 2 回のローカルサービス起動/停止、実エンジンによる双方向ループバック転送を含む 67 件の回帰テスト、1,131 ファイルの展開後の一致確認に合格。今回の iPhone 実機による無線映像・音声や双方向 AirDrop は未検証。

> 以下の v2.0.3, v2.0.2 の説明は履歴として保持。現在のソース構成と MSI ビルドについては [SOURCE.md](SOURCE.md) および [ビルドノート](packaging/msi-v2.0.5/README.md) を参照。

**2.0.2 インストール更新：** 元の論理ウィンドウ 1200×720 を保持、DPI は物理ピクセル換算のみで WebView レイアウトや映像比率を変えません。MSI 初画面で7言語を選択、対応するシステム既定言語、それ以外は英語を初期選択し手動変更可能。デスクトップ/スタートメニューのショートカットと、標準 Windows Installer 対話型削除を呼び出す `uninstall.exe` を作成しユーザーデータを保持。AirDrop ドライバーは別管理、システム通知/UAC/角丸は Windows に依存します。

インストール先：`C:\TEMP` を選ぶと `C:\TEMP\Apple Cast` にインストールし、末尾が Apple Cast の場合は重複させず直接使用します。

## 1. 新機能と改善

- AirPlay の画面ミラーリング、ALAC 音声のみ、適応型の3モード。実際にネゴシエートされた解像度やコーデック表示。
- 実験的 AirDrop の送受信、近くのデバイス検出、ファイル選択・ドラッグ＆ドロップ、進捗リング、送信キャンセル、実際の完了応答。
- 利用可能な GPU デコーダー、WASAPI 出力デバイスの列挙と選択、更新や利用不能のチェック。
- 7言語、ライト/ダーク/システム連動、アコーディオン、ウィンドウ角丸、ばね運動、確認カード。
- フォルダー版・検証付き自己展開単一 EXE、ローカル設定の保持・バックアップ、プロセス回収、診断、独立した AirDrop メンテナンス。

AirPlay はネットワーク方式です。PC は同じ LAN に有線接続できますが、USB ミラーリングやスマートフォンのタッチ・キーボード・マウスによる遠隔操作には対応しません。固定120fps、遅延ゼロ、DRM コンテンツ、全機種対応を保証するものではありません。

## 2. 動作環境

Windows 10/11 x64、.NET Framework 4.8、[Microsoft Edge WebView2 Runtime](https://developer.microsoft.com/microsoft-edge/webview2/)。配布パッケージを使用する場合、Python の個別インストールは不要です。基本受信の実測環境は iOS 27 と Windows 10/11。その他 iOS、iPadOS、macOS 送信側の全バージョンは未検証です。

通常の AirPlay は相互通信可能な LAN とデバイス検出が必要です。PC は Ethernet または Wi-Fi で接続でき、Bluetooth と AirDrop ドライバーは不要です。Direct3D の H.264/H.265 ハードウェアデコードを推奨、CPU でのデコードも可能です。実験的 AirDrop は Windows x64 ビルド19041以上、既定ゲートウェイのある PCI 有線 LAN、対応する空き PCIe/USB 無線アダプター、能動探索用の BLE アドバタイズ機能が必要です。[NekoDrop v3.7.4](https://github.com/zheznanohana/nekodrop/releases/tag/v3.7.4)。

## 3. インストール・初回起動

1. 信頼できる完全な配布パッケージを入手。フォルダー版をすべて展開し、`AppleCast.exe` と同じ階層の `components/`、`runtime/`、`tools/`、`licenses/`、空の `data/` を保持します。EXE だけのコピーは不可。`portable/` は不要です。
2. 単一ファイル版は `win_exe/portable/AppleCast.exe` のみ使用できます。初回起動時 `%LOCALAPPDATA%\Apple Cast\packages` に展開・検証し、同じバージョンを再利用。設定・端末情報は `%LOCALAPPDATA%\Apple Cast\data` に保存します。空き容量を確保し、終了後不要な旧バージョンディレクトリを整理できますが data は保持します。
3. WebView2 が不足している場合は Microsoft の x64 Evergreen Runtime をインストール。Windows 11 の Smart App Control によりブロックされた場合、セキュリティ機能を全体で無効にするのではなく、信頼できる署名済み版または管理者による確認を推奨します。
4. 通常の AirPlay はそのまま利用できます。AirDrop は別途任意の設定が必要です。

**MSI 2.0.5：** 対応する MSI を起動し、既定の C:\Program Files\Apple Cast または任意のインストール先を選択、スタートメニューから起動し Windows 設定から削除。設定・ログ・WebView2 キャッシュは %LOCALAPPDATA%\Apple Cast\data。AirDrop ドライバーは自動インストールされません。第7節と [MSI のインストール手順](INSTALL-MSI.md) を参照。未署名のテスト版は Store 認証済みではありません。

## 4. 接続手順

| 受信モード | Apple 端末側の操作 | PC |
|---|---|---|
| 画面ミラーリング | コントロールセンター → 画面ミラーリング → 受信機名 | 独立ウィンドウに映像と音声 |
| ロスレス音声 · ALAC | 音楽カード → AirPlay 音声出力 → 受信機名 | 音声のみ、コーデックはログで確認 |
| 適応型（既定） | 上記いずれか | 両方の接続方式を待機 |

同じ LAN に接続し、受信機名（UTF-8 1～50バイト、ダブルクォート・先頭ハイフン・末尾バックスラッシュ不可）を入力。モード、画質、デコーダー、音声出力を選択して受信開始。ファイアウォールは信頼できるプライベートネットワークのみ許可。iPhone/iPad の対応メニューで受信機を選択。Mac はコントロールセンターや音声出力から試せますが実機未検証。実際のサイズ、コーデック、GPU 状態を確認します。送信端末の切断後も次の接続を待機。変更時は停止→設定→再開始→再接続。映像ウィンドウを閉じると受信が停止し、メイン画面の終了時は確認が表示されます。二重起動は通知します。

## 5. 画質・音声・ウィンドウ

| 設定 | 要求値/効果 |
|---|---|
| 1080p | 1920×1080 @ 60fps、互換性優先 |
| 1440p（既定） | 2560×1440 @ 60fps、HEVC 要求 |
| 2160p | 3840×2160 @ 60fps、HEVC 要求 |
| GPU 自動/選択 | Direct3D ハードウェアデコーダー優先 |
| CPU マルチスレッド | ソフトウェアデコード |
| WASAPI（既定） | 既定または列挙した出力機器、低遅延オプション |
| DirectSound / 自動 | 代替出力 |
| 音声互換モード | 送信時刻を待たず再生、同期に影響する場合あり |

実際の解像度・フレームレートは端末、ネットワーク、コーデック、ハードウェアに依存します。ログ `ALAC 44100/16/2` は該当セッションが 44.1kHz/16bit/ステレオの Apple Lossless の意味。ミラー音声は AAC-ELD の場合があり、常にロスレス・ビットパーフェクトとは限りません。

コントロールパネル初期 1200×720、最小 460×560。改変エンジンは別ウィンドウで映像の比率を保持し、その場でフェードイン/アウト。左ボタンで映像をドラッグして移動、角の内側をドラッグして等比拡縮。上端に全画面/復帰、最小化、閉じる操作が表示。既定・iPhone風・適応型角丸はシステム/エンジンが対応する場合。縦横切替は映像に応じ、視差効果を減らす設定も考慮します。

## 6. インターフェースと独自インタラクション

画質、ハードウェア、AirDrop、音声、言語、テーマ、追加設定を統一折りたたみメニューとして表示し、展開した項目を可視範囲へ移動。簡体字中国語、英語、ドイツ語、スペイン語、フランス語、日本語、韓国語の7言語、ライト/ダーク/システム連動。独自の情報設計、配色、カード、文言、アイコン操作、ばね曲線と遷移。キーフレームはブラウザレンダラーに渡し、各フレームを Python から連続指示しない構成です。実際の滑らかさは測定が必要です。ハードウェア状態はログの上端、一時通知、終了時のモーダルカード、AirDrop のデバイスカードと進捗リング。アバターはローカル表示のみで、iPhone の連絡先写真には影響しません。

## 7. 実験的 AirDrop：設定・送受信

不要な場合はオフに。**通常の AirPlay に AirDrop ドライバーは不要です。** 完全な配布物/ソースの `runtime/airdrop/README.md` に詳細があります。

1. PC を有線 LAN に接続しネットワークを確認。Wi-Fi 接続は解除し、対応する無線アダプターを有効のまま空けておきます。PC の Bluetooth と iPhone の Wi-Fi/Bluetooth をオン。元の WLAN ドライバーを保持、既存 NekoDrop の設定・サービスを上書きしない。管理端末は管理者に確認。
2. 受信停止→「AirDrop」→「チェックと設定」（パネルのボタン）、または `tools/AirDrop.cmd`。メニュー **3** は読み取り専用チェック、**1** インストール、**4** 更新、**2** アンインストール、**0** 終了。Apple Cast と NekoDrop を終了し、変更を確認、Y と UAC 管理者許可を選択。
3. アプリを再起動し AirDrop を有効→受信開始。サービスは必要時に稼働し、停止で網カード返還を要求。非対応時は AirDrop を切り普通の AirPlay を利用。
4. **受信：** 接続デバイス横の円形 AirDrop アイコン→受信フォルダー設定（既定デスクトップ）。iPhone でファイル/写真→共有→AirDrop→PC。送信者を確認し受け入れる。受信フォルダー確認、旧ファイルは自動移動しない。
5. **送信：** iPhone を解除、必要時「すべての人（10分間）」を一時設定。普通のファイル1～100件を選択またはドロップ、名前確認、実際に検出した端末を選択し iPhone で承認。リングは実進捗、応答確認後のみ完了。カードを閉じても転送継続。
6. 送信中はデバイス更新が送信キャンセルとなり、その送信のみ中止。自動再送なし。応答待ち60秒、アップロード進捗なし45秒、最終応答135秒、キャンセル猶予5秒。応答なしのとき受信側ファイルを確認してから再送。
7. 受信は原則毎回確認。記憶オプションは保存成功後の同一セッションに限定、リンクローカルアドレス・名称・モデルを照合しますが本人確認ではなく偽装可能。信頼環境のみ。接続切断、停止、記憶解除で消去。リンクの受信は手動確認。

設定ツールは NekoDropService、ドライバー、一時的なローカル署名証明書を導入し、SHA-256 照合、ファイアウォールを指定 IPv6 リンクローカル範囲とポートに限定します。ローカル署名はメーカー署名と異なります。メニュー2/Y で返還を確認し記録済みサービス・代理ドライバー・ルール・証明書を削除、受信ファイルは保持。古いドライバーを完全に復元できない場合があります。他の PC の秘密鍵・個人証明書・端末情報をコピーしないでください。

## 8. トラブルシューティング

- 起動不可：x64、WebView2、完全な配布物、起動ログを確認。
- 受信機が表示されない：サービス起動、LAN 相互接続、AP/ゲスト隔離、mDNS、プライベートネットワークのファイアウォール。
- 黒画面/カクつき：再接続、1080p、CPU または他の GPU、HEVC と実際の解像度確認。
- 無音：正しい出力機器・音量、DirectSound/自動/互換を試す。`first packet received` はパケット受信、`decoded PCM reached the output pipeline` は出力 pipeline 到達を示し、スピーカー再生の証明ではない。
- AirDrop 端末が空：BLE アドバタイズ、空き WLAN、iPhone の公開設定を確認。iPhone の共有→AirDrop 一覧を開いたまま試す。本当に検出した端末のみ送信。BluetoothError(1) はその時の radio 利用不可であり故障確定ではない。応答なし時は相手の受信ファイル確認。
- [Issues](https://github.com/svip1321/Apple-Cast/issues) に OS/送信機、モード、GPU/ネットワーク/音声、再現手順、個人情報を除いた `data/receiver.log` を提出。個人ファイル、シリアル、鍵や data 全体を公開しないこと。

## 9. 完全なソースから実行・ビルド

64bit CPython 3.13/3.14/3.15（3.15.2推奨）、ビルドは3.15。Tcl/Tk、WebView2、全コンポーネントを保持。公開リポジトリに一部ファイルのみの場合、完全ソースと適法に配布可能なランタイムが必要。

```bat
cd /d C:\Apple
py -3.15 -m pip install -r requirements.txt
tools\setup-engine.cmd
pyw -3.15 main.pyw
```

対応 UxPlay/GStreamer があれば既存エンジンパスを設定。MSYS2 UCRT64、GStreamer、mDNS、UxPlay 1.74 開発コミット `fbd040e70e754e01fa7e6df810fecd08b6484ada`、改変エンジン `uxplay-animated.exe`。64bit Python 3.15、.NET Framework 4.8 C# コンパイラー、完全な部品で `build_win_exe.bat` を実行。PyInstaller onedir と C# 自己展開ランチャーがエンジン、AirDrop マニフェスト、リソース、ライセンス、構造を検証。出力は `win_exe/AppleCast.exe`、`win_exe/portable/AppleCast.exe`。2.0.2 は `native_host/build_native.py` で C# WinForms WebView2 ホストと Python バックグラウンドを構築し、`tools/build_msi.py` と `tools/verify_msi.py` で MSI 作成・展開検証。[MSI インストール手順](INSTALL-MSI.md) を参照。上記 Python/EXE コマンドは旧ホストの開発・回帰用です。

## 10. アーキテクチャとファイル

| パス | 役割 |
|---|---|
| `main.pyw` | 起動・単一インスタンス |
| `apple_cast/app.py` | WebView2 ホスト |
| `apple_cast/receiver.py`, `devices.py` | 受信、プロセス、設定、ログ、GPU/WASAPI |
| `apple_cast/airdrop.py`, `drop_transfers.py` | サービス、転送キュー、応答 |
| `apple_cast/web/` | HTML/CSS/JS、テーマ、言語、動作 |
| `tools/`, `runtime/msys64/`, `runtime/source/` | 構築、エンジン、ソース |
| `runtime/airdrop/` | 実験的セットアップ・ライセンス |
| `data/` | 個人設定・ログ・WebView2プロファイル。配布は空 |
| `build_win_exe.py`, `build_win_exe.bat` | ビルド |
| `AppleCast-LICENSE.txt` | 権利・ライセンス |

2.0.1 は C# WinForms ネイティブ WebView2、変更しない HTML/CSS/JS、非同期メッセージブリッジ `native_host/bridge.js`、pywebview/pythonnet を使わない Python バックグラウンド `AppleCastBackend.exe`、独立 UxPlay/GStreamer。旧ホストは pywebview 6.2.1。フレームレートを保証するものではありません。NekoDrop/AWDL は別系統のファイル転送で、AirPlay の一モードではありません。

## 11. 独自設計・知的財産・特許

Copyright © 2026 Clumsy Fawn（粗糙的鹿包 / svip1321）。権利が明確なオリジナル実装：画面情報設計・レイアウト・配色・文言・カード・アイコン操作の組み合わせ、ばね/メニュー/スクロール連携、通知や転送状態、デバイス列挙/受信制御/設定バックアップ/ログ、GPL エンジンに基づく映像窓の比率・角丸・動作変更、AirDrop のコントロール・キュー・タイムアウト・応答・設定/復旧、自己展開・検証・バージョン再利用・独自リソース完全性確認。第三者のプロトコル・商標・エンジン・ドライバー・シンボルの権利を主張しません。

**特許一覧：** 現在の資料には検証可能な出願番号、公開番号、特許番号、管轄、請求項、法的状態がありません。「出願中」「登録済」「独占特許」とは表示しません。上記はソフトウェア実装の説明であり、特許権の宣言ではありません。公式資料確認後に名称、出願人、国、番号、日付、状態、公式検索先を記載します。

## 12. 上流コンポーネントとライセンス

| プロジェクト | 用途 | ライセンス |
|---|---|---|
| [UxPlay](https://github.com/FDH2/UxPlay) | AirPlay 改変エンジン | GPL v3 または適用される後続版 |
| [GStreamer](https://gstreamer.freedesktop.org/) | メディア/プラグイン | 個別 |
| [NekoDrop](https://github.com/zheznanohana/nekodrop) v3.7.4 | 実験的 AirDrop | GPL-2.0・個別ライセンス |
| [pywebview](https://github.com/r0x0r/pywebview), [CPython](https://www.python.org/) | 旧ホスト、SDKビルド依存、Python実行環境 | 個別 |
| [WebView2](https://developer.microsoft.com/microsoft-edge/webview2/) | レンダリング | Microsoft 条項 |
| [MSYS2](https://www.msys2.org/), [PyInstaller](https://pyinstaller.org/) | ビルド | 個別 |

AWDL、ドライバー、ファームウェア、GPUI の声明は `runtime/airdrop/licenses/` および `licenses/`。[コンポーネント](https://github.com/svip1321/Apple-Cast/blob/main/COMPONENTS.md)、[AppleCast-LICENSE.txt](AppleCast-LICENSE.txt)。改変 UxPlay バイナリ配布では GPL に従い著作権・ライセンスおよび対応する完全ソース・構築スクリプトを提供。独自部分の制限は上流 GPL 等の権利には及びません。Apple、AirPlay、AirDrop、iPhone、iPad、Mac の商標は各権利者に帰属し、Apple Inc. の公認・提携・協賛はありません。

## 13. 作者とサポート

[粗糙的鹿包（svip1321）](https://github.com/svip1321) · 作者、OpenAI Codex · AI コーディング支援。[プロジェクト](https://github.com/svip1321/Apple-Cast) · [Issues](https://github.com/svip1321/Apple-Cast/issues) · svip1321@gmail.com
