# Selection Actions

## English summary

**Selection Actions** is a tiny Windows / Linux (X11) resident tool:
drag-select text in any application and a small popup appears next to
your cursor with **Translate / Search / Copy** buttons — plus any custom
actions you define.

- Translation direction is automatic: Japanese text is translated to
  English, anything else to Japanese.
- The popup first tries to show the translation **inline** (via the
  unofficial Google Translate `gtx` endpoint); if that fails, the
  Translate button opens Google Translate in your browser, as before.
- Selection capture: on Windows the tool sends Ctrl+C and reads the
  clipboard (restoring your previous clipboard content afterwards). On
  Linux/X11 it reads the X11 **PRIMARY** selection directly — no Ctrl+C
  is sent and your clipboard is never touched — and only falls back to
  the Ctrl+C method when PRIMARY is empty.
- **Wayland is not supported.** pynput's global hooks cannot work under
  native Wayland (XWayland does not expose global input either), so the
  app detects a Wayland session at startup, prints a clear warning and
  exits. An X11 session is required on Linux.
- Settings and custom actions live in a user-editable `config.json`
  (custom actions are URL templates with `{text}` placeholders) — the
  same format on both platforms.
- Quit anytime with **Ctrl+Alt+Q**. No account, no telemetry, MIT licensed.
- A Chrome companion extension (right-click menu entries) is included
  under `extras/chrome-extension/`.

> **Status / verification note:** the pure logic is unit-tested, and the
> Linux version passed a smoke test under Xvfb (app construction,
> PRIMARY-selection round-trip, clipboard left untouched, foreground
> process detection, Wayland refusal, and a real PyInstaller binary
> build). It has **not yet been verified on a real desktop** (Windows or
> Linux X11): the global mouse hook, popup behaviour and drag detection
> still need a real machine. The Windows exe build must be run on
> Windows (PyInstaller cannot cross-compile).

日本語の説明は以下。

---

## これは何か

テキストを選択すると、その場に小さなポップアップが出て「翻訳」「検索」「コピー」ができる Windows / Linux（X11）用の常駐ツールです。ブラウザでもメモ帳でも Word でも、どのアプリで選択しても効きます。

## できること

- 文字をドラッグで選択 → そばにポップアップ（翻訳 / 検索 / コピー / ✕）が出る
- 選択した範囲をもう一度右クリック → 同じポップアップを出し直す
- **翻訳**: まずポップアップ内に翻訳結果をその場で表示（インライン翻訳）。失敗したときや大きく読みたいときは、「翻訳」ボタンで Google 翻訳をブラウザで開く（日本語の文なら英訳、それ以外は和訳に自動で切り替え）
- **検索**: Google 検索をブラウザで開く
- **コピー**: 選択テキストをクリップボードに入れる
- **カスタムアクション**: `config.json` に URL テンプレートを書くと、ポップアップに独自ボタンを追加できる（後述）

## 準備（Python 版）

1. Python 3.10 以上が必要です
2. このフォルダで一度だけ:
   ```
   pip install -r requirements.txt
   ```

### Linux の場合の追加要件

- **X11 セッション必須**です。Wayland では起動時に警告を出して終了します（後述）
- tkinter が必要です。ディストリビューションのパッケージで入れてください（Debian/Ubuntu: `sudo apt install python3-tk`）
- pynput が使う python-xlib は `requirements.txt` で自動的に入ります

## 起動

- Windows: `start.bat` をダブルクリック（コンソールは出ません）
- Linux: `./start.sh`（バックグラウンドで起動します）
- 終了は **Ctrl + Alt + Q**
- PC 起動時に自動で立ち上げたい場合:
  - Windows: `start.bat` のショートカットをスタートアップフォルダ（`shell:startup`）に入れてください
  - Linux: `packaging/selection-actions.desktop` のパスを自分の環境に合わせて書き換え、`~/.config/autostart/` にコピーしてください

## exe / バイナリ版のビルド

PyInstaller はクロスコンパイルできないため、**ビルドは対象 OS 上で**行ってください。

- Windows: `build.bat` を実行すると `dist\SelectionActions.exe`（単一ファイル、コンソールなし）ができます
- Linux: `./build-linux.sh` を実行すると `dist/SelectionActions`（単一ファイル）ができます

設定を変えたい場合は `config.json` を実行ファイルと同じフォルダに置いてください（各ビルドスクリプトが自動でコピーします）。

## 設定（config.json）

`config.json` を編集すると再起動後に反映されます。壊れた JSON や不正な値は無視され、デフォルト値で起動します。全項目入りの例は `config.example.json` を参照。

| キー | デフォルト | 説明 |
|---|---|---|
| `drag_threshold_px` | 25 | これ以上動いたドラッグを「選択」とみなす（px） |
| `capture_timeout_sec` | 0.35 | Ctrl+C の結果を待つ最大時間（秒） |
| `popup_ttl_sec` | 20 | ポップアップを自動で消すまでの秒数 |
| `max_url_text` | 1800 | URL に載せる文字数の上限 |
| `inline_translate` | true | ポップアップ内インライン翻訳の ON/OFF |
| `translate_timeout_sec` | 5.0 | インライン翻訳の通信タイムアウト（秒） |
| `excluded_processes` | [] | Ctrl+C 取得を行わないプロセス名のリスト |
| `custom_actions` | [] | 追加ボタンの定義（下記） |

### カスタムアクション

`custom_actions` に `{ "name": ボタン名, "url": URLテンプレート }` を並べます。テンプレート内のプレースホルダ:

