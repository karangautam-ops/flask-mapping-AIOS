import sys
import os
import json
import hashlib
import requests

sys.path.append(os.path.join(os.path.dirname(__file__), 'Cerebrum'))
sys.path.append(os.path.join(os.path.dirname(__file__), 'AIOS'))

from cerebrum.tool.base import BaseTool
from cerebrum.llm.apis import llm_chat_with_tool_call_output
from cerebrum.memory.apis import create_memory, search_memories
from cerebrum.config.config_manager import config

aios_kernel_url = config.get_kernel_url()
AGENT_NAME = "bridge_agent"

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

def get_schema_hash(source_schema, dest_schema):
    """Generate unique hash for schema pair"""
    combined = json.dumps({"source": sorted(source_schema), "dest": sorted(dest_schema)}, sort_keys=True)
    return hashlib.md5(combined.encode()).hexdigest()

def extract_schema_from_data(data):
    """Extract field names from sample data"""
    if isinstance(data, str):
        data = json.loads(data)
    if isinstance(data, list) and len(data) > 0:
        return list(data[0].keys())
    return []

def check_memory_for_mapping(schema_hash):
    """Check if we have a cached mapping for these schemas"""
    try:
        query = f"schema mapping hash {schema_hash}"
        response = search_memories(
            agent_name=AGENT_NAME,
            query=query,
            k=1,
            base_url=aios_kernel_url
        )

        # Handle both dict and object response
        if isinstance(response, dict):
            search_results = response.get('response', {}).get('search_results', [])
        else:
            search_results = response.search_results or []

        if search_results and len(search_results) > 0:
            # Parse the first relevant memory
            memory_text = search_results[0].get('content', '')
            if 'Mapping:' in memory_text:
                # Extract JSON mapping from memory
                mapping_str = memory_text.split('Mapping:')[1].strip()
                # Find the JSON part
                start = mapping_str.find('{')
                end = mapping_str.rfind('}') + 1
                if start >= 0 and end > start:
                    mapping_json = mapping_str[start:end]
                    return json.loads(mapping_json)
        return None
    except Exception as e:
        print(f"[Memory] Error checking memory: {e}")
        return None

def store_mapping_in_memory(schema_hash, source_schema, dest_schema, mapping):
    """Store the schema mapping in AIOS memory for future reuse"""
    try:
        memory_content = f"""Schema mapping learned:
Source schema: {json.dumps(source_schema)}
Destination schema: {json.dumps(dest_schema)}
Hash: {schema_hash}
Mapping: {json.dumps(mapping)}"""

        metadata = {
            "type": "schema_mapping",
            "schema_hash": schema_hash,
            "source_fields": ",".join(source_schema),
            "dest_fields": ",".join(dest_schema)
        }

        response = create_memory(
            agent_name=AGENT_NAME,
            content=memory_content,
            metadata=metadata,
            base_url=aios_kernel_url
        )

        # Handle both dict and object response
        if isinstance(response, dict):
            response_data = response.get('response', {})
            success = response_data.get('success', False)
            memory_id = response_data.get('memory_id')
            error = response_data.get('error')
        else:
            success = response.success
            memory_id = response.memory_id
            error = response.error

        if success:
            print(f"[Memory] ✅ Stored mapping in AIOS memory (hash: {schema_hash})")
            print(f"[Memory] Memory ID: {memory_id}")
        else:
            print(f"[Memory] ⚠️ Failed to store: {error}")
    except Exception as e:
        print(f"[Memory] ⚠️ Could not store in memory: {e}")

def apply_cached_mapping(source_data, mapping):
    """Apply cached mapping to transform data without LLM call"""
    if isinstance(source_data, str):
        source_data = json.loads(source_data)

    transformed = []
    for record in source_data:
        new_record = {}
        for dest_field, source_field in mapping.items():
            if source_field in record:
                new_record[dest_field] = record[source_field]
        transformed.append(new_record)

    return transformed

