# uninvest.it Ontology

What exists in investing. The categories of things that investing primitives refer to.

Ontology precedes epistemology: before we ask how we know things, we must ask what kinds of things there are. The investing domain has five fundamental categories. Every primitive belongs to at least one; most belong to several.

---

## 1. Assets

An asset is a resource with economic value that produces future cash flows or appreciation. Assets are the objects of investing — the things capital is allocated into.

Assets are not reducible to their prices. A share of stock is a fractional ownership claim on a real business with real employees, real customers, and real competitive dynamics. A bond is a contractual obligation to receive future cash flows. Real estate is a physical asset that generates rental income. The asset exists independently of what anyone is willing to pay for it at any moment.

This ontological commitment — that assets have intrinsic properties independent of price — is what separates investing from pure speculation. The speculator asks: what will others pay for this tomorrow? The investor asks: what is this actually worth, and is today's price below that?

Key asset distinctions:
- **Asset vs. Price** — the thing vs. what you pay for it; these diverge materially and frequently
- **Asset vs. Liability** — assets produce positive future cash flows; liabilities consume them
- **Real assets vs. Financial assets** — physical things (real estate, commodities) vs. claims on future cash flows (equities, bonds)
- **Productive assets vs. Non-productive assets** — Buffett's distinction: gold and Bitcoin don't produce; businesses and bonds do

The `asset-class` primitive organizes the universe of assets into categories with shared characteristics. The `portfolio` structure holds the investor's current collection of assets.

---

## 2. Value

Value is the intrinsic worth of an asset based on its future cash flows, discounted to the present. It is the thing price oscillates around. It exists independently of what anyone pays.

The value/price distinction is the central ontological commitment of fundamental investing. Price is observable at any moment; value must be estimated. Price is determined by supply and demand among all market participants, most of whom are not doing fundamental analysis. Value is determined by the underlying economics of the asset.

The investor's core claim: over long enough horizons, price converges to value. The margin of safety is the gap between value and price at purchase — the buffer that makes the investment safe even if the value estimate is wrong.

Key value distinctions:
- **Intrinsic value vs. Market price** — what it's worth vs. what it trades for
- **Value vs. Yield** — total worth vs. current income as a fraction of price
- **Accounting value vs. Economic value** — what the balance sheet says vs. what the cash flows support
- **Terminal value vs. Interim value** — the value at exit vs. the value being created along the way

The `value` primitive (L0) is the atom. `DCF-valuation` (L3) is the primary technique for estimating it. `valuation` (L2) is the structure produced. `margin-of-safety` (L2) is the gap that makes the investment safe.

---

## 3. Time

Time is the dimension in which compounding operates. It is not merely a backdrop — it is the investor's primary resource, the mechanism by which quality compounds into wealth.

The investor's relationship to time differs fundamentally from the trader's. The trader fights time — decay, overnight risk, capital tied up. The investor works with time. A good business held for twenty years at 15% per year returns 16x. The same capital trading in and out returns far less after transaction costs, taxes, and behavioral errors.

Time also contains cycles. Business cycles, market cycles, credit cycles — the investor must understand where in the cycle they are without being controlled by it. The patient investor benefits from cycles: they buy when pessimism is excessive and hold through recovery.

Key time distinctions:
- **Holding period** — the duration of an investment; longer is generally better for quality assets
- **Time horizon** — the investor's planning window; must exceed the market's typical irrationality duration
- **Compounding period** — how frequently returns are reinvested; more frequent compounds faster
- **Cycle position** — where in the business/market/credit cycle we currently are
- **Time to thesis resolution** — how long before the investment thesis is confirmed or falsified

The `time` primitive (L0) is the atom. `compounding` (L0, L9) is the mechanism. `hold` (L1) is the operation. `long-term-thinking` (L9) is the philosophy.

---

## 4. Risk

In investing, risk means the probability and magnitude of permanent capital loss. This is not the statistician's definition (volatility, standard deviation) and not the trader's definition (mark-to-market exposure). An investor who holds a great business through a 40% market drawdown has not lost; one who sells at the bottom has.

The risk ontology of investing is asymmetric. Loss compounds against you: a 50% drawdown requires a 100% gain to recover. A 90% drawdown requires a 900% gain. This asymmetry means that avoiding catastrophic loss is more valuable than maximizing upside — the philosophy of permanent-capital-loss-avoidance.

Risk exists at multiple levels:
- **Business risk** — the company's competitive position deteriorates
- **Financial risk** — leverage amplifies both gains and losses; too much kills
- **Valuation risk** — you paid too much; no margin of safety
- **Concentration risk** — too much capital in one position or correlated positions
- **Liquidity risk** — you cannot exit without destroying the price
- **Behavioral risk** — you make the wrong decision at the wrong time

Key risk distinctions:
- **Risk vs. Volatility** — risk is permanent loss; volatility is temporary fluctuation
- **Systematic risk vs. Idiosyncratic risk** — market-wide vs. company-specific
- **Known risk vs. Uncertainty** — Knight's distinction; investing operates mostly in uncertainty

The `risk` primitive (L0) is the atom. `margin-of-safety` (L2) and `hedge` (L1) manage it. `drawdown` (L2) measures it. `permanent-capital-loss-avoidance` (L9) is the philosophy built around it.

---

## 5. Capital

Capital is the financial resource being stewarded. It is finite, depletable, and — the investor's fundamental advantage — self-compounding when allocated well.

Capital has a stewardship dimension that distinguishes investing from trading. The long-horizon investor holds capital in trust — sometimes for future generations, sometimes for retirement, sometimes for institutions. The obligation to preserve and grow capital across time is not merely financial; it is a kind of fiduciary responsibility to future claimants on that capital.

Capital also has an opportunity cost. Capital allocated to one asset cannot be simultaneously allocated to another. The `allocate` operation is therefore never made in isolation — it is always made in the context of what else capital could be doing.

Key capital distinctions:
- **Capital vs. Cash** — invested capital is at work; idle cash is optionality at a cost
- **Cost basis** — what was paid; determines tax treatment and realized return
- **Permanent capital vs. Temporary capital** — capital that will not be withdrawn under any circumstance vs. capital subject to redemption
- **After-tax capital vs. Pre-tax capital** — what actually compounds for the investor
- **Human capital vs. Financial capital** — the investor's earning potential vs. their accumulated savings

The `capital` primitive (L0) is the atom. `allocate` and `size` (L1) distribute it. `portfolio` (L2) is its current state. `stewardship` (L9) is the philosophy of its responsibility.
