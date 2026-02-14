import requests
import json
import time
import random
import datetime
from colorama import init, Fore, Style
import sys
import yaml
import pandas as pd
import numpy as np
import argparse

import os

# Add to existing imports
sys.path.append('.') # Dibutuhkan agar 'branch' dikenali sebagai package
from v2_engine_standalone import V2PolicyEngine, HybridPatternAnalyzer, PatternAnalysisResult
from database_manager import V2DatabaseManager
v2_db = V2DatabaseManager('v2_live_predictions.db')

# --- KONFIGURASI ---
# Token API akan selalu digenerate secara dinamis menggunakan login_to_api()
# Tidak menggunakan hardcoded token dari config.yaml untuk keamanan dan freshness
# --------------------

# Inisialisasi warna untuk CMD
init(autoreset=True)

# Menyimpan riwayat game dengan batas 25
display_history = []

# Session tracking
current_session_id = None
session_stats = {
    'total_bets': 0,
    'winning_bets': 0,
    'losing_bets': 0,
    'skipped_periods': 0,
    'max_loss_streak': 0
}

VIRTUAL_BALANCE = 3150000  # Virtual balance for demo mode

print(f"\n{'='*60}")
print(f"PREDIKSI V2 - DEMO MODE (VIRTUAL MONEY ONLY)")
print(f"Live predictions with virtual balance")
print(f"{'='*60}\n")

def create_feature_dataframe(api_data):
    """
    Membuat DataFrame dengan fitur lengkap yang diperlukan oleh Enhanced V2 Engine,
    diadaptasi dari AbsoluteUltimateSurgicalAnalyzer dengan hybrid pattern support.
    """
    if not api_data or len(api_data) < 35:
        return pd.DataFrame()

    df = pd.DataFrame(api_data).iloc[::-1].reset_index(drop=True)
    df['Period'] = df['issueNumber'].astype(str)
    df['Number'] = df['number'].astype(int)
    df['Size'] = df['Number'].apply(lambda x: 'Big' if x >= 5 else 'Small')
    
    # --- MULAI LOGIKA FITUR LENGKAP ---
    df['Size_Binary'] = (df['Size'] == 'Big').astype(int)
    
    for i in range(1, 35):
        df[f'Prev_{i}_Size'] = df['Size_Binary'].shift(i)
        
    df['Current_Streak'] = _calculate_streaks(df['Size_Binary'])
    df['Current_Streak_Type'] = df['Size_Binary'].copy()
    
    feature_dfs = []
    
    # Fitur Rolling Counts
    big_count_features = {}
    small_count_features = {}
    for window in [2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 15, 18, 20, 25, 30]:
        big_count_features[f'Recent_Big_Count_{window}'] = _rolling_count(df['Size_Binary'], window, 1)
        small_count_features[f'Recent_Small_Count_{window}'] = _rolling_count(df['Size_Binary'], window, 0)
    feature_dfs.append(pd.DataFrame(big_count_features))
    feature_dfs.append(pd.DataFrame(small_count_features))

    # Fitur Pola
    entropy_features = {}
    alternation_features = {}
    for window in [2, 3, 4, 5, 6, 7, 8, 10, 12, 15, 18, 20, 25]:
        entropy_features[f'Pattern_Entropy_{window}'] = _calculate_pattern_entropy(df['Size_Binary'], window)
        alternation_features[f'Alternation_Score_{window}'] = _calculate_alternation_score(df['Size_Binary'], window)
    feature_dfs.append(pd.DataFrame(entropy_features))
    feature_dfs.append(pd.DataFrame(alternation_features))

    # Fitur Momentum Bias
    bias_features = {}
    for window in [2, 3, 4, 5, 6, 7, 8, 9, 10]:
        bias_features[f'Bias_Momentum_{window}'] = _calculate_bias_momentum(df['Size_Binary'], window)
    feature_dfs.append(pd.DataFrame(bias_features))

    # Fitur Lanjutan
    volatility_features = {}
    momentum_features = {}
    for window in [3, 5, 7, 10, 12, 15]:
        volatility_features[f'Pattern_Volatility_{window}'] = _calculate_pattern_volatility(df['Size_Binary'], window)
        momentum_features[f'Streak_Momentum_{window}'] = _calculate_streak_momentum(df['Current_Streak'], window)
    feature_dfs.append(pd.DataFrame(volatility_features))
    feature_dfs.append(pd.DataFrame(momentum_features))

    # Fitur Micro-pattern
    micro_pattern_features = {}
    sequence_hash_features = {}
    for window in range(2, 8):
        micro_pattern_features[f'Micro_Pattern_{window}'] = _calculate_micro_patterns(df['Size_Binary'], window)
        sequence_hash_features[f'Sequence_Hash_{window}'] = _calculate_sequence_hash(df['Size_Binary'], window)
    feature_dfs.append(pd.DataFrame(micro_pattern_features))
    feature_dfs.append(pd.DataFrame(sequence_hash_features))

    # Fitur Teoretis
    theoretical_features = {
        'Chaos_Index': _calculate_chaos_index(df['Size_Binary']),
        'Predictability_Score': _calculate_predictability_score(df['Size_Binary']),
        'Fractal_Dimension': _calculate_fractal_dimension(df['Size_Binary'])
    }
    feature_dfs.append(pd.DataFrame(theoretical_features))
    
    all_features = pd.concat(feature_dfs, axis=1)
    df = pd.concat([df, all_features], axis=1)
    
    # Hapus baris dengan NaN setelah semua fitur dibuat
    df = df.dropna().reset_index(drop=True)
    
    # --- AKHIR LOGIKA FITUR LENGKAP ---
    
    # Tambahkan kembali fitur rasio yang digunakan di versi sebelumnya untuk keamanan
    if 'Recent_Big_Count_10' in df.columns and 'Recent_Small_Count_10' in df.columns:
        df['Big_Small_Dist_Ratio_10'] = df['Recent_Big_Count_10'] / (df['Recent_Small_Count_10'] + 1e-6)
    
    return df