def execute_agent():
    print("=" * 80)
    print("AIOS Bridge Agent - Optimized with Memory")
    print("=" * 80)

    tools_dict = {
        "fetch_source_data": FetchSourceDataTool(),
        "fetch_destination_schema": FetchDestinationSchemaTool(),
        "push_destination_data": PushDestinationDataTool()
    }

    print("\n[Agent] Starting intelligent data bridge operation...")
    print("[Agent] Checking AIOS memory for cached mappings...")

    try:
        # Step 1: Fetch schemas (always needed to check for changes)
        print("\n[Step 1] Fetching current schemas...")
        source_data = tools_dict["fetch_source_data"].run({})
        dest_schema_str = tools_dict["fetch_destination_schema"].run({})

        source_schema = extract_schema_from_data(source_data)
        dest_schema = json.loads(dest_schema_str)

        print(f"[Schema] Source: {source_schema}")
        print(f"[Schema] Destination: {dest_schema}")

        # Step 2: Generate schema hash
        schema_hash = get_schema_hash(source_schema, dest_schema)
        print(f"[Schema] Hash: {schema_hash}")

        # Step 3: Check memory for cached mapping
        print("\n[Step 2] Checking AIOS memory...")
        cached_mapping = check_memory_for_mapping(schema_hash)

        if cached_mapping:
            print(f"[Memory] ✅ Found cached mapping in AIOS memory!")
            print(f"[Memory] Mapping: {json.dumps(cached_mapping, indent=2)}")
            print(f"[Optimization] 🚀 SKIPPING LLM CALL - Using cached mapping!")

            # Apply cached mapping directly (NO LLM CALL!)
            print("\n[Step 3] Applying cached transformation...")
            transformed_data = apply_cached_mapping(source_data, cached_mapping)

            # Push data
            print("[Step 4] Pushing transformed data...")
            result = tools_dict["push_destination_data"].run({
                "data": json.dumps(transformed_data)
            })

            print(f"\n[Result] {result}")
            print("\n✅ COMPLETED WITHOUT LLM CALL - Maximum efficiency!")
            print("💰 Token cost: $0.00 (used cached mapping)")

        else:
            print(f"[Memory] ❌ No cached mapping found")
            print(f"[Decision] 🤖 LLM CALL REQUIRED - Need to learn mapping")

            # Step 4: Use LLM to learn the mapping (only when necessary)
            print("\n[Step 3] Calling LLM to learn schema mapping...")

            tool_schemas = [tool.get_tool_call_format() for tool in tools_dict.values()]

            system_prompt = """You are an autonomous data bridge agent. Your task is to:

1. Use the fetch_source_data tool to retrieve user data from the source system
2. Use the fetch_destination_schema tool to discover the target database schema
3. Analyze both schemas and semantically map the source fields to destination fields
4. Transform the data to match the destination schema
5. Use the push_destination_data tool to save the transformed data

IMPORTANT: Do NOT assume any field mappings. You must discover the schemas dynamically and reason about the semantic relationships between fields.

Complete the entire pipeline autonomously."""

            messages = [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": "Bridge the user data from the source backend to the destination backend."}
            ]

            max_iterations = 10
            all_tool_calls = []
            learned_mapping = {}

            for iteration in range(max_iterations):
                print(f"\n[LLM] Iteration {iteration + 1}/{max_iterations}")

                response = llm_chat_with_tool_call_output(
                    agent_name=AGENT_NAME,
                    messages=messages,
                    tools=tool_schemas,
                    base_url=aios_kernel_url
                )

                if isinstance(response, dict):
                    response_data = response.get("response", response)
                else:
                    response_data = response.__dict__

                if not response_data.get('tool_calls'):
                    print("[LLM] No more tool calls. Task complete!")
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

                    print(f"[Tool] Executing: {tool_name}")

                    if tool_name in tools_dict:
                        result = tools_dict[tool_name].run(tool_args)

                        # If pushing data, extract the learned mapping
                        if tool_name == "push_destination_data" and "data" in tool_args:
                            try:
                                transformed = json.loads(tool_args["data"])
                                source = json.loads(source_data)

                                # Learn the mapping by comparing source and transformed
                                if len(transformed) > 0 and len(source) > 0:
                                    for dest_field in transformed[0].keys():
                                        for source_field in source[0].keys():
                                            if source[0][source_field] == transformed[0].get(dest_field):
                                                learned_mapping[dest_field] = source_field
                                                break

                                    print(f"[Learning] Extracted mapping: {json.dumps(learned_mapping, indent=2)}")
                            except Exception as e:
                                print(f"[Learning] Could not extract mapping: {e}")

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

            # Step 5: Store learned mapping in memory
            if learned_mapping:
                print("\n[Step 4] Storing learned mapping in AIOS memory...")
                store_mapping_in_memory(schema_hash, source_schema, dest_schema, learned_mapping)
                print("💾 Next run will use cached mapping - NO LLM call needed!")

            print(f"\n✅ COMPLETED WITH LLM LEARNING")
            print(f"🔧 Total tool calls: {len(all_tool_calls)}")
            print("💡 Mapping cached for future runs")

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
