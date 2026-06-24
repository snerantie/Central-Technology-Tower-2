# Manco AI Agent

An AI assistant for the Management Team that ties together **Jira Cloud**,
**Microsoft 365** (Outlook for delivery in Phase 0; SharePoint, Teams,
and meeting transcripts in later phases), and **AWS Bedrock** to:

1. Watch information sources and propose Jira tickets for action items
   (always with a human-approval step).
2. Produce status reports, reminders, and digests for the team.
3. Answer questions and surface insights from the Manco SharePoint corpus.

This repository is built to run cheaply: Python on AWS Lambda, Amazon Nova
Lite for the LLM work, Microsoft Graph for M365 access, and email as the
initial delivery channel. No paid subscriptions are required beyond
pay-as-you-go Bedrock token costs.

> **Phase 0 note:** delivery is via email (Microsoft Graph `Mail.Send`).
> Direct posting to a Teams channel ran into tenant DLP policies, so the
> Teams integration is deferred to Phase 3 where we will build a proper
> Teams app with Resource-Specific Consent — which is also what we need
> for the interactive ticket-approval cards anyway.

## Phase plan

| Phase | What it does | Status |
|------:|---|---|
| 0 | Vertical slice: read one Jira issue → summarise with Bedrock → email the result via Microsoft Graph | **In this repo** |
| 1 | Scheduled status digests (daily/weekly) from Jira to email | Planned |
| 2 | Q&A over Manco SharePoint via Graph + Bedrock | Planned |
| 3 | Teams app (RSC) for interactive ticket-approval cards; action extraction from meeting transcripts | Planned |
| 4 | Add Teams chat, Outlook mail, and SharePoint as sources for action extraction | Planned |
| 5 | Cross-source insight reports (correlate tickets to documents and meetings) | Planned |

## Repository layout

```
Central-Technology-Tower-2/
├── manco/                       # Library code
│   ├── config.py                #   Env-var-driven config
│   ├── jira_client.py           #   Atlassian REST API v3
│   ├── auth.py                  #   Microsoft Graph token provider (MSAL)
│   ├── email_client.py          #   Graph Mail.Send wrapper
│   ├── bedrock_client.py        #   AWS Bedrock Converse API
│   └── handlers/
│       └── phase0_smoke_test.py #   The Phase 0 vertical slice
├── lambda_function.py           # AWS Lambda entry point
├── scripts/
│   └── run_smoke_test.py        # Run the Phase 0 slice locally
├── docs/
│   └── setup.md                 # Step-by-step integration setup
├── requirements.txt
├── .env.example
└── .gitignore
```

## Quick start (local)

1. **Run through `docs/setup.md`** to provision the three integrations (Jira API
   token, Teams Workflow webhook, AWS Bedrock model access).
2. Copy `.env.example` to `.env` and fill in the values.
3. Install dependencies (a virtual environment is recommended):
   ```bash
   python -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```
4. Run the smoke test:
   ```bash
   python scripts/run_smoke_test.py
   ```
5. Check the recipient mailbox — you should see an email with the Jira
   issue summary and an AI-generated two-sentence summary.

## Deploying to AWS Lambda

When you are ready to run this on a schedule, package the project as a
Lambda zip and trigger it from EventBridge. The handler is
`lambda_function.lambda_handler`. The Lambda execution role needs
`bedrock:InvokeModel` permission for your chosen Nova Lite inference
profile, and outbound HTTPS to `*.atlassian.net`, `login.microsoftonline.com`,
and `graph.microsoft.com`.

Detailed Lambda packaging and IaC will be added in a later phase.
