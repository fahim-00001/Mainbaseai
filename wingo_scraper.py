"""
Wingo Live Data Scraper
Fetches real-time game data from the Wingo API.

Usage:
    scraper = WingoScraper()
    history = scraper.get_history(pages=4)  # Get last 40 rounds
    current = scraper.get_current_round()    # Get current/next round info
"""

import requests
import json
import time
import datetime
from typing import Dict, List, Optional
from dataclasses import dataclass

# API Configuration
API_BASE_URL = "https://api.55fiveapi.com/api/webapi"
ORIGIN = "https://zexfira.com"
REFERER = f"{ORIGIN}/"

# Page signatures for pagination (required for history API)
PAGE_SIGNATURES = [
    {"random": "2a48076cb5704c94962526254ac9a2cf", "signature": "76FC6D0CF6BEAE2BDD7A28D7C12DAC78"},
    {"random": "37da6681bd744b8bb10b7ee5c2144110", "signature": "F7923762D6666ECCCFA9DFEFE4D1B9A7"},
    {"random": "50afde381e7c4747b4b79bc390b1a1e1", "signature": "09671B4FAE727611259E50E7E51EAD51"},
    {"random": "2901d445b4b14fcd93173be23e35184e", "signature": "3F02FA1565D778290009DDCAB8E0CCA7"}
]

# Signature for current round
ISSUE_SIGNATURE = {
    "random": "4431ad57be4f4c3b9e2fcaedd064bdba",
    "signature": "ABC935D9B1AF1DA76F556AF81737E834"
}

@dataclass
class WingoRound:
    """Represents a single Wingo game round."""
    period: str
    number: int
    big_small: str
    color: str
    premium: int = 0
    timestamp: str = ""