| プレースホルダ | 意味 |
|---|---|
| `{text}` | 選択テキスト（URL エンコード済み、上限文字数で切り捨て） |
| `{text:query}` | 選択テキスト（クエリ形式エンコード、空白は `+`） |
| `{text:raw}` | 選択テキスト（エンコードなし。用途を理解している場合のみ） |
| `{tl}` / `{lang}` | 翻訳先言語（日本語文なら `en`、それ以外は `ja`） |

例（`config.example.json` にも収録）:

```json
"custom_actions": [
  {"name": "DeepL", "url": "https://www.deepl.com/translator#auto/{tl}/{text}"},
  {"name": "辞書", "url": "https://ejje.weblio.jp/content/{text:query}"}
]
```

存在しないプレースホルダを書いたボタンは押しても何も起きません（起動自体は止まりません）。

### 除外プロセス（excluded_processes）

ターミナルのように Ctrl+C に別の意味があるアプリでは、`excluded_processes` にプロセス名（例: Windows なら `"WindowsTerminal.exe"`、Linux なら `"gnome-terminal"`）を書くと、そのアプリが前面にある間は選択テキストの取得を行いません。

正直な制限:

- 判定は前面ウィンドウのプロセス名を取る方式で、**ベストエフォート**です。プロセス名が取れなかった場合は「除外しない」側に倒れます（取りこぼし防止のため）。
- 取得方法は OS ごと: Windows は Win32 API、Linux/X11 はフォーカスウィンドウの `_NET_WM_PID` ＋ `/proc/<pid>/comm` です。Linux 側は Xvfb 上で動作確認済みですが、実デスクトップ（ウィンドウマネージャ経由）では未検証です。名前のマッチング規則自体は両 OS 共通でテスト済みです。

## 仕組みと注意

- 選択テキストの取得方法は OS で異なります:
  - **Linux/X11**: ドラッグ選択で X11 の PRIMARY セレクションに入るテキストを直接読みます。Ctrl+C は送らず、通常のクリップボード（CLIPBOARD）には一切触れません。PRIMARY が空の場合だけ、下記の Ctrl+C 方式にフォールバックします
  - **Windows**（と Linux のフォールバック）: 「Ctrl+C を送ってクリップボードを読む」方式です。取得後にクリップボードは元の内容へ戻します（コピーボタンを押したときだけ選択テキストが入ります）
- そのため、Ctrl+C 方式が使われる場面では、Ctrl+C に別の意味があるアプリ（コマンド実行中のターミナル等）で誤作動の可能性があります。気になるアプリは `excluded_processes` に入れてください
- **Wayland 非対応（Linux）**: pynput のグローバルフックはネイティブ Wayland では動作せず、XWayland 経由でもグローバルな入力は取れません。そのため Wayland セッションでは起動時に警告を表示して終了します。Linux では X11 セッションでログインしてください
- 右クリックしたときは、そのアプリ本来の右クリックメニューも一緒に出ます（Windows の仕様上、他アプリのメニューを消すことはできません）。ポップアップは少し上にずらして表示します
- **インライン翻訳について**: `translate.googleapis.com` の `gtx` エンドポイントは Google の**非公式・無保証**のものです。仕様変更や制限で動かなくなる可能性があります。その場合でも「翻訳」ボタンからブラウザで開く従来動作は常に使えます。OFF にしたい場合は `inline_translate` を `false` にしてください

## Chrome 拡張（おまけ）

`extras/chrome-extension/` に、Chrome の右クリックメニューへ「選択テキストを翻訳」「選択テキストを検索」を追加する拡張が入っています（入れ方は同フォルダの README 参照）。ブラウザ内だけならこちら、どのアプリでも使いたいなら本ツール、という使い分けです。

## 開発

```
pip install -r requirements-dev.txt
python -m pytest        # 純粋ロジック（言語判定・URL生成・設定・テンプレート展開）のテスト
```

構成:

- `selection_actions/core.py` — 言語判定、URL 生成、テンプレート展開、gtx の URL/レスポンス処理（tkinter/pynput に依存しない）
- `selection_actions/config.py` — config.json の読み込み・検証、除外プロセスの名前マッチ
- `selection_actions/translate.py` — インライン翻訳の通信（失敗時は None を返し、ブラウザ表示にフォールバック）
- `selection_actions/platforms.py` — Wayland 判定、`/proc` の comm 解析、取得方式の選択（純粋ロジック）
- `selection_actions/platform_windows.py` / `platform_linux.py` — OS 固有の前面プロセス取得
- `selection_actions/app.py` — tkinter ポップアップと pynput のグローバル監視（GUI 本体）
- `app_main.py` — 起動用スクリプト（start.bat / start.sh / PyInstaller の入口）

## 検証状況（重要）

- 純粋ロジックの単体テスト（74件）と、全ソースの構文チェックは Linux 上で実施済みです
- Linux 版は Xvfb 上でスモークテスト済みです: アプリの構築、PRIMARY セレクションの読み取り（設定したテキストと一致）、取得後に CLIPBOARD が無変更であること、前面プロセス検出（`_NET_WM_PID` → `/proc` の comm）、Wayland 環境での警告＋終了、PyInstaller 製バイナリのビルドと起動
- **実デスクトップでの動作（Windows 実機、Linux X11 実セッションでのグローバルマウスフック・ポップアップ表示・ドラッグ検出）は未検証です**。実機での動作確認はこれからです

## ライセンス

MIT License — 詳細は [LICENSE](LICENSE) を参照。
