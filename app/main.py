import argparse
import os
from pyexpat.errors import messages
import sys
import json 

from openai import OpenAI

API_KEY = os.getenv("OPENROUTER_API_KEY")
BASE_URL = os.getenv("OPENROUTER_BASE_URL", default="https://openrouter.ai/api/v1")

def read_file(file_path):
    try:
        with open(file_path, "r") as f:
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

    while True:
        chat = client.chat.completions.create(
            model="anthropic/claude-haiku-4.5",
            messages=[{"role": "user", "content": args.p}],
            tools=[
                {
                    "type": "function",
                    "function": {
                        "name": "Read",
                        "description": "Read the contents of a file from the local filesystem",
                        "parameters": {
                            "type": "object",
                            "properties": {
                                "file_path": {
                                    "type": "string",
                                    "description": "The path to the file to read, relative to the current working directory.",
                                }
                            },
                            "required": ["file_path"],
                        },
                    }
                }
            ],
            tool_choice="auto", 
        )

        if not chat.choices or len(chat.choices) == 0:
                raise RuntimeError("no choices in response")

        response = chat.choices[0].message
        response_message = chat.choices[0].message

        message_dict = {
                "role": response_message.role,
                "content": response_message.content,
            }
        if hasattr(response_message, "tool_calls") and response_message.tool_calls:
                message_dict["tool_calls"] = [
                    {
                        "id": tc.id,
                        "type": tc.type,
                        "function": {
                            "name": tc.function.name,
                            "arguments": tc.function.arguments,
                        },
                    }
                    for tc in response_message.tool_calls
                ]
        messages.append(message_dict)
        if not message_dict.get("tool_calls"):
                print(response.content)
                break
    
    if chat.choices[0].message.tool_calls:
        for tc in chat.choices[0].message.tool_calls or []:
            args = json.loads(tc.function.arguments)
            if tc.function.name == "Read":
                with open(args["file_path"], "r") as f:
                    print(f.read())

    else:
        if chat.choices[0].message.content:
            print(chat.choices[0].message.content)


if __name__ == "__main__":
    main()

