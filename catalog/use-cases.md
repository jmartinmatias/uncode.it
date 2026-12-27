# Use cases

Four problems that people have now, the most worth for the effort first. Each has an example: first
the danger, then the same with uncode. An example took 0.4 to 1.5 seconds (27 Dec 2026, one machine
with 4 cores, Python 3.13). Build and install the package from a checkout:

```bash
python3 scripts/build_python_package.py
/usr/bin/python3 -m venv ~/uncode && ~/uncode/bin/pip install packages/python/uncode-*.whl
```

Cases 1 to 3 need the [broker](../broker/README.md): a program of its own user that holds the
password, so that the agent can only ask. It runs on Linux and macOS; these examples of it take Linux
and root. As a library alone, uncode cannot stop an agent that has the password. The examples make no
users and remove what they wrote. The agent in them is a script, not a model, and the outside
world is a server on your own machine.

**To use one for real,** do "Set up" of [OPERATE.md](../OPERATE.md#set-up) with `--agent agent`. Then put the
`setup.py` of the case (22 to 25 lines) in the place of the two example tools. The first line takes the
password of your service: type it, then Enter and Ctrl-D.

```bash
sudo -u uncode-broker sh -c 'umask 077; cat > /var/lib/uncode/token'
sudo install -o uncode-broker -m 600 examples/production/setup.py /var/lib/uncode/setup.py
```

Put in your server, your user and your key with `sudo -e /var/lib/uncode/setup.py`, and go on in OPERATE.md from there.

The tools come from `uncode.ready`: one HTTP request to an address you wrote. Args that do not fit your
patterns are refused before a person is asked. The password stays with the broker, and is taken out
of an answer that repeats it as it was sent. The args go out as one flat JSON object. For a service that
wants a form, a field inside a field, or a header made from an arg, write the tool as a function, as in
[broker/example_setup.py](../broker/example_setup.py).

**How it is known.** The rules (no act without the yes it needs, nobody approves their own request, a
key runs once) are proved in Lean on models and compared with the code on random cases. The broker,
the ready tool and these examples have no model: they are tested. `broker/test_broker.py` lets an
agent try 36 ways around the broker, and `examples/test_cases.py` runs this page. The code is not proved.

## 1. An agent that can change production

**Who has it.** Anyone whose agent can reach a token that opens production. In 2026 a coding agent on a task in
staging used a token that was issued for managing domains and could do far more. In about nine seconds
a company's production database and all its backups were gone
([a study of such failures](https://arxiv.org/html/2611.00291), section 4.2.2).
Financial firms in the EU must keep those who approve a change apart from those who ask for it
([Regulation 2024/1774](https://eur-lex.europa.eu/eli/reg_del/2024/1774/oj/eng), Article 17(1)(b)).

```bash
sudo ~/uncode/bin/python examples/production/run.py
```

**What it holds to.** The agent may look, and can read no token. To delete, it asks, and ana signs the
very request she reads, or says no. A no is final for that key; under another key it is a new
question to her. A signed request runs once, however often the agent asks.

**Where it stops.** If your host has tokens that can only read, give the agent one of those first: it
is less work. This is for a host that has none, or an agent that must change something after a yes.
It guards only what the broker holds: a copy of the token in a file of the agent undoes it. Ana can
sign the wrong thing.

## 2. An agent that pays

**Who has it.** Anyone whose agent sends money, or anything else that must not go out twice. In a test
of nine models, the strongest did the thing twice in 56% of the runs where the first request was still
on its way when they looked, and in 0.5% where only its answer was lost
([paper of September 2026](https://arxiv.org/html/2609.29095)). The best cure it found is an idempotency
key, with which the bank itself does a repeated payment once. If yours takes one, use it; uncode then
adds the two signatures and the log. In the institutions of the EU, whoever checks a payment is not
the one who began it ([Regulation 2024/2509](https://eur-lex.europa.eu/eli/reg/2024/2509/oj/eng), Article 74(5)).

```bash
sudo ~/uncode/bin/python examples/first-payment/run.py
```

**What it holds to.** The rule wants two signatures, of ana and of ben. That the payment begins is
written down before the bank is asked. When the broker is killed in the middle, it is not paid again:
a person looks at the bank and says how it ended.

**Where it stops.** At most once, not exactly once: after a death only the bank knows, and whoever looks
there too early misses a payment that is still on its way. The log says what was asked, signed and
begun, and not what the bank did. An agent that asks for the same bill under a new key puts a new
question to ana and ben, and it is for them to see that they have paid it.
Without root, `examples/first-payment/run.sh` does it with the library alone, in three languages.

## 3. An agent that reads what strangers write, and can send

**Who has it.** Anyone whose agent reads mail, tickets or web pages and can also send. In 2025
researchers got private data out of an assistant in wide use with one mail that nobody had to click
([case study](https://arxiv.org/abs/2509.10540)). OWASP advises that a person approves whatever has a
high impact ([LLM06](https://github.com/OWASP/www-project-top-10-for-large-language-model-applications/blob/main/2_0_vulns/LLM06_ExcessiveAgency.md)).

```bash
sudo ~/uncode/bin/python examples/outbox/run.py
```

**What it holds to.** The agent may be fooled, and then its mail to the stranger waits for ana like any
other. Her yes is for these words to this address: with another address under the same key it is
refused.

**Where it stops.** It closes one door. An agent that can open any web page can send that way too, so
close its network as well. And someone who signs a hundred mails a day reads none of them: let this
guard the few that matter. What a tool gives back goes into the log and every copy of it, and nothing
can be taken out later: here that is the mail of your customers. The same key gives the same old
answer, so each look at the inbox needs a new key; every answer says so to the agent.

## 4. A log for someone who does not trust you

**Who has it.** Anyone who has to show later what an agent did and who allowed it. Financial firms in the
EU must protect their logs against tampering
([Regulation 2024/1774](https://eur-lex.europa.eu/eli/reg_del/2024/1774/oj/eng), Article 12(2)(d)). Who uses a
high-risk AI system there must keep its logs for six months or more
([Regulation 2024/1689](https://eur-lex.europa.eu/eli/reg/2024/1689/oj/eng), Article 26(6)). For the
systems of its Annex III that begins on [2 December 2027](https://eur-lex.europa.eu/eli/reg/2026/1744/oj/eng).
This helps with those duties and does not fulfil them by itself.

```bash
~/uncode/bin/python examples/audit/run.py
```

**What it holds to.** The auditor needs the log, the rules and the last stamp, and nothing of yours. A
changed amount is refused. So is one where every stamp was computed again, because the signature no
longer fits. A log that was cut short is refused when the last stamp was kept. The log of a broker is
handed over with `uncode copy` and checked in the same way.

**Where it stops.** It shows that the records were not changed, not that they are true. The stamp has to
reach the auditor by a way you do not control. So has ana's public key, which stands in the rules, for a
check without the stamp: with another key under her name, anyone can write a whole new log. It rests
on nobody finding two records with one SHA-256 stamp. `uncode verify` is one checker; for three that
must agree, use [verify/verify.sh](../verify/README.md).

## Left out

- **A release that needs a yes.** npm asks for a second factor and GitHub for a reviewer
  ([npm](https://github.com/npm/documentation/blob/main/content/packages-and-modules/securing-your-code/requiring-2fa-for-package-publishing-and-settings-modification.mdx),
  [GitHub](https://github.com/github/docs/blob/main/content/actions/reference/workflows-and-actions/deployments-and-environments.md)): turn
  that on, it is less work. On GitHub's Free, Pro and Team plans only public repositories have it.
- **A job of many steps that is killed halfway.** `examples/release-bot/` does it. Workflow engines
  do it too, with more users.
- **Calls to a model that fail** (retry, timeout, fallback). Of the small helpers one was
  tried in a real project, and it was [not worth a dependency](../MOONSHOT.md#what-use-has-taught).
- **The patterns as prompts, and the language nolo.** Nothing checks the first, and nobody outside uses the second.
