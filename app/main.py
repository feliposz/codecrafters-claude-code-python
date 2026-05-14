import argparse
import os
import sys
import json
from openai import OpenAI

API_KEY = os.getenv("OPENROUTER_API_KEY")
API_MODEL = os.getenv("OPENROUTER_API_MODEL", default="anthropic/claude-haiku-4.5")
BASE_URL = os.getenv("OPENROUTER_BASE_URL", default="https://openrouter.ai/api/v1")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("-p", required=True)
    args = p.parse_args()

    if not API_KEY:
        raise RuntimeError("OPENROUTER_API_KEY is not set")

    client = OpenAI(api_key=API_KEY, base_url=BASE_URL)

    tools = [
        {
            "type": "function",
            "function": {
                "name": "Read",
                "description": "Read and return the contents of a file",
                "parameters": {
                "type": "object",
                "properties": {
                    "file_path": {
                    "type": "string",
                    "description": "The path to the file to read"
                    }
                },
                "required": ["file_path"]
                }
            }
        }
    ]

    chat = client.chat.completions.create(
        model=API_MODEL,
        messages=[{"role": "user", "content": args.p}],
        tools=tools,
    )

    if not chat.choices or len(chat.choices) == 0:
        raise RuntimeError("no choices in response")

    message = chat.choices[0].message

    if message.tool_calls:
        for tc in message.tool_calls:
            if tc.type != "function":
                raise RuntimeError("only 'function' tools implemented")
            tool = tc.function.name
            args = json.loads(tc.function.arguments)
            if tool == "Read":
                tool_read(args["file_path"])
            else:
                raise RuntimeError("tool '{}' not implemented".format(tool))
    else:
        print(chat.choices[0].message.content)

def tool_read(file_path):
    with open(file_path, "r") as f:
        print(f.read())

if __name__ == "__main__":
    main()
