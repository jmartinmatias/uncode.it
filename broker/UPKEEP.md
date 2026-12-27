# Upkeep: rules, backup, an older log

For the day when you need it. The everyday commands are in [README.md](README.md).

## Change a rule

The whole log is read under the rules in the setup now. So a rule that was used stays in `RULES` as it
was. For a new key, another approver or a second yes, add a rule under a new name and give the tool that one.
What was asked before stays under the old rule and its old key. If someone else may have the old key, say
no to what waits. You sign the name of the tool and its args, not its code: after you change what a tool
does, a yes given before runs the new code.

`"stamped": True, "log": "payments"` in a rule ties it to one log. Do it before its first use.
A start reads the whole log, about 4 seconds for each 1,000 signed yeses.

## Backup, and an older log

Back up `/var/lib/uncode` (it has your secrets). Leave `/var/lib/uncode-started` out: the broker writes there
what it began, so that it notices when an older log is put back. It then runs nothing and names the last
ten calls that log lacks. Put the newest log back, all its files: `log.json` is the newest, `log.json.1` the
oldest. If only `log.json` is lost, let the file with the highest number take its place.

If the newest log is lost for good, `sudo uncode accept-log` goes on with the older one. It lists the calls
that ran and are not in it: look outside at what came of each. They never run again under the same key.