# ==============================================================================
# FUNGSI PEMBANTU UNTUK PEMBUATAN FITUR (DARI AbsoluteUltimateSurgicalAnalyzer)
# ==============================================================================
def _calculate_streaks(series):
    streaks = []
    current_streak = 0
    prev_value = None
    for value in series:
        if prev_value is None or value == prev_value:
            current_streak += 1
        else:
            current_streak = 1
        streaks.append(current_streak)
        prev_value = value
    return streaks

def _rolling_count(series, window, target_value):
    rolling_window = series.rolling(window=window, min_periods=1)
    return (rolling_window.apply(lambda x: (x == target_value).sum(), raw=True).shift(1)).fillna(0)

def _calculate_pattern_entropy(series, window):
    def entropy(s):
        if len(s) <= 1: return 0.5
        p = s.mean()
        if p == 0 or p == 1: return 0
        return -(p * np.log2(p) + (1 - p) * np.log2(1 - p))
    return series.rolling(window=window, min_periods=1).apply(entropy, raw=True).shift(1).fillna(0.5)

def _calculate_alternation_score(series, window):
    def alternation(s):
        if len(s) <= 1: return 0.5
        changes = np.sum(np.diff(s) != 0)
        max_changes = len(s) - 1
        return changes / max_changes if max_changes > 0 else 0.5
    return series.rolling(window=window, min_periods=1).apply(alternation, raw=True).shift(1).fillna(0.5)

def _calculate_bias_momentum(series, window):
    r = series.rolling(window=window)
    mean_recent = r.mean().shift(1)
    mean_older = r.mean().shift(window + 1)
    return (mean_recent - mean_older).abs().fillna(0)

def _calculate_pattern_volatility(series, window):
    def volatility(s):
        if len(s) <= 2: return 0.5
        ratios = [s[i-2:i].mean() for i in range(2, len(s))]
        return np.std(ratios) if len(ratios) > 1 else 0.5
    return series.rolling(window=window, min_periods=1).apply(volatility, raw=True).shift(1).fillna(0.5)

def _calculate_streak_momentum(streak_series, window):
    def momentum(s):
        if len(s) <= 1: return 0
        return s[-1] - s.mean()
    return streak_series.rolling(window=window, min_periods=1).apply(momentum, raw=True).shift(1).fillna(0)

def _calculate_micro_patterns(series, window):
    def pattern_sig(s):
        if len(s) < 1: return 0.5
        sig = np.sum(s * (2**np.arange(len(s))))
        return sig / (2**len(s))
    return series.rolling(window=window, min_periods=1).apply(pattern_sig, raw=True).shift(1).fillna(0.5)

def _calculate_sequence_hash(series, window):
    def seq_hash(s):
        if len(s) < 1: return 0.5
        h = 0
        for i, val in enumerate(s):
            h = (h * 3 + val * (i + 1)) % 1000
        return h / 1000
    return series.rolling(window=window, min_periods=1).apply(seq_hash, raw=True).shift(1).fillna(0.5)

def _calculate_chaos_index(series, window=10):
    def chaos(s):
        if len(s) <= 3: return 0.5
        breaks = np.sum(np.diff(s) != 0)
        chaos_level = breaks / (len(s) - 1)
        if len(s) >= 4:
            second_order = sum(s[i] == s[i-2] for i in range(2, len(s)))
            chaos_level += (second_order / (len(s) - 2)) * 0.3
        return min(chaos_level, 1.0)
    return series.rolling(window=window, min_periods=1).apply(chaos, raw=True).shift(1).fillna(0.5)

