# Run the broker

For whoever runs it on a server. [broker/README.md](broker/README.md) says what the broker is and what it does not do.

It needs Linux, Python 3.11 or newer, and root; the service needs systemd. The steps were run on 27 Dec 2026 on Ubuntu
24.04 with systemd 255 and Python 3.12 and 3.13. In them `ana` is you, and `bot` is the user that the agent runs as.
For a Mac [the last part](#on-a-mac) has what is different.

## Install

As yourself. Debian and Ubuntu leave one part of Python out: `sudo apt install python3-venv`.

```bash
/usr/bin/python3 -m venv ~/uncode && ~/uncode/bin/pip install ./uncode-0.2.0rc1-py3-none-any.whl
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

The user of the agent may have no way to become root or you. The first `setup` refuses one that sudo lets run anything, or
that is in a group such as `docker`. It looks nowhere else, and later runs do not look again.

Then put your own tools and passwords in the place of the examples:

```bash
sudoedit /var/lib/uncode/setup.py
sudo uncode check
sudo systemctl restart uncode-broker
```

`check` also tries which terminal `sudo` gives each agent. After a change of `AGENTS` run `sudo uncode setup` first.

Start the agent in a window of its own:

```bash
sudo -iu bot
```

Not with `su` or `runuser`: then the agent shares your terminal, and can type `uncode approve` in it for you. `sudo`
before 1.9.14 shares it too; `setup` tells it not to, in `/etc/sudoers.d/uncode`. Never type your password in the agent's
window: a program can draw a prompt that looks like yours. An agent that ran before an upgrade keeps the terminal it had,
so start it again.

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
how long the log is, and its last stamp. A monitor goes by the exit code:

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

Install the new wheel as above, then run `sudo ~/uncode/bin/uncode setup`. The new code first reads your setup and log.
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

The package needs Python 3.11 or newer, such as Homebrew's. The broker itself runs on Apple's own, which only root can
change: `xcode-select --install` gets that one, and whoever has Homebrew has it.

```bash
python3 -m venv ~/uncode && ~/uncode/bin/pip install ./uncode-0.2.0rc1-py3-none-any.whl
~/uncode/bin/uncode demo
```

Then do [Set up](#set-up). It makes `bot` with a home in `/Users/bot`, no password, and out of sight where people log in.
macOS may tell you that a background item was added: that is the broker.

### What to type instead

| Above | On a Mac |
|---|---|
| `sudoedit FILE` | `sudo -e FILE` |
| `sudo systemctl restart uncode-broker` | `sudo launchctl kickstart -k system/it.uncode.broker` |
| `sudo systemctl stop uncode-broker` | `sudo launchctl bootout system/it.uncode.broker` |
| `sudo systemctl start uncode-broker` | `sudo launchctl bootstrap system /Library/LaunchDaemons/it.uncode.broker.plist` |
| `sudo journalctl -u uncode-broker` | `sudo tail -n 50 /var/lib/uncode/output.txt` |
| `/run/uncode` | `/var/lib/uncode-socket`, which a restart of the machine leaves alone |

A broker that dies is started again within about 10 seconds. One that you stopped starts again with the machine, or when
you run `setup`.

Apple's Python is 3.9. Your tools run on it too, so write them for that one.

On an Intel Mac, `/usr/local/bin` belongs to whoever installed Homebrew. They could put another `uncode` there; `setup`
takes that, since they can become root anyway.

### Take it away again

The last line removes the log, the setup and its passwords for good. The agent's user and `~/uncode` stay.

```bash
sudo launchctl bootout system/it.uncode.broker
sudo rm -r /Library/LaunchDaemons/it.uncode.broker.plist /etc/sudoers.d/uncode /usr/local/bin/uncode /opt/uncode /var/lib/uncode-socket
sudo rm -r /var/lib/uncode /var/lib/uncode-started && sudo dscl . -delete /Users/uncode-broker && sudo dscl . -delete /Groups/uncode-broker
```

macOS may refuse to delete the user, with `eDSPermissionError`. Then let your terminal have Full Disk Access, in System
Settings under Privacy & Security, and run the last line again without its first part.
