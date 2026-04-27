import argparse
import os
import json
from openai import OpenAI
from app.tools.file_handler import read_file, Write, bashtool

API_KEY = os.getenv("OPENROUTER_API_KEY")
BASE_URL = os.getenv("OPENROUTER_BASE_URL", default="https://openrouter.ai/api/v1")

TOOLS = [read_file, Write, bashtool]
tools_schema = [t.schema for t in TOOLS]
tool_map = {t.name: t for t in TOOLS}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("-p", required=True)
    args = p.parse_args()

    if not API_KEY:
        raise RuntimeError("OPENROUTER_API_KEY is not set")

    client = OpenAI(api_key=API_KEY, base_url=BASE_URL)
    messages = [{"role": "user", "content": args.p}]

    while True:
        chat = client.chat.completions.create(
            model="anthropic/claude-haiku-4.5",
            messages=messages,
            tools=tools_schema,
        )

        if not chat.choices:
            raise RuntimeError("no choices in response")

        response_message = chat.choices[0].message

        message_dict = {"role": response_message.role, "content": response_message.content}
        if hasattr(response_message, "tool_calls") and response_message.tool_calls:
            message_dict["tool_calls"] = [
                {
                    "id": tc.id,
                    "type": tc.type,
                    "function": {"name": tc.function.name, "arguments": tc.function.arguments},
                }
                for tc in response_message.tool_calls
            ]
        messages.append(message_dict)

        if not message_dict.get("tool_calls"):
            print(response_message.content)
            break

        for tc in response_message.tool_calls:
            args_dict = json.loads(tc.function.arguments)
            result = tool_map[tc.function.name](**args_dict)
            messages.append({"role": "tool", "tool_call_id": tc.id, "content": result})


if __name__ == "__main__":
    main()