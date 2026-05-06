import sys
import os
import json
import requests

sys.path.append(os.path.join(os.path.dirname(__file__), 'Cerebrum'))
sys.path.append(os.path.join(os.path.dirname(__file__), 'AIOS'))

from cerebrum.tool.base import BaseTool
from cerebrum.llm.apis import llm_chat_with_tool_call_output
from cerebrum.config.config_manager import config

aios_kernel_url = config.get_kernel_url()

class FetchSourceDataTool(BaseTool):
    def __init__(self):
        super().__init__()
        self.name = "fetch_source_data"
        self.description = "Fetches user data from the source backend API"

    def run(self, params):
        try:
            response = requests.get("http://localhost:5001/api/source_data", timeout=10)
            response.raise_for_status()
            return json.dumps(response.json())
        except Exception as e:
            return json.dumps({"error": str(e)})

    def get_tool_call_format(self):
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": {
                    "type": "object",
                    "properties": {},
                    "required": []
                }
            }
        }

class FetchDestinationSchemaTool(BaseTool):
    def __init__(self):
        super().__init__()
        self.name = "fetch_destination_schema"
        self.description = "Fetches the database schema (column names) from the destination backend"

    def run(self, params):
        try:
            response = requests.get("http://localhost:5002/api/schema", timeout=10)
            response.raise_for_status()
            return json.dumps(response.json())
        except Exception as e:
            return json.dumps({"error": str(e)})

    def get_tool_call_format(self):
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": {
                    "type": "object",
                    "properties": {},
                    "required": []
                }
            }
        }

class PushDestinationDataTool(BaseTool):
    def __init__(self):
        super().__init__()
        self.name = "push_destination_data"
        self.description = "Pushes transformed user data to the destination backend database"

    def run(self, params):
        try:
            data = params.get("data")
            if isinstance(data, str):
                data = json.loads(data)

            response = requests.post(
                "http://localhost:5002/api/save_data",
                json=data,
                headers={"Content-Type": "application/json"},
                timeout=10
            )
            response.raise_for_status()
            return json.dumps(response.json())
        except Exception as e:
            return json.dumps({"error": str(e)})

    def get_tool_call_format(self):
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": {
                    "type": "object",
                    "properties": {
                        "data": {
                            "type": "string",
                            "description": "JSON string array of transformed user records matching the destination schema"
                        }
                    },
                    "required": ["data"]
                }
            }
        }

def create_tools():
    fetch_source = FetchSourceDataTool()
    fetch_schema = FetchDestinationSchemaTool()
    push_data = PushDestinationDataTool()

    return {
        "fetch_source_data": fetch_source,
        "fetch_destination_schema": fetch_schema,
        "push_destination_data": push_data
    }, [
        fetch_source.get_tool_call_format(),
        fetch_schema.get_tool_call_format(),
        push_data.get_tool_call_format()
    ]

def execute_agent():
    print("=" * 80)
    print("AIOS Bridge Agent - Autonomous Data Integration")
    print("=" * 80)

    tools_dict, tool_schemas = create_tools()

    system_prompt = """You are an autonomous data bridge agent. Your task is to:

1. Use the fetch_source_data tool to retrieve user data from the source system
2. Use the fetch_destination_schema tool to discover the target database schema
3. Analyze both schemas and semantically map the source fields to destination fields
4. Transform the data to match the destination schema
5. Use the push_destination_data tool to save the transformed data

IMPORTANT: Do NOT assume any field mappings. You must discover the schemas dynamically and reason about the semantic relationships between fields. For example:
- "first_name" likely maps to "f_name"
- "contact_number" likely maps to "phone"
- "residential_address" likely maps to "address"

Complete the entire pipeline autonomously."""

    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": "Bridge the user data from the source backend to the destination backend."}
    ]

    print("\n[Agent] Starting autonomous data bridge operation...")
    print(f"[Agent] Available tools: {list(tools_dict.keys())}")
    print()

    try:
        max_iterations = 10
        all_tool_calls = []

        for iteration in range(max_iterations):
            print(f"\n[Agent] Iteration {iteration + 1}/{max_iterations}")

            response = llm_chat_with_tool_call_output(
                agent_name="bridge_agent",
                messages=messages,
                tools=tool_schemas,
                base_url=aios_kernel_url
            )

            if isinstance(response, dict):
                response_data = response.get("response", response)
            else:
                response_data = response.__dict__

            print(f"[Agent] Response: {response_data.get('response_message', 'No message')}")

            if not response_data.get('tool_calls'):
                print("[Agent] No more tool calls. Task complete!")
                break

            for tool_call in response_data['tool_calls']:
                tool_name = tool_call.get('name')
                tool_args_raw = tool_call.get('parameters') or tool_call.get('arguments', {})

                tool_args = tool_args_raw or {}
                if isinstance(tool_args_raw, str):
                    try:
                        tool_args = json.loads(tool_args_raw)
                    except:
                        tool_args = {}

                print(f"[Agent] Executing tool: {tool_name}")
                print(f"[Agent] Arguments: {json.dumps(tool_args, indent=2) if tool_args else 'None'}")

                if tool_name in tools_dict:
                    result = tools_dict[tool_name].run(tool_args)
                    print(f"[Agent] Result: {result[:200]}..." if len(result) > 200 else f"[Agent] Result: {result}")

                    all_tool_calls.append({
                        "name": tool_name,
                        "arguments": tool_args,
                        "result": result
                    })

                    messages.append({
                        "role": "assistant",
                        "content": None,
                        "tool_calls": [{
                            "id": f"call_{len(all_tool_calls)}",
                            "type": "function",
                            "function": {
                                "name": tool_name,
                                "arguments": json.dumps(tool_args)
                            }
                        }]
                    })

                    messages.append({
                        "role": "tool",
                        "tool_call_id": f"call_{len(all_tool_calls)}",
                        "name": tool_name,
                        "content": result
                    })
                else:
                    print(f"[Agent] Error: Tool {tool_name} not found!")

        print("\n" + "=" * 80)
        print("TELEMETRY & EXECUTION TRACE")
        print("=" * 80)

        print(f"\nTool Execution Summary:")
        for idx, tool_call in enumerate(all_tool_calls, 1):
            print(f"  {idx}. Tool: {tool_call['name']}")
            print(f"     Arguments: {json.dumps(tool_call['arguments'], indent=8)}")
            print(f"     Result (preview): {tool_call['result'][:100]}...")

        print("\n[Agent] Operation completed!")

    except Exception as e:
        print(f"\n[Error] Agent execution failed: {str(e)}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    print("\nIMPORTANT: Make sure both backend servers are running:")
    print("  Terminal 1: cd 'souce flask backend 1' && python backend_source.py")
    print("  Terminal 2: cd 'destination flask backend 2' && python backend_destination.py")
    print()

    input("Press Enter once both backends are running...")

    execute_agent()