def _calculate_predictability_score(series, window=8):
    def predictability(s):
        if len(s) <= 2: return 0.5
        consistency = 1 - abs(s.mean() - 0.5) * 2
        alternations = np.sum(np.diff(s) != 0)
        regularity = 1 - abs(alternations - len(s)/2) / (len(s)/2) if len(s) > 0 else 0
        return (consistency + regularity) / 2
    return series.rolling(window=window, min_periods=1).apply(predictability, raw=True).shift(1).fillna(0.5)

def _calculate_fractal_dimension(series, window=12):
    def fractal(s):
        if len(s) <= 3: return 1.5
        changes_1 = np.sum(np.diff(s) != 0)
        changes_2 = sum(s[i] != s[i-2] for i in range(2, len(s)))
        if changes_1 > 0 and changes_2 > 0:
            return 1 + min(changes_2 / changes_1, 1.0)
        return 1.0
    return series.rolling(window=window, min_periods=1).apply(fractal, raw=True).shift(1).fillna(1.5)

def get_timestamp():
    return int(time.time())

def get_api_token():
    """Return the hardcoded Bearer token for API access."""
    return "Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpYXQiOiIxNzU2MDUwOTQyIiwibmJmIjoiMTc1NjA1MDk0MiIsImV4cCI6IjE3NTYwNTI3NDIiLCJodHRwOi8vc2NoZW1hcy5taWNyb3NvZnQuY29tL3dzLzIwMDgvMDYvaWRlbnRpdHkvY2xhaW1zL2V4cGlyYXRpb24iOiI4LzI0LzIwMjUgMTE6MjU6NDIgUE0iLCJodHRwOi8vc2NoZW1hcy5taWNyb3NvZnQuY29tL3dzLzIwMDgvMDYvaWRlbnRpdHkvY2xhaW1zL3JvbGUiOiJBY2Nlc3NfVG9rZW4iLCJVc2VySWQiOiIxMzgxNTcyIiwiVXNlck5hbWUiOiI2MjgyMjg0NjA4MjQwIiwiVXNlclBob3RvIjoiOSIsIk5pY2tOYW1lIjoiaW9jaHdkIiwiQW1vdW50IjoiMTA4MzQuNDQiLCJJbnRlZ3JhbCI6IjAiLCJMb2dpbk1hcmsiOiJINSIsIkxvZ2luVGltZSI6IjgvMjQvMjAyNSAxMDo1NTo0MiBQTSIsIkxvZ2luSVBBZGRyZXNzIjoiMjAyLjY1LjIyOS4xOSIsIkRiTnVtYmVyIjoiMCIsIklzdmFsaWRhdG9yIjoiMCIsIktleUNvZGUiOiIxNjQ5IiwiVG9rZW5UeXBlIjoiQWNjZXNzX1Rva2VuIiwiUGhvbmVUeXBlIjoiMCIsIlVzZXJUeXBlIjoiMCIsIlVzZXJOYW1lMiI6Imp1bGlvd2FkdWRva29AZ21haWwuY29tIiwiaXNzIjoiand0SXNzdWVyIiwiYXVkIjoibG90dGVyeVRpY2tldCJ9.oHXAhfWCBXelqWAcXKmfVJjYEAnSsLNni2DSfUKPxvs"

def place_virtual_bet(bet_amount, bet_type):
    """Place a virtual bet for demo purposes only."""
    print(Fore.YELLOW + f"[DEMO MODE] Virtual bet placed: {bet_amount} on {bet_type}")
    return {'success': True, 'demo': True}

def safe_api_request(url, headers, data):
    """Wrapper untuk request API yang aman dengan penanganan kesalahan."""
    try:
        response = requests.post(url, headers=headers, data=json.dumps(data))
        if response.status_code == 200:
            json_response = response.json()
            if json_response.get('code') == 0:
                return json_response
            else:
                print(Fore.RED + f"Kesalahan dari API: {json_response.get('msg', 'Tidak ada pesan error')}")
                return None
        else:
            print(Fore.RED + f"Kesalahan HTTP: Status {response.status_code} - {response.text}")
            return None
    except requests.exceptions.RequestException as e:
        print(Fore.RED + f"Kesalahan koneksi: {e}")
        return None
    except json.JSONDecodeError:
        print(Fore.RED + "Gagal mendekode respons JSON dari server.")
        return None

