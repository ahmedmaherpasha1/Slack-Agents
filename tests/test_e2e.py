"""End-to-end integration test for the Marketing Manager pipeline.

Uses real Gemini + Tavily APIs. Run with:
    cd Slack_Agents
    source .venv/bin/activate
    python tests/test_e2e.py [session_id]

Requires GOOGLE_API_KEY and TAVILY_API_KEY in marketing_manager/.env
"""

import os
import sys
import time

# --- Load environment from the package .env --------------------------------
from dotenv import load_dotenv

env_path = os.path.join(os.path.dirname(__file__), "..", "marketing_manager", ".env")
load_dotenv(env_path, override=True)

from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types

from marketing_manager.agent import root_agent
from marketing_manager.settings import OUTPUT_DIR

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
USER_PROMPT = (
    "I'm launching a new AI scheduling tool for marketing agencies in Saudi Arabia. "
    "Can you help me analyze the market, build a Go-to-Market plan, "
    "and create a campaign brief for my launch? "
    "Please include both regional and international competitors in your research."
)

SESSION_ID = sys.argv[1] if len(sys.argv) > 1 else "e2e"
APP_NAME = "marketing_manager"
USER_ID = "test_user"

# Expected state keys after a full pipeline run
EXPECTED_STATE_KEYS = [
    "product_description",
    "competitors",          # populated by CompetitorDiscoveryAgent
    "target_market",
    "geographical_region",
    "competitor_scope",
    "competitor_discovery_report",
    "competitor_research",
    "audience_sentiment",
    "ad_intelligence",
    "competitive_analysis",
    "gtm_strategy",
    "campaign_plan",
    "brand_identity",
    "content_strategy",
    "generated_posts",
    "content_calendar",
]

EXPECTED_ARTIFACTS = [
    "01_competitor_discovery.md",
    "02_competitor_research.md",
    "03_audience_sentiment.md",
    "04_ad_intelligence.md",
    "05_competitive_analysis.md",
    "06_gtm_strategy.md",
    "07_campaign_plan.md",
    "08_audit_report.md",
    "09_brand_identity.md",
    "10_content_strategy.md",
    "11_generated_posts.md",
    "12_content_calendar.md",
]


