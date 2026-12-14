import csv
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse, parse_qs

import requests

API_ROOT = "https://www.googleapis.com/youtube/v3"
DATA_DIR = Path("data")
CSV_PATH = DATA_DIR / "channel_stats.csv"
REPORT_PATH = DATA_DIR / "latest_report.md"
JSON_PATH = DATA_DIR / "latest_snapshot.json"


def api_get(resource, params):
    params = {**params, "key": os.environ["YOUTUBE_API_KEY"]}
    response = requests.get(f"{API_ROOT}/{resource}", params=params, timeout=30)
    response.raise_for_status()
    return response.json()


def extract_channel_identifier():
    channel_id = os.getenv("YOUTUBE_CHANNEL_ID", "").strip()
    handle = os.getenv("YOUTUBE_HANDLE", "").strip()
    channel_url = os.getenv("YOUTUBE_CHANNEL_URL", "").strip()

    if channel_id:
        return ("id", channel_id)
    if handle:
        return ("forHandle", handle if handle.startswith("@") else f"@{handle}")

    # Optional: accept a channel URL later without requiring it now.
    if channel_url:
        parsed = urlparse(channel_url)
        path = parsed.path.strip("/")
        if path.startswith("channel/"):
            return ("id", path.split("/", 1)[1])
        if path.startswith("@"):
            return ("forHandle", path[1:])
        raise ValueError(
            "Could not identify a channel from YOUTUBE_CHANNEL_URL. "
            "Use a /channel/UC... URL or a @handle URL."
        )

    raise ValueError(
        "Add YOUTUBE_CHANNEL_ID or YOUTUBE_HANDLE in GitHub Secrets. "
        "The channel URL/ID can remain blank until you are ready."
    )


def get_channel():
    kind, value = extract_channel_identifier()
    params = {"part": "snippet,statistics,contentDetails", "maxResults": 1}
    params[kind] = value
    result = api_get("channels", params).get("items", [])
    if not result:
        raise ValueError("No channel found. Check the channel ID or handle.")
    return result[0]


def get_recent_videos(uploads_playlist_id, limit=10):
    playlist = api_get(
        "playlistItems",
        {
            "part": "contentDetails,snippet",
            "playlistId": uploads_playlist_id,
            "maxResults": limit,
        },
    )
    video_ids = [
        item["contentDetails"]["videoId"]
        for item in playlist.get("items", [])
        if item.get("contentDetails", {}).get("videoId")
    ]
    if not video_ids:
        return []

    videos = api_get(
        "videos",
        {"part": "snippet,statistics", "id": ",".join(video_ids)},
    )
    return videos.get("items", [])


def as_int(mapping, key):
    try:
        return int(mapping.get(key, 0))
    except (TypeError, ValueError):
        return 0


def main():
    if not os.getenv("YOUTUBE_API_KEY"):
        raise ValueError("Missing YOUTUBE_API_KEY environment variable.")

    DATA_DIR.mkdir(exist_ok=True)
    channel = get_channel()
    snippet = channel.get("snippet", {})
    stats = channel.get("statistics", {})
    uploads_id = (
        channel.get("contentDetails", {})
        .get("relatedPlaylists", {})
        .get("uploads")
    )

    recent_videos = get_recent_videos(uploads_id) if uploads_id else []
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")

    snapshot = {
        "collected_at_utc": now,
        "channel_id": channel.get("id", ""),
        "channel_title": snippet.get("title", ""),
        "channel_url": f"https://www.youtube.com/channel/{channel.get('id', '')}",
        "subscriber_count": as_int(stats, "subscriberCount"),
        "view_count": as_int(stats, "viewCount"),
        "video_count": as_int(stats, "videoCount"),
        "hidden_subscriber_count": bool(stats.get("hiddenSubscriberCount", False)),
        "recent_videos": [],
    }

    for video in recent_videos:
        vstats = video.get("statistics", {})
        snapshot["recent_videos"].append({
            "video_id": video.get("id", ""),
            "title": video.get("snippet", {}).get("title", ""),
            "published_at": video.get("snippet", {}).get("publishedAt", ""),
            "views": as_int(vstats, "viewCount"),
            "likes": as_int(vstats, "likeCount"),
            "comments": as_int(vstats, "commentCount"),
            "url": f"https://www.youtube.com/watch?v={video.get('id', '')}",
        })

    JSON_PATH.write_text(json.dumps(snapshot, indent=2, ensure_ascii=False), encoding="utf-8")

    fieldnames = [
        "collected_at_utc", "channel_id", "channel_title",
        "subscriber_count", "view_count", "video_count",
        "hidden_subscriber_count",
    ]
    write_header = not CSV_PATH.exists()
    with CSV_PATH.open("a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        if write_header:
            writer.writeheader()
        writer.writerow({key: snapshot[key] for key in fieldnames})

    lines = [
        f"# YouTube channel report",
        "",
        f"- **Channel:** {snapshot['channel_title']}",
        f"- **Collected (UTC):** {now}",
        f"- **Channel URL:** {snapshot['channel_url']}",
        f"- **Subscribers:** {snapshot['subscriber_count']:,}"
        + (" (hidden by channel owner)" if snapshot["hidden_subscriber_count"] else ""),
        f"- **Total views:** {snapshot['view_count']:,}",
        f"- **Uploaded videos:** {snapshot['video_count']:,}",
        "",
        "## Recent videos",
        "",
        "| Video | Views | Likes | Comments |",
        "|---|---:|---:|---:|",
    ]
    if snapshot["recent_videos"]:
        for video in snapshot["recent_videos"]:
            title = video["title"].replace("|", "\\|").replace("\n", " ")
            lines.append(
                f"| [{title}]({video['url']}) | {video['views']:,} | "
                f"{video['likes']:,} | {video['comments']:,} |"
            )
    else:
        lines.append("| No recent videos returned | - | - | - |")

    lines += [
        "",
        "> Note: YouTube may hide subscriber counts or display rounded public counts. "
        "This report reflects the statistics returned by the YouTube Data API; "
        "it does not provide private YouTube Studio analytics.",
        "",
    ]
    REPORT_PATH.write_text("\n".join(lines), encoding="utf-8")

    print(f"Updated statistics for: {snapshot['channel_title']}")
    print(f"Subscribers: {snapshot['subscriber_count']:,}")
    print(f"Total views: {snapshot['view_count']:,}")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        sys.exit(1)
