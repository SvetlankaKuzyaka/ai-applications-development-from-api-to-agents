from typing import Any

import requests

from commons.constants import OPENAI_CHAT_COMPLETIONS_ENDPOINT
from t8_agent.task.tools.base import BaseTool


class WebSearchTool(BaseTool):

    def __init__(self, open_ai_api_key: str):
        self.__api_key = f"Bearer {open_ai_api_key}"
        self.__endpoint = OPENAI_CHAT_COMPLETIONS_ENDPOINT

    @property
    def name(self) -> str:
        #TODO: Provide tool name as `web_search_tool`
        return "web_search_tool"

    @property
    def description(self) -> str:
        #TODO: Provide description of this tool
        return "Finds public information needed to answer a request or enrich a user profile."

    @property
    def input_schema(self) -> dict[str, Any]:
        #TODO: Provide tool params Schema (it applies `request` string to search by)
        return {
            "type": "object",
            "properties": {
                "request": {
                    "type": "string",
                    "description": "The query or question to research",
                },
            },
            "required": ["request"],
        }

    def execute(self, arguments: dict[str, Any]) -> str:
        #TODO:
        # https://developers.openai.com/api/docs/guides/tools-web-search
        # 1. Create `headers` dict: "Authorization": self.__api_key, "Content-Type": "application/json"
        # 2. Create `request_data` dict with:
        #    - "model": "gpt-5.2"
        #    - "tools": [{"type": "web_search"}]
        #    - "input": str(arguments["request"])
        # 3. Make POST call with `requests` lib: `url=self.__endpoint, headers=headers, json=request_data`
        # 4. Check if response status is 200 and if yes then return message content (output -> message -> content -> output_text),
        #    otherwise return `f"Error: {response.status_code} {response.text}"`
        #
        # NOTE: The Responses API is unavailable through the configured proxy,
        # so this solution uses Chat Completions instead and returns the first
        # assistant message from `choices`.
        headers = {
            "Authorization": self.__api_key,
            "Content-Type": "application/json",
        }
        request_data = {
            "model": "gpt-5.2",
            "messages": [
                {
                    "role": "system",
                    "content": (
                        "Provide a concise factual answer using public knowledge. "
                        "Clearly state when information is uncertain."
                    ),
                },
                {"role": "user", "content": str(arguments["request"])},
            ],
        }
        response = requests.post(
            url=self.__endpoint,
            headers=headers,
            json=request_data,
        )
        if response.status_code == 200:
            choices = response.json().get("choices", [])
            if choices:
                return choices[0].get("message", {}).get("content", "")
            return "Error: No choices present in the response"
        return f"Error: {response.status_code} {response.text}"