def response_GetNoaverageEmerdList(api_token):
    headers = {
        'authority': 'api.55fiveapi.com',
        'accept': 'application/json, text/plain, */*',
        'accept-language': 'en-US,en;q=0.9,id-ID;q=0.8,id;q=0.7',
        'authorization': api_token,
        'content-type': 'application/json; charset=UTF-8',
        'origin': 'https://zexfira.com',
        'referer': 'https://zexfira.com/',
        'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/139.0.0.0 Safari/537.36 Edg/139.0.0.0',
    }
    
    page_signatures = [
        {"random": "2a48076cb5704c94962526254ac9a2cf", "signature": "76FC6D0CF6BEAE2BDD7A28D7C12DAC78"},
        {"random": "37da6681bd744b8bb10b7ee5c2144110", "signature": "F7923762D6666ECCCFA9DFEFE4D1B9A7"},
        {"random": "50afde381e7c4747b4b79bc390b1a1e1", "signature": "09671B4FAE727611259E50E7E51EAD51"},
        {"random": "2901d445b4b14fcd93173be23e35184e", "signature": "3F02FA1565D778290009DDCAB8E0CCA7"}
    ]

    all_game_history = []
    for page_num in range(1, 5):
        print(f"Mendapatkan data histori halaman {page_num}/4...")
        page_info = page_signatures[page_num - 1]
        
        data = {
            "pageSize": 10, "pageNo": page_num, "typeId": 1, "language": 0,
            "random": page_info["random"], "signature": page_info["signature"],
            "timestamp": get_timestamp()
        }
        
        response = safe_api_request('https://api.55fiveapi.com/api/webapi/GetNoaverageEmerdList', headers, data)
        
        if response and response.get('data') and response['data'].get('list'):
            all_game_history.extend(response['data']['list'])
            time.sleep(0.5)
        else:
            print(Fore.YELLOW + f"Gagal mendapatkan data untuk halaman {page_num}.")
            break

    if all_game_history:
        return {'data': {'list': all_game_history}}
    else:
        return None

def response_GetGameIssue(api_token):
    headers = {
        'authority': 'api.55fiveapi.com',
        'accept': 'application/json, text/plain, */*',
        'accept-language': 'en-US,en;q=0.9,id-ID;q=0.8,id;q=0.7',
        'authorization': api_token,
        'content-type': 'application/json; charset=UTF-8',
        'origin': 'https://zexfira.com',
        'referer': 'https://zexfira.com/',
        'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/139.0.0.0 Safari/537.36 Edg/139.0.0.0',
    }
    data = {
        "typeId": 1, "language": 0, "random": "4431ad57be4f4c3b9e2fcaedd064bdba",
        "signature": "ABC935D9B1AF1DA76F556AF81737E834", "timestamp": get_timestamp()
    }
    return safe_api_request('https://api.55fiveapi.com/api/webapi/GetGameIssue', headers, data)


def calculate_bet(bet_progression, bet_index, is_loss):
    if is_loss:
        bet_index += 1
    else:
        bet_index = 0
    if bet_index >= len(bet_progression):
        bet_index = len(bet_progression) - 1
    return bet_progression[bet_index], bet_index



def load_backtest_data(csv_path):
    """Load and prepare data from CSV file for backtesting."""
    try:
        df = pd.read_csv(csv_path)
        print(Fore.GREEN + f"✓ Loaded {len(df)} records from {csv_path}")
        
        # Convert to API-like format for compatibility
        backtest_data = []
        for _, row in df.iterrows():
            backtest_data.append({
                'issueNumber': str(row['Period']),
                'number': str(row['Number']),
                'colour': 'red' if row['Number'] >= 5 else 'green',  # Simplified color mapping
                'premium': '0'  # Default premium
            })
        
        return backtest_data
    except Exception as e:
        print(Fore.RED + f"Error loading backtest data: {e}")
        return None

