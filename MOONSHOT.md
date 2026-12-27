# Moonshot: the password alone is no longer enough

Written 27 Dec 2026, beside version 0.2.0-rc.1 of the broker. Outside facts carry a link. [S] means that only a
search excerpt was read: open the link before you repeat it. Time limits are budgets, not forecasts.

## The aim

Today, when a program pays, deletes or writes in your name, the one who receives the order sees the right password
and cannot tell whether you said yes. In five years they can ask for your signed yes to exactly that act, check it
without trusting the program or us, and take it once, so that a lost or borrowed password does nothing alone.

What is there: the rules of the gate are 62 theorems, proved in Lean on a model; the code is tested, not proved. A log
can be checked in three languages, and the installed broker brings two of the checkers. An agent with a user of its own
tried 36 ways past the broker and paid nothing without a yes. What is missing is people: one user, one repository, one
signed request ([24 Nov 2026](LEAN-FOR-AGENTS.md)).

## Three steps, each useful if everything stops there

### 1. Ten people who are not the owner (two weeks, then 30 days)
- **Before it starts:** the owner's word for a release, and about 40 messages in his name, until ten have said yes. One day of work: a search for stray passwords that shows only file names, a made-up wrong request, and one call made by a model, since Claude Code has only [connected so far](broker/README.md).
- **Done:** one person sits with each of the ten, installs 0.2.0, and puts one act behind it: a delete, a migration or a deploy. That is where it went wrong most often, four incidents in ten months. At [DataTalks.Club](https://alexeyondata.substack.com/p/how-i-dropped-our-production-database) [S] AWS restored the database after a day; at [PocketOS](https://www.tomshardware.com/tech-industry/artificial-intelligence/claude-powered-ai-coding-agent-deletes-entire-company-database-in-9-seconds-backups-zapped-after-cursor-tool-powered-by-anthropics-claude-goes-rogue) [S] reports differ on how much came back. Agents fix what stops these ten, nothing else.
- **Asked in the same talks,** because steps 2 and 3 hang on it: do you want to say yes from a phone, or is a login over SSH from the phone enough? And ten operators see a made-up receipt: which act would you refuse without it?
- **It worked when** after 30 days 5 of the 10 still have it on and the old password is still gone. They tell us; the program sends nothing. How often they were asked does not count: who deletes a server once a month is asked once a month.
- **We stop** at 0 or 1, and write down why. At 2 to 4 we fix what most of them name and try ten others, once. Under 5 again is a stop. 5 of 10 is a weak sign: among all such people it can be anything from 24% to 76%.
- **Against it:** [HumanLayer](https://github.com/humanlayer/humanlayer), once the known approval service, no longer names approval of single calls on its page. Tools close to this one have [18](https://github.com/gethelio/helio), [7](https://github.com/hoophq/mcpproxy), [2](https://pypi.org/project/agentpass/) and [0](https://github.com/NordenSoft/noa-mandate-core) stars. Helio can run as a user of its own, by [a recipe of seven steps](https://github.com/gethelio/helio/blob/main/docs/deployment-separate-user.md) for Ubuntu; [noa](https://www.npmjs.com/package/noa-mcp-proxy) has a signed yes and offline checks. We found neither with both; here one command gives both, also on a Mac. The makers of the agents own the place where the agent asks. [Anthropic](https://claude.com/blog/auto-mode-default-in-claude-code) argues for its automatic mode, and yet: "For high-stakes changes to production infrastructure, we still recommend reviewing Claude's actions yourself." And [undo](https://railway.com/changelog/2026-05-01-undoable-deletes) [S], 48 hours at Railway, beats a yes wherever it is possible.

### 2. The yes comes from your phone (six weeks, only if 5 of the ten want it)
- **Built:** a small app with a key of its own. It shows the act, works out the id from what it shows, and signs that. Not a web page with a passkey: a passkey signs [a challenge that the page picks](https://github.com/w3c/webauthn/blob/main/index.bs) and not the text on the screen, so whoever serves the page could get another act signed. And a page needs a domain, so a server.
- **It worked when** 5 people still use it after 30 days, and a number changed between broker and phone is never signed. Else we stop.
- **Against it:** [AgentPass](https://pypi.org/project/agentpass/), [Auth0](https://auth0.com/ai/docs/intro/asynchronous-authorization) [S] and [Mercury](https://mercury.com/mcp.md) [S] already ask on a phone. And whoever is root on your machine still reads what the broker holds.

### 3. Your own server asks for the yes (three months, only if 2 of the ten operators name an act)
- **Built:** a receipt, which is one request and its signed yes cut out of the log, and a guard for one address on your server, which lets an act through only with a receipt for exactly that act, once. A password from a forgotten file then does nothing there. Tried on 27 Dec 2026 in a throwaway script: a receipt is 466 bytes, and five wrong uses and a second use were refused.
- **It worked when** 5 servers that are not ours still run the guard after 30 days. Then we write the format down and ask one service we do not run. Under 2 we stop.
- **Against it:** it helps only where you run the receiver. [Stripe](https://docs.stripe.com/account/approvals) [S], Mercury, [npm](https://github.com/npm/cli/pull/9379) and GitHub have an approval of their own. [AP2](https://github.com/google-agentic-commerce/AP2/blob/main/docs/ap2/specification.md) has the user's signed yes for payments: if it grows to other acts, we take its format. Nobody has asked us for a receipt, and we do not know who would pay.

## What has to be true, the weakest first

| It has to be true that | What speaks against it | The cheapest test | It fails when |
|---|---|---|---|
| people other than the owner keep it on | the stars above, and no such user yet | step 1 | under 5 of 10, twice |
| a receiver has a reason to ask | those who move money have their own approval | in step 1, show ten operators a made-up receipt | under 2 name an act: step 3 is off |
| a person who is asked reads | in [a test with 1,053 paid testers](https://claude.com/blog/auto-mode-default-in-claude-code) people stopped 13.6% of the dangerous commands: about 17% early in a session, about 5% after 50 prompts | in step 1, two made-up wrong requests each, for a tool that does nothing. The ten know that it may happen that month, not when. It shows what they overlook; a number to rely on takes about 100 | 5 or fewer of 20 get a no, so surely under half: then limits, a waiting time and undo replace the yes |
| no other copy of the password lies about | at PocketOS the agent found one in an unrelated file | in step 1 each person searches their own machine: an hour | found on more than 5 of 10: step 3 goes before step 2 |
| the phone signs what it shows | the request could be changed on the way | one day in step 2: change one number between broker and phone | anything runs that was not shown |
| the text of the rules has one reading | one author wrote all three checkers | in step 3, someone who has not seen the code writes a checker of receipts from the text: a week | it takes a forged receipt |
