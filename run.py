#!/usr/bin/env python3
"""Run the YouTube Scraper dashboard."""
from web.app import app

if __name__ == '__main__':
    print("Starting YouTube Scraper Dashboard...")
    print("Access the dashboard at: http://localhost:5000")
    app.run(host='0.0.0.0', port=5000, debug=True)