"""CSV export tool for content calendar — exports generated posts as a CSV file."""

import csv
import json
import logging
import os
import re

from google.adk.tools.tool_context import ToolContext

from ..settings import OUTPUT_DIR

logger = logging.getLogger(__name__)

_SAFE_SESSION_ID_RE = re.compile(r"^[a-zA-Z0-9_\-]{1,128}$")


def _safe_session_id(session_id: str) -> str:
    if _SAFE_SESSION_ID_RE.match(session_id):
        return session_id
    return re.sub(r"[^a-zA-Z0-9_\-]", "_", session_id)[:128]


CSV_COLUMNS = [
    "post_number",
    "posting_day",
    "posting_time",
    "platform",
    "post_type",
    "content_pillar",
    "caption",
    "hashtags",
    "visual_direction",
    "cta_type",
]


def export_calendar_csv(tool_context: ToolContext) -> dict:
    """Exports the generated posts as a CSV file for import into social scheduling tools.

    Reads the `generated_posts` JSON array from session state, parses it,
    and writes a CSV file to the output directory. The CSV is compatible
    with Buffer, Hootsuite, and similar social media scheduling platforms.

    Returns:
        dict: Contains 'status', 'path', and 'post_count' on success,
              or 'status' and 'error_message' on failure.
    """
    try:
        raw_posts = tool_context.state.get("generated_posts", "")

        if not raw_posts or raw_posts.startswith("No "):
            return {
                "status": "error",
                "error_message": "No generated posts found in state. Run the post generation agent first.",
            }

        # Extract JSON from the posts string — it may be wrapped in markdown
        json_text = raw_posts.strip()
        if "```" in json_text:
            match = re.search(r"```(?:json)?\s*\n?(.*?)```", json_text, re.DOTALL)
            if match:
                json_text = match.group(1).strip()

        # Find the JSON array boundaries
        start = json_text.find("[")
        end = json_text.rfind("]")
        if start != -1 and end != -1:
            json_text = json_text[start:end + 1]

        try:
            posts = json.loads(json_text)
        except json.JSONDecodeError as e:
            return {
                "status": "error",
                "error_message": f"Failed to parse generated posts as JSON: {e}",
            }

        if not isinstance(posts, list) or len(posts) == 0:
            return {
                "status": "error",
                "error_message": "Generated posts JSON is not a non-empty array.",
            }

        session_id = tool_context.session.id if tool_context.session else "default"
        safe_id = _safe_session_id(session_id)
        session_dir = os.path.join(OUTPUT_DIR, safe_id)
        os.makedirs(session_dir, exist_ok=True)

        csv_path = os.path.join(session_dir, "content_calendar.csv")

        with open(csv_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=CSV_COLUMNS, extrasaction="ignore")
            writer.writeheader()
            for post in posts:
                row = dict(post)
                # Convert hashtags list to space-separated string for CSV
                if isinstance(row.get("hashtags"), list):
                    row["hashtags"] = " ".join(row["hashtags"])
                writer.writerow(row)

        logger.info(
            "Content calendar CSV exported: %s (%d posts)", csv_path, len(posts)
        )

        return {
            "status": "success",
            "path": csv_path,
            "post_count": len(posts),
            "message": f"Content calendar exported to output/{safe_id}/content_calendar.csv ({len(posts)} posts)",
        }

    except Exception as e:
        logger.error("Failed to export calendar CSV: %s", e, exc_info=True)
        return {"status": "error", "error_message": f"Failed to export calendar CSV: {e}"}
