if command -v sheldon >/dev/null 2>&1; then
    if [[ ! -f $HOME/.config/sheldon/plugins.toml ]] ; then
        if [[ -f $HOME/dotfiles/config/sheldon/plugins.toml ]]; then
            # リンクが無いだけ(rcup 未実行)の状態で init すると実ファイルが作られ、
            # 後の rcup が overwrite プロンプトを出す(ADR-035 の corpus 事故と同型)。
            echo "sheldon: plugins.toml のリンクが無い。init せず rcup を先に実行してください" >&2
        else
            yes | sheldon init --shell zsh
        fi
    fi
    eval "$(sheldon source)"
fi
