# The screenshots of the tables in the README.
# `just shots` takes them, with vhs (https://github.com/charmbracelet/vhs).

Output tables.gif

Require spacetar

Set Shell "bash"
Set FontSize 16
Set Width 1920
Set Height 1080
Set Padding 20
Set TypingSpeed 1ms
Set Theme "Catppuccin Mocha"

Hide
Type "export PS1='❯ ' LESS=-RS && clear"
Enter
Show

Type `spacetar molecules --environment ism`
Enter
Sleep 3s
Screenshot images/molecules_table.png
Type "q"
Sleep 500ms
Type "clear"
Enter

Type `spacetar telescopes`
Enter
Sleep 3s
Screenshot images/telescopes_table.png
Type "q"
Sleep 500ms
Type "clear"
Enter
