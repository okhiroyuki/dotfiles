---
date: 2026-12-19
status: accepted
---

# dotfiles内の決定をリポジトリ内ADR管理に移しdotfiles-adrスキルを追加する

## 背景と問題

dotfiles 関連の決定が llm-wiki に記録されていた。llm-wiki はこの Mac の
~/Documents/llm-wiki にあり、dotfiles リポジトリを clone する会社マシンからは
届かないため、決定の理由が両マシンで共有されない。決定の理由は、その変更と同じ
Git 履歴に載る場所に置くべきである。

もう一つの背景は、rcm に許可リスト機構が無いことである。rcrc(5) の設定変数は
COPY_ALWAYS / DOTFILES_DIRS / EXCLUDES / HOSTNAME / TAGS / SYMLINK_DIRS /
UNDOTTED のみであり、除外との戦いは rcm の構造上避けられない。

## 決定

1. dotfiles 関連の ADR 32 本を llm-wiki から `.claude/docs/adr/` に移設した。
   llm-wiki には、リポジトリ外の判断（ADR-019/022/034）だけを残す
2. dotfiles-adr スキルを `.claude/skills/` に置く。プロジェクトローカルスキルで
   rcup 配布外のため、このリポジトリで作業しているときだけ読み込まれる
3. ADR の書き込み前検査は gitleaks を直接実行する
   （ルールは `tools/cli/llm-wiki/gitleaks.toml`）。llm-wiki CLI への依存は持たない
4. 採番はリポジトリ内だけで独立に採番する。llm-wiki 側の採番 CLI は変更しない
5. qmd のコレクションはグローバル設定に `dotfiles-adr` として登録する。
   プロジェクトローカルの `.qmd` は不採用である。cwd に .qmd があると qmd が
   ローカル索引を優先し、llm-wiki CLI が継承 cwd のまま qmd を実行するため、
   リポジトリ内で llm-wiki 検索が劣化する副作用がある
6. chezmoi / dotter / GNU stow への乗り換えはしない。EXCLUDES の維持コストが
   実害になったときに再検討する

## 結果

- rcup の実測が 9 秒から 3 秒になった。corpus は SYMLINK_DIRS により
  ディレクトリリンク 1 本になり、会社マシンでも同じ挙動になる
- `qmd search 'rcup EXCLUDES' -c dotfiles-adr` で ADR-035 がヒットすることを確認した
- 移設した 32 本は gitleaks 検査を全件通過し、目視点検でも個人識別子は見つからなかった

## 運用上の注意

- 会社マシンでは pull 後に `scripts/gen-qmd-config.sh` を再実行する必要がある
- 会社業務・業務データは ADR に書かない（claude-config-scope.md と同じ線）
- status: proposed の ADR の記入方法は未確定であり、template への反映は保留中

## 関連

- [ADR-017](ADR-017-skill-evals-not-deployed-via-rcup.md) — EXCLUDES による配布外の前例
- [ADR-027](ADR-027-qmd-index-yml-template-generation.md) — qmd 設定のテンプレート生成
- [ADR-035](ADR-035-rcup-excludes-corpus-dirlink.md) — rcup 掃除と chezmoi 保留
- llm-wiki: wiki/_index.md の Decisions 節に案内を残した。移設の記録は wiki/_log.md にある
