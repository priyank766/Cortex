"""Web search tool using DuckDuckGo (no API key needed)."""
from __future__ import annotations

import json
import logging

from duckduckgo_search import DDGS

from .base import Tool, ToolContext, ToolResult

logger = logging.getLogger(__name__)


class WebSearchTool(Tool):
    name = "web_search"
    description = (
        "Search the web for information using DuckDuckGo. "
        "Use this when you need up-to-date information, documentation, or facts "
        "that are not available in the working directory. "
        "Returns a list of results with titles, URLs, and snippets."
    )
    parameters = {
        "type": "object",
        "properties": {
            "query": {
                "type": "string",
                "description": "The search query to look up",
            },
            "max_results": {
                "type": "integer",
                "description": "Maximum number of results to return (default: 5, max: 10)",
            },
        },
        "required": ["query"],
    }
    requires_approval = False

    async def execute(self, arguments: dict, context: ToolContext) -> ToolResult:
        query = arguments.get("query", "").strip()
        max_results = min(int(arguments.get("max_results", 5)), 10)

        if not query:
            return ToolResult(output="Error: query is required", is_error=True)

        logger.info(f"Web search: {query!r} (max={max_results})")

        try:
            with DDGS() as ddgs:
                results = list(ddgs.text(query, max_results=max_results))

            if not results:
                return ToolResult(output=f"No results found for: {query}")

            lines = [f"Search results for: {query!r}\n"]
            for i, r in enumerate(results, 1):
                lines.append(f"{i}. **{r.get('title', 'No title')}**")
                lines.append(f"   URL: {r.get('href', '')}")
                lines.append(f"   {r.get('body', '')}\n")

            return ToolResult(output="\n".join(lines))

        except Exception as e:
            logger.exception("Web search failed")
            return ToolResult(output=f"Search failed: {e}", is_error=True)
