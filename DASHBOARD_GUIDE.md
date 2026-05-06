# AIOS Bridge Agent - Complete Dashboard Guide

## 🎉 Your AIOS System is Now Live!

### Access the Dashboard

**Open in your browser:**
```
http://localhost:3000
```

---

## 📊 Dashboard Features

### 1. **Control Panel**
- **Run AIOS Bridge Button**: Click to trigger the autonomous data transformation
- **Clear Logs Button**: Reset the execution logs

### 2. **Schema Comparison**
- **Left Panel**: Source backend schema (first_name, last_name, contact_number, residential_address)
- **Right Panel**: Destination backend schema (f_name, l_name, phone, address)
- Visual representation of field differences

### 3. **Data Tables**
- **Source Data (Port 5001)**: Live view of data from the source backend
- **Destination Data (Port 5002)**: Live view of transformed data in destination database
- Auto-refreshes every 5 seconds

### 4. **Real-Time AIOS Logs**
- Live execution logs from the AIOS agent
- Color-coded by log level:
  - **Blue**: INFO messages
  - **Green**: SUCCESS messages
  - **Yellow**: TOOL execution logs
  - **Red**: ERROR messages
  - **Gray**: DEBUG messages
- Auto-scrolls to latest log

### 5. **Database Access Information**
- SQLite database path
- CLI commands to access the database
- Example queries

---

## 🗄️ Database Access Credentials

### Destination Database (SQLite)

**Database Path:**
```
/Users/karangautam/project bridge/destination flask backend 2/users.db
```

**Table Name:** `users`

**Schema:**
- `id` (INTEGER PRIMARY KEY AUTOINCREMENT)
- `f_name` (TEXT)
- `l_name` (TEXT)
- `phone` (TEXT)
- `address` (TEXT)

### Access via Command Line

**Open SQLite CLI:**
```bash
sqlite3 "/Users/karangautam/project bridge/destination flask backend 2/users.db"
```

**Query all users:**
```sql
SELECT * FROM users;
```

**Count records:**
```sql
SELECT COUNT(*) FROM users;
```

**Exit SQLite CLI:**
```sql
.quit
```

### Access via GUI Tools

You can use any of these SQLite browser applications:

1. **DB Browser for SQLite** (Free, Cross-platform)
   - Download: https://sqlitebrowser.org/
   - Open the database file directly

2. **DBeaver** (Free, Cross-platform)
   - Download: https://dbeaver.io/
   - Connect to SQLite and browse the file

3. **TablePlus** (Free tier available, macOS)
   - Download: https://tableplus.com/
   - Create SQLite connection

---

## 🚀 How to Use the Dashboard

### Step-by-Step Guide

1. **Open the Dashboard**
   ```
   http://localhost:3000
   ```

2. **Verify Services are Online**
   - Check the "AIOS: Online" badge in the top-right corner
   - Ensure source and destination data tables are loaded

3. **Review the Schemas**
   - Observe the schema differences in the "Schema Comparison" section
   - Note that field names are different (this is what AIOS will map)

4. **Click "Run AIOS Bridge"**
   - The button will show "Running..." with a spinner
   - Watch the logs in real-time as the agent:
     - Fetches source data
     - Discovers destination schema
     - Maps fields semantically (using AI reasoning)
     - Transforms the data
     - Pushes to destination database

5. **View Results**
   - The "Destination Data" table will automatically refresh
   - You'll see the transformed data with the new schema
   - Check the database using SQLite CLI or GUI tools

6. **Review Logs**
   - Scroll through the execution logs to see each step
   - Identify which tools were called and their results

---

## 🔄 Running Services

All services are currently running:

| Service | Port | Status | URL |
|---------|------|--------|-----|
| **Dashboard** | 3000 | ✅ Running | http://localhost:3000 |
| **AIOS Kernel** | 8000 | ✅ Running | http://localhost:8000 |
| **Source Backend** | 5001 | ✅ Running | http://localhost:5001 |
| **Destination Backend** | 5002 | ✅ Running | http://localhost:5002 |

### Check Service Status

```bash
# Check all ports
lsof -i :3000 -i :5001 -i :5002 -i :8000 | grep LISTEN

# Check specific service
curl http://localhost:3000  # Dashboard
curl http://localhost:8000/docs  # AIOS Kernel
curl http://localhost:5001/api/source_data  # Source Backend
curl http://localhost:5002/api/users  # Destination Backend
```

---

## 🛠️ API Endpoints

### Dashboard APIs (Port 3000)

