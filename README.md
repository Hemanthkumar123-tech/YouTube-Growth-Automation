# YouTube Growth & Analytics Automation

A small Python project that periodically collects **public YouTube channel statistics** using the official YouTube Data API v3 and stores a history in the repository.

It monitors channel subscriber count, total views, video count, and statistics for up to 10 recent videos. It does not create accounts, subscribe accounts, or generate artificial engagement.

## 1. Create a YouTube Data API key

1. Open [Google Cloud Console](https://console.cloud.google.com/).
2. Create or select a Google Cloud project.
3. Enable **YouTube Data API v3**.
4. Create an API key under **APIs & Services → Credentials**.
5. Restrict the key to YouTube Data API v3 where possible. Do not publish the key.

This project reads public channel/video statistics. Private YouTube Studio analytics require a separate OAuth 2.0 setup and are not included.

## 2. Add the channel later

You can leave the channel details blank for now. When ready, open your GitHub repository:

**Settings → Secrets and variables → Actions → New repository secret**

Add:

- `YOUTUBE_API_KEY` — your API key.
- `YOUTUBE_CHANNEL_ID` — channel ID beginning with `UC`, or use `YOUTUBE_HANDLE` instead.
- `YOUTUBE_HANDLE` — optional handle, such as `yourchannel` (without `@` is fine).
- `YOUTUBE_CHANNEL_URL` — optional alternative. Use a `/channel/UC...` or `/@handle` URL.

Set either `YOUTUBE_CHANNEL_ID` or `YOUTUBE_HANDLE`. If both are supplied, channel ID takes priority.

## 3. Run it

1. Push this folder to a GitHub repository.
2. Add the repository secrets above.
3. Open **Actions → YouTube Channel Monitor → Run workflow** for a first manual run.
4. The workflow also runs every 6 hours and commits updated files under `data/`.

GitHub Actions is scheduled automation, not a continuously running server. Scheduled starts can be delayed by GitHub, and public API quota limits apply.

## 4. Output files

- `data/channel_stats.csv` — historical snapshots.
- `data/latest_snapshot.json` — latest structured snapshot.
- `data/latest_report.md` — readable latest report.

## 5. Run locally (optional)

```bash
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate

pip install -r requirements.txt

# Set environment variables before running:
# Windows PowerShell:
$env:YOUTUBE_API_KEY="your-key"
$env:YOUTUBE_CHANNEL_ID="UC..."
python main.py
```

## Notes

- Subscriber counts can be hidden or rounded by YouTube.
- This uses public Data API statistics, not private Studio metrics such as impressions, watch time, or audience retention.
- Keep API keys in GitHub Secrets; never commit them to the repository.
- Do not use automated accounts, purchased subscribers, or artificial engagement.
