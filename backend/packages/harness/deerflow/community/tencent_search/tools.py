"""
Tencent Web Search Tool - Search the web using Tencent TMS SearchPro API.

Configuration (in config.yaml):
  tools:
    - use: deerflow.community.tencent_search.tools:web_search_tool
      group: tencent_search
      secret_id: $TENCENT_SECRET_ID
      secret_key: $TENCENT_SECRET_KEY
      max_results: 10
      mode: 0

Environment variables (in .env):
  TENCENT_SECRET_ID=your_secret_id
  TENCENT_SECRET_KEY=your_secret_key
"""

import json
import logging
from typing import Optional

from langchain.tools import tool

from deerflow.config import get_app_config

logger = logging.getLogger(__name__)


def _get_tencent_credentials() -> tuple[str, str]:
    """Get Tencent Cloud credentials from config.

    Returns:
        Tuple of (secret_id, secret_key)

    Raises:
        ValueError: If credentials are not configured
    """
    # Try to find the tool config by name "web_search" with tencent_search use path
    config = get_app_config()
    tool_config = None

    for tool in config.tools:
        if "tencent_search" in tool.use:
            tool_config = tool
            break

    if tool_config is None:
        raise ValueError(
            "Tencent search tool not configured. "
            "Add tool config to config.yaml with use: deerflow.community.tencent_search.tools:web_search_tool"
        )

    secret_id = tool_config.model_extra.get("secret_id") if tool_config.model_extra else None
    secret_key = tool_config.model_extra.get("secret_key") if tool_config.model_extra else None

    if not secret_id or not secret_key:
        raise ValueError(
            "Tencent search credentials not configured. "
            "Set TENCENT_SECRET_ID and TENCENT_SECRET_KEY in .env file, "
            "then reference them in config.yaml as $TENCENT_SECRET_ID and $TENCENT_SECRET_KEY."
        )

    return secret_id, secret_key


def _search_pro(
    query: str,
    max_results: int = 10,
    mode: int = 0,
    insite: Optional[str] = None,
    from_time: Optional[int] = None,
    to_time: Optional[int] = None,
) -> list[dict]:
    """
    Execute search using Tencent TMS SearchPro API.

    Args:
        query: Search keywords
        max_results: Maximum number of results (10/20/30/40/50)
        mode: Search mode (0=natural, 1=vertical, 2=hybrid)
        insite: Domain filter
        from_time: Start timestamp
        to_time: End timestamp

    Returns:
        List of search results
    """
    try:
        from tencentcloud.common import credential
        from tencentcloud.common.common_client import CommonClient
        from tencentcloud.common.exception.tencent_cloud_sdk_exception import (
            TencentCloudSDKException,
        )
        from tencentcloud.common.profile.client_profile import ClientProfile
        from tencentcloud.common.profile.http_profile import HttpProfile
    except ImportError as e:
        logger.error(
            f"Tencent Cloud SDK not installed. Run: pip install tencentcloud-sdk-python-tms"
        )
        return []

    try:
        secret_id, secret_key = _get_tencent_credentials()
    except ValueError as e:
        logger.error(str(e))
        return []

    try:
        # Build request parameters
        params = {
            "Query": query,
            "Cnt": max_results,
            "Mode": mode,
        }

        # Add optional parameters
        if insite:
            params["Insite"] = insite
        if from_time is not None:
            params["FromTime"] = from_time
        if to_time is not None:
            params["ToTime"] = to_time

        # Initialize client
        cred = credential.Credential(secret_id, secret_key)
        httpProfile = HttpProfile()
        httpProfile.endpoint = "tms.tencentcloudapi.com"
        clientProfile = ClientProfile()
        clientProfile.httpProfile = httpProfile

        common_client = CommonClient("tms", "2020-12-29", cred, "", profile=clientProfile)
        response = common_client.call_json("SearchPro", params)

        # Extract results from response
        # Tencent TMS API returns: {"Response": {"Pages": [json_str, ...], ...}}
        # Each page is a JSON string that needs to be parsed
        if "Response" in response and "Pages" in response["Response"]:
            pages = response["Response"]["Pages"]
            results = []
            for page_json in pages:
                try:
                    page = json.loads(page_json)
                    results.append(page)
                except json.JSONDecodeError:
                    logger.warning(f"Failed to parse page JSON: {page_json[:100]}...")
            return results
        return []

    except TencentCloudSDKException as e:
        logger.error(f"Tencent TMS API error: {e}")
        return []
    except Exception as e:
        logger.error(f"Failed to search with Tencent TMS: {e}")
        return []


@tool("web_search", parse_docstring=True)
def web_search_tool(
    query: str,
    max_results: int = 10,
    mode: int = 0,
    insite: Optional[str] = None,
    from_time: Optional[int] = None,
    to_time: Optional[int] = None,
) -> str:
    """Search the web using Tencent TMS SearchPro API.

    Use this tool to find current information, news, articles, and facts from the internet.
    Supports natural search, vertical search, and hybrid search modes.

    Args:
        query: Search keywords describing what you want to find. Be specific for better results.
        max_results: Maximum number of results to return. Options: 10, 20, 30, 40, 50. Default is 10.
        mode: Search mode. 0=natural search, 1=vertical search, 2=hybrid search. Default is 0.
        insite: Optional domain filter to search within a specific website.
        from_time: Optional start timestamp for time-range filtering.
        to_time: Optional end timestamp for time-range filtering.

    Returns:
        JSON string containing search results with title, url, and content for each result.
    """
    # Validate max_results
    allowed_counts = {10, 20, 30, 40, 50}
    if max_results not in allowed_counts:
        max_results = 10  # fallback to default

    # Validate mode
    if mode not in {0, 1, 2}:
        mode = 0  # fallback to default

    results = _search_pro(
        query=query,
        max_results=max_results,
        mode=mode,
        insite=insite,
        from_time=from_time,
        to_time=to_time,
    )

    if not results:
        return json.dumps(
            {"error": "No results found", "query": query}, ensure_ascii=False
        )

    # Normalize results to unified format
    # Tencent TMS API returns: title, url, passage
    normalized_results = [
        {
            "title": r.get("title", ""),
            "url": r.get("url", ""),
            "content": r.get("passage", r.get("content", "")),
        }
        for r in results
    ]

    output = {
        "query": query,
        "total_results": len(normalized_results),
        "results": normalized_results,
    }

    return json.dumps(output, indent=2, ensure_ascii=False)
