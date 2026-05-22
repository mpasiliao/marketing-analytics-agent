# Chapter 01 — Why Coding Agents Beat BI Tools for B2B Marketing Analytics

> **Status:** full chapter (Phase 2)

## The premise

For embedded marketing analysts working with B2B clients, the traditional choices look like this:

1. **Buy the client a BI tool** (Tableau, Looker, Power BI). License, implementation, training. The analyst becomes a dashboard-builder.
2. **Use spreadsheets.** Flexible but no rigor, no version control, no auditability.
3. **Get the client's data team to build pipelines.** Months of waiting for someone else's roadmap.
4. **Use a coding agent + Python + CSV exports.** Set up in an afternoon. Total ownership of the analysis layer.

This chapter argues for option 4. Not because the other three are wrong — they're each right in specific situations. But for *most* B2B marketing analytics work done by an embedded analyst with one or a few clients, option 4 wins on speed, cost, ownership, and handoff quality.

## What "BI tools" actually optimize for

Tableau and its peers are great at:
- Producing pretty dashboards stakeholders can self-serve
- Connecting to warehouses with maintained schemas
- Sharing views across large organizations
- Governance, permissions, and audit at scale

They're less great at:
- Ad-hoc analysis that doesn't fit the schema someone else designed
- Producing analyses that are reproducible *outside* the BI tool
- Letting the analyst control the entire workflow from data shape to narrative
- Being cheap and fast for a 1–10 person team

The thing nobody admits: most marketing dashboards in BI tools are read by 3 people, twice a week, for about 30 seconds. The economics rarely justify the implementation cost for a single embedded engagement.

## What spreadsheets actually optimize for

Spreadsheets are great at:
- Quick scratch math
- One-off analyses where reproducibility doesn't matter
- Communicating numbers in a format anyone can read

They're terrible at:
- Anything with > 100k rows (Excel chokes, Google Sheets is slower)
- Version control (no diff that shows what changed in a cell)
- Reproducibility (formulas drift; "the workbook that does the report" is brittle)
- Handoff (the next analyst can't follow your VLOOKUP chain)

For embedded analysts, the spreadsheet failure mode is *handoff*. The client takes back a `.xlsx` and within six weeks it's broken or unmaintained.

## What coding agents actually optimize for

This stack — Claude Code + Python + DuckDB + markdown + git — optimizes for:

- **Reproducibility.** Every analysis is a script in version control. Re-run it next quarter.
- **Auditability.** Every metric definition is a file. Every change is a commit + log entry.
- **Handoff.** When the engagement ends, you push the repo to the client. They own it.
- **Speed of ad-hoc work.** "Show me MQLs by source for accounts in the food-tech segment" is one prompt away.
- **Low setup cost.** No license fees, no implementation, no warehouse credentials.

What it's less great at:
- Stakeholders self-serving dashboards (Streamlit is OK; not on par with Looker for end-users)
- Massive datasets (10M+ rows fast; 100M+ wants a real warehouse)
- Multi-team analytics with strict governance (use this for one client, not 10 cross-functional ones)

## When BI tools still win

Be honest about the boundary. Use a real BI tool when:
- The client already has one and the engagement is *augmenting* it, not replacing
- Multiple non-technical stakeholders need to self-serve daily
- The company is large enough that "the analyst running scripts" is a single point of failure
- The data already lives in a well-modeled warehouse with semantic-layer governance

## When spreadsheets still win

- Pure one-off "I need a number in 5 minutes" requests
- Communicating final results to non-technical stakeholders who'll never reopen the file
- Modeling exercises that benefit from cell-by-cell visibility (some forecasting work)

## The "rented" vs "owned" framing

The deeper argument: BI tools are *rented*. You pay every year. If you stop paying, the dashboards go dark. The vendor controls features, pricing, and your data export options.

Coding-agent workflows are *owned*. The code, the definitions, the scripts — all in version control, all yours. If Claude Code stops shipping tomorrow, the repo still runs. If the client wants to fork a different agent, the markdown definitions and Python scripts come along.

For embedded analysts, "owned" matters more than "rented" because **you're handing back to the client at engagement end**. A rented BI tool means handing back a subscription. An owned workspace means handing back a deliverable.

## The decision tree

```
Is the client's marketing analytics team:
├─ 10+ people with established BI tooling?
│  └─ Augment their existing stack, don't replace
│
├─ 3-9 people, mixed Excel + some BI?
│  └─ Coding-agent workspace is the upgrade. Run it alongside their existing reporting.
│
├─ 1-2 people (often: the CMO + one analyst)?
│  └─ Coding-agent workspace is the primary stack. Don't introduce a BI tool.
│
└─ "We don't really have one — that's why you're here"
   └─ Coding-agent workspace + build the analytics function on top of it
```

Most B2B SaaS companies under 200 employees fall into the bottom two buckets. That's the sweet spot for this repo.

## What this means for you

If you're an embedded analyst reading this chapter as you set up a new client, you'll spend time over the next week:

1. **Asking the client which bucket they're in.** Some founders say "we have HubSpot reporting" and mean nothing.
2. **Documenting their current state honestly in `analytics-os/sources/`.** Don't pretend they have a stack they don't.
3. **Picking the right scope** for the engagement based on the bucket. A 1-2 person marketing team doesn't need attribution modeling in week one — they need a weekly digest that summarizes what happened.

The rest of the chapters in this repo assume you've decided to use the coding-agent workspace. If after this chapter you decided the client actually needs a BI tool, that's a fine decision — close the repo and recommend Looker.

## What's next

Chapter 02 — Context Engineering for Analytics. If you've decided to proceed with this stack, the next question is: how do you tell the agent what *this client's* MQL definition is, so every analysis uses the right criterion?
