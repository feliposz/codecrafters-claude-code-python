import argparse
import os
import sys
import json
import subprocess
from openai import OpenAI

API_KEY = os.getenv("OPENROUTER_API_KEY")
API_MODEL = os.getenv("OPENROUTER_API_MODEL", default="anthropic/claude-haiku-4.5")
BASE_URL = os.getenv("OPENROUTER_BASE_URL", default="https://openrouter.ai/api/v1")
MAX_LOOP = 100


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
                            "description": "The path to the file to read",
                        }
                    },
                    "required": ["file_path"],
                },
            },
        },
        {
            "type": "function",
            "function": {
                "name": "Write",
                "description": "Write content to a file",
                "parameters": {
                    "type": "object",
                    "required": ["file_path", "content"],
                    "properties": {
                        "file_path": {
                            "type": "string",
                            "description": "The path of the file to write to",
                        },
                        "content": {
                            "type": "string",
                            "description": "The content to write to the file",
                        },
                    },
                },
            },
        },
        {
            "type": "function",
            "function": {
                "name": "Bash",
                "description": "Execute a shell command",
                "parameters": {
                    "type": "object",
                    "required": ["command"],
                    "properties": {
                        "command": {
                            "type": "string",
                            "description": "The command to execute",
                        }
                    },
                },
            },
        },
    ]

    messages = [{"role": "user", "content": args.p}]

    for i in range(MAX_LOOP):
        print("[DBG] Loop #", i, file=sys.stderr)
        #print("[DBG] messages:", messages, file=sys.stderr)
        chat = client.chat.completions.create(
            model=API_MODEL,
            messages=messages,
            tools=tools,
        )

        if not chat.choices or len(chat.choices) == 0:
            raise RuntimeError("no choices in response")

        message = chat.choices[0].message

        messages.append(message)

        if message.tool_calls:
            for tc in message.tool_calls:
                if tc.type != "function":
                    raise RuntimeError("only 'function' tools implemented")
                tool = tc.function.name
                args = json.loads(tc.function.arguments)
                if tool == "Read":
                    result = tool_read(args["file_path"])
                    messages.append(
                        {"role": "tool", "tool_call_id": tc.id, "content": result}
                    )
                elif tool == "Write":
                    result = tool_write(args["file_path"], args["content"])
                    messages.append(
                        {"role": "tool", "tool_call_id": tc.id, "content": result}
                    )
                elif tool == "Bash":
                    result = tool_bash(args["command"])
                    messages.append(
                        {"role": "tool", "tool_call_id": tc.id, "content": result}
                    )
                else:
                    raise RuntimeError("tool '{}' not implemented".format(tool))
        else:
            print(chat.choices[0].message.content)
            exit()
    raise RuntimeError("max loops reached!")


def tool_read(file_path):
    print("[DBG] tool_read('{}')".format(file_path), file=sys.stderr)
    with open(file_path, "r") as f:
        return f.read()


def tool_write(file_path, content):
    print("[DBG] tool_write('{}', '{}')".format(file_path, content), file=sys.stderr)
    with open(file_path, "w") as f:
        f.write(content)
        return content

def tool_bash(command):
    print("[DBG] tool_bash('{}')".format(command), file=sys.stderr)
    completed_process = subprocess.run(
        ["bash", "-c", command],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )
    return completed_process.stdout

if __name__ == "__main__":
    main()
