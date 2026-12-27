#!/bin/sh
# Install the uncode broker, or bring it up to date. Setup, key, secrets and log that are there stay.
#
#   sudo sh broker/install.sh                      the agent runs as you; a yes takes sudo and your password
#   sudo sh broker/install.sh --agent-user NAME    the agent has a user of its own; a yes is yours alone
#
# This part finds a Python that only root can change, because whoever can change it can read the
# passwords the broker holds. uncode.py, beside it, does the rest.
PATH=/usr/bin:/bin:/usr/sbin:/sbin
export PATH
stop() { echo "not installed: $*" >&2; exit 1; }
here=$(cd "$(dirname "$0")" && pwd) || exit 1
[ "$(id -u)" = 0 ] || stop "this needs root: sudo sh $0 $*"
case $(uname) in
    Linux) try="/usr/bin/python3 /usr/local/bin/python3"; get="Install the python3 of your system" ;;
    # /usr/bin/python3 of a Mac only asks to install one, or leads to this one
    Darwin) try="/Library/Developer/CommandLineTools/usr/bin/python3"; get="Get Apple's with: xcode-select --install" ;;
    *) stop "the broker runs on Linux and macOS" ;;
esac
why="there is no Python at $try"
for python in $try; do
    [ -x "$python" ] || continue
    why=$("$python" -ISB "$here/uncode.py" python 2>&1) && exec "$python" -ISB "$here/uncode.py" install "$@"
done
stop "$why. $get"
