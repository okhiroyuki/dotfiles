# dotfiles

Personal dotfiles for macOS, based on [thoughtbot/dotfiles](https://github.com/thoughtbot/dotfiles)
and managed with [rcm](https://github.com/thoughtbot/rcm).

- Manages settings (zsh, git, starship, and more) in this repository and symlinks them into your home directory with `rcup`.
- Switches packages and some settings for **private** machines.
- Keeps machine-local / domain-specific personal settings out of version control in `local/` (gitignored).

## Requirements

- macOS
- [Homebrew](https://brew.sh/)
- zsh as your login shell

## Install

Clone the repository into `~/dotfiles`:

```zsh
git clone git@github.com:okhiroyuki/dotfiles.git ~/dotfiles
cd ~/dotfiles
```

Then run the private setup (note: restore the private qmd collection template
first — see below — so that `mise run setup` generates the qmd config with it):

```zsh
# This procedure is for the private machine. On a work machine, keep a Brewfile in
# `local/` (untracked) and run plain `rcup` (see the Update section).
brew bundle --file=host-private/Brewfile
env RCRC=$HOME/dotfiles/rcrc rcup -B private
```

`env RCRC=...` tells `rcup` where the config file is on the first run.
It then symlinks that `rcrc` to `~/.rcrc`, so later runs need only `rcup -B private`.

Then install the pinned tools and run the first-time setup
(git hooks, textlint, and the semble CLI):

```zsh
mise install
mise run setup
```

Claude Code and OpenCode are not installed by the Brewfile. Install them and finish the setup:

```zsh
bash scripts/setup-claude.sh   # Claude Code CLI and plugins
mise run schedule:plugins      # register the daily plugin-update job (launchd)
npm install -g @tobilu/qmd@2.9.0   # primary search engine for llm-wiki (version is updated by Renovate)
qmd update && qmd embed        # build the initial index (10+ min; see tools/cli/llm-wiki/README.md).
                               # Restore the wiki data and corpora first (see host-private/AGENTS.md
                               # checklist item 9) so the index is not built empty
npm install -g @googleworkspace/gwscli  # mail reports from OpenCode automations (auth step: host-private/AGENTS.md checklist item 4)
mise run install:scapple       # optional: global CLI used by the scapple skill
mise run install:bpmn-open     # optional: global CLI used by the bpmn-open skill
```

The OpenCode **CLI** is not installed by the Brewfile (standalone; the Desktop cask is).
The first-time steps are described in
[host-private/AGENTS.md](host-private/AGENTS.md). When Claude Code becomes available,
re-run `mise run setup` so that the semble MCP server gets registered.

`qmd`'s private collection template (`host-private/config/qmd/index.yml.private.template`,
not committed) needs to be restored from a backup before `mise run setup` regenerates the
qmd config; otherwise the bookmeter/tabelog collections stay missing (see ADR-038).

Note that `karabiner.json` and its `assets/complex_modifications/` (GUI imports can add new
files there), `zed/settings.json`, `claude/settings.json`, `~/.gitconfig`,
`~/.config/mise/config.toml` (`mise settings set` writes there), and
`config/sheldon/plugins.toml` (`sheldon add` / `sheldon lock` write there)
are rewritten by their apps or by standard commands (`git config --global` writes the include
_source_, not `~/.gitconfig.local`). crit keeps its config and runtime state (including
`auth`) under `~/.config/crit` and `~/.local/state/crit` — outside this repo since the
XDG migration (see `host-private/AGENTS.md`). Check `git diff`
after such operations and take the changes into the repo deliberately.

## Update

```zsh
git pull
rcup -B private   # private machine. On work machines run plain `rcup`
mise run setup
```

`mise run setup` is idempotent and cheap; it applies tool-pin changes to the
machine (for example, a semble version bump updates both the CLI and the
registered MCP server).

`npm install -g` tools (`qmd`, `gwscli`) are installed under the mise-managed
node version. The monthly maintenance automation runs `mise prune`, which removes
tool versions that are no longer in use — after a node pin update, reinstall the
npm global CLIs with the same commands from the Install section above.

`host-private/` (the private machine's config) is only used when `rcup` is run
with `-B private`; see [.claude/rules/rcm.md](.claude/rules/rcm.md) (repository-local,
not distributed to `~/.claude`) for the rcm host-tag mechanism.

## Make your own customizations

Put personal or domain-specific settings you do not want committed under `local/` (see [local/README.md](local/README.md)).
It is gitignored, but `rcup` reads it the same way as the rest of `~/dotfiles` and symlinks its files into your home directory.

## Development

Lint and test are defined as [mise](https://mise.jdx.dev/) tasks in `mise.toml`, so CI, your local shell, and the git hooks all run the exact same checks.

```zsh
mise install        # install the pinned tools (dprint, shellcheck, actionlint, yamllint, ...)
mise run setup      # enable the git hooks (pre-commit: lint + staged secrets, pre-push: test)

mise run check      # everything CI runs (lint + test)
mise run lint       # dprint / yamllint / shellcheck / actionlint / gitleaks
mise run fmt        # apply dprint formatting
mise run test       # 全テスト（scapple / bpmn-open / bookmeter / llm-wiki / OpenCodeプラグイン / Claudeフック / レビュー検証 / install-semble）
```

CI (`.github/workflows/check.yml`) simply runs `mise run check`.
Note: the pre-push hook runs the full test suite only when `tools/cli/scapple/**` or
`tools/cli/bpmn-open/**` changed (CI covers the rest). In remote Claude sessions,
`session-start.sh` installs only part of the linters (dprint/actionlint are CI-only).

## License

See [LICENSE](LICENSE).
