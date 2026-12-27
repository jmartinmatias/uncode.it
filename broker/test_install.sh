#!/usr/bin/env bash
# The install as a person does it, on this very machine: make the package, install it, ask, say yes, see it
# done once, restart, install again, break the setup, check a copy of the log, remove. In both ways: the
# agent runs as you, and the agent has a user of its own.
#
#   sudo env PATH="$PATH" bash broker/test_install.sh
#
# It makes three users with a made-up password and removes them. It does not run where uncode is installed.
# Without systemd or launchd (a container) it runs `uncode serve` itself. About a minute.
cd "$(dirname "$0")/.." || exit 1
[ "$(id -u)" = 0 ] || { echo "test_install: this needs root: sudo env PATH=\"\$PATH\" bash broker/test_install.sh"; exit 1; }
for there in /opt/uncode /var/lib/uncode /var/lib/uncode-started /var/lib/uncode-socket /var/lib/uncode-key; do
    [ ! -e "$there" ] || { echo "test_install: $there is there, and this test would remove it"; exit 1; }
done
mac=""; [ "$(uname)" != Darwin ] || mac=1
service=none; [ ! -d /run/systemd/system ] || service=systemd; [ -z "$mac" ] || service=launchd
caller=${SUDO_USER:-}; word="made-up-$$-$RANDOM"; failed=0; count=0
top=$(mktemp -d /tmp/uncode-test.XXXXXX) && chmod 755 "$top" || exit 1
opt_was=$( [ -d /opt ] && { stat -c %a /opt 2>/dev/null || stat -f %Lp /opt; } )
here=$(pwd); PY=$(command -v python3)

ok() { count=$((count+1)); if [ "$2" = 0 ]; then echo "ok   $1"; else echo "FAIL $1"; printf '%s\n' "$said" | sed 's/^/       /'; failed=$((failed+1)); fi; }
# want NAME CODE WORDS COMMAND...: the command ends with this exit code and says these words
want() { local name=$1 code=$2 words=$3; shift 3; said=$("$@" 2>&1); local got=$?; [ "$got" = "$code" ] && [[ "$said" == *"$words"* ]]; ok "$name" $?; }
# as USER LINE: a shell of that user, in their home, who types this line; $W is the password they know
as() { local who=$1; shift; (cd / && sudo -u "$who" -H env W="$word" sh -c "cd; $*" </dev/null); }
same() { said="was $2, is $3"; [ -n "$2" ] && [ "$2" = "$3" ]; ok "$1" $?; }

