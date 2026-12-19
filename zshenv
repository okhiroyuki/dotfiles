# Runs for every zsh invocation, including non-interactive shells
# (scripts, tool subprocesses) where zshrc's mise activation never
# runs. Keep this file limited to lightweight PATH setup only.

# Shared with zprofile: macOS's /etc/zprofile path_helper runs *after*
# zshenv for login shells and can push /opt/homebrew/bin behind /usr/bin,
# so this has to be re-applied there too (see homebrew.zsh).
[[ -f ~/.zsh/configs/homebrew.zsh ]] && source ~/.zsh/configs/homebrew.zsh

# ~/.local/bin には claude CLI と uv tool install で入るコマンド（semble など）が置かれる。
# zshrc 側だけでなく zshenv で追加しないと、フック・エージェントが動かす非対話シェルで解決できない。
case ":$PATH:" in
  *":$HOME/.local/bin:"*) ;;
  *) export PATH="$HOME/.local/bin:$PATH" ;;
esac

# semble の埋め込みモデルを日本語対応の静的埋め込み(hotchpotch/bekko-static-embedding-v1)に
# 差し替える(OpenCode・Claude Code 双方の CLI・フックは zsh 経由で起動されるため
# zshenv の export で効く)。未設定だとデフォルトの英語・コード特化モデル
# (minishlab/potion-code-16M-v2)になり日本語クエリが弱い。
# bekko は多言語静的埋め込みで model2vec 互換、日本語+コード混合クエリで最良だった。
# 元の bekko は短いクエリで float16 のオーバーフローを起こし意味検索が効かなくなるため、
# scripts/install-semble.sh が作る正規化を有効にした版があればそちらを使う。
# モデルや semble の版を変えたら `mise run eval:semble-model -- --baseline` で精度と警告を確かめる。
_semble_bekko_normalized="$HOME/.local/share/semble/models/bekko-static-embedding-v1-normalized"
if [[ -f "$_semble_bekko_normalized/config.json" ]]; then
  export SEMBLE_MODEL_NAME="$_semble_bekko_normalized"
else
  export SEMBLE_MODEL_NAME="hotchpotch/bekko-static-embedding-v1"
fi
unset _semble_bekko_normalized

# crit は cursor への integration を意図的に導入していない(cursor の review エージェントは
# crit を使わないための運用判断)。未設定だと crit check が毎回導入案内を出すので止める。
export CRIT_NO_INTEGRATION_CHECK=1

# ~/dotfiles/tools/cli/llm-wiki の llm-wiki CLI をどのディレクトリからでも使えるようにする。
# tools/ は rcm 管理外なのでリポジトリ内のパスを直接 PATH に載せる。
# llm-wiki 以外の tools/cli/<name> も同型のブロック（存在確認+重複チェック付き prepend）で足す。
if [ -d "$HOME/dotfiles/tools/cli/llm-wiki" ]; then
  case ":$PATH:" in
    *":$HOME/dotfiles/tools/cli/llm-wiki:"*) ;;
    *) export PATH="$HOME/dotfiles/tools/cli/llm-wiki:$PATH" ;;
  esac
fi

# bookmeter — 読書メーター読み取りCLI（tools/cli/bookmeter）
if [ -d "$HOME/dotfiles/tools/cli/bookmeter" ]; then
  case ":$PATH:" in
    *":$HOME/dotfiles/tools/cli/bookmeter:"*) ;;
    *) export PATH="$HOME/dotfiles/tools/cli/bookmeter:$PATH" ;;
  esac
fi

# tabelog — 食べログ投稿取得CLI（host-private/tools/cli/tabelog）
if [ -d "$HOME/dotfiles/host-private/tools/cli/tabelog" ]; then
  case ":$PATH:" in
    *":$HOME/dotfiles/host-private/tools/cli/tabelog:"*) ;;
    *) export PATH="$HOME/dotfiles/host-private/tools/cli/tabelog:$PATH" ;;
  esac
fi

# pnpm.zsh を先に読む。prepend の後勝ちのため、mise-shims.zsh を後に読むと shims が
# 先頭に来る。非対話シェル（hook・スクリプトの subprocess）で pnpm を呼ぶときも mise の
# pin に解決させるための順序である。scapple・bpmn-open は shim が無いので PNPM_HOME/bin で解決される
[[ -f ~/.zsh/configs/pnpm.zsh ]] && source ~/.zsh/configs/pnpm.zsh
[[ -f ~/.zsh/configs/mise-shims.zsh ]] && source ~/.zsh/configs/mise-shims.zsh

# qmd — LLM向けローカル検索CLI（tools/cli/qmd）。
# mise shim はアクティブ node が qmd を提供しないと失敗するため、
# node を動的に解決するラッパを shim より先に置く。
if [ -d "$HOME/dotfiles/tools/cli/qmd" ]; then
  case ":$PATH:" in
    *":$HOME/dotfiles/tools/cli/qmd:"*) ;;
    *) export PATH="$HOME/dotfiles/tools/cli/qmd:$PATH" ;;
  esac
fi

# claude-status は sheldon (zshrc経由、対話シェルのみ) で PATH に追加されるが、
# Claude Code の statusLine は非対話シェルでコマンドを起動するため .zshrc は読まれない。
# sheldon のクローン先を直接 PATH に載せて非対話シェルからも解決できるようにする。
_claude_status_dir="$HOME/.local/share/sheldon/repos/github.com/claude-contrib/claude-status"
if [ -d "$_claude_status_dir" ]; then
  case ":$PATH:" in
    *":$_claude_status_dir:"*) ;;
    *) export PATH="$_claude_status_dir:$PATH" ;;
  esac
fi
unset _claude_status_dir
