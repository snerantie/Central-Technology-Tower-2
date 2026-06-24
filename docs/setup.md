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

## 2. Microsoft Teams webhook (via Power Automate)

We use a Power Automate flow to receive a webhook POST and post the
content into a Teams channel. This works on basic M365 with no extra
licences.

1. Open **<https://make.powerautomate.com>** and sign in with your work
   account.
2. In the left sidebar click **Create**.
3. Click **Instant cloud flow**.
4. In the dialog: leave the name blank for now (we'll set it after) and
   under "Choose how to trigger this flow" search for `Teams webhook`.
5. Pick **When a Teams webhook request is received** (Microsoft Teams
   icon — standard connector, no premium licence required).
6. Click **Create**.
7. The trigger card opens. Click **Use sample payload to generate
   schema** and paste:
   ```json
   {
     "title": "Hello",
     "message_html": "Test message"
   }
   ```
   Click **Done**. (This tells the flow what fields to expect.)
8. Set **Who can trigger the flow?** to **Anyone**.
9. Click **+ New step** below the trigger.
10. In the action search, type `post message in a chat` and pick
    **Post message in a chat or channel** (Microsoft Teams).
11. Configure:
    - **Post as:** `Flow bot`
    - **Post in:** `Channel`
    - **Team:** select your team
    - **Channel:** select your channel
    - **Message:** click in the body area, switch to the **HTML** tab
      (the `</>` icon in the formatting toolbar), and paste:
      ```
      <strong>{title}</strong><br><br>{message_html}
      ```
      Now replace each placeholder with the dynamic content from the
      trigger:
        - Highlight `{title}` and from the dynamic-content panel on the
          right, click **title**.
        - Highlight `{message_html}` and click **message_html**.
12. At the top right click **Save**.
13. Rename the flow: click the flow name in the top-left breadcrumbs,
    set it to `Manco AI Webhook`.
14. Click on the trigger ("When a Teams webhook request is received") to
    expand it. The HTTPS POST URL is shown there. Click the copy icon
    next to the URL.
15. Paste it into `.env`:

```
TEAMS_WEBHOOK_URL=https://prod-XX.westeurope.logic.azure.com:443/workflows/...
```

> **Sanity check:** in the left sidebar click **My flows**. Your flow
> should be listed and its status should be **On**. If it shows **Off**,
> click it and toggle it on.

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
