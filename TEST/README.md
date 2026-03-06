# AcmeCorp Demo Workspace 🚀

Fictional startup dataset for demonstrating Cortex capabilities.  
Series B company, 25 employees, 3 products, 2 quarters of sales data.

## Files

```
TEST/
├── company_config.json          ← Products, MRR, Q3/Q4 targets, tech stack
├── sales/
│   ├── q1_2025.csv              ← 26 deals across 4 regions, 3 products
│   └── q2_2025.csv              ← 30 deals, first $102K deal, stronger numbers
├── team/
│   ├── employees.csv            ← 25 employees — salary, performance, equity
│   └── performance_reviews_q2.md ← Manager notes, promotions, PIP details
└── logs/
    └── server_2025-06-30.log    ← Production logs with 500 errors, slow endpoints
```

## Demo Prompts

| Prompt | What it shows |
|---|---|
| "Calculate total MRR and how far are we from Q3 target" | JSON + math reasoning |
| "Who had the highest revenue in Q2 and what was their win rate?" | CSV analysis |
| "Find all 500 errors in the logs — which endpoint is broken?" | Log parsing |
| "Write a Q2 performance summary report" | File creation |
| "Who is on a performance improvement plan?" | Natural language over markdown |
| "Compare Q1 vs Q2 — which region grew the most?" | Multi-file analysis |
| "Which salesperson closed the most deals under $30K?" | Data filtering |
| "How much equity does the engineering team hold in total?" | Cross-file reasoning |