class WingoScraper:
    """
    Scraper for fetching live Wingo game data.
    
    Note: The API requires a valid Bearer token. Tokens expire periodically
    and need to be refreshed from the game website.
    """
    
    def __init__(self, token: Optional[str] = None):
        """
        Initialize the scraper.
        
        Args:
            token: Bearer token for API authentication. If None, uses default.
        """
        self._token = token or self._get_default_token()
        self._session = requests.Session()
        self._session.headers.update(self._get_headers())
    
    def _get_default_token(self) -> str:
        """Get default Bearer token. May need to be updated periodically."""
        # Token updated: 2026-01-11 02:15
        return "Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpYXQiOiIxNzY4MDY4ODc5IiwibmJmIjoiMTc2ODA2ODg3OSIsImV4cCI6IjE3NjgwNzA2NzkiLCJodHRwOi8vc2NoZW1hcy5taWNyb3NvZnQuY29tL3dzLzIwMDgvMDYvaWRlbnRpdHkvY2xhaW1zL2V4cGlyYXRpb24iOiIxLzExLzIwMjYgMTo0NDozOSBBTSIsImh0dHA6Ly9zY2hlbWFzLm1pY3Jvc29mdC5jb20vd3MvMjAwOC8wNi9pZGVudGl0eS9jbGFpbXMvcm9sZSI6IkFjY2Vzc19Ub2tlbiIsIlVzZXJJZCI6IjEzODE1NzIiLCJVc2VyTmFtZSI6IjYyODIyODQ2MDgyNDAiLCJVc2VyUGhvdG8iOiI5IiwiTmlja05hbWUiOiJpb2Nod2QiLCJBbW91bnQiOiIyNzEuNTAiLCJJbnRlZ3JhbCI6IjAiLCJMb2dpbk1hcmsiOiJINSIsIkxvZ2luVGltZSI6IjEvMTEvMjAyNiAxOjE0OjM5IEFNIiwiTG9naW5JUEFkZHJlc3MiOiIyMDIuNjUuMjMxLjgzIiwiRGJOdW1iZXIiOiIwIiwiSXN2YWxpZGF0b3IiOiIwIiwiS2V5Q29kZSI6IjE2OTciLCJUb2tlblR5cGUiOiJBY2Nlc3NfVG9rZW4iLCJQaG9uZVR5cGUiOiIwIiwiVXNlclR5cGUiOiIwIiwiVXNlck5hbWUyIjoianVsaW93YWR1ZG9rb0BnbWFpbC5jb20iLCJpc3MiOiJqd3RJc3N1ZXIiLCJhdWQiOiJsb3R0ZXJ5VGlja2V0In0.RRFs7IxhxQ3vb2Bbp9Mde7GDfJOjXNHlmTX-XJ0OXcs"
    
    def _get_headers(self) -> Dict[str, str]:
        """Get API request headers."""
        return {
            'authority': 'api.55fiveapi.com',
            'accept': 'application/json, text/plain, */*',
            'accept-language': 'en-US,en;q=0.9,id-ID;q=0.8,id;q=0.7',
            'authorization': self._token,
            'content-type': 'application/json; charset=UTF-8',
            'origin': ORIGIN,
            'referer': REFERER,
            'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/139.0.0.0 Safari/537.36'
        }
    
    def _get_timestamp(self) -> int:
        """Get current timestamp in seconds (10 digits, not milliseconds)."""
        return int(time.time())
    
    def _api_request(self, endpoint: str, data: Dict) -> Optional[Dict]:
        """
        Make a POST request to the API.
        
        Args:
            endpoint: API endpoint (e.g., 'GetGameIssue')
            data: Request payload
            
        Returns:
            JSON response or None if failed
        """
        url = f"{API_BASE_URL}/{endpoint}"
        try:
            response = self._session.post(url, json=data)
            if response.status_code == 200:
                result = response.json()
                if result.get('code') == 0:
                    return result
                else:
                    print(f"⚠️ API Error: {result.get('msg', 'Unknown error')}")
                    return None
            else:
                print(f"❌ HTTP Error: {response.status_code}")
                return None
        except requests.exceptions.RequestException as e:
            print(f"❌ Connection Error: {e}")
            return None
        except json.JSONDecodeError:
            print("❌ Invalid JSON response")
            return None
    
    def get_current_round(self) -> Optional[Dict]:
        """
        Get information about the current/next game round.
        
        Returns:
            Dict with current round info (issue number, countdown, etc.)
        """
        data = {
            "typeId": 1,
            "language": 0,
            "random": ISSUE_SIGNATURE["random"],
            "signature": ISSUE_SIGNATURE["signature"],
            "timestamp": self._get_timestamp()
        }
        return self._api_request("GetGameIssue", data)
    
    def get_history(self, pages: int = 4) -> List[WingoRound]:
        """
        Get historical game results.
        
        Args:
            pages: Number of pages to fetch (10 results per page)
            
        Returns:
            List of WingoRound objects
        """
        all_rounds = []
        
        for page_num in range(1, min(pages + 1, 5)):
            print(f"📥 Fetching page {page_num}/{pages}...")
            
            page_info = PAGE_SIGNATURES[page_num - 1]
            data = {
                "pageSize": 10,
                "pageNo": page_num,
                "typeId": 1,
                "language": 0,
                "random": page_info["random"],
                "signature": page_info["signature"],
                "timestamp": self._get_timestamp()
            }
            
            response = self._api_request("GetNoaverageEmerdList", data)
            
            if response and response.get('data') and response['data'].get('list'):
                for item in response['data']['list']:
                    round_data = self._parse_round(item)
                    if round_data:
                        all_rounds.append(round_data)
                time.sleep(0.5)  # Rate limiting
            else:
                print(f"⚠️ Failed to get page {page_num}")
                break
        
        print(f"✅ Fetched {len(all_rounds)} rounds")
        return all_rounds
    
    def _parse_round(self, item: Dict) -> Optional[WingoRound]:
        """Parse API response item into WingoRound."""
        try:
            period = item.get('issueNumber', '')
            number = int(item.get('number', 0))
            
            # Determine Big/Small
            big_small = 'Big' if number >= 5 else 'Small'
            
            # Determine color (0=Red+Violet, 5=Green+Violet)
            if number == 0:
                color = 'red,violet'
            elif number == 5:
                color = 'green,violet'
            elif number in [1, 3, 7, 9]:
                color = 'green'
            else:  # 2, 4, 6, 8
                color = 'red'
            
            return WingoRound(
                period=str(period),
                number=number,
                big_small=big_small,
                color=color,
                premium=int(item.get('premium', 0)),
                timestamp=item.get('openTime', '')
            )
        except Exception as e:
            print(f"⚠️ Parse error: {e}")
            return None
    
    def to_csv_format(self, rounds: List[WingoRound]) -> str:
        """Convert rounds to CSV format for loading into the app."""
        lines = ["Period,Number,Big/Small,Color,Premium"]
        for r in rounds:
            lines.append(f"{r.period},{r.number},{r.big_small},{r.color},{r.premium}")
        return "\n".join(lines)
    
    def update_token(self, new_token: str):
        """Update the Bearer token."""
        self._token = new_token
        self._session.headers.update({'authorization': new_token})
        print("✅ Token updated")


def main():
    """Test the scraper."""
    print("=" * 60)
    print("🎰 WINGO LIVE SCRAPER TEST")
    print("=" * 60)
    
    scraper = WingoScraper()
    
    # Get current round
    print("\n📊 Getting current round...")
    current = scraper.get_current_round()
    if current and current.get('data'):
        data = current['data']
        print(f"   Issue: {data.get('issue', 'N/A')}")
        print(f"   Countdown: {data.get('second', 'N/A')}s")
    else:
        print("   ⚠️ Could not get current round (token may be expired)")
    
    # Get history
    print("\n📜 Getting history...")
    history = scraper.get_history(pages=2)
    
    if history:
        print("\n   Last 10 results:")
        print("   " + "-" * 50)
        for r in history[:10]:
            print(f"   {r.period}: {r.number} ({r.big_small}, {r.color})")
        
        # Save to CSV
        csv_data = scraper.to_csv_format(history)
        print(f"\n   CSV output available ({len(history)} rows)")
    else:
        print("   ⚠️ No history fetched (token may be expired)")
    
    print("\n" + "=" * 60)
    print("⚠️  Note: API token expires periodically. Update if needed.")
    print("=" * 60)


if __name__ == "__main__":
    main()