def run_backtest(config, backtest_data, start_period=None, end_period=None):
    """Run backtesting simulation using historical data."""
    print(Fore.CYAN + "\n" + "="*60)
    print(Fore.CYAN + "BACKTESTING MODE - Historical Data Validation")
    print(Fore.CYAN + "="*60 + "\n")
    
    # Filter data by period range if specified
    if start_period or end_period:
        filtered_data = []
        for record in backtest_data:
            period = int(record['issueNumber'])
            if start_period and period < start_period:
                continue
            if end_period and period > end_period:
                continue
            filtered_data.append(record)
        backtest_data = filtered_data
        print(Fore.YELLOW + f"Filtered to {len(backtest_data)} records (Period: {start_period} to {end_period})")
    
    if len(backtest_data) < 50:
        print(Fore.RED + "Not enough data for backtesting (minimum 50 records required)")
        return
    
    # Initialize backtesting variables
    initial_balance = VIRTUAL_BALANCE
    current_balance = initial_balance
    bet_progression = config['betting_progression']
    bet_index = 0
    
    # Statistics tracking
    stats = {
        'total_periods': 0,
        'total_bets': 0,
        'winning_bets': 0,
        'losing_bets': 0,
        'skipped_periods': 0,
        'max_loss_streak': 0,
        'balance_history': []
    }
    
    # Initialize V2 Engine
    v2_engine = V2PolicyEngine(config)
    print(Fore.GREEN + "✓ V2 Policy Engine initialized for backtesting")
    
    # Process each period
    for i in range(35, len(backtest_data)):  # Start from index 35 to have enough history
        current_period = backtest_data[i]
        history_data = backtest_data[max(0, i-40):i]  # Use last 40 periods as history
        
        period_id = current_period['issueNumber']
        actual_number = int(current_period['number'])
        
        # Create features for prediction
        features_df = create_feature_dataframe(history_data)
        
        if features_df.empty:
            print(Fore.YELLOW + f"Period {period_id}: Skipping due to insufficient features")
            stats['skipped_periods'] += 1
            continue
        
        # Get V2 Engine decision
        last_row = features_df.iloc[-1].to_dict()
        should_bet, prediction_label = v2_engine.get_decision(last_row, bet_index)
        
        # Determine bet amount
        current_bet = bet_progression[min(bet_index, len(bet_progression) - 1)]
        
        # Evaluate prediction
        predicted_big = (prediction_label == "BESAR")
        actual_big = (actual_number >= 5)
        is_correct = (predicted_big == actual_big)
        
        stats['total_periods'] += 1
        
        if should_bet:
            stats['total_bets'] += 1
            
            if is_correct:
                current_balance += current_bet
                stats['winning_bets'] += 1
                bet_index = 0  # Reset loss streak
                result_str = Fore.GREEN + "WIN ✅"
            else:
                current_balance -= current_bet
                stats['losing_bets'] += 1
                bet_index += 1  # Increment loss streak
                result_str = Fore.RED + "LOSS ❌"
            
            stats['max_loss_streak'] = max(stats['max_loss_streak'], bet_index)
            
            print(f"Period {period_id[-4:]}: {actual_number} | Pred: {prediction_label} | Bet: {current_bet} | {result_str} | Balance: {current_balance:,.0f}")
        else:
            stats['skipped_periods'] += 1
            print(f"Period {period_id[-4:]}: {actual_number} | Pred: {prediction_label} | {Fore.YELLOW}SKIP ⚠️{Style.RESET_ALL} | Balance: {current_balance:,.0f}")
        
        stats['balance_history'].append(current_balance)
        
        # Show progress every 100 periods
        if stats['total_periods'] % 100 == 0:
            accuracy = (stats['winning_bets'] / max(stats['total_bets'], 1)) * 100
            print(Fore.CYAN + f"Progress: {stats['total_periods']} periods | Accuracy: {accuracy:.1f}% | Balance: {current_balance:,.0f}")
    
    # Final results
    print(Fore.CYAN + "\n" + "="*60)
    print(Fore.CYAN + "BACKTESTING RESULTS")
    print(Fore.CYAN + "="*60)
    
    total_profit = current_balance - initial_balance
    accuracy = (stats['winning_bets'] / max(stats['total_bets'], 1)) * 100
    
    print(f"Initial Balance: {initial_balance:,.0f}")
    print(f"Final Balance: {current_balance:,.0f}")
    print(f"Total Profit/Loss: {total_profit:+,.0f} ({(total_profit/initial_balance)*100:+.2f}%)")
    print(f"Total Periods: {stats['total_periods']}")
    print(f"Total Bets: {stats['total_bets']}")
    print(f"Winning Bets: {stats['winning_bets']}")
    print(f"Losing Bets: {stats['losing_bets']}")
    print(f"Skipped Periods: {stats['skipped_periods']}")
    print(f"Accuracy: {accuracy:.2f}%")
    print(f"Max Loss Streak: {stats['max_loss_streak']}")
    
    if stats['balance_history']:
        max_balance = max(stats['balance_history'])
        min_balance = min(stats['balance_history'])
        print(f"Max Balance: {max_balance:,.0f}")
        print(f"Min Balance: {min_balance:,.0f}")
        print(f"Max Drawdown: {max_balance - min_balance:,.0f}")

