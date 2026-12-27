# Five things worth a yes

In the order of how often it went wrong for others. To use one: keep its password with `sudo uncode secret NAME`, paste its
block at the end of the setup (`sudo nano /var/lib/uncode/setup.py`), then `sudo uncode restart`. Several blocks can
stand in one setup. The agent asks as shown, or with the same names through `uncode mcp`. `uncode` shows you the
request, `sudo uncode approve ID` signs it, and it runs once, when the agent asks again with the same key.

**First take away every other copy of the password.** The broker guards the one it holds and no other. Make a new
one for it, revoke the old one, and look through `.env` files, `~/.pgpass`, the shell history, and the logins of `gh` and `hcloud`.

**Put few things here.** A person who is asked all day stops reading: users approve [97% of the permission prompts in Claude Code](https://claude.com/blog/auto-mode-default-in-claude-code).
The same page still wants a person for this kind of act: "For high-stakes changes to production infrastructure, we still recommend reviewing Claude's actions yourself."

**Try it first on something you can lose.** `test_ready.py`, in the repository, runs the blocks below as they stand here: on Linux
against a real PostgreSQL and stand-ins for Hetzner, GitHub, Mollie and the mail server, on macOS all but the first. None was tried on the real service.

\* marks a page of which only a search excerpt was read, on 27 Dec 2026.

## 1. Change or delete data in a live database

In July 2025 an agent deleted a company's live database during a code freeze: the freeze was [only a sentence in the chat](https://fortune.com/2025/07/23/ai-coding-tool-replit-wiped-database-called-it-a-catastrophic-failure/) \*.
It said that a rollback was impossible; the rollback worked.

```python
from ready import run, secret
TOOLS["sql_on_live_shop"] = run(
    "Run SQL on the live database of the shop. All of it is done, or nothing.",
    ["/usr/bin/psql", "--no-psqlrc", "--dbname=postgresql://shop_admin@db.shop.example/shop?sslmode=require",
     "--command=set statement_timeout = '60s'; {sql}"],
    args={"sql": 1000}, env={"PGPASSWORD": secret("shop-db")})
```

The agent asks:

```sh
uncode ask sql_on_live_shop orders-before-2020 '{"sql": "delete from orders where year < 2020"}'
```

You see, and sign:

```text
  tool   sql_on_live_shop   (rule ask, key 'orders-before-2020')
  args   {"sql": "delete from orders where year < 2020"}
```

**Stops at:** you sign the words, not the number of rows. Give the agent a login that can only read, let it count first,
and compare. A `commit` in the text ends "all or nothing" there. `shop_admin` must not be a superuser: that one can start
programs on the database server. Leave the words before `{sql}` where they are: without them psql takes a text that begins
with `\` for a command of its own, and so runs any program. `sslmode=require` encrypts and does not check who answers.
On a Mac the psql of Homebrew belongs to you, so the agent could change it, and `run` refuses it.

## 2. Delete a server

In April 2026 an agent deleted a production volume [with one API call](https://www.tomshardware.com/tech-industry/artificial-intelligence/claude-powered-ai-coding-agent-deletes-entire-company-database-in-9-seconds-backups-zapped-after-cursor-tool-powered-by-anthropics-claude-goes-rogue) \*, and the backups went with it. Reports differ on how much came back.
It had found the token in an unrelated file. This case stops that only when no other copy of the token is left.

```python
from ready import api, secret
TOOLS["delete_server_and_its_backups"] = api(
    "Delete a server at Hetzner Cloud. Its backups go with it, its snapshots stay.",
    "DELETE", "https://api.hetzner.cloud/v1/servers/{server}",
    {"Authorization": "Bearer " + secret("hetzner")},
    args={"server": {"old-shop": 4711001, "staging": 4711002}})
```

```sh
uncode ask delete_server_and_its_backups delete-old-shop '{"server": "old-shop"}'
```

You read a name, not a number. The live server is not on the list, so the agent cannot even ask for it: it is refused, and nobody is asked.

**Stops at:** the name is the one you gave; check the number behind it once. [Backups go with the server](https://docs.hetzner.com/cloud/servers/backups-snapshots/faq/) \*.
**Free instead:** Hetzner's delete protection, but the token that deletes [can also lift it](https://github.com/hetznercloud/hcloud-python/blob/main/hcloud/servers/client.py).
Railway now lets you [undo a delete for 48 hours](https://railway.com/changelog/2026-05-01-undoable-deletes) \*.

## 3. Send a mail in your name

In February 2026 an agent sent [over 500 messages](https://www.bloomberg.com/news/articles/2026-02-04/openclaw-s-an-ai-sensation-but-its-security-a-work-in-progress) \* to its user, his wife and strangers.

```python
from ready import mail, secret
TOOLS["mail_to_client"] = mail(
    "Send one mail from ana@shop.example to someone at client.example.",
    "smtp.shop.example", "ana@shop.example", secret("mail"), to=r"[a-z0-9._-]+@client\.example")
```

```sh
uncode ask mail_to_client offer-17 '{"to": "bo@client.example", "subject": "Offer 17", "text": "Dear Bo,\n\nthe price is 1,200 euros until Friday.\n\nAna"}'
```

**Stops at:** "done" means that your mail server took it. It may still bounce. One receiver, no copies, no attachments.
Port 465 is the usual. iCloud wants `port=587` and [a password made for one app](https://support.apple.com/en-us/102525) \*.
**Free instead:** Claude's Gmail connector [asks before each mail](https://claude.com/docs/connectors/google/gmail) \* until you choose "Always allow".

## 4. Give a customer money back

In May 2026 a public post talked one bot into making another pay [$150,000 to $200,000](https://beincrypto.com/grok-wallet-bankr-drb-prompt-injection/) \*. We found no wrong refund by an agent.

```python
from ready import api, secret
TOOLS["refund"] = api(
    "Give a customer money back through Mollie, at most 99.99 euros.",
    "POST", "https://api.mollie.com/v2/payments/{payment}/refunds",
    {"Authorization": "Bearer " + secret("mollie")},
    body={"amount": {"currency": "EUR", "value": "{euros}"}, "description": "Refund for order {order}"},
    args={"payment": "tr_[A-Za-z0-9]{4,30}", "euros": r"[0-9]{1,2}\.[0-9]{2}", "order": (1, 9999999)})
```

```sh
uncode ask refund refund-order-1007 '{"payment": "tr_7UhSN1zuXS", "euros": "25.00", "order": 1007}'
```

**Stops at:** the money can only go back to whoever paid, but a wrong order number is yours to notice. When Mollie's
answer is lost the call says `Unsure`: look there before you allow another one.
**Free instead:** Stripe [asks by itself](https://docs.stripe.com/account/approvals) \* before a refund by a key marked as an agent's.
At [Mercury](https://mercury.com/mcp.md) \* and [Revolut](https://developer.revolut.com/docs/guides/manage-accounts/transfers/payment-drafts) \* a program prepares a payment and you release it.

## 5. Merge to main, where a merge goes live

In July 2025 an outsider's commit [went into a release of Amazon Q by itself](https://github.com/aws/aws-toolkit-vscode/security/advisories/GHSA-7g7f-ff96-5gcw). That was a token with too many rights. We found no agent that broke a live system by merging its own work.

**Free instead, and better where you have it:** a [protected branch](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/about-protected-branches)
that wants one approval. The agent has an account of its own and you approve in the browser. It is free for public repositories and needs GitHub Pro
or more for private ones. This case is for what is left, and for whoever wants every yes in one log.

```python
from ready import api, secret
TOOLS["merge_to_main"] = api(
    "Merge a pull request of ana/shop. It goes live at once.",
    "PUT", "https://api.github.com/repos/ana/shop/pulls/{pull}/merge",
    {"Authorization": "Bearer " + secret("github")},
    body={"sha": "{commit}", "merge_method": "squash"},
    args={"pull": (1, 999999), "commit": "[0-9a-f]{40}"})
```

```sh
uncode ask merge_to_main merge-42 '{"pull": 42, "commit": "6dcb09b5b57875f334f61aebed695e2e4193db5e"}'
```

You sign the commit, so read it on GitHub first. If anything is pushed after that, GitHub refuses the merge.

**Stops at:** whoever may push a branch may also merge: GitHub gives both with one right, "Contents: write". So the
agent gets an account that can only read the repository, and works in a fork. It cannot be done for a private repository of a
personal account, where [everyone you invite may write](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/repository-access-and-collaboration/permission-levels-for-a-personal-account-repository) \*.
What others merged in between is not in what you signed.

## Afterwards: who said yes to what

Every case leaves it in the log. `sudo uncode copy FOLDER` gives you the log, its head (the stamp of the newest record) and the command that checks it.
A log handed over without more shows only that it is well formed: you hold the key and could have written it yesterday. So give your client
the head now and then, as you go. Later they check that the log still holds it, with `verify/verify.sh log.json rules.json --kept FILE`, where FILE
has the heads they got, one on each line. For that they need this repository, Python and Go. Financial firms in the EU must keep approving a change apart from asking for it
([Regulation 2024/1774](https://eur-lex.europa.eu/eli/reg_del/2024/1774/oj), Art. 17). For a firm of one, the log shows a yes and not two independent people.