- `GET /` - Dashboard UI
- `GET /api/source_data` - Fetch source backend data
- `GET /api/destination_data` - Fetch destination database records
- `GET /api/destination_schema` - Get destination table schema
- `GET /api/db_info` - Get database access information
- `POST /api/run_bridge` - Trigger AIOS bridge agent
- `GET /api/logs` - Get execution logs (with running status)
- `POST /api/clear_logs` - Clear execution logs

### Source Backend APIs (Port 5001)

- `GET /api/source_data` - Returns 5 mock users with source schema

### Destination Backend APIs (Port 5002)

- `GET /api/schema` - Returns destination table column names
- `GET /api/users` - Returns all users from database
- `POST /api/save_data` - Accepts JSON array and inserts into database

### AIOS Kernel APIs (Port 8000)

- `GET /docs` - Swagger API documentation
- `POST /core/llm/chat` - LLM chat endpoint
- `POST /core/llm/call_tool` - LLM tool calling endpoint

---

## 📝 Example Workflow

### 1. Initial State
- Source has 5 users with schema: `first_name, last_name, contact_number, residential_address`
- Destination database is empty or has old data

### 2. Run AIOS Bridge
- Agent fetches source data
- Agent fetches destination schema: `f_name, l_name, phone, address`
- Agent uses LLM to semantically map:
  - `first_name` → `f_name`
  - `last_name` → `l_name`
  - `contact_number` → `phone`
  - `residential_address` → `address`

### 3. Data Transformation
Agent transforms:
```json
// Source
{
  "first_name": "John",
  "last_name": "Doe",
  "contact_number": "555-0101",
  "residential_address": "123 Main St"
}

// Destination
{
  "f_name": "John",
  "l_name": "Doe",
  "phone": "555-0101",
  "address": "123 Main St"
}
```

### 4. Results
- 5 records inserted into destination database
- Dashboard shows transformed data in real-time
- Logs confirm successful execution

---

## 🔍 Troubleshooting

### Dashboard Not Loading
```bash
# Check if dashboard is running
lsof -i :3000

# Restart dashboard
cd "/Users/karangautam/project bridge"
"/Users/karangautam/project bridge/AIOS/venv/bin/python3" frontend_dashboard.py
```

### AIOS Kernel Offline
```bash
# Check kernel status
curl http://localhost:8000/docs

# Restart kernel
cd "/Users/karangautam/project bridge/AIOS"
./venv/bin/python3 -m runtime.launch > /tmp/aios_kernel.log 2>&1 &
```

### Backend Not Responding
```bash
# Source backend
cd "/Users/karangautam/project bridge/souce flask backend 1"
/opt/homebrew/bin/python3 backend_source.py

# Destination backend
cd "/Users/karangautam/project bridge/destination flask backend 2"
/opt/homebrew/bin/python3 backend_destination.py
```

### View Error Logs
```bash
# Dashboard logs
tail -f /tmp/dashboard.log

# AIOS Kernel logs
tail -f /tmp/aios_kernel.log
```

---

## 📖 Additional Resources

### View Database in Terminal
```bash
# Open database
sqlite3 "/Users/karangautam/project bridge/destination flask backend 2/users.db"

# Show tables
.tables

# Show schema
.schema users

# Query data
SELECT * FROM users;

# Pretty print
.mode column
.headers on
SELECT * FROM users;
```

### Clear Destination Database
```bash
sqlite3 "/Users/karangautam/project bridge/destination flask backend 2/users.db" "DELETE FROM users;"
```

### Test AIOS Independently
```bash
cd "/Users/karangautam/project bridge"
"/Users/karangautam/project bridge/AIOS/venv/bin/python3" aios_bridge_agent.py
```

---

## 🎯 Key Features Demonstrated

✅ **Autonomous Schema Discovery**: No hardcoded mappings
✅ **AI-Powered Field Mapping**: LLM reasons about semantic relationships
✅ **Tool Orchestration**: Agent decides tool call sequence
✅ **Real-Time Monitoring**: Live logs and data updates
✅ **Complete Transparency**: Full execution trace visible
✅ **Database Integration**: Direct SQLite access
✅ **Production-Ready UI**: Professional dashboard interface

---

## 📞 Support

For issues or questions about AIOS, visit:
- AIOS GitHub: https://github.com/agiresearch/AIOS
- Cerebrum SDK: https://github.com/agiresearch/Cerebrum

---

**Enjoy your AIOS Bridge Agent! 🚀**
