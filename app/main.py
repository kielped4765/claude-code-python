import argparse
import os
import sys
import json 

from openai import OpenAI

API_KEY = os.getenv("OPENROUTER_API_KEY")
BASE_URL = os.getenv("OPENROUTER_BASE_URL", default="https://openrouter.ai/api/v1")

def read_file(path):
    try:
        with open(path, "r") as f:
            return f.read()
    except Exception as e:
        return f"Error reading file: {e}"
    

def main():
    p = argparse.ArgumentParser()
    p.add_argument("-p", required=True)
    args = p.parse_args()

    if not API_KEY:
        raise RuntimeError("OPENROUTER_API_KEY is not set")

    client = OpenAI(api_key=API_KEY, base_url=BASE_URL)

    chat = client.chat.completions.create(
        model="anthropic/claude-haiku-4.5",
        messages=[{"role": "user", "content": args.p}],
        tools=[
            {
                "type": "function",
                "function": {
                    "name": "read_file",
                    "description": "Read the contents of a file from the local filesystem",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "path": {
                                "type": "string",
                                "description": "The path to the file to read, relative to the current working directory.",
                            }
                        },
                        "required": ["path"],
                    },
                }
            }
        ],
        tool_choice="auto", 
    )

    tools: List[ChatCompletionToolUnionParam] = [read_tool]

    if not chat.choices or len(chat.choices) == 0:
        raise RuntimeError("No choices in response")
    
    if chat.choices[0].message.content:
        print(chat.choices[0].message.content)

    for tc in chat.choices[0].message.tool_calls or []:
        args = json.loads(tc.function.arguments)
        if tc.function.name == "read_file":
            with open(args["path"], "r") as f:
                print(f.read())


if __name__ == "__main__":
    main()

