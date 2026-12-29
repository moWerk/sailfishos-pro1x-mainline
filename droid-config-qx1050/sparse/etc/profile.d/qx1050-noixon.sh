# Pro1-X: switch off terminal flow control (XON/XOFF) in interactive shells.
# On the hardware keyboard Ctrl+S is easy to hit by accident: it pauses the terminal's output, the
# Terminal looks frozen, and closing it with output still waiting left the app unable to start again
# until a reboot (forum report, 2026-12). Ctrl+S then does nothing; Ctrl+Q is no longer needed.
case $- in *i*) [ -t 0 ] && stty -ixon 2>/dev/null ;; esac
