---
type: operator
symbol: community
arity: 2
layer: 3
---

# community — Brewing Algebra Operator

## Signature
```
community(design_decision: recipe | release | style | direction, participants: audience_segment) → co-created_outcome
```

## What It Does

Involves an external community — homebrewers, subscribers, customers, or the public — in a design decision that is normally made internally by the brewery. The community becomes a co-creator, not just a consumer. The outcome of the community process is an input to the brewery's production decision.

`community` is not feedback collection (which is passive and post-hoc). It is active co-creation: the community's input changes what the brewery produces, what it releases, or what direction it takes. The community has genuine influence on the outcome.

**Key question before applying:** Does the community input actually change the decision, or is it decorative participation? If the brewery has already decided and is using community engagement for marketing purposes, `community` is dishonest. The operator is only meaningful when the community's input is genuinely load-bearing.

---

## Parameters

| Parameter | What to specify |
|---|---|
| `design_decision` | The specific decision the community influences |
| `participants` | Who is included in the community process |
| `mechanism` | How community input is collected and weighted |
| `authority` | What the community decides vs. what the brewery retains authority over |

---

## Community Mechanisms

### Voting (preference aggregation)
The community votes on a set of options; the highest-voted option is produced or released.

- "We are releasing three variants; you choose which becomes the permanent offering"
- "Vote for this year's anniversary style: Baltic porter vs. Doppelbock vs. Old ale"
- "Which collaboration should we pursue next: Brewery A or Brewery B?"

The brewery defines the option set; the community selects from it. The brewery retains authority over what is on the ballot; the community decides the outcome.

### Homebrew competition (recipe sourcing)
The community submits recipes; the brewery selects one for commercial production. The recipe is wholly community-originated.

- Open call for recipes in a specific style
- Professional judging panel selects finalists
- Public vote on finalists, or panel selects the winner
- Winner's recipe produced commercially; winner credited and compensated

The brewery contributes execution; the community contributes the recipe. A genuine co-creation.

### Community-supported brewery (CSB model)
Subscribers pay in advance for a season of beer. The subscription gives them influence over what is produced — voting rights on seasonal releases, access to exclusive brews, participation in design decisions.

- Subscription fee is working capital; members become invested stakeholders
- Influence is a benefit of membership; the brewery has financial security; the community has creative input
- Analog of Community Supported Agriculture (CSA); agricultural-season commitment applied to brewing

### Crowdsourced recipe development
The recipe is developed in public: each decision (grain bill, hop variety, yeast) is opened to community input before the next decision is made. The community follows the recipe's development and contributes expertise.

- Requires the community to have brewing knowledge (homebrewer community, not general public)
- Produces a beer with genuine community ownership — many contributors recognize their input in the final recipe
- Risk: design by committee can produce incoherent recipes; a moderator with final authority is required

### Residency / incubator programs
The brewery provides space, equipment, and mentorship to a community member (homebrewer, aspiring brewer) to develop a concept to commercial viability. The community member's concept is the input; the brewery's infrastructure is the resource.

---

## Documented Community Applications

### Brooklyn Brewery's homebrew competition (historical)
Ran homebrew competitions with commercial production as the prize. The homebrewer's recipe was produced at Brooklyn Brewery scale; the homebrewer collaborated on the brew day. Community as recipe source.

### New Belgium Brewing employee ownership
New Belgium gave employees equity ownership and voting rights in the company. The employee community is a governance participant, not just a labor input. Community at the institutional level.

### Patreon / subscription models (craft breweries)
Some small breweries use subscription models that give members early access, exclusive releases, and voting on future releases. The subscription is a community mechanism.

### Beer Judge Certification Program (BJCP) style guidelines
The BJCP is a community-managed organization that defines beer style guidelines. The guidelines are developed through a community process (working groups, public comment periods, member review). The outcome — the style guidelines — is used by competitions, breweries, and homebrewers worldwide. Community governance of a shared knowledge commons.

---

## Community vs. Consumer Research

```
consumer research: the brewery asks what consumers want; uses the answers to inform its own decision
community: the community's input directly determines the outcome; the boundary between brewery and community is deliberately porous

consumer research: the brewery retains full authority; it listens and decides
community: authority is shared; the community's vote, submission, or decision is binding within the defined scope
```

`community` requires genuine shared authority. Without it, it is consumer research wearing the clothes of participation.

---

## Limits

**Design by committee risk:** Communities tend toward conservative, familiar choices. A community vote on the next beer release is more likely to produce a known style than an experimental one. If the brewery's identity requires experimental output, community authority over direction will pull toward safety.

**Representation bias:** The community that participates in online votes, submits homebrew competition entries, or buys subscriptions is not representative of the full consumer population. It is the most engaged, most experienced, and often most opinionated segment. Decisions made by this community may not reflect what the broader market wants.

**Expertise asymmetry:** Recipe development decisions require brewing expertise. If the community lacks that expertise, their input on grain bills or hop schedules may be uninformed. Community authority works best when it is applied to decisions the community is qualified to make (flavor preference, occasion design, release format) rather than technical decisions requiring specialized knowledge.

---

## Composes With

- `open` — publishing the recipe invites community engagement; `open ∘ community` is the full transparency cycle
- `seed` — a community homebrew competition is a `seed` pipeline with the community as the origin of the hypothesis
- `iterate` — community feedback on each release can drive the next `iterate` cycle; the community becomes the selection pressure in the evolutionary process
- `narrate` — the community co-creation story is a powerful narrative; the beer made by and for the community is a different product from the same liquid made without that process