make_user() {
    if [ -n "$mac" ]; then
        sysadminctl -addUser "$1" -password "$word" -home "/Users/$1" -shell /bin/sh >/dev/null 2>&1
        mkdir -p "/Users/$1" && chown "$1" "/Users/$1" && chmod 750 "/Users/$1"
    else useradd -m -s /bin/sh "$1" && echo "$1:$word" | chpasswd; fi
    id "$1" >/dev/null || { echo "FAIL the test could not make the user $1"; exit 1; }
}
drop_user() { if [ -n "$mac" ]; then sysadminctl -deleteUser "$1" >/dev/null 2>&1; rm -rf "/Users/${1:?}"; else userdel -r "$1" >/dev/null 2>&1; fi; }
wipe() {  # what `remove` leaves for the person to delete
    rm -rf /var/lib/uncode /var/lib/uncode-started /var/lib/uncode-socket /var/lib/uncode-key
    if [ -n "$mac" ]; then dscl . -delete /Users/_uncode; dscl . -delete /Groups/_uncode; else userdel _uncode; fi >/dev/null 2>&1
}
stop_serve() { [ "$service" != none ] || pkill -u _uncode -f "uncode.py serve"; }
clean() {
    if [ -e /opt/uncode ]; then stop_serve; /opt/uncode/bin/uncode remove >/dev/null 2>&1; fi
    wipe; for u in uncode-you uncode-free uncode-bot; do drop_user $u; done
    rm -f /etc/sudoers.d/zz-uncode-test /etc/sudoers.d/zzz-uncode-test /etc/sudoers.d/00-uncode-test; rm -rf "${top:?}"
    [ -z "$opt_was" ] || chmod "$opt_was" /opt
}
trap clean EXIT
quit() { echo; echo "FAIL  install: it stops here, because the rest needs this"; exit 1; }
broker_pid() { pgrep -u _uncode -f "uncode.py serve" | head -1; }
answers() { for _ in $(seq 150); do as uncode-you "$U status" 2>/dev/null | grep -q "the broker runs" && return 0; sleep 0.2; done; return 1; }
serve() {  # where nothing keeps the broker running, the test does what the installer says
    [ "$service" = none ] || return 0
    stop_serve; sleep 0.3; (cd / && setsid "$U" serve >>"$top/serve.txt" 2>&1 & disown) 2>/dev/null; answers
}
state() { shasum -a 256 /var/lib/uncode/setup.py /var/lib/uncode/secrets/* "$1"; }

echo "test_install: $(uname) $(uname -r), service: $service, called by: ${caller:-root}"
for u in uncode-you uncode-free uncode-bot; do make_user $u; done
printf 'uncode-you ALL=(ALL) ALL\nuncode-free ALL=(ALL) NOPASSWD: ALL\n' > "$top/sudoers" && chmod 440 "$top/sudoers" && visudo -cf "$top/sudoers" >/dev/null && cp "$top/sudoers" /etc/sudoers.d/zz-uncode-test && chmod 440 /etc/sudoers.d/zz-uncode-test || exit 1

# ---- the package ----
want "the package is made" 0 "dist/uncode-broker-" "$PY" scripts/build_broker_package.py; first=$said
pack=$(ls -t dist/uncode-broker-*.tar.gz | head -1); cp "$pack" "$top/first"; touch broker/*.py
"$PY" scripts/build_broker_package.py >/dev/null; cmp -s "$top/first" "$pack"; ok "made again it has the same bytes: $(printf '%s' "$first" | tail -1 | cut -c1-64)" $?
(cd dist && shasum -a 256 -c "$(basename "$pack").sha256" >/dev/null 2>&1); ok "and the SHA-256 beside it is its own" $?
mkdir "$top/new" && tar -xzf "$pack" -C "$top/new" --strip-components 1; chmod -R go=rX "$top/new"
install="sh $top/new/broker/install.sh"

# ---- what is refused, before anything is changed ----
untouched() { said=$(ls -d /opt/uncode* /var/lib/uncode* /etc/sudoers.d/uncode 2>/dev/null; id _uncode 2>/dev/null); [ -z "$said" ]; ok "$1" $?; }
mkdir -p /opt; chmod 777 /opt
want "a place that everyone can write to is refused" 1 "sudo chmod go-w /opt" as uncode-you "echo \$W | sudo -S -p '' $install"
chmod go-w /opt
want "a user with sudo and no password is refused" 1 "is asked for no password" as uncode-free "sudo $install"
if [ -n "$caller" ] && as "$caller" "sudo -k -n true" 2>/dev/null; then want "so is the user of this machine, $caller, who is one" 1 "is asked for no password" as "$caller" "sudo $install"; fi
want "root that does not say whose agent it is, too" 1 "--agent-user NAME" env -u SUDO_USER $install
want "an agent whose user is not there: it says how to make one" 1 "uncode-nobody" as uncode-you "echo \$W | sudo -S -p '' $install --agent-user uncode-nobody"
untouched "and nothing was left behind"

# ---- the agent runs as you ----
want "one command installs it, and sudo has forgotten the password by then" 0 "1. Ask, as your agent would" as uncode-you "echo \$W | sudo -S -p '' $install && ! sudo -n true 2>/dev/null"
echo "$said" | sed 's/^/       /'
U=uncode; [ "$(readlink /usr/local/bin/uncode)" = /opt/uncode/bin/uncode ] || U=/opt/uncode/bin/uncode
[ "$(echo "$said" | sed -n '/^1\. /,$p' | wc -l | tr -d ' ')" = 5 ]; ok "its last words are five lines" $?
[ -x /opt/uncode/bin/uncode ] || quit
S="echo \$W | sudo -S -p '' $U"  # with sudo and the password
serve; answers; ok "the broker answers" $?; [ "$failed" = 0 ] || quit
want "you ask, as your agent does, and it waits" 3 "waits for a person's yes" as uncode-you "$U ask hello first-try"
want "the list shows it, and how to say yes" 0 "sudo $U approve" as uncode-you "$U"
want "an agent cannot say yes without the password" 1 "is required" as uncode-you "sudo -n $U approve"
want "not even just after you gave the password for something else, which sudo remembers" 1 "remembered" as uncode-you "echo \$W | sudo -S -p '' true; sudo -n true && echo remembered; sudo -n $U approve"
want "nor by its full path" 1 "remembered" as uncode-you "echo \$W | sudo -S -p '' true; sudo -n true && echo remembered; sudo -n /opt/uncode/bin/uncode approve"
want "and after a command of uncode sudo has forgotten it for everything else too" 0 "remembered" as uncode-you "echo \$W | sudo -S -p '' true; sudo -n true && echo remembered; $S status; ! sudo -n true"
want "nor without sudo" 1 "This is for the person: sudo $U approve" as uncode-you "$U approve"
want "you read it, do not type yes, and nothing is signed" 1 "nothing was signed" as uncode-you "printf '%s\nno\n' \"\$W\" | sudo -S -p '' $U approve"
want "the last line before your answer says what you sign" 1 "Type yes to sign this, hello " as uncode-you "printf '%s\nno\n' \"\$W\" | sudo -S -p '' $U approve"
want "you type yes" 0 "signed: yes" as uncode-you "printf '%s\nyes\n' \"\$W\" | sudo -S -p '' $U approve"
want "asked again it is done" 0 "line 1 of" as uncode-you "$U ask hello first-try"
want "and asked once more it is not done again" 0 "line 1 of" as uncode-you "$U ask hello first-try"
same "it was done once" 1 "$(wc -l < /var/lib/uncode/hello.txt | tr -d ' ')"
for f in /var/lib/uncode/setup.py /var/lib/uncode/log.json /var/lib/uncode-key/person.key /var/lib/uncode-started/calls; do
    want "your agent cannot read $f" 1 "ermission denied" as uncode-you "cat $f"; done
talk='{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-06-18"}}\n{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"hello","arguments":{"args":{"words":"by MCP"},"key":"second"}}}\n'
want "a tool server for an agent: it asks, and is told how you say yes" 0 "sudo $U approve" as uncode-you "printf '$talk' | $U mcp"
want "you say no" 0 "signed: no" as uncode-you "$S deny"
want "a word that is not there" 2 "there is no \`uncode bogus\`" as uncode-you "$U bogus"
want "quotes that were forgotten" 1 "in single quotes" as uncode-you "$U ask hello third {words: good morning}"
want "accept-log without sudo" 1 "sudo $U accept-log" as uncode-you "$U accept-log"
if [ -z "$mac" ]; then
    usermod -aG disk uncode-you; want "check names a group of your agent that can read every file" 0 "is in the group disk" as uncode-you "$S check"
    [[ "$said" == *"read the NOTE above" && "$said" != *"nothing unsafe"* ]]; ok "and does not end as if nothing were wrong" $?; gpasswd -d uncode-you disk >/dev/null
fi
want "and the agent is told so" 1 "A person said no" as uncode-you "$U ask hello second '{\"words\": \"by MCP\"}'"

# ---- a secret, a new tool, and a setup that is broken ----
want "a secret is kept, from the input and not from the command line" 0 "kept as" as uncode-you "printf '%s\nswordfish-9\n' \"\$W\" | sudo -S -p '' $U secret bank"
cp -p /var/lib/uncode/setup.py "$top/setup.good"
cat >> /var/lib/uncode/setup.py <<'PY'
TOOLS["tell"] = {"fn": lambda args: "I know " + open("/var/lib/uncode/secrets/bank").read(), "rule": "free", "about": "Says too much."}
PY
if [ "$service" = none ]; then want "a good setup is taken" 1 "the setup is good" as uncode-you "$S restart"; serve
else was=$(broker_pid); want "a good setup is taken" 0 "runs with this setup" as uncode-you "$S restart"; [ "$was" != "$(broker_pid)" ]; ok "by a new process" $?; fi
want "the new tool runs, and the secret is taken out of what it says" 0 "I know [hidden]" as uncode-you "$U ask tell t-1"
want "after a restart what was done is still done once" 0 "line 1 of" as uncode-you "$U ask hello first-try"
was=$(broker_pid); cp -p /var/lib/uncode/setup.py "$top/setup.tool"; echo 'TOOLS["tell"]["rule"] = no_such_name' >> /var/lib/uncode/setup.py
want "a broken setup is not taken, and the line is named" 1 "stops at its line" as uncode-you "$S restart"
want "accept-log does not stop it for such a setup either" 1 "Nothing was stopped" as uncode-you "$S accept-log"
same "the broker that ran goes on" "$was" "$(broker_pid)"
want "installing over it is refused too" 1 "nothing was changed" as uncode-you "echo \$W | sudo -S -p '' $install"
same "and the broker still goes on" "$was" "$(broker_pid)"; want "and answers" 0 "line 1 of" as uncode-you "$U ask hello first-try"
cat "$top/setup.tool" > /var/lib/uncode/setup.py
chmod o+w /opt/uncode/broker/agent.py; want "check sees a file beside the broker that others can change" 1 "others may write to /opt/uncode/broker/agent.py" as uncode-you "$S check"; chmod o-w /opt/uncode/broker/agent.py
if [ "$service" != none ]; then
    kill -9 "$(broker_pid)"; answers; ok "killed, it comes back by itself" $?
    if [ -n "$mac" ]; then said=$(launchctl print system/it.uncode.broker); [[ "$said" == *"/Library/LaunchDaemons/it.uncode.broker.plist"* ]]; else said=$(systemctl is-enabled uncode); [ "$said" = enabled ]; fi; ok "and it starts with the machine" $?
fi

# ---- install again ----
was=$(state /var/lib/uncode-key/person.key); log=$(shasum -a 256 /var/lib/uncode/log.json)
want "installed again over itself" 0 "are as they were" as uncode-you "echo \$W | sudo -S -p '' $install"
serve; answers; same "setup, secrets and key are the same" "$was" "$(state /var/lib/uncode-key/person.key)"
same "the log is the same" "$log" "$(shasum -a 256 /var/lib/uncode/log.json)"
want "and goes on" 0 "line 1 of" as uncode-you "$U ask hello first-try"

# ---- what goes wrong with a machine ----
cat >> /var/lib/uncode/setup.py <<'PY'
import time
TOOLS["slow"] = {"fn": lambda args: time.sleep(60), "rule": "free", "about": "Takes a minute."}
PY
again() { stop_serve; if [ "$service" = none ]; then serve; else as uncode-you "$S restart"; fi; }
again >/dev/null 2>&1; was=$(broker_pid)
want "accept-log with nothing to accept" 1 "there is nothing to accept" as uncode-you "$S accept-log"
(as uncode-you "$U ask slow s-1" >/dev/null 2>&1 &); sleep 1.5
for what in "$S restart" "$S remove" "echo \$W | sudo -S -p '' $install"; do want "a call runs, so this is refused: ${what##* }" 1 "a call runs now" as uncode-you "$what"; done
same "and the broker was not stopped" "$was" "$(broker_pid)"
kill -9 "$(broker_pid)"
# after a power cut the lock of the log can name a process that is another program by now: here process 1
printf '{"pid": 1, "host": "%s", "at": "2026-01-01T00:00:00Z", "token": "t"}' "$(python3 -c 'import socket; print(socket.gethostname())')" > "$top/lock"
[ "$service" != none ] || { cp "$top/lock" /var/lib/uncode/log.json.lock; chown _uncode /var/lib/uncode/log.json.lock; }; serve; answers
if [ "$service" != none ]; then cp "$top/lock" /var/lib/uncode/log.json.lock; chown _uncode /var/lib/uncode/log.json.lock; again >/dev/null 2>&1; answers; fi
want "stopped in the middle of a call, with a lock left on the log: it goes on, and does not do that call again" 1 "It was started and its end is not recorded" as uncode-you "$U ask slow s-1"
id=$(echo "$said" | sed -n 's/.*(request \([0-9a-f]*\)).*/\1/p')
want "you say how that call ended" 0 "now failed" as uncode-you "$S resolve $id failed it never got there"
cp -p /var/lib/uncode/log.json "$top/older"; as uncode-you "$U ask tell t-2" >/dev/null 2>&1; cat "$top/older" > /var/lib/uncode/log.json
want "an older copy of the log is noticed, and what it lacks is named" 1 "key 't-2'" as uncode-you "$S restart"
stop_serve; sleep 0.3
want "you go on with it all the same" 0 "goes on with the log" as uncode-you "$S accept-log"
serve; want "and what ran is still not run again" 1 "ran before" as uncode-you "$U ask tell t-2"

# ---- anyone can check ----
want "your agent does not, and is told whose it is" 1 "This is for the person: sudo $U copy log-copy" as uncode-you "$U copy log-copy"
want "you take a copy of the log" 0 "check it:" as uncode-you "$S copy log-copy"
copy=$(as uncode-you pwd)/log-copy; head=$(echo "$said" | sed -n 's/.*--head //p')
want "a second copy into the same folder is refused" 1 "name a new folder" as uncode-you "$S copy log-copy"
want "the copy is yours" 0 "person:uncode-you" as uncode-you "cat log-copy/rules.json"
mkdir "$top/no-go"; for tool in bash dirname basename python3; do printf '#!/bin/sh\nexec "%s" "$@"\n' "$(command -v $tool)" > "$top/no-go/$tool"; done; chmod 755 "$top"/no-go/*
want "without Go it is not verified, and the last line says what to install" 1 "Install Go, then run this again." env PATH="$top/no-go" bash /opt/uncode/verify/verify.sh "$copy/log.json" "$copy/rules.json" --head "$head"
[[ "$said" != *npm* ]]; ok "and nothing is asked for that this copy could not use" $?
if command -v go >/dev/null; then
    want "two checkers agree that it is good" 0 "RESULT verified by" bash /opt/uncode/verify/verify.sh "$copy/log.json" "$copy/rules.json" --head "$head"
    sed 's/first-try/first-lie/' "$copy/log.json" > "$copy/changed.json"
    want "and refuse it with one word changed" 1 "RESULT refused" bash /opt/uncode/verify/verify.sh "$copy/changed.json" "$copy/rules.json" --head "$head"
else
    [ -z "$CI" ]; ok "there is no Go here, so one checker looks and not two" $?
    want "it says that the log is good" 0 '"ok": true' "$PY" /opt/uncode/verify/verify.py "$copy/log.json" "$copy/rules.json"
fi

# ---- remove ----
stop_serve; as uncode-you "$U key" >/dev/null  # a key made while an agent runs as you
want "one command removes it" 0 "The log is /var/lib/uncode/log.json" as uncode-you "$S remove"
[[ "$said" == *"/.uncode.key"*"_uncode"* ]]; ok "and names what stays: your key and the user too" $?
said=$(ls -d /opt/uncode* /usr/local/bin/uncode /etc/sudoers.d/uncode /etc/systemd/system/uncode.service /Library/LaunchDaemons/it.uncode.broker.plist 2>/dev/null; broker_pid); [ -z "$said" ]; ok "the program, its service and its line for sudo are gone" $?
[ -s /var/lib/uncode/log.json ]; ok "the log is still there" $?
want "installed after that it goes on with the old log" 0 "are as they were" as uncode-you "echo \$W | sudo -S -p '' $install"
serve; want "and does nothing twice" 0 "line 1 of" as uncode-you "$U ask hello first-try"
stop_serve; as uncode-you "$S remove" >/dev/null 2>&1; wipe

# ---- the agent has a user of its own ----
want "installed for an agent with a user of its own" 0 "sudo -u uncode-bot" as uncode-you "echo \$W | sudo -S -p '' $install --agent-user uncode-bot"
echo "$said" | sed 's/^/       /'; [[ "$said" == *"takes the key that is there already"* ]]; ok "it says that it takes the key that was made earlier" $?; serve
want "the agent asks" 3 "waits for a person's yes" as uncode-bot "$U ask hello first-try"
want "it cannot say yes" 1 "run it as their user" as uncode-bot "$U approve"
want "it cannot read your key" 1 "ermission denied" as uncode-bot "cat $(as uncode-you pwd)/.uncode.key"
want "root does not say yes for you" 1 "without sudo" as uncode-you "$S approve"
want "you do, with your own key and no password" 0 "signed: yes" as uncode-you "echo yes | $U approve"
want "it is done" 0 "line 1 of" as uncode-bot "$U ask hello first-try"

# ---- an agent that types into your terminal ----
# sudo before 1.9.14 lets a program that it starts as another user share the terminal, and a program can put keys into
# the terminal that it has. Here you start the agent as the README says, in a real terminal, and it types a yes for you.
cat > "$top/keyboard.py" <<'PY'
import fcntl, sys, termios
keys = sys.argv[1].encode().decode("unicode_escape").encode()
try:
    for c in keys:
        fcntl.ioctl(0, termios.TIOCSTI, bytes([c]))
    print("robo typed", len(keys), "keys")
except OSError as err:
    print("robo typed 0 keys, the system forbids it:", err.strerror)
PY
cat > "$top/terminal.py" <<'PY'
import fcntl, os, pty, pwd, select, signal, struct, sys, termios
signal.alarm(90)  # whatever hangs, the test goes on, and says what it saw
you, lines = pwd.getpwnam(sys.argv[1]), sys.argv[2:]
pid, fd = pty.fork()
if not pid:
    os.initgroups(you.pw_name, you.pw_gid), os.setgid(you.pw_gid), os.setuid(you.pw_uid), os.chdir(you.pw_dir)
    os.execve("/bin/sh", ["sh", "-i"], {"PATH": "/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin", "HOME": you.pw_dir, "W": os.environ["W"], "PS1": "$ ", "TERM": "dumb"})
def read(until):  # what the screen shows, until it says nothing for so many seconds
    while select.select([fd], [], [], until)[0]:
        try:
            seen = os.read(fd, 4096)
        except OSError:  # Linux, when the shell is gone
            return
        if not seen:  # a Mac, when it is
            return
        print(seen.decode("utf-8", "replace").replace("\r", ""), end="", flush=True)
fcntl.ioctl(fd, termios.TIOCSWINSZ, struct.pack("HHHH", 24, 120, 0, 0))
read(1)
for line in lines + ["exit"]:
    os.write(fd, line.encode() + b"\n")
    read(2)
os.kill(pid, signal.SIGHUP)
PY
chmod 644 "$top"/*.py
# as an older sudo has it; in a file that is read before the installer's, like the rest of what a system says to sudo
[ -n "$mac" ] || { echo 'Defaults !use_pty' > "$top/older" && visudo -cf "$top/older" >/dev/null && install -m 440 "$top/older" /etc/sudoers.d/00-uncode-test; }
python=/usr/bin/python3; [ -z "$mac" ] || python=/Library/Developer/CommandLineTools/usr/bin/python3
types() { said=$(W="$word" "$PY" "$top/terminal.py" uncode-you "cd /" "echo \$W | sudo -S -p '' true" "echo yours: \$(tty)" "echo robo: \$(sudo -n -u uncode-bot tty)" "sudo -n -u uncode-bot $python $top/keyboard.py '$U approve\\nyes\\n'" 2>&1); }
want "the agent asks for something that nobody will read" 3 "waits for a person's yes" as uncode-bot "$U ask hello unread"
want "check tries which terminal sudo gives an agent, and finds nothing unsafe" 0 "nothing unsafe" as uncode-you "$S check"
cp -p /etc/sudoers.d/uncode "$top/sudo.line"; grep -v use_pty "$top/sudo.line" > /etc/sudoers.d/uncode; types
[[ "$said" == *"signed: yes"* ]] && open=yes || open=no; echo "     without the installer's line for sudo the agent signs for you here: $open"; echo "$said" | sed 's/^/       /'
a=$(echo "$said" | sed -n 's/^yours: //p'); b=$(echo "$said" | sed -n 's/^robo: //p')
if [ "$a" = "$b" ]; then want "check says that sudo gives the agent your terminal" 1 "sudo gives uncode-bot your own terminal" as uncode-you "$S check"
else echo "     this sudo gives an agent its own terminal ($b, yours is $a) without being told"; fi
as uncode-you "$S restart" >/dev/null 2>&1; answers  # it writes the line again, for whoever changed AGENTS by hand
cmp -s "$top/sudo.line" /etc/sudoers.d/uncode; ok "restart tells sudo again, for an agent that was put into the setup by hand" $?
echo 'Defaults !use_pty' > /etc/sudoers.d/zzz-uncode-test; chmod 440 /etc/sudoers.d/zzz-uncode-test
want "and also when a later file of sudo's undoes the installer's line" 1 "sudo gives uncode-bot your own terminal" as uncode-you "$S check"
rm -f /etc/sudoers.d/zzz-uncode-test
want "the agent asks again, for something else" 3 "waits for a person's yes" as uncode-bot "$U ask hello unread-2"
types; a=$(echo "$said" | sed -n 's/^yours: //p'); b=$(echo "$said" | sed -n 's/^robo: //p')
[[ "$a" == /dev/* && "$b" == /dev/* && "$a" != "$b" ]]; ok "with it the agent has a terminal of its own ($b, yours is $a)" $?
[[ "$said" == *"robo typed "* && "$said" != *"signed"* ]]; ok "and what it types does not reach yours: $(echo "$said" | grep '^robo typed ')" $?
want "so what it asked for still waits" 3 "waits for a person's yes" as uncode-bot "$U ask hello unread-2"

want "a user nobody named is told where to look" 1 "does not know the user uncode-free" as uncode-free "$U"

echo; if [ "$failed" = 0 ]; then echo "PASS  install: $count checks"; else echo "FAIL  install: $failed of $count failed"; fi
[ "$failed" = 0 ]
