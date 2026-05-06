# Running the AIOS Bridge Agent

## Quick Start

### 1. Start Source Backend (Terminal 1)
```bash
cd "/Users/karangautam/project bridge/souce flask backend 1"
python backend_source.py
```
Expected output: `Starting Source Backend on http://localhost:5001`

### 2. Start Destination Backend (Terminal 2)
```bash
cd "/Users/karangautam/project bridge/destination flask backend 2"
python backend_destination.py
```
Expected output: `Starting Destination Backend on http://localhost:5002`

### 3. Run AIOS Bridge Agent (Terminal 3)
Make sure AIOS kernel is running first (if needed), then:
```bash
cd "/Users/karangautam/project bridge"
python aios_bridge_agent.py
```

## What Happens

1. **Agent discovers source schema** - Calls `fetch_source_data` tool
   - Gets data: `first_name`, `last_name`, `contact_number`, `residential_address`

2. **Agent discovers destination schema** - Calls `fetch_destination_schema` tool
   - Gets schema: `f_name`, `l_name`, `phone`, `address`

3. **Agent reasons semantically** - LLM maps fields:
   - `first_name` → `f_name`
   - `last_name` → `l_name`
   - `contact_number` → `phone`
   - `residential_address` → `address`

4. **Agent transforms data** - Creates new JSON with mapped fields

5. **Agent pushes data** - Calls `push_destination_data` tool

## Verify Results

After agent runs, check the destination database:
```bash
curl http://localhost:5002/api/users
```

You should see 5 users inserted with the transformed schema.

## Telemetry Output

The agent will display:
- **Token Usage**: Prompt tokens, completion tokens, total
- **Tool Execution Trace**: Sequence of tool calls with arguments
- **Timing Information**: Duration of each step

## First Run vs Subsequent Runs

**First Run:**
- Higher token usage (agent learns the schemas)
- Multiple tool calls to discover and reason

**Subsequent Runs:**
- Similar token usage (schemas must be re-discovered each time)
- Agent doesn't store state between runs
- Token count remains consistent as task complexity is the same

## Architecture Notes

- **Pure AI Agent**: No hardcoded field mappings
- **AIOS Kernel**: Handles LLM routing and tool execution
- **Cerebrum SDK**: Provides `BaseTool` class and `llm_call_tool` API
- **Dynamic Discovery**: Agent queries schemas at runtime
- **Semantic Mapping**: LLM reasoning determines field relationships
