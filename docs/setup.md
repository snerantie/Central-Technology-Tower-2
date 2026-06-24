# Phase 0 setup guide

Three things to provision before the smoke test will run. Allow about
30 minutes the first time.

---

## 1. Jira Cloud API token

You will sign in as yourself; the token has the same permissions your
account has. For Phase 0 that's fine — later phases may use a dedicated
service account.

1. Go to <https://id.atlassian.com/manage-profile/security/api-tokens>.
2. Click **Create API token**, give it a label like `manco-ai-agent`,
   copy the value somewhere safe (you cannot view it again).
3. Note your Atlassian site URL — it looks like
   `https://your-company.atlassian.net`.
4. Pick any existing issue key you can read (e.g. `PROJ-1`) for the
   smoke test target.

Fill these into `.env`:

```
JIRA_BASE_URL=https://your-company.atlassian.net
JIRA_EMAIL=you@example.com
JIRA_API_TOKEN=<paste token>
SMOKE_TEST_ISSUE_KEY=PROJ-1
```

---

## 2. Microsoft Teams Workflow webhook

The legacy "Incoming Webhook" connector is being retired. The
replacement is a **Power Automate Workflow** that's free in Teams.

1. In Microsoft Teams, open the channel you want the bot to post to
   (e.g. create one called `manco-ai-assistant`).
2. Click the `...` menu next to the channel name → **Workflows**.
3. Search for **Post to a channel when a webhook request is received**
   and click it.
4. Sign in if prompted, accept the connections, and click **Next**.
5. Confirm the team and channel, then click **Add workflow**.
6. Teams shows you an HTTPS URL — **copy it**. This is your webhook URL.
7. Paste into `.env`:

```
TEAMS_WEBHOOK_URL=https://prod-XX.westeurope.logic.azure.com:443/workflows/...
```

> **Note:** the workflow expects a Teams message envelope containing an
> Adaptive Card. The `TeamsClient` in this repo already produces that
> shape, so no further configuration is needed.

---

## 3. AWS Bedrock — Nova Lite access

Bedrock requires you to explicitly enable each model the first time you
use it.

1. Sign into the AWS Console as a user with Bedrock + IAM permissions.
2. Pick a region with Nova Lite available — `us-east-1` is the safest
   default; `eu-west-1` works if you prefer EU.
3. Go to **Amazon Bedrock → Model access** in the chosen region.
4. Click **Modify model access**, tick **Amazon Nova Lite**, and submit.
   Approval is normally instant for Amazon-owned models.
5. Note the cross-region inference profile id:
   - US: `us.amazon.nova-lite-v1:0`
   - EU: `eu.amazon.nova-lite-v1:0`
6. Configure local AWS credentials (one of):
   - `aws configure` if you have the AWS CLI installed
   - or set `AWS_ACCESS_KEY_ID` / `AWS_SECRET_ACCESS_KEY` /
     `AWS_SESSION_TOKEN` in your shell or `.env`.

Fill into `.env`:

```
AWS_REGION=us-east-1
BEDROCK_MODEL_ID=us.amazon.nova-lite-v1:0
```

For Lambda, the execution role needs at minimum:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": ["bedrock:InvokeModel", "bedrock:Converse"],
      "Resource": [
        "arn:aws:bedrock:*::foundation-model/amazon.nova-lite-v1:0",
        "arn:aws:bedrock:*:*:inference-profile/us.amazon.nova-lite-v1:0",
        "arn:aws:bedrock:*:*:inference-profile/eu.amazon.nova-lite-v1:0"
      ]
    }
  ]
}
```

---

## 4. Run the smoke test

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python scripts/run_smoke_test.py
```

You should see logs ending with `Posting Adaptive Card to Teams`, and a
new card in your Teams channel showing the Jira issue, an AI-generated
two-sentence summary, and a token usage line.

If anything fails, the most common causes are:

- **401 from Jira:** the token or email is wrong, or you don't have read
  access to the issue.
- **AccessDenied / model not available from Bedrock:** model access
  isn't enabled, or you're using a region that doesn't host Nova Lite.
- **400 / 4xx from the Teams webhook:** the workflow URL is mistyped,
  or the workflow has been disabled in Teams.

Once Phase 0 is green, Phase 1 (scheduled digests) builds on the same
modules.
