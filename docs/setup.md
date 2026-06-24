# Phase 0 setup guide

Three integrations to provision before the smoke test will run. Allow
about 30 minutes the first time.

---

## 1. Jira Cloud API token

You sign in as yourself; the token has the same permissions your
account has. For Phase 0 that's fine — later phases may use a dedicated
service account.

1. Go to <https://id.atlassian.com/manage-profile/security/api-tokens>.
2. Click **Create API token**, give it a label like `manco-ai-agent`,
   copy the value somewhere safe (you cannot view it again).
3. Note your Atlassian site URL — looks like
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

## 2. Microsoft Entra ID app — email via Graph

We use Microsoft Graph's `Mail.Send` application permission to send
HTML email from the management mailbox. This needs a one-time Entra app
registration with admin consent.

### Register the app

1. Sign into the Entra admin portal at
   <https://entra.microsoft.com> (you said you're the admin).
2. Left sidebar → **Identity** → **Applications** → **App registrations**.
3. Click **+ New registration** at the top.
4. **Name:** `Manco AI Agent`.
5. **Supported account types:** *Accounts in this organizational directory only* (single tenant).
6. Leave **Redirect URI** blank.
7. Click **Register**.

You'll land on the new app's Overview page.

### Note the two IDs

On the Overview page, note these two values:

- **Application (client) ID** → put into `.env` as `GRAPH_CLIENT_ID`
- **Directory (tenant) ID** → put into `.env` as `GRAPH_TENANT_ID`

### Create a client secret

1. Left sidebar of the app: **Certificates & secrets**.
2. **Client secrets** tab → **+ New client secret**.
3. Description: `manco-ai-agent`. Expiry: 6 or 12 months — pick what
   suits your rotation policy.
4. Click **Add**.
5. **Copy the secret's `Value` immediately** — once you navigate away
   you can never see it again. Put it into `.env` as
   `GRAPH_CLIENT_SECRET`.

> If you lose the value, you have to create a new secret and delete the
> old one.

### Grant the Mail.Send permission

1. Left sidebar: **API permissions**.
2. Click **+ Add a permission**.
3. Pick **Microsoft Graph**.
4. Choose **Application permissions** (not delegated).
5. In the search box: `Mail.Send`. Tick **Mail.Send** in the results.
6. Click **Add permissions**.
7. Back on the API permissions screen you'll see `Mail.Send` listed
   with status "Not granted". Click the **Grant admin consent for
   *your-tenant*** button at the top of the list and confirm.

The status should change to "Granted for *your-tenant*" with a green
tick. The app can now send mail as any mailbox in the tenant.

> ### Optional: scope it to a single mailbox
>
> `Mail.Send` is tenant-wide by default. For a tighter blast radius,
> apply an Exchange application access policy that restricts the app
> to one mailbox (typically your own, or a dedicated `manco-ai@...`
> shared mailbox). Microsoft docs:
> <https://learn.microsoft.com/exchange/permissions-exo/application-rbac>.
> Optional for Phase 0; recommended before production.

### Configure email addresses

Decide who sends and who receives:

- `EMAIL_FROM` — the mailbox the email is sent **from**. Most commonly
  your own mailbox. Must exist in the tenant.
- `EMAIL_TO` — comma-separated list of recipients. For Phase 0 set this
  to your own email so you can see the result without bothering anyone.

```
GRAPH_TENANT_ID=<tenant id from Overview>
GRAPH_CLIENT_ID=<client id from Overview>
GRAPH_CLIENT_SECRET=<secret value>
EMAIL_FROM=you@yourcompany.com
EMAIL_TO=you@yourcompany.com
```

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

You should see logs ending with `Sending email via Microsoft Graph`,
and an email arrive in the `EMAIL_TO` mailbox with the Jira issue, an
AI-generated two-sentence summary, and a link to open the ticket.

If anything fails, the most common causes are:

- **401 from Jira:** the token or email is wrong, or you don't have
  read access to the issue.
- **AccessDenied / model not available from Bedrock:** model access
  isn't enabled, or you're using a region that doesn't host Nova Lite.
- **AADSTS / invalid_client / invalid_grant from Graph:** the client
  secret value is wrong, expired, or the wrong tenant id.
- **403 ErrorAccessDenied from sendMail:** Mail.Send hasn't been
  admin-consented, or the `EMAIL_FROM` mailbox doesn't exist in the
  tenant.

Once Phase 0 is green, Phase 1 (scheduled digests) builds on the same
modules.
