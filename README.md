# Power BI Refresh Monitor — Teams Tab + Outgoing Webhook

Live Power BI dataset refresh status in Microsoft Teams.  
**No Azure AD App Registration. No Azure Bot Service. Uses Power Automate (already in your M365 licence) for all Power BI authentication.**

---

## How it works

```
Power Automate (every 30 min)
  └─ Power BI connector → gets datasets + refresh history + schedule
  └─ HTTP action → POST /api/pbi/cache  →  Flask caches it

Teams
  ├─ Tab  → polls GET /api/pbi/status every 60 s → renders table
  └─ Outgoing Webhook  → @mention → GET status → replies with Adaptive Card
```

---

## Prerequisites

| Tool | Version |
|---|---|
| Python | 3.9 or later (uses built-in `zoneinfo`) |
| ngrok | Any free version |
| Power Automate | Included in your M365 E3/E5 licence |

---

## Step 1 — Clone and install

```powershell
cd "\\molina.mhc\mhroot\CorpIS\OM\Aman Ullah\Ammu\Refresh Monitor\backend"

python -m venv venv
.\venv\Scripts\Activate.ps1

pip install -r requirements.txt
```

---

## Step 2 — Configure environment variables

```powershell
Copy-Item .env.example .env
notepad .env
```

Fill in:

| Variable | Value |
|---|---|
| `CACHE_SECRET` | Any random string — you'll put the same value in Power Automate |
| `WEBHOOK_HMAC_SECRET` | Copied from Teams after you create the Outgoing Webhook (Step 5) |
| `PORT` | `3978` (or any free port) |

Generate a strong random secret:

```python
python -c "import secrets; print(secrets.token_hex(32))"
```

---

## Step 3 — Start ngrok

In a **separate terminal**:

```powershell
ngrok http 3978
```

Note the HTTPS forwarding URL, e.g. `https://abc123.ngrok-free.app`.  
You will need it in Steps 4 and 6.

---

## Step 4 — Start the server

```powershell
# In the backend/ directory with venv active
python server.py
```

Verify it works:

```
GET https://<ngrok-url>/api/pbi/status
→ { "items": [], "lastUpdated": null }
```

---

## Step 5 — Build the Power Automate flow

> **Licence note:** The **Power BI** connector is standard (free).  
> The **HTTP** action requires a Premium licence (usually included in M365 E3/E5).  
> If HTTP is not available, skip action 5 and use only the Teams Post action (action 6).

