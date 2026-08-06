#
# version managers (この端末のみ)
#
# 共有 zshrc は mise + uv に一本化済みだが、この端末は mise 未導入で
# rbenv / nodenv / pyenv / asdf を使っている。shims が Homebrew の
# /opt/homebrew/bin より前に来る必要があるので zshrc の末尾で初期化する。
#

if [ -n "$(command -v rbenv)" ]; then
    eval "$(rbenv init - zsh)"
fi
if [ -n "$(command -v nodenv)" ]; then
    eval "$(nodenv init -)"
fi
if [ -n "$(command -v pyenv)" ]; then
    eval "$(pyenv init --path)"
    eval "$(pyenv init - --no-rehash)"
fi
export PATH="${ASDF_DATA_DIR:-$HOME/.asdf}/shims:$PATH"
fpath=(${ASDF_DATA_DIR:-$HOME/.asdf}/completions $fpath)
