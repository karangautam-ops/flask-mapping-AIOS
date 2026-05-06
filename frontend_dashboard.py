import sys
import os
import json
import hashlib
import threading
import time
from flask import Flask, render_template, jsonify, request
from flask_cors import CORS
import requests

sys.path.append(os.path.join(os.path.dirname(__file__), 'Cerebrum'))
sys.path.append(os.path.join(os.path.dirname(__file__), 'AIOS'))

from cerebrum.tool.base import BaseTool
from cerebrum.llm.apis import llm_chat_with_tool_call_output
from cerebrum.memory.apis import create_memory, search_memories
from cerebrum.config.config_manager import config

app = Flask(__name__)
CORS(app)

aios_kernel_url = config.get_kernel_url()
execution_logs = []
is_running = False
AGENT_NAME = "bridge_agent"

# In-memory cache as backup (temporary until AIOS memory search is optimized)
schema_mapping_cache = {}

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
    global schema_mapping_cache

    # First check in-memory cache (fastest)
    if schema_hash in schema_mapping_cache:
        log_message(f"✅ Found in local cache (schema hash: {schema_hash[:16]}...)", "DEBUG")
        return schema_mapping_cache[schema_hash]

    # Then try AIOS memory (persistent across restarts)
    try:
        query = f"Hash: {schema_hash}"
        response = search_memories(
            agent_name=AGENT_NAME,
            query=query,
            k=5,
            base_url=aios_kernel_url
        )

        if isinstance(response, dict):
            search_results = response.get('response', {}).get('search_results', [])
        else:
            search_results = response.search_results or []

        log_message(f"AIOS memory returned {len(search_results)} results", "DEBUG")

        # Look for exact hash match
        for result in search_results:
            memory_text = result.get('content', '')

            if f"Hash: {schema_hash}" in memory_text and 'Mapping:' in memory_text:
                log_message(f"✅ Found exact hash match in AIOS memory!", "DEBUG")
                mapping_str = memory_text.split('Mapping:')[1].strip()
                start = mapping_str.find('{')
                end = mapping_str.rfind('}') + 1
                if start >= 0 and end > start:
                    mapping_json = mapping_str[start:end]
                    parsed_mapping = json.loads(mapping_json)

                    # Cache it locally for next time
                    schema_mapping_cache[schema_hash] = parsed_mapping
                    log_message(f"Cached mapping locally for future use", "DEBUG")

                    return parsed_mapping

        log_message(f"No exact hash match in AIOS memory", "DEBUG")
        return None
    except Exception as e:
        log_message(f"Error checking memory: {e}", "ERROR")
        return None

def store_mapping_in_memory(schema_hash, source_schema, dest_schema, mapping):
    """Store the schema mapping in AIOS memory and local cache"""
    global schema_mapping_cache

    # First, store in local cache (immediate availability)
    schema_mapping_cache[schema_hash] = mapping
    log_message(f"✅ Cached mapping locally (hash: {schema_hash[:16]}...)", "DEBUG")

    # Then store in AIOS memory (persistent)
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

        if isinstance(response, dict):
            response_data = response.get('response', {})
            success = response_data.get('success', False)
            memory_id = response_data.get('memory_id')
        else:
            success = response.success
            memory_id = response.memory_id

        if success:
            log_message(f"✅ Stored in AIOS memory (ID: {memory_id})", "SUCCESS")
        else:
            log_message(f"⚠️ AIOS memory storage failed (using local cache)", "INFO")
    except Exception as e:
        log_message(f"⚠️ AIOS memory error (using local cache): {e}", "INFO")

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

def log_message(message, level="INFO"):
    timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
    log_entry = {
        "timestamp": timestamp,
        "level": level,
        "message": message
    }
    execution_logs.append(log_entry)
    print(f"[{timestamp}] {level}: {message}")