1. Go to [make.powerautomate.com](https://make.powerautomate.com) → **Create** → **Scheduled cloud flow**
2. **Trigger:** Recurrence — every **30 minutes**
3. **Initialize variable** (`allItems`, type Array, value `[]`)
4. **Power BI — Get datasets in group**  
   - Group: `eee9d113-ef5a-464e-91b9-b7ceb438f454` (or select your workspace by name)
5. **Apply to each** over `value` (the dataset array):
   a. **Power BI — Get refresh history of a dataset in a group**  
      - Dataset: `id` from current item  
      - Top entries: `1`
   b. **Power BI — Get refresh schedule of a dataset in a group**  
      - Dataset: `id` from current item  
      - Click ⋯ → **Configure run after** → check **has failed** and **is skipped** (handles datasets without a schedule)
   c. **Data Operations — Compose** with the following expression:  
      ```
      {
        "id": items('Apply_to_each')?['id'],
        "name": items('Apply_to_each')?['name'],
        "type": "Semantic Model",
        "lastRefreshStart": first(body('Get_refresh_history')?['value'])?['startTime'],
        "lastRefreshEnd": first(body('Get_refresh_history')?['value'])?['endTime'],
        "status": first(body('Get_refresh_history')?['value'])?['status'],
        "scheduleDays": body('Get_refresh_schedule')?['days'],
        "scheduleTimes": body('Get_refresh_schedule')?['times'],
        "scheduleTimezone": body('Get_refresh_schedule')?['localTimeZoneId']
      }
      ```
   d. **Append to array variable** (`allItems`, value: `outputs('Compose')`)
6. **HTTP — POST** (outside the Apply to each)  
   - Method: `POST`  
   - URI: `https://<ngrok-url>/api/pbi/cache`  
   - Headers: `X-Cache-Secret` = your `CACHE_SECRET` value from `.env`  
   - Body: `{ "items": @{variables('allItems')} }`
7. *(Optional)* **Teams — Post card in a chat or channel** — post a summary to your chosen channel

**Test:** Click **Run** → check the Flask terminal for the incoming POST.

---

## Step 6 — Create the Teams Outgoing Webhook

1. In Teams, go to the channel you want to use
2. Click ⋯ next to the channel name → **Manage team** → **Apps** tab
3. At the bottom right: **Create an outgoing webhook**
4. Fill in:
   - **Name:** `RefreshMonitor`
   - **Callback URL:** `https://<ngrok-url>/api/webhook`
   - **Description:** Power BI refresh status
5. Click **Create** — Teams shows a **security token (HMAC)**
6. Copy that token → paste it as `WEBHOOK_HMAC_SECRET` in your `.env`
7. Restart the server (`Ctrl+C` then `python server.py`)

**Test:** In that Teams channel, type `@RefreshMonitor` (or whatever name you chose).  
The bot should reply with an Adaptive Card table.

---

## Step 7 — Sideload the Teams Tab

1. Open `manifest/manifest.json`
2. Replace every `<<YOUR_NGROK_DOMAIN>>` with your ngrok domain (without `https://`), e.g. `abc123.ngrok-free.app`
3. Replace `<<REPLACE_WITH_A_NEW_GUID>>` with a fresh GUID:
   ```python
   python -c "import uuid; print(uuid.uuid4())"
   ```
4. Zip the manifest folder contents:
   ```powershell
   cd "..\manifest"
   Compress-Archive -Path manifest.json, color.png, outline.png -DestinationPath ..\RefreshMonitor.zip -Force
   ```
5. In Teams: **Apps** → **Manage your apps** → **Upload an app** → **Upload a custom app** → select `RefreshMonitor.zip`
6. Pin it to your left sidebar or add to a channel

---

## Project Structure

```
Refresh Monitor/
├── backend/
│   ├── server.py               # Flask entry point
│   ├── routes/
│   │   ├── cache.py            # POST /api/pbi/cache
│   │   ├── status.py           # GET  /api/pbi/status
│   │   └── webhook.py          # POST /api/webhook
│   ├── utils/
│   │   ├── data_store.py       # Thread-safe in-memory cache
│   │   ├── hmac_verify.py      # HMAC-SHA256 Teams signature verification
│   │   ├── adaptive_card.py    # Adaptive Card builder
│   │   └── next_refresh.py     # Compute next refresh from schedule
│   ├── requirements.txt
│   └── .env.example
├── tab/
│   ├── index.html
│   ├── app.js
│   └── style.css
├── manifest/
│   ├── manifest.json
│   ├── color.png
│   └── outline.png
└── README.md
```

---

## Moving to a permanent server

When you move off ngrok to an internal server or cloud host:

1. Update `manifest/manifest.json` — replace the ngrok domain with your real domain
2. Update the Power Automate HTTP action URL
3. Update the Outgoing Webhook callback URL in Teams
4. Re-zip and re-upload the manifest (or update via Developer Portal)

---

## Troubleshooting

| Symptom | Fix |
|---|---|
| Tab shows "Could not load data" | Check ngrok is running; check CORS in Flask; open `/api/pbi/status` directly |
| Webhook returns 401 | HMAC secret mismatch — re-copy the token from Teams and update `.env`, restart server |
| Cache always empty | PA flow not running or HTTP action failing — run flow manually, check run history for errors |
| `scheduleDays`/`scheduleTimes` null | Dataset has no scheduled refresh set in Power BI — shows "—" in Next Refresh, which is correct |
| `zoneinfo` error on Windows | Run `pip install tzdata` |
