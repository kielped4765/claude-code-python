import argparse
import os
import sys
import subprocess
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
    
def write_file(file_path, content):
     try:
        os.makedirs(os.path.dirname(file_path), exist_ok=True)
        with open(file_path, "w") as f:
             f.write(content)
        return f"Successfully wrote to {file_path}"
     except Exception as e:
          return f"Error writing file: {e}"
     
def Bash_tool(command: str) -> str:
     """Execute a shell command
     :param command: The command to execute
     """
     result = subprocess.run(command, shell=True, capture_output=True, text=True)
     if result.stderr:
          return result.stderr
     return result.stdout

def main():
    p = argparse.ArgumentParser()
    p.add_argument("-p", required=True)
    args = p.parse_args()

    if not API_KEY:
        raise RuntimeError("OPENROUTER_API_KEY is not set")

    client = OpenAI(api_key=API_KEY, base_url=BASE_URL)

    messages=[{"role": "user", "content": args.p}]

    while True:
        chat = client.chat.completions.create(
            model="anthropic/claude-haiku-4.5",
            messages=messages,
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
                    },
                },
                {
                    "type": "function",
                    "function": {
                        "name": "Write",
                        "description": "Write content to a file",
                        "parameters": {
                            "type": "object",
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
                            "required": ["file_path", "content"],
                        },
                    },
                },
                {
                     "type": "function",
                     "function": {
                          "name": "Bash_tool",
                          "description": "Execute a shell command",
                          "parameters": {
                               "type": "object",
                               "required": ["command"],
                               "properties": {
                                    "command": {
                                        "type": "string",
                                        "descrpition": "The command to execute"
                                    }
                               }
                          }
                     }
                }
            ],
            tool_choice="auto",
        )

        
        if not chat.choices or len(chat.choices) == 0:
                raise RuntimeError("no choices in response")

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

        if chat.choices[0].message.tool_calls:
            for tc in chat.choices[0].message.tool_calls or []:
                args = json.loads(tc.function.arguments)
                if tc.function.name == "Read":
                    result = read_file(args["file_path"])
                    messages.append(
                         {"role": "tool", "tool_call_id": tc.id, "content": result}
                    )
                elif tc.function.name == "Write":
                     result = write_file(args["file_path"], args["content"])
                     messages.append(
                          {"role": "tool", "tool_call_id": tc.id, "content": result}
                     )
                
                elif tc.function.name == "Bash_tool":
                     result = Bash_tool(args["command"])
                     messages.append(
                          {"role": "tool", "tool_call_id": tc.id, "name": tc.function.name, "content": result} 
                     )
                     
        if not message_dict.get("tool_calls"):
                print(response_message.content)
                break

if __name__ == "__main__":
    main()

