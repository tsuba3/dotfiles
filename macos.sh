#!/bin/bash
# macOS の設定（2026-12-08 に旧 Mac から書き出し）
# Dock
defaults write com.apple.dock orientation -string right
defaults write com.apple.dock tilesize -int 46
defaults write com.apple.dock show-recents -bool false
defaults write com.apple.dock mru-spaces -bool false      # 操作スペースを並べ替えない
defaults write com.apple.dock wvous-br-corner -int 14     # 右下 = クイックメモ
defaults write com.apple.dock wvous-br-modifier -int 0
# キーボード（反映はログアウト後）
defaults write -g KeyRepeat -int 2
defaults write -g InitialKeyRepeat -int 25
defaults write -g ApplePressAndHoldEnabled -bool false    # 長押しでアクセント記号を出さない
# トラックパッド
defaults write -g com.apple.trackpad.scaling -float 1.5
# Finder
defaults write com.apple.finder FXPreferredViewStyle -string Nlsv
killall Dock Finder
