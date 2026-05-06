# 📝 Add Data Form Feature - User Guide

## ✨ New Feature: Add Source Data via Form

Your dashboard now includes a **form to add new data** directly from the web interface!

---

## 🌐 Access the Updated Dashboard

**Open in your browser:**
```
http://localhost:3000
```

---

## 📋 How to Use the Form

### Step 1: Locate the Form
At the top of the dashboard, you'll see a new section:
**"Add New Source Data"** with four input fields

### Step 2: Fill in the Form
Enter user information with the **source schema** fields:
- **First Name**: e.g., "Alice"
- **Last Name**: e.g., "Johnson"
- **Contact Number**: e.g., "555-1234"
- **Residential Address**: e.g., "100 Main Street, Cityville"

### Step 3: Submit
Click the **"Add to Source Backend"** button

### Step 4: Confirmation
You'll see a success message showing:
- "✅ Success! Added 1 record"
- Total number of records in the source backend

### Step 5: Run AIOS Bridge
Click **"Run AIOS Bridge"** to process the new data
- AIOS will automatically discover the schemas
- Map the fields semantically (first_name → f_name, etc.)
- Transform and save to destination database

---

## 🎯 Complete Workflow Example

### 1. Add New Data
```
Form Input:
- First Name: Sarah
- Last Name: Williams
- Contact Number: 555-7890
- Residential Address: 789 Elm St, Springfield
```

Click **"Add to Source Backend"** ✅

### 2. Verify Source Data
The **Source Data** table will automatically refresh and show:
```
| first_name | last_name | contact_number | residential_address |
|-----------|-----------|----------------|---------------------|
| ...existing data...                                          |
| Sarah     | Williams  | 555-7890       | 789 Elm St, Springfield |
```

### 3. Run AIOS Bridge
Click **"Run AIOS Bridge"**

Watch the real-time logs:
```
[INFO] Starting AIOS Bridge Agent execution
[TOOL] Executing tool: fetch_source_data
[TOOL] Executing tool: fetch_destination_schema
[INFO] Agent reasoning about field mappings...
[TOOL] Executing tool: push_destination_data
[SUCCESS] Data saved successfully
```

### 4. View Transformed Data
The **Destination Data** table updates automatically:
```
| id | f_name | l_name   | phone    | address                    |
|----|--------|----------|----------|----------------------------|
| ...                                                            |
| 6  | Sarah  | Williams | 555-7890 | 789 Elm St, Springfield   |
```

---

## 🗑️ Additional Features

### Clear All Source Data
Click the **"Clear All Source Data"** button to remove all records from the source backend
- Confirmation dialog will appear
- Useful for starting fresh with only your custom data

### Multiple Records
You can add multiple records one by one:
1. Fill form → Submit
2. Fill form → Submit
3. Fill form → Submit
4. Then click "Run AIOS Bridge" once to process all

---

## 🔄 How It Works Behind the Scenes

### Data Flow
```
Form Input (Browser)
    ↓
Dashboard Backend (Port 3000) → POST /api/add_source_data
    ↓
Source Backend (Port 5001) → POST /api/source_data
    ↓
Data stored in MOCK_USER_DATA array
    ↓
AIOS Agent fetches via GET /api/source_data
    ↓
AI transforms: first_name → f_name, etc.
    ↓
Destination Backend (Port 5002) → POST /api/save_data
    ↓
SQLite Database (users.db) - Data persisted
```

### Schema Mapping (AI-Powered)
The AIOS agent autonomously maps:
- `first_name` → `f_name`
- `last_name` → `l_name`
- `contact_number` → `phone`
- `residential_address` → `address`

**No hardcoded mappings!** The LLM reasons about semantic relationships.

---

## 🧪 Try These Examples

### Example 1: Tech Employee
```
First Name: Alex
Last Name: Martinez
Contact Number: 555-3000
Residential Address: 42 Silicon Valley Blvd, Tech City
```

