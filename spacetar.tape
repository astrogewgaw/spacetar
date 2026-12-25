# The spacetar preview GIF.
# CI records it on every push to main (see .github/workflows/gifs.yml), and
# `just gif` records it locally, with vhs (https://github.com/charmbracelet/vhs).

Output spacetar.gif

Require spacetar

Set Shell "bash"
Set FontSize 16
Set Width 1600
Set Height 900
Set Padding 20
Set TypingSpeed 75ms
Set Theme "Catppuccin Mocha"

Hide
Type "export PS1='❯ ' && clear"
Enter
Show

Type "spacetar"
Sleep 400ms
Enter
Sleep 3s

# Go through the tabs.
Tab
Sleep 1.5s
Tab
Sleep 1.5s
Tab
Sleep 1.5s
Tab
Sleep 1.5s
Tab
Sleep 1s

# Look for a drink.
Ctrl+F
Sleep 500ms
Type "ethanol"
Sleep 2s
Enter
Sleep 1s
Enter
Sleep 3s

# And find out what else is in the same place.
Enter
Sleep 3s
Escape
Sleep 1s
Escape
Sleep 1s

Ctrl+T
Sleep 1.5s
Ctrl+T
Sleep 1.5s
Escape
Sleep 1s
Type "q"
Sleep 1s
