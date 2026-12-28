# Evidence Scoring Methodology

## Quick Rules (apply during drafting)

| Situation | Action |
|-----------|--------|
| Government report, official stats, top-tier media | Mark as **高置信度** |
| 2+ independent sources agree | Mark as **高置信度** |
| Single source, known credible outlet | Mark as **中置信度** |
| Single source, unknown credibility | Mark as `[待验证]` |
| Sources conflict | Present both, note `[存争议]` |
| AI-generated or user-generated content | Mark as **低置信度**, seek corroboration |

## Source Credibility Tiers

### Tier 1 — High Credibility
- Government statistics (统计局, BLS, Eurostat)
- Official company filings (年报, 10-K, 招股说明书)
- Peer-reviewed journals
- Major wire services (Reuters, AP, 新华社)
- Established financial data providers (Wind, Bloomberg)

### Tier 2 — Medium Credibility
- Industry association reports
- Major media outlets (WSJ, Caixin, FT)
- Research firm reports (Gartner, IDC, McKinsey)
- University/institute publications

### Tier 3 — Low Credibility (use with caution, prefer corroboration)
- Personal blogs, Medium, Substack
- Social media posts (Twitter, Weibo, 雪球)
- Company marketing materials
- Unattributed forum posts

## Scoring Formula

For each claim:
```
confidence = min(source_credibility + corroboration_bonus, 10)

source_credibility = Tier1: 8 / Tier2: 5 / Tier3: 2
corroboration_bonus = each_independent_confirmation: +2 (max +4)
```

| Score Range | Label |
|-------------|-------|
| 8–10 | **高置信度** |
| 5–7 | **中置信度** |
| 2–4 | **低置信度 / 待验证** |
| 0–1 | **不可靠** |

## Contradiction Handling

When sources conflict:
1. **Mark the contradiction** explicitly: `[存争议: A说X, B说Y]`
2. **Weigh the sources**: Prioritize Tier 1 over Tier 2/3
3. **Add a third search** if the conflict is critical to the research question
4. **Present both views** in the report, do not silently pick one
