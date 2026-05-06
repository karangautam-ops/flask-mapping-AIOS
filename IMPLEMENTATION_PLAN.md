# AIOS Bridge Agent - Implementation Plan

## Understanding

Based on the .claude requirements and exploration of AIOS/Cerebrum structure, here's what needs to be built:

### Architecture Overview
This is a **fully autonomous AI agent** that acts as an intelligent data bridge between two microservices. The agent uses:
- **AIOS Kernel**: Provides the LLM routing and tool execution infrastructure
- **Cerebrum SDK**: Provides agent abstractions (`cerebrum.llm.apis` for LLM calls, `cerebrum.tool.base.BaseTool` for custom tools)
- **Dynamic Schema Discovery**: Agent discovers schemas at runtime via API calls
- **Semantic Reasoning**: Agent uses LLM reasoning to map fields intelligently (e.g., `first_name` → `f_name`)

### Key Components

#### 1. **backend_source.py** (Flask on port 5001)
- **Purpose**: Source data system with different schema
- **Endpoint**: `GET /api/source_data`
- **Returns**: Mock user data with schema like:
  ```json
  [
    {
      "first_name": "John",
      "last_name": "Doe",
      "contact_number": "555-1234",
      "residential_address": "123 Main St"
    }
  ]
  ```

#### 2. **backend_destination.py** (Flask on port 5002)
- **Purpose**: Destination system with SQLite and different schema
- **SQLite Table**: `users` with columns: `f_name`, `l_name`, `phone`, `address`
- **Endpoints**:
  - `GET /api/schema` - Returns column names dynamically
  - `POST /api/save_data` - Accepts transformed data array
- **Schema Discovery**: Critical for agent to query target schema at runtime

#### 3. **aios_bridge_agent.py** (AIOS Agent)
- **Custom Tools** (using `BaseTool` from Cerebrum):
  1. `FetchSourceDataTool` - GET from port 5001
  2. `FetchDestinationSchemaTool` - GET /api/schema from port 5002
  3. `PushDestinationDataTool` - POST to port 5002

- **Agent Workflow**:
  1. Initialize AIOS connection (using `cerebrum.llm.apis`)
  2. Define custom tools inheriting from `BaseTool`
  3. Create agent with system prompt instructing:
     - Fetch source data using tool
     - Fetch destination schema using tool
     - Use LLM reasoning to map fields semantically
     - Transform data payload
     - Push using tool
  4. Execute: `llm_call_tool()` with tools and messages
  5. Extract telemetry: token counts, tool call sequence, timing

### Why This Is "Pure AI Agent" (Not Simple LLM Calls)

1. **No Hardcoded Mapping**: Agent discovers schemas dynamically via tools
2. **Autonomous Reasoning**: LLM decides the semantic mapping (first_name → f_name)
3. **Tool Orchestration**: Agent decides which tools to call and in what order
4. **AIOS Infrastructure**: Uses kernel for LLM routing, tool execution, and telemetry

### Expected Agent Behavior

```
Agent receives task: "Bridge data from source to destination"

Agent reasoning flow:
1. "I need to fetch source data" → calls fetch_source_data tool
2. "I need to know destination schema" → calls fetch_destination_schema tool
3. "I see source has 'first_name' and dest has 'f_name', these are semantically equivalent"
   "contact_number maps to phone, residential_address maps to address"
4. Transforms: [{"first_name": "John", ...}] → [{"f_name": "John", ...}]
5. "I'll push the transformed data" → calls push_destination_data tool
```

## Implementation Steps

### Phase 1: Flask Backends (Simple, No AI)
1. `backend_source.py` - Basic Flask app with mock data endpoint
2. `backend_destination.py` - Flask + SQLite with schema discovery endpoint

### Phase 2: Custom Tools (Cerebrum SDK)
1. Create 3 tool classes inheriting from `BaseTool`
2. Implement `run()` method with requests library
3. Implement `get_tool_call_format()` for OpenAI function calling spec

### Phase 3: AIOS Agent (Core Logic)
1. Initialize with `cerebrum.llm.apis.llm_call_tool()`
2. System prompt: NO hardcoded schemas, instruct dynamic discovery
3. Provide tools to agent
4. Execute and let agent orchestrate

### Phase 4: Telemetry
1. Extract from AIOS response metadata
2. Print: token usage (prompt vs completion), tool call trace with timing

## File Structure
```
/Users/karangautam/project bridge/
├── souce flask backend 1/
│   └── backend_source.py           # Flask port 5001
├── destination flask backend 2/
│   └── backend_destination.py      # Flask port 5002 + SQLite
│   └── users.db                    # SQLite database (created on first run)
└── aios_bridge_agent.py            # AIOS agent with 3 custom tools (main directory)
```

## Dependencies
- Flask (backends)
- requests (tools)
- cerebrum SDK (already in Cerebrum/)
- AIOS kernel (already in AIOS/)
- sqlite3 (built-in)

## Success Criteria
- Agent autonomously maps mismatched schemas
- Agent uses tools to fetch/push data
- No hardcoded field mappings in agent code
- Telemetry shows token usage and tool sequence
- Clean, professional code without unnecessary comments

---

**Ready to proceed?** Once approved, I'll generate all 3 files with complete implementation.
