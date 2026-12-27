# Run the broker

For whoever runs it on a server. [broker/README.md](broker/README.md) says what the broker is and what it does not do.

It needs Linux, Python 3.11 or newer, and root; the service needs systemd. The steps were run on 27 Dec 2026 on Ubuntu
24.04 with systemd 255 and Python 3.12 and 3.13. In them `ana` is you, and `bot` is the user that the agent runs as.
For a Mac [the last part](#on-a-mac) has what is different.

## Install

As yourself, in a checkout of this repository. There is no release yet, so the first line builds the package. Debian and
Ubuntu leave one part of Python out: `sudo apt install python3-venv`.

```bash
/usr/bin/python3 scripts/build_python_package.py
/usr/bin/python3 -m venv ~/uncode && ~/uncode/bin/pip install packages/python/uncode-*.whl
~/uncode/bin/uncode demo
```

The demo shows one payment, from asking to checking, in a folder that it removes again.

## Set up

Make your key, then give `setup` the public half that is printed:

```bash
~/uncode/bin/uncode keygen ~/approver.key
sudo ~/uncode/bin/uncode setup --agent bot --person ana --key PUBLIC
```

It makes the users, the folders, the code in `/opt/uncode`, the command `uncode` for every user, a setup with two
example tools, and the service, and says each thing. `--dry-run` only says them. Run again, it makes what is missing.
It never writes over a setup, a log or a key.

**Every program that runs as you can sign for you.** `~/approver.key` has no password, and only other users are kept from
it. So start no agent as yourself on this machine, also not one that you use for other work: start it as `bot`.

The user of the agent may have no way to become root or you. The first `setup` refuses one that sudo lets run anything, or
that is in a group such as `docker`. It looks nowhere else, and later runs do not look again.

Then put your own tools and passwords in the place of the examples:

```bash
sudo -e /var/lib/uncode/setup.py
sudo uncode check
sudo systemctl restart uncode-broker
```

[Rules and tools](broker/README.md#rules-and-tools) lists every field, and shows how a large amount needs two people. If you
called an example tool before, `check` names its rule: keep `free` and `money` beside your own rules, or give `LOG` and
`STARTED` new names for an empty log. `check` also tries which terminal `sudo` gives each agent. After a change of `AGENTS`
run `sudo uncode setup` first.

Start the agent in a window of its own:

```bash
sudo uncode as bot
```

That is a shell of `bot`, apart from you. Do not use `su`, `runuser` or `sudo -iu bot` for it. With the first two the agent
shares your terminal, and can type `uncode approve` in it for you. `sudo` before 1.9.14 shares it too; `setup` tells it not
to, in `/etc/sudoers.d/uncode`. On a Mac all three leave the agent in your login, where a script that it opens runs as you
and can sign with your key; the broker refuses an agent there. Never type your password in the agent's window: a program can
draw a prompt that looks like yours. An agent that ran before an upgrade keeps what it had, so start it again.

## Move your agent

An agent that runs as you today has to move to `bot`, with its program, its login and its files, and without your passwords.

1. In the window that `sudo uncode as bot` opens, install the agent and log in, as you once did for yourself. For Claude Code:

   ```bash
   curl -fsSL https://claude.ai/install.sh | bash
   ~/.local/bin/claude mcp add -s user uncode -- uncode mcp
   ~/.local/bin/claude
   ```

   That window cannot open your browser, so copy the address that it shows into yours. The first two lines were tried on
   a Mac, and Claude Code then reports the broker as connected. The login was not tried, and none of it on Linux.
2. Give it a copy of the files that it works on, from your own window. This leaves out every file named `.env`. Add an
   `--exclude` for each other file with a password, and look for passwords in the history of a repository too. On a Mac the
   home is `/Users/bot`.

   ```bash
   tar -C ~ --exclude .env -cf - project | sudo -u bot tar -C /home/bot -xf -
   ```
3. Change every password that the agent could read until now, and write the new one into `setup.py` alone.

[How the agent asks](broker/README.md#the-agents-side), and [how to change a rule](broker/README.md#change-a-rule-or-a-tool) that was used.

## Answer

```bash
uncode pending
uncode approve 1a2b3c4d5e6f --key ~/approver.key
```

`pending` shows who asks, for which tool and with which args. `approve` shows the one whose id you type once more, asks,
and signs when you type `yes`. The agent's next call with the same key runs the tool.

A yes is good for a day. If the call has not begun by then, it waits for you again. `--for 2h` makes it shorter; `90m` and
`3d` work too. To take a yes back, `uncode deny` with the same id and key, as long as the call has not begun. In a script,
where nobody can be asked, `--yes` signs without the question.

A call that ran when the broker stopped stays `started`. Look outside at what came of it, then say so:
`uncode resolve 1a2b3c4d5e6f --done "seen at the bank"`, or `--failed "never left"`.

To be told that something waits, name a command in the setup. This one posts to a web address:

```python
NOTIFY = ["/usr/bin/curl", "--config", "/var/lib/uncode/notice.curl"]
```

```
# /var/lib/uncode/notice.curl, a file of uncode-broker with mode 600
url = "https://example.org/your-address"
data-binary = "@-"
fail
```

Its input is how many wait, and the id, tool and agent of each new one. The args are left out, since an agent can write
anything there. It runs at once, but at most every 5 minutes, and is stopped after 30 seconds. If it fails, the journal
says so and it is tried again. After a restart it says once more what still waits. Every user can read the arguments of a
command, so a secret address belongs in a file.

## Watch

`uncode status`, as yourself or as `uncode-broker`, says what waits and for how long, how many calls were left started,
how long the log is, and its last stamp: a number made from every line of the log, which changes when one of them does.
A monitor goes by the exit code:

| Code | It means |
|---|---|
| 0 | nothing to do |
| 1 | a person has to answer, or to look at a call that was left started |
| 2 | no broker answers, or it would refuse a call: an older log was put back, the log is locked, or the disk is full |

`sudo journalctl -u uncode-broker` is what the broker itself says. When it dies, systemd starts it again after 5 seconds.

## Back up

```bash
uncode copy ~/uncode-log
```

This writes every file of the log and the rules to a new folder, and prints the head, the last stamp of the log. Keep the
head somewhere else: `uncode verify log.json rules.json --head HEAD` then shows that nothing was cut off since. Keep a
copy of `setup.py` where you keep passwords. Leave `/var/lib/uncode-started` out of every backup: by it the broker
notices that an older log was put back.

## Put a log back

```bash
sudo systemctl stop uncode-broker
sudo install -o uncode-broker -m 600 ~/uncode-log/log.json* /var/lib/uncode/
sudo -u uncode-broker uncode check
sudo systemctl start uncode-broker
```

When that log is older than what the broker has started, `check` names the last ten calls that ran and are not in it,
and the broker does not start until the newest log is back. `log.json` is the newest file and `log.json.1` the oldest:
if only `log.json` is lost, let the file with the highest number take its place, and leave the others.

If the newest log is lost for good, go on with the older one, with every broker of this log stopped:

```bash
sudo -u uncode-broker uncode accept-log
```

It lists every call that ran and is not in that log. Look outside at what came of each. The same key never runs them
again, unless their tool is `repeatable`. One that still waits in the older log is marked in `pending` as one that ran:
your no only takes it off that list.

On a new machine run `setup` first, then put back `setup.py` and the log. The broker has no record of its own there yet,
so a log with calls that ran needs `accept-log`, and nobody can tell what ran after it.

## Upgrade

Build and install the new wheel as above, with `pip install --force-reinstall`, since the version may be the same. Then run
`sudo ~/uncode/bin/uncode setup`. The new code first reads your setup and log.
If something is wrong, the old code stays. If not, it takes the place of the old, and the service starts again; a call
that runs at that moment is left started. To go back, do the same with the older wheel.

## Take away

The last line removes the log, the setup and its passwords for good. The agent's user and `~/uncode` stay.

```bash
sudo systemctl disable --now uncode-broker
sudo rm -r /etc/systemd/system/uncode-broker.service /etc/sudoers.d/uncode /usr/local/bin/uncode /opt/uncode /run/uncode
sudo rm -r /var/lib/uncode /var/lib/uncode-started && sudo userdel uncode-broker
```

## Without systemd

`setup` makes the rest, and you start the broker: `sudo -u uncode-broker uncode serve`. After an upgrade stop it and start
it again. After a restart of the machine `/run/uncode` is gone; `setup` makes it again. A broker that was stopped while it
wrote leaves the lock of the log, and the next one removes it when it can tell that its process is gone. In a new container
it cannot tell. Then every call says that the log is locked: see that no broker runs, and delete
`/var/lib/uncode/log.json.lock`.

## On a Mac

Everything above holds, but for the commands here. `setup` and `check` are the same, and launchd does the work of systemd.

### Install it

With [Homebrew](https://brew.sh), as yourself, in a checkout of this repository:

```bash
brew install python
$(brew --prefix)/bin/python3 scripts/build_python_package.py
$(brew --prefix)/bin/python3 -m venv ~/uncode && ~/uncode/bin/pip install packages/python/uncode-*.whl
~/uncode/bin/uncode demo
```

If pip says that it needs another Python, `~/uncode` is left from an older one: `rm -r ~/uncode`, and again. The broker
itself runs on Apple's own Python, which only root can change. Whoever has Homebrew has that one.

Then do [Set up](#set-up). It makes `bot` with a home in `/Users/bot`, no password, and out of sight where people log in.
macOS may tell you that a background item was added: that is the broker. The steps were run on 27 Dec 2026 on macOS 15
(Intel), 26 and 27 (Apple silicon).

### What to type instead

| Above | On a Mac |
|---|---|
| `sudo systemctl restart uncode-broker` | `sudo launchctl kickstart -k system/it.uncode.broker` |
| `sudo systemctl stop uncode-broker` | `sudo launchctl bootout system/it.uncode.broker` |
| `sudo systemctl start uncode-broker` | `sudo launchctl bootstrap system /Library/LaunchDaemons/it.uncode.broker.plist` |
| `sudo journalctl -u uncode-broker` | `sudo tail -n 50 /var/lib/uncode/output.txt` |
| `/run/uncode` | `/var/lib/uncode-socket`, which a restart of the machine leaves alone |

A broker that dies is started again within about 10 seconds. One that you stopped starts again with the machine, or when
you run `setup`.

Apple's Python is 3.9. Your tools run on it too, so write them for that one. 25 of the 83 bricks of the library need a
newer one, `guard`, `cache`, `queue` and `timeout` among them.

The agent can read whatever every user of the Mac can. `chmod 750 ~` closes your home to it, if it is open. Let `setup`
make the agent's user: one that you made yourself is in the group `staff`, as you are, and still gets in. `check` does not read the access lists that macOS can add to a file (`ls -le` shows them).

`shell-init: error retrieving current directory` before an answer does no harm: the broker's user may not read the folder
that you stand in.

Time Machine is to leave the broker's own record out, as every backup is:
`sudo tmutil addexclusion -p /private/var/lib/uncode-started`.

On an Intel Mac, `/usr/local/bin` belongs to whoever installed Homebrew. They could put another `uncode` there; `setup`
takes that, since they can become root anyway.

### Take it away again

The last line removes the log, the setup and its passwords for good. The agent's user and `~/uncode` stay.

```bash
sudo launchctl bootout system/it.uncode.broker
sudo rm -r /Library/LaunchDaemons/it.uncode.broker.plist /etc/sudoers.d/uncode /usr/local/bin/uncode /opt/uncode /var/lib/uncode-socket
sudo rm -r /var/lib/uncode /var/lib/uncode-started && sudo dscl . -delete /Users/uncode-broker && sudo dscl . -delete /Groups/uncode-broker
```

The agent's user goes with `sudo dscl . -delete /Users/bot && sudo dscl . -delete /Groups/bot && sudo rm -r /Users/bot`.
macOS may refuse to delete a user, with `eDSPermissionError`. Then let your terminal have Full Disk Access, in System
Settings under Privacy & Security, and run the line again without what is done.
