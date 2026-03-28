---
reviewed: 2026-03-28
level: L6
type: system
uncode_analog: init
---

# Mise-en-Place — L6 Mixology System

## Primitive
All ingredients, tools, ice, garnishes, and glassware prepared and organized before service begins; the precondition system.

## Role
Mise en place is borrowed from the kitchen but it is arguably more critical in the bar. A cook can leave their station mid-service to retrieve an ingredient; a bartender cannot make a guest wait two minutes while searching for the lime wedges. Service is real-time, high-volume, and unforgiving. Mise en place means that every ingredient is juiced, every garnish is cut, every syrup is bottled and labeled, every glass is chilled, and every tool is in its place before the first guest orders. Then service is fast, consistent, and calm.

## Properties
- **Citrus prep** — juice squeezed to order for small service; pre-juiced within 4 hours for busy service; labeled with time
- **Garnish prep** — citrus cut, herbs picked and stored on ice, dehydrated garnishes pre-loaded
- **Ice ready** — appropriate ice format in each well; service ice in reach; no fetching during service
- **Syrup stock** — all house syrups labeled, dated, and in service bottles; par levels checked
- **Tool placement** — jigger, bar spoon, strainer, muddler in the same place every service; muscle memory requires consistency

## Behavior
```
Given: a shift starting in 45–60 minutes; empty bar
Apply: systematically prepare every component required for that shift's menu;
       verify par levels; organize by frequency of use; check every component quality
Yield: bar that is ready for service from the first order; no component missing;
       quality verified; bartender can operate from muscle memory rather than searching
```

## Interactions
- **spec-system** — specs tell you what components are needed; mise en place prepares them
- **batch-program** — batched cocktails as mise en place for high-volume components
- **ice-program** — ice preparation as a critical component of mise en place
- **hospitality** — mise en place enables the bartender to be present with guests rather than searching for ingredients

## Failure Modes
- **Not tasting citrus juice** — pre-juiced citrus not checked; acidity varies; cocktails go out unverified
- **Inadequate par levels** — running out of a key syrup or garnish mid-service; gaps in the menu
- **Mis-labeled containers** — similar-looking syrups unlabeled; wrong syrup in cocktail
- **Skipping mise en place** — improvising components during service; slow, inconsistent, error-prone

## Composes Into
- **spec-system** — mise en place operationalizes the spec system for each shift
- **batch-program** — batching is the most powerful mise en place technique
- **hospitality** — prepared bartenders can give full attention to guests

## uncode.it Analog
**init** — Mise en place is the init operation: it initializes the bar's runtime environment before the program (service) begins. Just as a program's init function loads dependencies, sets state, and prepares the environment so that all subsequent operations execute successfully, mise en place loads ingredients, prepares components, and sets the bar's physical state so that all subsequent service operations execute reliably and at speed.
