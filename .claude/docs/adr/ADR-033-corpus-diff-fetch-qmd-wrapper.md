---
date: 2026-12-19
status: draft
tags: []
models_considered: []
---

# 個人コーパスCLIの差分取り込みとqmdのnode非依存ラッパ

# 決定

bookmeter・tabelog の個人コーパス取得CLIの `fetch` を差分取り込み既定にし、全件再取得を `--full` に統一する。また qmd は node のバージョンを固定せず動的に解決するラッパ（`tools/cli/qmd/qmd`）を PATH 最優先に置く。週次の corpus 更新は OpenCode automation で毎週日曜朝に実行する。

## 背景

- bookmeter CLI は毎回全件取得（約1000冊をAPIでページング、約50秒）で、`build_corpus.py` も全ファイル上書きしていた。そのため週次更新のたびに qmd が corpus 全体を再埋め込み対象にしていた
- tabelog CLI は詳細HTMLをキャッシュして再取得しないため、過去投稿の編集が `--force` でしか反映されなかった
- qmd は mise shim 経由だと「アクティブ node が qmd を提供しない」環境（グローバル node=24.22.2、qmd は 26系にのみ存在）で失敗する（[ADR-028](ADR-028-qmd-embed-qwen3-4b.md)）。当初の automation は `mise exec node@26.15.0` で回避したが、node のバージョン固定を配管に持ち込むのは避けたい

## 選択肢と決定

差分の設計は2方式を検討し、データ源の性質に合わせて使い分ける。

1. **先頭打ち切り方式**（bookmeter。API の一覧が新着順で、既知レコードの編集も先頭ページに現れる前提）: 既知レコードだけで構成されるページが2ページ続いたらページングを打ち切り、既存 raw と `id` でマージする。取得側を優先するので最近の編集も反映される
2. **更新日比較方式**（tabelog。一覧カセットに更新日 `rvwrst-cassette__update` がある）: 既存 raw の同一 bid の記録と更新日が違う投稿だけ詳細を再取得する。更新日が取れないカセットは既存キャッシュを信頼する

打ち切りページ数を2にした根拠は次のとおりである。既知ページの後に新規が現れた場合はカウンタがリセットされるため、並びが多少崩れても取りこぼさない。1ページで打ち切ると並び崩れで新規1件を取りこぼすリスクがあり、3ページ以上は打ち切りまでの取得が長くなる。2はその間を取った安全側の値である。

qmd ラッパは node のバージョンを書かず、`~/.local/share/mise/installs/node/<実体バージョン>/bin/qmd` の最新を動的に選ぶ。node-llama-cpp のネイティブモジュールが node の ABI に結びつくため、qmd と同じインストール内の node で起動する。PATH への追加は2箇所で行う。zshenv（非対話シェル＝automation・エージェント用）と、zshrc の post 設定での precmd（対話シェル用。mise activate が毎プロンプト shims を先頭に戻すため）である。

## 結果

導入後の動作と検証結果は次のとおりである。

- 週次 automation（日曜 7:00 tabelog / 7:30 bookmeter JST、timeout 15分）が `fetch && export && build_corpus.py && qmd update && qmd embed -c <collection>` を実行する
  （追記 2026-12-20: cron 定義は automations.json にある。timeout の個別指定は定義に無く、opencode 側の既定に依存する）
- bookmeter は実データで655件のうち先頭3ページで打ち切り、qmd は変更23ファイルのみ再埋め込み（2秒）だった
- tabelog は実データで48件すべて更新日が一致し、詳細取得0件だった
- テストは bookmeter 32件・tabelog 23件（差分判定 `should_refetch` の5件を追加）を通過した
- 両CLIとも `--full` で全件再構築でき、差分が破損した場合の保険になる

- （追記 2027-01-02）qmd ラッパは撤去済み。qmd を mise の npm バックエンド（`host-private/config/mise/config.toml` の `npm:@tobilu/qmd` pin）に移行したため、node とは別ディレクトリにインストールされ shim が安定して解決する。zshenv・zsh/configs/post/mise.zsh の PATH 維持処理も削除した。aube の trust policy により `trust_policy_excludes = ["stdout-update@4.1.2"]`（node-llama-cpp 経由の推移依存。4.1.1 との tarball 差分は exports パス修正のみで byte 等価と監査済み）を pin に付けている
