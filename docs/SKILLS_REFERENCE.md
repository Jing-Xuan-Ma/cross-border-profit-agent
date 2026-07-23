# Skills Reference

This document summarizes reusable Skill and Agent patterns that can guide the project design.

## Public Patterns Reviewed

### Claude Code Skills

Claude Code Skills use a `SKILL.md` file with frontmatter and task instructions. A skill can include supporting files such as templates, examples, scripts, and reference docs. This pattern is useful for repeatable workflows.

Useful ideas for this project:

- Keep each workflow narrow and reusable.
- Put long reference material outside the main skill file.
- Use explicit trigger descriptions so the agent knows when to load the skill.
- Use dynamic context or scripts for repeatable calculations when available.
- Use human approval for workflows with side effects.

### Agent Skills Open Standard

Agent Skills are designed as portable capability folders. A skill can bundle instructions, reference documents, examples, and helper scripts.

Useful ideas for this project:

- Treat each cross-border SOP as a capability.
- Keep business assumptions visible and versioned.
- Separate reusable formulas from product-specific analysis.
- Make outputs structured enough for downstream systems.

### OpenAI Agents SDK

OpenAI Agents SDK supports code-defined agents, tools, orchestration, handoffs, guardrails, tracing, and human-in-the-loop approval flows.

Useful ideas for this project:

- Use specialized agents for product parsing, supplier matching, duty estimation, and decisioning.
- Use typed tool calls for data lookup and cost calculation.
- Add guardrails before any external side effect, such as contacting suppliers or updating listings.
- Use tracing to debug why a recommendation was made.

### Pydantic AI Capabilities

Pydantic AI emphasizes structured outputs, type-safe dependencies, validation, tools, evaluations, and observability.

Useful ideas for this project:

- Define strict output schemas for profit analysis.
- Validate all monetary, percentage, weight, and dimension fields.
- Use dependency injection for APIs, database sessions, exchange rates, and logistics templates.
- Unit-test tools without calling real LLMs when possible.

## Proposed Project Skills

### analyze-product

Input: Amazon URL, ASIN, 1688 URL, product keyword, or uploaded row.

Output: full product analysis report with margin, ROI, risks, confidence, and recommendation.

### match-supplier

Input: market listing and supplier offer.

Output: match score, uncertain fields, mismatch warnings, and explanation.

### estimate-duty

Input: product category, material, description, origin, destination.

Output: candidate HS codes, estimated duty, Section 301 flag, compliance warnings, confidence.

### calculate-landed-cost

Input: purchase price, quantity, freight, duty, FBA fees, ads, returns, exchange rate.

Output: landed cost, total cost, net profit, net margin, ROI, sensitivity analysis.

### market-risk-review

Input: Amazon listing data and price history.

Output: demand signal, competition level, review barrier, price trend, risk score.

### watch-margin

Input: product analysis and threshold settings.

Output: alert when margin, ROI, Buy Box, supplier price, freight, or exchange rate changes materially.

### supplier-scorecard

Input: supplier profile, offer, MOQ, transaction history, reviews, sample result.

Output: supplier score, risks, negotiation notes, and test order recommendation.