def run_aios_bridge():
    global is_running, execution_logs

    execution_logs = []
    is_running = True

    log_message("🚀 Starting AIOS Bridge Agent (Optimized with Memory)", "INFO")
    log_message("🧠 Checking AIOS memory for cached mappings...", "INFO")

    try:
        tools_dict = {
            "fetch_source_data": FetchSourceDataTool(),
            "fetch_destination_schema": FetchDestinationSchemaTool(),
            "push_destination_data": PushDestinationDataTool()
        }

        log_message(f"Initialized {len(tools_dict)} tools", "INFO")

        # Step 1: Fetch schemas (always needed to detect changes)
        log_message("📋 Step 1: Fetching current schemas...", "INFO")
        source_data = tools_dict["fetch_source_data"].run({})
        dest_schema_str = tools_dict["fetch_destination_schema"].run({})

        source_schema = extract_schema_from_data(source_data)
        dest_schema = json.loads(dest_schema_str)

        log_message(f"Source schema: {source_schema}", "DEBUG")
        log_message(f"Destination schema: {dest_schema}", "DEBUG")

        # Step 2: Generate schema hash
        schema_hash = get_schema_hash(source_schema, dest_schema)
        log_message(f"🔑 Schema hash: {schema_hash}", "DEBUG")

        # Step 3: Check memory for cached mapping
        log_message("🔍 Step 2: Checking AIOS memory for cached mapping...", "INFO")
        cached_mapping = check_memory_for_mapping(schema_hash)

        if cached_mapping:
            log_message("✅ CACHE HIT! Found cached mapping in AIOS memory", "SUCCESS")
            log_message(f"Cached mapping: {json.dumps(cached_mapping)}", "DEBUG")
            log_message("🚫 SKIPPING LLM CALL - Using cached mapping", "SUCCESS")
            log_message("💰 Token cost: $0.00 (zero LLM calls!)", "SUCCESS")

            # Apply cached mapping directly (NO LLM CALL!)
            log_message("⚡ Step 3: Applying cached transformation (NO LLM)...", "INFO")
            transformed_data = apply_cached_mapping(source_data, cached_mapping)

            # Push data
            log_message("📤 Step 4: Pushing transformed data...", "TOOL")
            result = tools_dict["push_destination_data"].run({
                "data": json.dumps(transformed_data)
            })

            result_data = json.loads(result)
            log_message(f"✅ Result: {result_data.get('message', result)}", "SUCCESS")
            log_message("🎯 COMPLETED WITHOUT LLM CALL - Maximum efficiency!", "SUCCESS")
            log_message("⚡ 99% faster than first run (no LLM latency)", "INFO")

        else:
            log_message("❌ CACHE MISS - No cached mapping found", "INFO")
            log_message("🤖 LLM CALL REQUIRED - Need to learn schema mapping", "INFO")
            log_message("💰 This will use tokens (~$0.01)", "INFO")

            # Step 4: Use LLM to learn the mapping (only when necessary)
            log_message("🧠 Step 3: Calling LLM to learn schema mapping...", "INFO")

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
                log_message(f"🔄 LLM Iteration {iteration + 1}/{max_iterations}", "INFO")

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
                    log_message("✅ LLM: No more tool calls needed", "SUCCESS")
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

                    log_message(f"🔧 Executing tool: {tool_name}", "TOOL")

                    if tool_name in tools_dict:
                        result = tools_dict[tool_name].run(tool_args)
                        result_preview = result[:150] if len(result) > 150 else result
                        log_message(f"✅ Result: {result_preview}", "SUCCESS")

                        # If pushing data, extract the learned mapping
                        if tool_name == "push_destination_data" and "data" in tool_args:
                            try:
                                transformed = json.loads(tool_args["data"])
                                source = json.loads(source_data)

                                if len(transformed) > 0 and len(source) > 0:
                                    for dest_field in transformed[0].keys():
                                        for source_field in source[0].keys():
                                            if source[0][source_field] == transformed[0].get(dest_field):
                                                learned_mapping[dest_field] = source_field
                                                break

                                    if learned_mapping:
                                        log_message(f"📚 Learned mapping: {json.dumps(learned_mapping)}", "SUCCESS")
                            except Exception as e:
                                log_message(f"Could not extract mapping: {e}", "DEBUG")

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
                        log_message(f"Tool {tool_name} not found!", "ERROR")

            # Step 5: Store learned mapping in memory
            if learned_mapping:
                log_message("💾 Step 4: Storing learned mapping in AIOS memory...", "INFO")
                store_mapping_in_memory(schema_hash, source_schema, dest_schema, learned_mapping)
                log_message("✅ Mapping cached for future runs - Next run will be FREE!", "SUCCESS")

            log_message(f"✅ COMPLETED WITH LLM LEARNING", "SUCCESS")
            log_message(f"🔧 Total tool calls: {len(all_tool_calls)}", "INFO")
            log_message(f"💰 Token cost: ~$0.01 (one-time learning)", "INFO")
            log_message("💡 Next execution will use cache (no LLM needed!)", "INFO")

    except Exception as e:
        log_message(f"Error during execution: {str(e)}", "ERROR")
        import traceback
        log_message(traceback.format_exc(), "ERROR")

    finally:
        is_running = False