### Example 2: Teacher
```
First Name: Emma
Last Name: Thompson
Contact Number: 555-4500
Residential Address: 15 Education Lane, School District
```

### Example 3: Doctor
```
First Name: Dr. Robert
Last Name: Chen
Contact Number: 555-6789
Residential Address: 888 Medical Center Dr, Hospital Town
```

---

## 📊 Monitoring Your Data

### Source Data View
- Shows all data with **source schema** (first_name, last_name, etc.)
- Auto-refreshes every 5 seconds
- Located in left column under "Source Data (Port 5001)"

### Destination Data View
- Shows transformed data with **destination schema** (f_name, l_name, etc.)
- Auto-refreshes every 5 seconds after AIOS runs
- Located in right column under "Destination Data (Port 5002)"

### Real-Time Logs
- Color-coded by type (INFO, SUCCESS, ERROR, TOOL)
- Shows every step of AIOS execution
- Auto-scrolls to latest entry

---

## 🔍 Verify in Database

After AIOS processes your form data, verify in SQLite:

```bash
# Open database
sqlite3 "/Users/karangautam/project bridge/destination flask backend 2/users.db"

# View all records
SELECT * FROM users;

# Find your specific record
SELECT * FROM users WHERE f_name = 'Sarah';

# Count total records
SELECT COUNT(*) FROM users;
```

---

## 🎨 Form Validation

The form includes built-in validation:
- ✅ All fields are required
- ✅ Must fill all inputs before submitting
- ✅ Success/error messages displayed

---

## 🛠️ API Endpoints (New)

### Add Data
```bash
POST http://localhost:5001/api/source_data
Content-Type: application/json

{
  "first_name": "John",
  "last_name": "Doe",
  "contact_number": "555-0000",
  "residential_address": "123 Main St"
}
```

### Clear All Data
```bash
POST http://localhost:5001/api/source_data/clear
```

### Dashboard Proxy (via Port 3000)
```bash
# Add via dashboard
POST http://localhost:3000/api/add_source_data

# Clear via dashboard
POST http://localhost:3000/api/clear_source_data
```

---

## 💡 Pro Tips

1. **Start Fresh**: Clear all data, add only your custom records, then run AIOS
2. **Batch Processing**: Add multiple records, then run AIOS once to process all
3. **Watch the Logs**: Real-time logs show exactly how AIOS maps your fields
4. **Schema Learning**: Try different field values to see how AIOS handles them
5. **Test Edge Cases**: Add special characters, long strings, numbers as text, etc.

---

## 🚨 Troubleshooting

### Form Not Submitting
- Check all fields are filled
- Verify source backend is running (port 5001)
- Check browser console for errors

### Data Not Appearing
- Refresh the page
- Check source backend logs: `tail -f /tmp/source_backend.log`
- Verify API response in network tab

### AIOS Not Processing New Data
- Ensure you clicked "Run AIOS Bridge" after adding data
- Check AIOS kernel is running (port 8000)
- Review execution logs in dashboard

---

## 🎯 What Makes This Special?

Unlike traditional ETL tools:
- ❌ **No manual mapping configuration**
- ❌ **No schema definitions needed**
- ❌ **No transformation scripts**

Instead:
- ✅ **AI discovers schemas automatically**
- ✅ **AI reasons about field relationships**
- ✅ **AI handles transformations autonomously**

You just add data → Click a button → AI does the rest!

---

## 📈 Use Cases

### 1. Testing Schema Changes
Add data with slight variations to test AIOS's mapping flexibility

### 2. Demo/Presentation
Show live data transformation in real-time to stakeholders

### 3. Data Migration
Add production data samples to validate transformations

### 4. ML Training
Generate diverse datasets for training data pipeline agents

---

**Enjoy the new form feature! 🎉**

Your AIOS Bridge Agent now supports both:
- ✅ Pre-loaded mock data (5 default records)
- ✅ Custom form submissions (unlimited records)
