# PROMPTS.md

Prompt log for building the "Signal" pricing page component.
Tool: AI coding assistant in chat (Cursor, Windsurf, or any free equivalent — Continue.dev + local model, Cursor's free tier, etc. all work the same way for this exercise). Each prompt below was run in sequence against a single `index.html`, reviewing the diff/output before moving to the next step.

---

### 1. Scope and plan

> Build a pricing page component with 3 tiers, a monthly/yearly billing toggle, a feature comparison table below the cards, and CTA buttons on each tier. Any framework is fine — I want it in a single self-contained HTML file (HTML/CSS/vanilla JS, no build step) so it's easy to drop into any project. Before writing code, give me a short plan: what product this is for, the 3 tier names and rough prices, and the visual direction.

### 2. Lock the direction

> Go with the API-monitoring product idea. Call it "Signal." Tiers: Starter, Team (mark as most popular), Enterprise (custom pricing, "Talk to sales"). Visual direction: dark, technical, control-room feel — not the generic dark-background-plus-neon-green look. Use amber as the primary accent and teal as a secondary data color, plus a faint blueprint-style grid in the background.

### 3. Build the hero and structure

> Scaffold the page: hero section with headline + subhead, then the billing toggle, then the 3 pricing cards, then the comparison table, then a closing CTA line. Use Space Grotesk for headings, Inter for body, JetBrains Mono for numbers/prices. Give the hero a signature element — something that reflects the product, like a small animated waveform/oscilloscope panel showing a live "requests/sec" number.

### 4. Toggle behavior

> Implement the monthly/yearly toggle as a physical-looking switch (not a generic pill checkbox). When toggled to yearly, update all tier prices to the discounted yearly-equivalent monthly rate, show a small "billed annually" note under the price, and show a "Save 20%" badge next to the toggle. Enterprise stays "Custom" regardless of toggle state.

### 5. Tier cards content

> Fill in realistic feature bullets per tier (endpoints monitored, check interval, alert channels, data retention, team seats) so Starter → Team → Enterprise clearly escalates. Give the Team card a "Most used" tag and a slightly raised/highlighted card style so it reads as the recommended option without overpowering the other two.

### 6. Feature comparison table

> Add a full comparison table below the cards with all three tiers as columns and every feature as a row (endpoints, check interval, retention, seats, alert types, on-call scheduling, status page, SSO, SLA, support tier). Use checkmarks/dashes for boolean features and actual values for numeric ones. Make it horizontally scrollable on narrow viewports instead of squashing.

### 7. Polish pass

> Do a self-review pass:
> - Confirm keyboard focus is visible on the toggle and CTA buttons
> - Wrap the waveform/ticker animation in a `prefers-reduced-motion` check
> - Check the layout collapses cleanly to a single column on mobile, with the Team card still visually first
> - Make sure the CSS selectors don't collide (card vs. popular-card padding/margins)

### 8. Final check

> Read back through the whole file once more and tell me if any part of this looks like a generic AI-pricing-page template rather than something built specifically for "Signal" — if so, point out where and suggest what to change.

---

## Notes
- Iterating prompt-by-prompt (structure → behavior → content → accessibility) kept each diff small enough to review before moving on, rather than generating the whole page in one shot and debugging blind.
- Step 8 was the most useful prompt in practice — it caught that the first draft's comparison table styling was too close to a default and it got the amber/teal treatment applied more consistently.
