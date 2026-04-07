"""Context parameter extraction tool for the root orchestrator.

Allows the root agent's LLM to extract key parameters from the user's
request and store them in session state for downstream pipeline agents.
Includes input validation to ensure minimum quality before running the pipeline.
"""

import logging

from google.adk.tools.tool_context import ToolContext

logger = logging.getLogger(__name__)

MIN_PRODUCT_DESC_LENGTH = 10
MAX_COMPETITORS = 10


def prepare_analysis(
    product_description: str,
    target_market: str,
    geographical_region: str,
    tool_context: ToolContext,
    competitor_scope: str = "regional",
    competitors: str = "",
) -> dict:
    """Extracts and stores the key analysis parameters before running the pipeline.

    Call this tool FIRST to store the user's product and market context. These
    parameters will be used by all downstream agents in the pipeline.
    Competitors are optional — if omitted, the Competitor Discovery Agent will
    automatically find them via web research before the pipeline begins.

    Args:
        product_description: What the product does and its key value proposition.
        target_market: The intended audience or market segment.
        geographical_region: The target geographic region or country for the analysis
            (e.g., "Saudi Arabia", "GCC", "Europe", "Southeast Asia").
        competitor_scope: Whether to include only regional competitors ("regional")
            or also international ones ("regional+international"). Defaults to "regional".
        competitors: Optional comma-separated list of competitor names. Leave empty
            to let the pipeline discover competitors automatically.

    Returns:
        dict: Confirmation that parameters have been stored and the pipeline is ready,
              or validation errors if inputs are insufficient.
    """
    errors = []

    # Validate product description
    product_description = (product_description or "").strip()
    if len(product_description) < MIN_PRODUCT_DESC_LENGTH:
        errors.append(
            f"Product description is too short ({len(product_description)} chars). "
            f"Please provide at least {MIN_PRODUCT_DESC_LENGTH} characters describing "
            f"what the product does and its value proposition."
        )

    # Validate target market
    target_market = (target_market or "").strip()
    if not target_market:
        errors.append(
            "Target market is empty. Please specify the intended audience "
            "(e.g., 'marketing agencies', 'enterprise SaaS companies')."
        )

    # Validate geographical region
    geographical_region = (geographical_region or "").strip()
    if not geographical_region:
        errors.append(
            "Geographical region is empty. Please specify the target region or country "
            "(e.g., 'Saudi Arabia', 'GCC', 'Europe', 'Southeast Asia')."
        )

    # Normalise competitor scope
    competitor_scope = (competitor_scope or "regional").strip().lower()
    if competitor_scope not in ("regional", "regional+international"):
        competitor_scope = "regional"

    # Clean and validate competitors only if explicitly provided
    competitors = (competitors or "").strip()
    competitor_list = list(dict.fromkeys(
        c.strip() for c in competitors.split(",") if c.strip()
    ))
    if competitor_list and len(competitor_list) > MAX_COMPETITORS:
        errors.append(
            f"Too many competitors ({len(competitor_list)}). "
            f"Please limit to {MAX_COMPETITORS} for a focused analysis."
        )
    competitors_clean = ", ".join(competitor_list)

    if errors:
        logger.warning("Input validation failed: %s", errors)
        return {
            "status": "validation_error",
            "errors": errors,
            "message": (
                "Some inputs need clarification before running the analysis:\n"
                + "\n".join(f"  • {e}" for e in errors)
                + "\n\nPlease ask the user to provide the missing information."
            ),
        }

    # Store validated parameters in state
    tool_context.state["product_description"] = product_description
    tool_context.state["target_market"] = target_market
    tool_context.state["geographical_region"] = geographical_region
    tool_context.state["competitor_scope"] = competitor_scope

    # Only pre-populate competitors if the user explicitly provided them;
    # otherwise the Competitor Discovery Agent will populate this key.
    if competitors_clean:
        tool_context.state["competitors"] = competitors_clean
        competitors_note = f"- Competitors: {competitors_clean} ({len(competitor_list)} total)\n"
        discovery_note = ""
    else:
        competitors_note = ""
        discovery_note = "- Competitors: will be discovered automatically by the pipeline\n"

    logger.info(
        "Analysis parameters stored — product: %s, competitors: %s, market: %s, region: %s, scope: %s",
        product_description[:60],
        competitors_clean or "(auto-discover)",
        target_market,
        geographical_region,
        competitor_scope,
    )

    return {
        "status": "success",
        "message": (
            f"Parameters stored. Ready to run the marketing analysis pipeline.\n"
            f"- Product: {product_description}\n"
            f"{competitors_note}"
            f"{discovery_note}"
            f"- Target market: {target_market}\n"
            f"- Geographical region: {geographical_region}\n"
            f"- Competitor scope: {competitor_scope}"
        ),
    }


def store_competitors(
    competitor_names: str,
    tool_context: ToolContext,
) -> dict:
    """Stores the discovered competitor names in session state.

    Called by the Competitor Discovery Agent after completing web research.
    Overwrites any previously stored competitor list.

    Args:
        competitor_names: Comma-separated list of competitor names discovered
            through web research (e.g., "Salesforce, HubSpot, Pipedrive").

    Returns:
        dict: Confirmation with the stored competitor list.
    """
    competitor_names = (competitor_names or "").strip()
    competitor_list = list(dict.fromkeys(
        c.strip() for c in competitor_names.split(",") if c.strip()
    ))

    if not competitor_list:
        logger.warning("store_competitors called with empty list")
        return {
            "status": "error",
            "message": "No competitor names provided. Please supply at least one competitor name.",
        }

    competitors_clean = ", ".join(competitor_list)
    tool_context.state["competitors"] = competitors_clean

    logger.info(
        "Competitors stored by discovery agent (%d): %s",
        len(competitor_list), competitors_clean,
    )

    return {
        "status": "success",
        "message": (
            f"Stored {len(competitor_list)} competitors for pipeline analysis: {competitors_clean}"
        ),
    }
