"""
V2 Analytics Dashboard

Real-time analytics and performance monitoring for the V2 live prediction engine.
"""

import sys
import os
import sqlite3
from datetime import datetime, timedelta
from colorama import init, Fore, Style

# Add the branch directory to the path
sys.path.append(os.path.dirname(__file__))

from database_manager import v2_db

# Initialize colorama
init(autoreset=True)

def show_session_summary():
    """Display summary of recent sessions."""
    print(Fore.CYAN + "📊 V2 Engine Session Summary")
    print("=" * 50)
    
    try:
        # Get the most recent session
        with sqlite3.connect(v2_db.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT * FROM v2_sessions 
                ORDER BY session_start DESC 
                LIMIT 5
            """)
            
            sessions = [dict(row) for row in cursor.fetchall()]
            
            if not sessions:
                print(Fore.YELLOW + "No sessions found in database.")
                return
            
            for session in sessions:
                status = "🟢 Active" if session['session_end'] is None else "🔴 Completed"
                start_time = datetime.fromisoformat(session['session_start']).strftime("%Y-%m-%d %H:%M:%S")
                
                print(f"\n📅 Session ID: {session['id']} - {status}")
                print(f"   Start: {start_time}")
                if session['session_end']:
                    end_time = datetime.fromisoformat(session['session_end']).strftime("%Y-%m-%d %H:%M:%S")
                    print(f"   End: {end_time}")
                
                ending_balance_str = f"{session['ending_balance']:,}" if session['ending_balance'] is not None else "Active"
                print(f"   💰 Balance: {session['starting_balance']:,} → {ending_balance_str}")
                if session['total_profit_loss']:
                    profit_color = Fore.GREEN if session['total_profit_loss'] > 0 else Fore.RED
                    print(f"   📈 P/L: {profit_color}{session['total_profit_loss']:,}")
                
                if session['total_bets']:
                    win_rate = (session['winning_bets'] / session['total_bets']) * 100 if session['total_bets'] > 0 else 0
                    print(f"   🎯 Bets: {session['total_bets']} (W:{session['winning_bets']} L:{session['losing_bets']} S:{session['skipped_periods']})")
                    print(f"   📊 Win Rate: {win_rate:.1f}%")
                    print(f"   ⚠️ Max Loss Streak: {session['max_loss_streak']}")
                
    except Exception as e:
        print(Fore.RED + f"Error retrieving session data: {e}")

def calculate_real_time_loss_streak():
    """Calculate the current ongoing loss streak across all sessions."""
    try:
        with sqlite3.connect(v2_db.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            
            # Get recent predictions ordered by timestamp DESC to find current streak
            cursor.execute("""
                SELECT is_correct, should_bet
                FROM v2_predictions 
                WHERE should_bet = 1  -- Only count actual bets
                ORDER BY timestamp DESC 
                LIMIT 50
            """)
            
            predictions = [dict(row) for row in cursor.fetchall()]
            
            if not predictions:
                return 0, 0  # current_streak, max_historical
            
            # Calculate current ongoing loss streak
            current_loss_streak = 0
            for pred in predictions:
                if not pred['is_correct']:  # Loss
                    current_loss_streak += 1
                else:  # Win - streak broken
                    break
            
            # Calculate max historical loss streak from all data
            cursor.execute("""
                SELECT is_correct
                FROM v2_predictions 
                WHERE should_bet = 1  -- Only count actual bets
                ORDER BY timestamp ASC
            """)
            
            all_predictions = [dict(row) for row in cursor.fetchall()]
            
            max_loss_streak = 0
            temp_streak = 0
            
            for pred in all_predictions:
                if not pred['is_correct']:  # Loss
                    temp_streak += 1
                    max_loss_streak = max(max_loss_streak, temp_streak)
                else:  # Win
                    temp_streak = 0
            
            return current_loss_streak, max_loss_streak
            
    except Exception as e:
        print(Fore.RED + f"Error calculating loss streak: {e}")
        return 0, 0

def show_recent_predictions():
    """Display recent predictions with outcomes."""
    print(Fore.CYAN + "\n🎯 Recent Predictions")
    print("=" * 50)
    
    try:
        recent = v2_db.get_recent_predictions(10)
        
        if not recent:
            print(Fore.YELLOW + "No recent predictions found.")
            return
            
        print("Period     | Pred | Actual | Result | Bet Amount | P/L")
        print("-" * 55)
        
        for pred in recent:
            period_short = pred['period_id'][-6:] if len(pred['period_id']) > 6 else pred['period_id']
            result_emoji = "✅" if pred['is_correct'] else "❌"
            bet_status = "🎯" if pred['should_bet'] else "⏭️"
            
            profit_loss = pred['profit_loss'] or 0
            pl_color = Fore.GREEN if profit_loss > 0 else (Fore.RED if profit_loss < 0 else "")
            
            print(f"{period_short:<10} | {pred['predicted_outcome']:<4} | {pred['actual_number']:<6} | {result_emoji}{bet_status:<3} | {pred['bet_amount']:>8,} | {pl_color}{profit_loss:>6,}")
            
    except Exception as e:
        print(Fore.RED + f"Error retrieving recent predictions: {e}")

def show_loss_streak_analysis():
    """Display comprehensive loss streak analysis - the main focus."""
    print(Fore.CYAN + "\n⚠️ LOSS STREAK ANALYSIS (PRIMARY FOCUS)")
    print("=" * 60)
    
    try:
        current_streak, max_historical = calculate_real_time_loss_streak()
        
        # Status indicators
        if current_streak == 0:
            streak_status = Fore.GREEN + "✅ NO ACTIVE LOSS STREAK"
        elif current_streak <= 2:
            streak_status = Fore.YELLOW + f"⚠️ ACTIVE LOSS STREAK: {current_streak}"
        elif current_streak <= 4:
            streak_status = Fore.RED + f"🚨 CRITICAL LOSS STREAK: {current_streak}"
        else:
            streak_status = Fore.RED + Style.BRIGHT + f"🔴 EMERGENCY: LOSS STREAK {current_streak} (EXCEEDS V2 TARGET)"
        
        print(f"📊 Current Active Loss Streak: {current_streak}")
        print(f"📈 Maximum Historical Loss Streak: {max_historical}")
        print(f"🎯 V2 Target Limit: ≤4 consecutive losses")
        print(f"📍 Status: {streak_status}")
        
        # Risk assessment
        if max_historical > 4:
            print(Fore.RED + f"⛔ WARNING: Historical max ({max_historical}) exceeds V2 target (≤4)")
            print(Fore.RED + "🔧 RECOMMENDATION: Review V2 adaptive cap logic and Level4 guard")
        else:
            print(Fore.GREEN + f"✅ System performing within V2 limits (max: {max_historical} ≤ 4)")
        
    except Exception as e:
        print(Fore.RED + f"Error in loss streak analysis: {e}")

def show_database_info():
    """Display database information."""
    print(Fore.CYAN + "\n💾 Database Information")
    print("=" * 50)
    
    try:
        file_size = os.path.getsize(v2_db.db_path) / 1024  # KB
        print(f"📁 Database: {v2_db.db_path}")
        print(f"📊 Size: {file_size:.1f} KB")
        
        with sqlite3.connect(v2_db.db_path) as conn:
            cursor = conn.cursor()
            
            # Count records in each table
            tables = [
                'v2_predictions', 'v2_decisions', 'live_game_data', 
                'v2_sessions', 'v2_analytics_cache'
            ]
            
            for table in tables:
                cursor.execute(f"SELECT COUNT(*) FROM {table}")
                count = cursor.fetchone()[0]
                print(f"   {table}: {count:,} records")
                
    except Exception as e:
        print(Fore.RED + f"Error retrieving database info: {e}")

def main():
    """Main dashboard function focused on loss streak monitoring."""
    print(Fore.YELLOW + "🚀 V2 Live Prediction Engine - Loss Streak Analytics Dashboard")
    print(Fore.YELLOW + "=" * 75)
    print(f"📅 Generated at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(Fore.CYAN + "\n🎯 PRIMARY FOCUS: Loss Streak Monitoring & Risk Assessment")
    
    try:
        # 1. MOST IMPORTANT: Real-time loss streak analysis
        show_loss_streak_analysis()
        
        # 2. Session summary with loss streak focus
        show_session_summary()
        
        # 3. Recent predictions with loss context
        show_recent_predictions()
        
        # 4. Database info
        show_database_info()
        
        # Final risk assessment
        current_streak, max_historical = calculate_real_time_loss_streak()
        print(Fore.CYAN + "\n🔍 RISK ASSESSMENT SUMMARY")
        print("=" * 40)
        
        if current_streak == 0:
            print(Fore.GREEN + "✅ SYSTEM STATUS: HEALTHY (No active loss streak)")
        elif current_streak <= 4:
            print(Fore.YELLOW + f"⚠️ SYSTEM STATUS: MONITORING (Active streak: {current_streak})")
        else:
            print(Fore.RED + Style.BRIGHT + f"🔴 SYSTEM STATUS: EMERGENCY (Streak {current_streak} > V2 target)")
        
        print(Fore.GREEN + "\n✅ Loss Streak Dashboard completed successfully!")
        
    except Exception as e:
        print(Fore.RED + f"Dashboard error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()