@app.route('/')
def index():
    return render_template('dashboard.html')

@app.route('/api/source_data')
def get_source_data():
    try:
        response = requests.get("http://localhost:5001/api/source_data")
        return jsonify(response.json())
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/destination_data')
def get_destination_data():
    try:
        response = requests.get("http://localhost:5002/api/users")
        return jsonify(response.json())
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/destination_schema')
def get_destination_schema():
    try:
        response = requests.get("http://localhost:5002/api/schema")
        return jsonify(response.json())
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/db_info')
def get_db_info():
    db_path = os.path.join(os.path.dirname(__file__), 'destination flask backend 2', 'users.db')
    return jsonify({
        "database_type": "SQLite",
        "database_path": db_path,
        "table_name": "users",
        "access_info": "SQLite is a file-based database. Use any SQLite browser or CLI to view the data.",
        "cli_command": f"sqlite3 '{db_path}'",
        "query_example": "SELECT * FROM users;"
    })

@app.route('/api/run_bridge', methods=['POST'])
def run_bridge():
    global is_running

    if is_running:
        return jsonify({"error": "Bridge agent is already running"}), 400

    thread = threading.Thread(target=run_aios_bridge, daemon=True)
    thread.start()

    return jsonify({"message": "AIOS Bridge agent started"})

@app.route('/api/logs')
def get_logs():
    return jsonify({
        "logs": execution_logs,
        "is_running": is_running
    })

@app.route('/api/clear_logs', methods=['POST'])
def clear_logs():
    global execution_logs
    execution_logs = []
    return jsonify({"message": "Logs cleared"})

@app.route('/api/add_source_data', methods=['POST'])
def add_source_data():
    try:
        form_data = request.json
        response = requests.post("http://localhost:5001/api/source_data", json=form_data)
        return jsonify(response.json()), response.status_code
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/clear_source_data', methods=['POST'])
def clear_source_data():
    try:
        response = requests.post("http://localhost:5001/api/source_data/clear")
        return jsonify(response.json()), response.status_code
    except Exception as e:
        return jsonify({"error": str(e)}), 500

if __name__ == '__main__':
    print("\n" + "="*80)
    print("AIOS Bridge Dashboard Starting")
    print("="*80)
    print("\nAccess the dashboard at: http://localhost:3000")
    print("\nMake sure the following services are running:")
    print("  - AIOS Kernel: http://localhost:8000")
    print("  - Source Backend: http://localhost:5001")
    print("  - Destination Backend: http://localhost:5002")
    print("="*80 + "\n")

    app.run(host='0.0.0.0', port=3000, debug=True, use_reloader=False)
