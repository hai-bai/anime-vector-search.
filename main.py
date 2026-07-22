from flask import Flask, jsonify, request
from flask_cors import CORS
import requests

# Initialize the Flask application instance
app = Flask(__name__)

# Enable CORS for all routes. This allows our frontend (e.g., Live Server on port 5500)
# to communicate with this Flask backend on port 5000 without browser security errors.
CORS(app)

# Define the target API endpoint as a constant for maintainability
TRACE_MOE_API_URL = "https://api.trace.moe/search"

@app.route('/api/search', methods=['POST'])
def search_anime():
    """
    Proxy endpoint that receives requests from the JS frontend and forwards
    them to the trace.moe API.
    """
    try:
        # Extract the JSON payload sent from our frontend JavaScript
        # force=True ensures it parses the JSON even if the mimetype is slightly off
        client_data = request.get_json(force=True)
        
        # We explicitly requested this vector payload structure in the requirements
        payload = {
            "vector": client_data.get("vector", "IBgHEw0NExYYDw4QDw8NEhARDg0TIgwaERMRGhMIDAsJ")
        }

        # Perform the server-to-server POST request.
        # timeout=10 is CRITICAL in production to prevent the server from hanging indefinitely 
        # if the trace.moe API goes down.
        response = requests.post(
            TRACE_MOE_API_URL, 
            json=payload, 
            timeout=10
        )

        # Check if the HTTP response code is 4xx or 5xx. If so, raise an exception.
        response.raise_for_status()

        # Parse the JSON response from trace.moe and return it to our frontend
        api_data = response.json()
        return jsonify(api_data), 200

    except requests.exceptions.HTTPError as http_err:
        # Handles 4xx and 5xx errors from the trace.moe API
        # We return the error string and pass along the API's status code
        return jsonify({"error": f"API HTTP error: {http_err}"}), response.status_code
    
    except requests.exceptions.ConnectionError:
        # Handles DNS failures, refused connections, etc.
        return jsonify({"error": "Failed to connect to Trace.moe API."}), 502
    
    except requests.exceptions.Timeout:
        # Handles requests that exceed our 10-second limit
        return jsonify({"error": "Trace.moe API request timed out."}), 504
    
    except Exception as e:
        # Catch-all for unexpected Python errors (e.g., JSON parsing errors)
        return jsonify({"error": f"Internal Server Error: {str(e)}"}), 500

if __name__ == '__main__':
    # Run the Flask development server on port 5000
    # debug=True allows hot-reloading during development
    app.run(host='127.0.0.1', port=5000, debug=True)