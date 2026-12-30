---
date: 2026-12-30
status: accepted
---

# ターミナルを WezTerm から macOS 標準の Terminal.app へ移行する

## 背景と問題

ターミナルとして WezTerm を使ってきたが、利用している機能は配色・フォント・
スクロールバック・少数のキーリマップ程度で、WezTerm の機能面の優位にほとんど
乗っていなかった。標準の Terminal.app で足りるため、WezTerm の維持
(アップデート、設定ファイルの管理)をやめて統制を減らすことにした。

移行にあたっての問題は、WezTerm の外見と操作性を Terminal.app でどこまで
再現できるかである。`wezterm.lua` の内容は次のとおりだった。

- 配色: iceberg-dark(16 色)
- フォント: HackGen35 Console NF 14pt、`line_height: 0.9`、`cell_width: 0.9`
- 初期サイズ 120×30、スクロールバック 3500 行、スクロールバー表示
- ベル無効
- キーリマップ: Option+←/→ を Alt+b/f、Option+↑/↓ を Ctrl+e/a として送信
- Option キーで合成文字(é など)を入力する

## 検討した選択肢

- WezTerm を使い続ける。機能面の利点が利用形態に対して過剰であり、
  維持コスト(設定ファイル、アップデート)が割に合わないため不採用。
- iTerm2 等のサードパーティ製ターミナルへ移行する。標準 Terminal.app で
  足りる要件に対して新たな依存を増やす理由がないため不採用。

## 決定

1. ターミナルを Terminal.app に統一し、WezTerm から移行する。
   プロファイルは `config/terminal/iceberg-dark.terminal` に置き、rcup で
   `~/.config/terminal/` に配布する。再インストール時はこのファイルを
   Terminal.app に取り込む。
2. プロファイルには WezTerm の設定を次のように写した。
   iceberg-dark の 16 色と背景 `#161821`・文字色 `#c6c8d1`、
   HackGen35 Console NF 14pt、`FontWidthSpacing`/`FontHeightSpacing` を
   0.9(`cell_width`/`line_height` の相当値)、120×30、スクロールバック
   3500 行、`Bell: false`、`keyMapBoundKeys` による 4 つのキーリマップ
   (Option+矢印を `\eb`/`\ef`/`\005`/`\001` として送信)。
   「Option キーを Meta にする」はオフのままにし、Option+文字の合成文字
   入力を WezTerm と同じ挙動に保つ。
3. WezTerm は削除する。`wezterm.lua` をリポジトリから削除し、Homebrew の
   cask でインストールされていたアプリ本体と `~/.wezterm.lua` のシンボリック
   リンク、状態ディレクトリ `~/.local/share/wezterm` も削除した。
4. Terminal.app のプロファイル実体は `com.apple.Terminal.plist` にあるため
   rcm 管理の対象外である(EXCLUDES で Library を除外済み)。リポジトリで管理
   するのは取り込み元の `.terminal` ファイルだけにする。

## 結果

Terminal.app の新規ウインドウが iceberg-dark の配色・フォント・キーリマップ
で開くことを確認した。色は Terminal.app 実物と同じ形式
(NSRGB 文字列 + `NSColorSpace: 2` の NSKeyedArchiver アーカイブ)で
`.terminal` ファイルに埋め込んであり、AppKit でのデコード検証を通している。

WezTerm 固有の調整のうち `cell_width: 0.9` は `FontWidthSpacing: 0.9` で近似
できた。Terminal.app は 24bit truecolor に対応しないが、iceberg-dark は
16 色テーマであり日常操作への影響はない。一部の CLI(bat など)が truecolor
前提で出力する場合のみ色味が変わる。

## 運用上の注意

- 新しいマシンのセットアップでは、Terminal.app のプロファイル設定で
  `~/.config/terminal/iceberg-dark.terminal` を取り込み、既定プロファイルに
  指定する。この 2 手順は rcup では自動化されない。
- WezTerm 向けの調整を戻したくなったときは、この ADR を更新せず
  新しい ADR として記録する。
