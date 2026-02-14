"""
Wingo API Server
Provides REST endpoints for the React dashboard to fetch live data.

Run: python wingo_api_server.py
Endpoints:
  GET /api/history - Get historical game data
  GET /api/current - Get current round info
  POST /api/token - Update the API token
"""

from flask import Flask, jsonify, request
from flask_cors import CORS
from wingo_scraper import WingoScraper
import json

app = Flask(__name__)
CORS(app)  # Enable CORS for React app

# Global scraper instance
scraper = WingoScraper()

@app.route('/api/health', methods=['GET'])
def health():
    """Health check endpoint."""
    return jsonify({'status': 'ok', 'message': 'Wingo API Server running'})

@app.route('/api/current', methods=['GET'])
def get_current():
    """Get current round information."""
    result = scraper.get_current_round()
    if result:
        return jsonify({'success': True, 'data': result.get('data')})
    else:
        return jsonify({'success': False, 'error': 'Failed to fetch current round. Token may be expired.'}), 500

@app.route('/api/history', methods=['GET'])
def get_history():
    """
    Get historical game data.
    Query params:
        pages: Number of pages to fetch (default 4, max 4)
        format: 'json' or 'csv' (default 'json')
    """
    pages = min(int(request.args.get('pages', 4)), 4)
    output_format = request.args.get('format', 'json')
    
    history = scraper.get_history(pages=pages)
    
    if not history:
        return jsonify({'success': False, 'error': 'Failed to fetch history. Token may be expired.'}), 500
    
    if output_format == 'csv':
        csv_data = scraper.to_csv_format(history)
        return csv_data, 200, {'Content-Type': 'text/csv'}
    else:
        data = [{
            'period': r.period,
            'number': r.number,
            'bigSmall': r.big_small,
            'color': r.color,
            'premium': r.premium,
            'timestamp': r.timestamp
        } for r in history]
        return jsonify({'success': True, 'data': data, 'count': len(data)})

@app.route('/api/token', methods=['POST'])
def update_token():
    """
    Update the API token.
    Body: { "token": "Bearer eyJ..." }
    """
    data = request.get_json()
    if not data or 'token' not in data:
        return jsonify({'success': False, 'error': 'Token required in request body'}), 400
    
    new_token = data['token']
    if not new_token.startswith('Bearer '):
        new_token = f'Bearer {new_token}'
    
    scraper.update_token(new_token)
    return jsonify({'success': True, 'message': 'Token updated'})

@app.route('/api/token/instructions', methods=['GET'])
def token_instructions():
    """Get instructions for obtaining a new API token."""
    return jsonify({
        'instructions': [
            '1. Open https://zexfira.com in your browser',
            '2. Log in to your account',
            '3. Open DevTools (F12) > Network tab',
            '4. Click on any game or refresh the page',
            '5. Find a request to api.55fiveapi.com',
            '6. Copy the "authorization" header value',
            '7. POST it to /api/token endpoint'
        ],
        'note': 'Tokens typically expire after 30 minutes'
    })

if __name__ == '__main__':
    import os
    is_production = os.environ.get('FLASK_ENV') == 'production'
    
    print("=" * 60)
    print("🎰 WINGO API SERVER")
    print(f"   Mode: {'PRODUCTION 24/7' if is_production else 'DEVELOPMENT'}")
    print("=" * 60)
    print("Endpoints:")
    print("  GET  /api/health    - Health check")
    print("  GET  /api/current   - Current round info")
    print("  GET  /api/history   - Historical data")
    print("  POST /api/token     - Update API token")
    print("=" * 60)
    print("⚠️  Note: API token expires periodically!")
    print("    Use /api/token/instructions for refresh guide")
    print("=" * 60)
    
    # Use waitress for production (more stable than Flask dev server)
    if is_production:
        try:
            from waitress import serve
            print("🚀 Starting with Waitress (production server)...")
            serve(app, host='0.0.0.0', port=5000, threads=4)
        except ImportError:
            print("⚠️  Waitress not installed, using Flask dev server")
            app.run(host='0.0.0.0', port=5000, debug=False, threaded=True)
    else:
        app.run(host='0.0.0.0', port=5000, debug=True)