def main():
    global current_session_id, session_stats
    
    # Parse command line arguments
    parser = argparse.ArgumentParser(description='V2 Prediction Engine - Live or Backtest Mode')
    parser.add_argument('--mode', choices=['live', 'backtest'], default='live',
                       help='Run mode: live (default) or backtest')
    parser.add_argument('--data', type=str, 
                       default='d:/2025/GithubSpace/reinforcement-learning-game-agent-main/data/databaru_from_api.csv',
                       help='Path to CSV file for backtesting')
    parser.add_argument('--start-period', type=int, help='Start period for backtesting (optional)')
    parser.add_argument('--end-period', type=int, help='End period for backtesting (optional)')
    
    args = parser.parse_args()
    
    try:
        # Get the directory where this script is located
        script_dir = os.path.dirname(os.path.abspath(__file__))
        config_path = os.path.join(script_dir, 'config.yaml')
        
        with open(config_path, 'r') as f:
            config = yaml.safe_load(f)
        
        if args.mode == 'backtest':
            # Backtesting mode
            print(Fore.CYAN + f"Loading backtest data from: {args.data}")
            backtest_data = load_backtest_data(args.data)
            
            if backtest_data is None:
                print(Fore.RED + "Failed to load backtest data. Exiting.")
                return
            
            run_backtest(config, backtest_data, args.start_period, args.end_period)
            return
        
        # Live mode (original functionality)
        print(Fore.CYAN + "Mode: LIVE DEMO (Virtual Money Only)")
        
        # Use hardcoded token for data fetching
        print(Fore.CYAN + "Using hardcoded Bearer token for data access...")
        api_token = get_api_token()
        print(Fore.GREEN + "✓ API token loaded for demo mode")
        
        print(Fore.YELLOW + f"💰 Using Virtual Balance: {VIRTUAL_BALANCE:,.2f} (Demo Mode)")
        initial_balance = VIRTUAL_BALANCE
        
        bet_progression = config['betting_progression']
        
        v2_engine = V2PolicyEngine(config)
        print(Fore.CYAN + "V2 Policy Engine dan Konfigurasi berhasil dimuat.")
        
        # Start new database session
        current_session_id = v2_db.start_session(
            starting_balance=int(initial_balance),
            session_notes=f"V2 Live Session started at {datetime.datetime.now()}"
        )
        print(Fore.GREEN + f"Database session started (ID: {current_session_id})")
        
    except Exception as e:
        print(Fore.RED + f"Gagal memuat V2 Policy Engine atau Konfigurasi: {e}")
        return

    current_balance = initial_balance
    bet_index = 0
    current_bet = bet_progression[0]
    next_bet_type = "BESAR"
    
    display_history.clear()
    session_stats = {'total_bets': 0, 'winning_bets': 0, 'losing_bets': 0, 'skipped_periods': 0, 'max_loss_streak': 0}
    print(Fore.CYAN + "Memulai loop prediksi...")

    try:
        while True:
            try:
                api_start_time = time.time()
                print("Mendapatkan data histori...")
                data1 = response_GetNoaverageEmerdList(api_token)
                
                if not data1 or not data1.get('data') or not data1['data'].get('list'):
                    print(Fore.RED + "Gagal mendapatkan data histori. Mencoba lagi...")
                    time.sleep(10)
                    continue

                game_history = data1['data']['list']
                
                print("Mendapatkan periode game selanjutnya...")
                data2 = response_GetGameIssue(api_token)
                if not data2 or not data2.get('data'):
                    print(Fore.RED + "Gagal mendapatkan periode game selanjutnya. Mencoba lagi...")
                    time.sleep(10)
                    continue

                api_response_time = time.time() - api_start_time

                # --- VALIDASI KRONOLOGIS ---
                next_issue_number = data2['data']['issueNumber']
                latest_closed_issue = game_history[0]['issueNumber']

                try:
                    if int(next_issue_number) != int(latest_closed_issue) + 1:
                        print(Fore.RED + f"Data tidak sinkron! Periode terbaru: {latest_closed_issue}, Periode berikutnya: {next_issue_number}. Melewatkan siklus.")
                        time.sleep(10) # Tunggu sebentar agar API sinkron
                        continue
                except ValueError:
                    print(Fore.RED + "Format nomor periode tidak valid. Melewatkan siklus.")
                    time.sleep(10)
                    continue
                # --- AKHIR VALIDASI ---

                latest_game = game_history[0]
                issue_number, number_str = latest_game['issueNumber'], latest_game['number']
                number = int(number_str)

                # Log live game data to database
                v2_db.log_live_game_data(
                    period_id=issue_number,
                    number=number,
                    color=latest_game.get('colour'),
                    premium=latest_game.get('premium'),
                    api_response_time=api_response_time
                )

                # --- LOGIKA PENCATATAN DAN KEPUTUSAN BARU (FIXED) ---
                # Evaluasi hasil dari taruhan periode SEBELUMNYA JIKA ada taruhan
                if len(display_history) > 0:
                    is_loss = (next_bet_type == "BESAR" and number < 5) or \
                              (next_bet_type == "KECIL" and number >= 5)
                else:
                    is_loss = False  # No previous bet to evaluate

                # Check if previous decision was actually a bet (not a skip)
                previous_was_bet = False
                if len(display_history) > 0:
                    last_entry = display_history[-1]
                    previous_was_bet = "SKIP" not in last_entry and "NO BET" not in last_entry

                # CRITICAL FIX: Only update loss streak when actual bets were placed
                # Following V2 Engine @experiment logic exactly
                if previous_was_bet:  # Only update streak for actual bets
                    if is_loss:
                        bet_index += 1  # Increment loss streak
                    else:
                        bet_index = 0   # Reset loss streak on win
                # If previous was SKIP: bet_index stays the same (no change)

                # Calculate next bet amount based on current bet_index
                if bet_index >= len(bet_progression):
                    bet_index = len(bet_progression) - 1
                next_bet_amount = bet_progression[bet_index]

                # Store previous balance for comparison
                previous_balance = current_balance

                # UPDATE BALANCE FROM PREVIOUS BET RESULT (if there was a bet)
                if previous_was_bet:  # Only update balance if previous was an actual bet
                    # Update virtual balance
                    if is_loss:
                        current_balance -= current_bet
                        session_stats['losing_bets'] += 1
                    else:
                        current_balance += current_bet
                        session_stats['winning_bets'] += 1
                    
                    session_stats['total_bets'] += 1

                # Buat prediksi BARU untuk periode selanjutnya
                print("Membuat fitur untuk V2 Engine...")
                features_df = create_feature_dataframe(game_history)
                
                # MAKE ENHANCED BETTING DECISION FOR NEXT PERIOD BEFORE PLACING BET
                if features_df.empty:
                    print(Fore.YELLOW + "DataFrame fitur kosong, menggunakan prediksi acak.")
                    should_bet, prediction_label = True, random.choice(["BESAR", "KECIL"])
                    regime_detected = "unknown"
                    feature_context = {}
                    pattern_analysis = {}
                else:
                    last_row = features_df.iloc[-1].to_dict()
                    print(Fore.MAGENTA + f"Meminta keputusan dari Enhanced V2 Engine (Loss Streak: {bet_index})...")
                    should_bet, prediction_label = v2_engine.get_decision(last_row, bet_index)
                    
                    # Get enhanced prediction dengan pattern analysis
                    prediction_result = v2_engine.get_prediction(last_row, bet_index)
                    pattern_analysis = prediction_result  # The result IS the pattern analysis
                    
                    # Detect regime for logging
                    regime_detected = v2_engine.controller.detect_regime(last_row)
                    feature_context = last_row

                # Log Enhanced V2 decision to database
                decision_type = "BET" if should_bet else "SKIP"
                v2_db.log_v2_decision(
                    period_id=next_issue_number,
                    decision_type=decision_type,
                    prediction=prediction_label,
                    loss_streak=bet_index,
                    adaptive_cap=v2_engine.controller.choose_cap(feature_context, bet_index) if feature_context else 6,
                    regime_detected=regime_detected,
                    level4_guard_active=v2_engine.controller.level4_continuation_guard(feature_context, bet_index) if feature_context else False,
                    feature_context=feature_context
                )
                
                # Log pattern analysis jika tersedia
                if pattern_analysis and 'confidence' in pattern_analysis:
                    print(Fore.CYAN + f"Pattern Analysis: Confidence={pattern_analysis.get('confidence', 0.5):.3f}, "
                                     f"Matched={pattern_analysis.get('pattern_matched', True)}, "
                                     f"Risk={pattern_analysis.get('risk_assessment', 'medium')}")
                    if pattern_analysis.get('fallback_used', False):
                        print(Fore.YELLOW + "⚠️ Fallback pattern digunakan untuk prediksi ini")

                # Update session stats
                session_stats['max_loss_streak'] = max(session_stats['max_loss_streak'], bet_index)

                # RECORD PREVIOUS PERIOD RESULT IN HISTORY
                if len(display_history) > 0:  # Only if there's a previous period to update
                    if not previous_was_bet:
                        # Previous was skipped - show SKIP result
                        result_display = "SKIP⚠️"
                        session_stats['skipped_periods'] += 1
                    else:
                        # Previous was a bet - show WIN/LOSS
                        if is_loss:
                            result_display = "MIN☑️"
                        else:
                            result_display = "WIN✅"
                    
                    # Update the last entry with actual result AND actual number
                    last_entry_parts = display_history[-1].split("│")
                    if len(last_entry_parts) >= 4:
                        # Update both the actual number (column 1) and result (column 3)
                        last_entry_parts[1] = f" {number_str:<4} "
                        last_entry_parts[3] = f" {result_display} "
                        display_history[-1] = "│".join(last_entry_parts)
                # SET UP FOR NEXT PERIOD
                current_bet = next_bet_amount
                next_bet_type = prediction_label

                # DISPLAY WHAT WILL HAPPEN NEXT PERIOD
                if should_bet:
                    # Place the virtual bet
                    bet_result = place_virtual_bet(current_bet, next_bet_type)
                    
                    if bet_result['success']:
                        bet_display = f"({next_bet_type[0]}){current_bet}"
                        confidence_indicator = "🎯" if pattern_analysis.get('confidence', 0.5) > 0.8 else "📊"
                        print(Fore.GREEN + f"Enhanced V2 Engine memutuskan: [DEMO] BERTARUH {current_bet} pada {next_bet_type} {confidence_indicator}")
                        if pattern_analysis.get('fallback_used', False):
                            print(Fore.YELLOW + "⚠️ Menggunakan fallback pattern untuk prediksi ini")
                    else:
                        print(Fore.RED + f"Virtual betting failed. Treating as SKIP.")
                        should_bet = False
                        bet_display = f"(SKIP)BET_FAILED"
                else:
                    bet_display = f"(SKIP)NO_BET"
                    skip_reason = "Enhanced Guard" if 'enhanced_level4_guard' in str(should_bet) else "Cap Limit"
                    print(Fore.RED + f"Enhanced V2 Engine memutuskan: JANGAN BERTARUH ({skip_reason}) (Prediksi: {prediction_label})")
                # ADD NEXT PERIOD TO HISTORY (will be updated with result later)
                display_history.append(f"{next_issue_number[-4:]:<4} │ ????<4 │ {bet_display:<11} │ WAIT⏳")
                
                # Log prediction for next period to database
                v2_db.log_prediction_result(
                    period_id=next_issue_number,
                    predicted_outcome=prediction_label,
                    actual_number=-1,  # Unknown yet
                    bet_amount=current_bet if should_bet else 0,  # 0 when skipping
                    balance_before=int(current_balance),
                    balance_after=int(current_balance),  # Will be updated next cycle
                    confidence_regime=regime_detected,
                    loss_streak=bet_index,
                    adaptive_cap=v2_engine.controller.choose_cap(feature_context, bet_index) if feature_context else 6,
                    should_bet=should_bet
                )

                if len(display_history) > 25:
                    display_history.pop(0)

                # Dapatkan nomor periode berikutnya untuk ditampilkan
                next_issue_number = data2['data']['issueNumber'] if data2 and data2.get('data') else "????"

                # Get live performance stats for display
                live_stats = v2_db.get_live_performance_stats(hours=24)
                
                # Use virtual balance for display
                display_balance = current_balance
                balance_source = "Virtual"
                print(Fore.BLUE + f"💰 Using {balance_source} balance: {display_balance}")

                history_message = "\n".join([
                    "┌────────┬─────┬───────────┬─────┐",
                    "│ Perio  │ Data│ Betting   │ L/W │",
                    "├────────┼─────┼───────────┼─────┤",
                    * [f"│ {record} │" for record in display_history],
                    "└────────┴─────┴───────────┴─────┘"
                ])
                
                # Enhanced prediction message with database stats
                bet_action = "BETTING" if should_bet else "SKIPPING"
                # Enhanced prediction message dengan hybrid pattern info
                confidence_display = f"{pattern_analysis.get('confidence', 0.5):.3f}" if pattern_analysis else "N/A"
                pattern_status = "🎯" if pattern_analysis.get('pattern_matched', True) else "🔍"
                fallback_indicator = "⚠️FB" if pattern_analysis.get('fallback_used', False) else ""
                
                prediction_message = "\n".join([
                    "📍55FIVE 1M ENHANCED V2 ENGINE📍",
                    f"📶 Next Period: {next_issue_number[-4:]} 👉 {next_bet_type} {pattern_status}",
                    f"⚡ Decision: {bet_action} ({current_bet if should_bet else 'NO BET'}) {fallback_indicator}",
                    f"💰 Balance: {display_balance}",
                    f"📊 Accuracy 24h: {live_stats.get('accuracy_percentage', 0):.1f}%",
                    f"🎯 Regime: {regime_detected.upper()} | Confidence: {confidence_display}",
                    f"📈 Session: W{session_stats['winning_bets']}/L{session_stats['losing_bets']}/S{session_stats['skipped_periods']}"
                ])
            
                print("\n" + Fore.YELLOW + "--- Riwayat 55FIVE WINGO 1M ---")
                print(Fore.GREEN + history_message)
                print(Fore.CYAN + prediction_message)

                # --- LOGIKA TUNGGU PRESISI ---
                now = datetime.datetime.now()
                # Hitung detik yang tersisa hingga menit berikutnya (detik ke-0)
                wait_seconds = 60.0 - (now.second + now.microsecond / 1_000_000)
                if wait_seconds > 0:
                    print(f"Menunggu {wait_seconds:.1f} detik hingga periode berikutnya...")
                    time.sleep(wait_seconds)
                
            except Exception as e:
                print(Fore.RED + f"Terjadi error tidak terduga: {e}")
                import traceback
                traceback.print_exc()
                print("Mencoba lagi dalam 10 detik...")
                time.sleep(10)
    
    except KeyboardInterrupt:
        print(Fore.YELLOW + "\nMenghentikan session...")
        
        # End database session
        if current_session_id:
            v2_db.end_session(
                session_id=current_session_id,
                ending_balance=int(current_balance),
                total_bets=session_stats['total_bets'],
                winning_bets=session_stats['winning_bets'],
                losing_bets=session_stats['losing_bets'],
                skipped_periods=session_stats['skipped_periods'],
                max_loss_streak=session_stats['max_loss_streak']
            )
            
            print(Fore.GREEN + f"Session berakhir. Total profit/loss: {current_balance - initial_balance}")
            
            # Show final stats
            final_stats = v2_db.get_live_performance_stats(hours=24)
            print(Fore.CYAN + f"Statistik akhir: {final_stats}")

if __name__ == "__main__":
    main()