# ---------------------------------------------------------------------------
# Runner
# ---------------------------------------------------------------------------
async def run_e2e():
    session_service = InMemorySessionService()
    session = await session_service.create_session(
        app_name=APP_NAME, user_id=USER_ID, session_id=SESSION_ID,
    )

    runner = Runner(
        agent=root_agent,
        app_name=APP_NAME,
        session_service=session_service,
    )

    user_msg = types.Content(
        role="user", parts=[types.Part(text=USER_PROMPT)]
    )

    print(f"=== E2E Test: {SESSION_ID} ===\n")
    start = time.time()

    agent_events: dict[str, int] = {}
    tool_calls: list[str] = []
    last_text = ""

    async for event in runner.run_async(
        user_id=USER_ID, session_id=SESSION_ID, new_message=user_msg,
    ):
        elapsed = int(time.time() - start)

        # Track agent transitions
        if hasattr(event, "author") and event.author:
            if event.author not in agent_events:
                agent_events[event.author] = 0
                print(f"  [{elapsed:5d}s] >>> {event.author}")

        # Track tool calls and text
        if event.content and event.content.parts:
            for part in event.content.parts:
                if part.function_call:
                    name = part.function_call.name
                    tool_calls.append(name)
                    print(f"           Tool: {name}")
                if hasattr(part, "text") and part.text:
                    last_text = part.text

        # Detect final output_key writes
        if hasattr(event, "author") and event.author:
            agent_events[event.author] = agent_events.get(event.author, 0) + 1

    # If the root agent asked a follow-up question (no tool calls), send confirmation
    if not tool_calls and last_text:
        print(f"\n  Root agent responded with text (no tools called):")
        print(f"  {last_text[:300]}...")
        print(f"\n  Sending follow-up confirmation...")

        followup_msg = types.Content(
            role="user",
            parts=[types.Part(text=(
                "Yes, proceed. Target region: Saudi Arabia. "
                "Include both regional and international competitors. "
                "The product is an AI scheduling tool for marketing agencies."
            ))],
        )

        async for event in runner.run_async(
            user_id=USER_ID, session_id=SESSION_ID, new_message=followup_msg,
        ):
            elapsed = int(time.time() - start)

            if hasattr(event, "author") and event.author:
                if event.author not in agent_events:
                    agent_events[event.author] = 0
                    print(f"  [{elapsed:5d}s] >>> {event.author}")

            if event.content and event.content.parts:
                for part in event.content.parts:
                    if part.function_call:
                        name = part.function_call.name
                        tool_calls.append(name)
                        print(f"           Tool: {name}")

            if hasattr(event, "author") and event.author:
                agent_events[event.author] = agent_events.get(event.author, 0) + 1

    elapsed_total = round(time.time() - start, 1)

    # Retrieve final session state
    final_session = await session_service.get_session(
        app_name=APP_NAME, user_id=USER_ID, session_id=SESSION_ID,
    )
    state = final_session.state if final_session else {}

    # --------------- Assertions ---------------
    errors: list[str] = []

    # 1. Check all expected state keys populated with real content
    for key in EXPECTED_STATE_KEYS:
        val = state.get(key, "")
        if not val or val.startswith("No ") or val == "Not specified":
            errors.append(f"State key '{key}' missing or default")
        else:
            chars = len(val)
            print(f"  FINAL {key}: {chars:,} chars")

    # 2. Check output files exist
    session_dir = os.path.join(OUTPUT_DIR, SESSION_ID)
    if not os.path.isdir(session_dir):
        errors.append(f"Output directory not found: {session_dir}")
        # Print whatever state we have for debugging
        print(f"\n  DEBUG — state keys: {list(state.keys())}")
        print(f"\n❌ FAILED — {len(errors)} error(s):")
        for e in errors:
            print(f"  • {e}")
        sys.exit(1)

    md_files = [f for f in os.listdir(session_dir) if f.endswith(".md") and f.startswith("gtm_report")]
    json_files = [f for f in os.listdir(session_dir) if f.endswith(".json") and f.startswith("gtm_report")]

    if not md_files:
        errors.append("No Markdown report found")
    if not json_files:
        errors.append("No JSON report found")

    # 3. Check artifacts
    artifacts_dir = os.path.join(session_dir, "artifacts")
    for artifact in EXPECTED_ARTIFACTS:
        path = os.path.join(artifacts_dir, artifact)
        if not os.path.exists(path):
            errors.append(f"Missing artifact: {artifact}")
        elif os.path.getsize(path) < 100:
            errors.append(f"Artifact too small: {artifact} ({os.path.getsize(path)} bytes)")

    # 4. Check pipeline.log exists
    log_path = os.path.join(session_dir, "pipeline.log")
    if not os.path.exists(log_path):
        errors.append("pipeline.log not found")

    # 5. Check run_history.log exists
    history_path = os.path.join(session_dir, "run_history.log")
    if not os.path.exists(history_path):
        errors.append("run_history.log not found")

    # 6. Verify structured JSON
    if json_files:
        import json
        json_path = os.path.join(session_dir, json_files[0])
        with open(json_path) as f:
            data = json.load(f)
        if not isinstance(data.get("competitive_analysis"), dict):
            errors.append("JSON competitive_analysis is not structured")
        elif "sections" not in data["competitive_analysis"]:
            errors.append("JSON competitive_analysis missing 'sections' key")

    # 7. Verify usage report
    usage_path = os.path.join(session_dir, "usage_report.json")
    if not os.path.exists(usage_path):
        errors.append("usage_report.json not found")
    else:
        import json
        with open(usage_path) as f:
            usage = json.load(f)
        if usage["tavily"]["total_calls"] == 0:
            errors.append("Usage report shows 0 Tavily calls")
        if usage["gemini"]["total_tokens"] == 0:
            errors.append("Usage report shows 0 Gemini tokens")
        print(f"\n  Usage Report:")
        print(f"    Gemini: {usage['gemini']['total_tokens']:,} tokens ({usage['gemini']['total_calls']} calls)")
        print(f"    Tavily: {usage['tavily']['total_calls']} calls ({usage['tavily']['cache_hits']} cached, {usage['tavily']['hit_rate']}% hit rate)")
        print(f"    Scrape: {usage['scrape']['total_calls']} calls ({usage['scrape']['bytes_fetched']:,} bytes)")

    # 8. Verify audit report
    audit_path = os.path.join(session_dir, "audit_report.json")
    if not os.path.exists(audit_path):
        errors.append("audit_report.json not found")
    else:
        import json
        with open(audit_path) as f:
            audit = json.load(f)
        overall = audit.get("overall_trust_score")
        if overall is None:
            errors.append("Audit report missing overall_trust_score")
        else:
            sections = audit.get("sections", {})
            print(f"\n  Audit Report (Trust Score: {overall}%):")
            for section, data in sections.items():
                score = data.get("trust_score", "?")
                verified = data.get("verified_claims", "?")
                total = data.get("total_claims", "?")
                print(f"    {section}: {score}% ({verified}/{total} claims verified)")

    # --------------- Report ---------------
    print(f"\nElapsed: {elapsed_total}s ({round(elapsed_total/60, 1)}m)")
    print(f"Agents seen: {len(agent_events)}")
    print(f"Tool calls: {len(tool_calls)}")

    print(f"\nOutput directory tree:")
    if os.path.isdir(session_dir):
        print(f"  {session_dir}/")
        for f in sorted(os.listdir(session_dir)):
            fpath = os.path.join(session_dir, f)
            if os.path.isdir(fpath):
                print(f"    {f}/")
                for af in sorted(os.listdir(fpath)):
                    afpath = os.path.join(fpath, af)
                    print(f"      {af} ({os.path.getsize(afpath):,} bytes)")
            else:
                print(f"    {f} ({os.path.getsize(fpath):,} bytes)")

    if errors:
        print(f"\n❌ FAILED — {len(errors)} error(s):")
        for e in errors:
            print(f"  • {e}")
        sys.exit(1)
    else:
        print(f"\n✅ PASSED — all checks OK")
        sys.exit(0)


if __name__ == "__main__":
    import asyncio
    asyncio.run(run_e2e())
