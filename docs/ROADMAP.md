# Roadmap

## Phase 0: Definition

- Define the user workflow: single product analysis first, batch sourcing later.
- Define success metrics: net margin, ROI, risk score, confidence score.
- Define trusted data sources and manual fallback inputs.
- Define compliance boundaries and disclaimers.

## Phase 1: Manual MVP

- Build core Pydantic models.
- Accept manually entered Amazon and supplier data.
- Implement landed cost and profit formulas.
- Generate a JSON and Markdown analysis report.
- Add basic risk rules for high-risk categories.

## Phase 2: Data Integrations

- Integrate Keepa for Amazon price history and BSR.
- Add supplier quote CSV/Excel ingestion.
- Add exchange rate provider.
- Add logistics cost templates.
- Add HTS lookup workflow for duty estimates.

## Phase 3: Agent Workflow

- Implement Product Parser Agent.
- Implement Supplier Search Agent.
- Implement Market Price Agent.
- Implement Product Matcher Agent.
- Implement Duty & Compliance Agent.
- Implement Cost Calculator Agent.
- Implement Decision Agent.

## Phase 4: Monitoring

- Store watch rules per product.
- Monitor Amazon price, Buy Box, China supplier price, exchange rate, and freight cost.
- Alert when estimated margin or ROI falls below threshold.
- Generate weekly opportunity and risk reports.

## Phase 5: Batch Sourcing

- Support keyword batches and product spreadsheets.
- Rank opportunities by profit, demand, competition, logistics, and compliance.
- Export shortlist reports for manual review.
- Add supplier scorecards.
