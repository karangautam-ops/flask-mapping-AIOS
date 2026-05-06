from flask import Flask, jsonify, request
from flask_cors import CORS

app = Flask(__name__)
CORS(app)

MOCK_USER_DATA = [
    {
        "first_name": "John",
        "last_name": "Doe",
        "contact_number": "555-0101",
        "residential_address": "123 Main St, Springfield"
    },
    {
        "first_name": "Jane",
        "last_name": "Smith",
        "contact_number": "555-0102",
        "residential_address": "456 Oak Ave, Riverside"
    },
    {
        "first_name": "Michael",
        "last_name": "Johnson",
        "contact_number": "555-0103",
        "residential_address": "789 Pine Rd, Lakewood"
    },
    {
        "first_name": "Emily",
        "last_name": "Davis",
        "contact_number": "555-0104",
        "residential_address": "321 Elm St, Hillside"
    },
    {
        "first_name": "David",
        "last_name": "Wilson",
        "contact_number": "555-0105",
        "residential_address": "654 Maple Dr, Sunnydale"
    }
]

@app.route('/api/source_data', methods=['GET'])
def get_source_data():
    return jsonify(MOCK_USER_DATA)

@app.route('/api/source_data', methods=['POST'])
def add_source_data():
    try:
        new_data = request.json
        if isinstance(new_data, list):
            MOCK_USER_DATA.extend(new_data)
            return jsonify({"message": f"Added {len(new_data)} records", "total": len(MOCK_USER_DATA)}), 201
        else:
            MOCK_USER_DATA.append(new_data)
            return jsonify({"message": "Added 1 record", "total": len(MOCK_USER_DATA)}), 201
    except Exception as e:
        return jsonify({"error": str(e)}), 400

@app.route('/api/source_data/clear', methods=['POST'])
def clear_source_data():
    MOCK_USER_DATA.clear()
    return jsonify({"message": "All source data cleared"}), 200

if __name__ == '__main__':
    print("Starting Source Backend on http://localhost:5001")
    print("Endpoint: GET /api/source_data")
    app.run(host='0.0.0.0', port=5001, debug=True)
