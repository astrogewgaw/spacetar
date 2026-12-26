# The screenshots of the summaries in the README.
# `just shots` takes them, with vhs (https://github.com/charmbracelet/vhs).

Output summaries.gif

Require spacetar

Set Shell "bash"
Set FontSize 16
Set Width 1100
Set Height 1200
Set Padding 20
Set TypingSpeed 1ms
Set Theme "Catppuccin Mocha"

Hide
Type "export PS1='❯ ' LESS=-RS && clear"
Enter
Show

Type `spacetar molecules ethanol`
Enter
Sleep 3s
Screenshot images/ethanol.png
Type "q"
Sleep 500ms
Type "clear"
Enter

Type `spacetar sources "Sgr B2"`
Enter
Sleep 3s
Screenshot images/Sgr_B2.png
Type "q"
Sleep 500ms
Type "clear"
Enter
