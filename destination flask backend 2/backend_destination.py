from flask import Flask, jsonify, request
import sqlite3
import os

app = Flask(__name__)

DB_PATH = os.path.join(os.path.dirname(__file__), 'users.db')

def init_db():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            f_name TEXT NOT NULL,
            l_name TEXT NOT NULL,
            phone TEXT NOT NULL,
            address TEXT NOT NULL
        )
    ''')
    conn.commit()
    conn.close()

@app.route('/api/schema', methods=['GET'])
def get_schema():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("PRAGMA table_info(users)")
    columns = cursor.fetchall()
    conn.close()

    column_names = [col[1] for col in columns if col[1] != 'id']
    return jsonify(column_names)

@app.route('/api/save_data', methods=['POST'])
def save_data():
    data = request.json

    if not isinstance(data, list):
        return jsonify({"error": "Expected a JSON array"}), 400

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    inserted_count = 0
    for record in data:
        try:
            cursor.execute('''
                INSERT INTO users (f_name, l_name, phone, address)
                VALUES (?, ?, ?, ?)
            ''', (
                record.get('f_name', ''),
                record.get('l_name', ''),
                record.get('phone', ''),
                record.get('address', '')
            ))
            inserted_count += 1
        except Exception as e:
            conn.close()
            return jsonify({"error": f"Failed to insert record: {str(e)}"}), 500

    conn.commit()
    conn.close()

    return jsonify({
        "message": "Data saved successfully",
        "records_inserted": inserted_count
    }), 201

@app.route('/api/users', methods=['GET'])
def get_users():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT id, f_name, l_name, phone, address FROM users")
    rows = cursor.fetchall()
    conn.close()

    users = []
    for row in rows:
        users.append({
            "id": row[0],
            "f_name": row[1],
            "l_name": row[2],
            "phone": row[3],
            "address": row[4]
        })

    return jsonify(users)

if __name__ == '__main__':
    init_db()
    print("Starting Destination Backend on http://localhost:5002")
    print("Endpoints:")
    print("  GET  /api/schema - Get database schema")
    print("  POST /api/save_data - Save user data")
    print("  GET  /api/users - View all saved users")
    app.run(host='0.0.0.0', port=5002, debug=True)
