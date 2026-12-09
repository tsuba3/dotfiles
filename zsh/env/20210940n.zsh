#
# path
#

export PDIR=~/Documents/Projects
export PATH=$PATH:/usr/local/opt/go/libexec/bin
export GOPATH=~/.golang
export PATH=$PATH:$GOPATH/bin

eval "$(/opt/homebrew/bin/brew shellenv)"
export PATH=~/.gcloud/bin:$PATH
export PATH="$PATH:$HOME/.cargo/bin"
export PATH="$PATH:/opt/homebrew/opt/rustup/bin"  # brew の rustup は keg-only
export PATH="$PATH:$HOME/.local/bin"
export PATH="$PATH:$HOME/.pyenv/bin"
export PATH="$PATH:$HOME/.nodenv/bin"
export PATH="$PATH:$HOME/.rbenv/bin"
export PATH="$PATH:$HOME/.cpdf/OSX-Intel"
export PATH="$PATH:$HOME/.pub-cache/bin"
# alias flutter='fvm flutter'

alias cpdf-help="open ~/.cpdf/cpdfmanual.pdf"

alias ringtone="afplay ~/.assets/iphone_ringtone.mp3"

export ATCODER_TEMPLATE="$HOME/Documents/Projects/atcoder/0templates"

export PATH="$PATH:/Applications/Visual Studio Code.app/Contents/Resources/app/bin"
export PATH="$HOME/.bin:$PATH"

# TeX Live
export MANPATH="$MANPATH:/usr/local/texlive/2021/texmf-dist.doc/man"
export INFOPATH="$INFOPATH:/usr/local/texlive/2021/texmf-dist/doc/info"
export PATH="$PATH:/usr/local/texlive/2021/bin/universal-darwin"


