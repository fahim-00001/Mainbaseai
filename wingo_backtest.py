"""
Wingo Backtesting Engine - Strategy Simulation & Profit Analysis
Tests various betting strategies against historical data.
"""

import pandas as pd
import numpy as np
from pathlib import Path
from dataclasses import dataclass
from typing import List, Dict, Tuple
import matplotlib.pyplot as plt

# Configuration
DATA_FILE = Path(r"d:\2026\Antigravity\databaru_from_api (3).csv")
OUTPUT_DIR = Path(r"d:\2026\Antigravity\backtest_output")
OUTPUT_DIR.mkdir(exist_ok=True)

@dataclass
class BetResult:
    round_id: int
    strategy: str
    bet_type: str
    bet_amount: int
    actual_result: int
    won: bool
    payout: int
    balance_after: int

class WingoBacktester:
    """Backtesting engine for Wingo betting strategies."""
    
    # Payout multipliers (typical Wingo)
    PAYOUTS = {
        'number': 9.0,       # Exact number match (adjusted for house edge)
        'big_small': 2.0,    # Big/Small correct
        'color_rg': 2.0,     # Red or Green correct
        'color_v': 4.5,      # Violet correct (0 or 5)
    }
    
    def __init__(self, initial_balance: int = 100000):
        self.initial_balance = initial_balance
        self.balance = initial_balance
        self.history: List[BetResult] = []
        self.df = None
        
    def load_data(self):
        """Load historical data."""
        self.df = pd.read_csv(DATA_FILE)
        self.df.columns = ['Period', 'Number', 'BigSmall', 'Color', 'Premium']
        self.df['Number'] = self.df['Number'].astype(int)
        self.df['IsBig'] = (self.df['Number'] >= 5).astype(int)
        self.df['IsGreen'] = self.df['Color'].str.contains('green', case=False, na=False).astype(int)
        print(f"✅ Loaded {len(self.df):,} rounds")
        return self
    
    def reset(self):
        """Reset balance and history."""
        self.balance = self.initial_balance
        self.history = []
        
    def place_bet(self, round_idx: int, bet_type: str, prediction: any, 
                  bet_amount: int, strategy_name: str) -> BetResult:
        """Place a bet and record result."""
        if bet_amount > self.balance:
            bet_amount = self.balance
        if bet_amount <= 0:
            return None
            
        row = self.df.iloc[round_idx]
        actual = row['Number']
        won = False
        payout = 0
        
        # Determine win
        if bet_type == 'number':
            won = (prediction == actual)
            payout = int(bet_amount * self.PAYOUTS['number']) if won else 0
        elif bet_type == 'big_small':
            actual_bs = 'Big' if actual >= 5 else 'Small'
            won = (prediction == actual_bs)
            # Violet numbers (0, 5) lose half bet on Big/Small
            if actual in [0, 5] and not won:
                payout = -bet_amount // 2  # Lose half
            else:
                payout = int(bet_amount * self.PAYOUTS['big_small'] - bet_amount) if won else -bet_amount
        elif bet_type == 'color':
            colors = row['Color'].lower()
            if prediction.lower() == 'violet':
                won = 'violet' in colors
                payout = int(bet_amount * self.PAYOUTS['color_v'] - bet_amount) if won else -bet_amount
            else:
                won = prediction.lower() in colors
                if actual in [0, 5] and not won:
                    payout = -bet_amount // 2
                else:
                    payout = int(bet_amount * self.PAYOUTS['color_rg'] - bet_amount) if won else -bet_amount
        
        self.balance += payout
        
        result = BetResult(
            round_id=round_idx,
            strategy=strategy_name,
            bet_type=bet_type,
            bet_amount=bet_amount,
            actual_result=actual,
            won=won,
            payout=payout,
            balance_after=self.balance
        )
        self.history.append(result)
        return result
    
    # ==================== STRATEGIES ====================
    
    def strategy_flat_big_small(self, bet_per_round: int = 1000, 
                                 start_idx: int = 100, prediction: str = 'Big'):
        """Flat betting on Big or Small."""
        self.reset()
        for i in range(start_idx, len(self.df)):
            if self.balance < bet_per_round:
                break
            self.place_bet(i, 'big_small', prediction, bet_per_round, 'Flat_BS')
        return self._summarize('Flat Big/Small')
    
    def strategy_martingale_bs(self, base_bet: int = 1000, max_bet: int = 64000,
                                start_idx: int = 100):
        """Martingale on Big/Small - double after loss."""
        self.reset()
        current_bet = base_bet
        prediction = 'Big'
        
        for i in range(start_idx, len(self.df)):
            if self.balance < current_bet:
                break
            
            bet_amount = min(current_bet, self.balance, max_bet)
            result = self.place_bet(i, 'big_small', prediction, bet_amount, 'Martingale_BS')
            
            if result and result.won:
                current_bet = base_bet
            else:
                current_bet = min(current_bet * 2, max_bet)
                
        return self._summarize('Martingale Big/Small')
    
    def strategy_anti_martingale_bs(self, base_bet: int = 1000, max_bet: int = 16000,
                                     start_idx: int = 100):
        """Anti-Martingale - double after win, reset after loss."""
        self.reset()
        current_bet = base_bet
        prediction = 'Big'
        
        for i in range(start_idx, len(self.df)):
            if self.balance < current_bet:
                break
            
            bet_amount = min(current_bet, self.balance, max_bet)
            result = self.place_bet(i, 'big_small', prediction, bet_amount, 'AntiMartingale_BS')
            
            if result and result.won:
                current_bet = min(current_bet * 2, max_bet)
            else:
                current_bet = base_bet
                
        return self._summarize('Anti-Martingale Big/Small')
    
    def strategy_streak_follow(self, base_bet: int = 1000, streak_threshold: int = 3,
                               start_idx: int = 100):
        """Follow streaks - bet on continuation after N same results."""
        self.reset()
        
        for i in range(start_idx, len(self.df)):
            if self.balance < base_bet:
                break
            
            # Check recent streak
            recent = self.df.iloc[max(0, i-streak_threshold):i]
            if len(recent) < streak_threshold:
                continue
                
            is_big_streak = all(recent['IsBig'] == 1)
            is_small_streak = all(recent['IsBig'] == 0)
            
            if is_big_streak:
                self.place_bet(i, 'big_small', 'Big', base_bet, 'StreakFollow')
            elif is_small_streak:
                self.place_bet(i, 'big_small', 'Small', base_bet, 'StreakFollow')
                
        return self._summarize('Streak Follow')
    
    def strategy_streak_reverse(self, base_bet: int = 1000, streak_threshold: int = 4,
                                start_idx: int = 100):
        """Mean reversion - bet against streaks."""
        self.reset()
        
        for i in range(start_idx, len(self.df)):
            if self.balance < base_bet:
                break
            
            # Check recent streak
            recent = self.df.iloc[max(0, i-streak_threshold):i]
            if len(recent) < streak_threshold:
                continue
                
            is_big_streak = all(recent['IsBig'] == 1)
            is_small_streak = all(recent['IsBig'] == 0)
            
            if is_big_streak:
                self.place_bet(i, 'big_small', 'Small', base_bet, 'StreakReverse')
            elif is_small_streak:
                self.place_bet(i, 'big_small', 'Big', base_bet, 'StreakReverse')
                
        return self._summarize('Streak Reverse (Mean Reversion)')
    
    def strategy_markov_predictor(self, base_bet: int = 1000, start_idx: int = 500):
        """Use Markov transition probabilities to predict."""
        self.reset()
        
        # Build transition matrix from first 500 rounds
        train_data = self.df.iloc[:start_idx]
        transitions = np.zeros((10, 10))
        
        for i in range(len(train_data) - 1):
            current = train_data.iloc[i]['Number']
            next_num = train_data.iloc[i+1]['Number']
            transitions[current, next_num] += 1
        
        # Normalize
        row_sums = transitions.sum(axis=1, keepdims=True)
        trans_probs = np.divide(transitions, row_sums, where=row_sums!=0)
        
        for i in range(start_idx, len(self.df)):
            if self.balance < base_bet:
                break
            
            last_num = self.df.iloc[i-1]['Number']
            probs = trans_probs[last_num]
            
            # Bet on Big if sum of Big number probs > 50%
            big_prob = probs[5:].sum()
            prediction = 'Big' if big_prob > 0.5 else 'Small'
            
            self.place_bet(i, 'big_small', prediction, base_bet, 'Markov')
            
        return self._summarize('Markov Predictor')
    
    def strategy_gap_hunter(self, base_bet: int = 1000, gap_threshold: float = 1.8,
                            start_idx: int = 500):
        """Bet on numbers that are overdue based on gap analysis."""
        self.reset()
        
        # Track gaps
        expected_gap = len(self.df) / 10 / 10  # rough estimate
        
        for i in range(start_idx, len(self.df)):
            if self.balance < base_bet:
                break
            
            # Calculate current gaps
            recent = self.df.iloc[max(0, i-200):i]
            last_seen = {}
            for j, row in recent.iterrows():
                last_seen[row['Number']] = j
            
            # Find most overdue
            current_gaps = {}
            for num in range(10):
                if num in last_seen:
                    current_gaps[num] = i - last_seen[num]
                else:
                    current_gaps[num] = 200
            
            # Get most overdue number
            overdue_num = max(current_gaps, key=current_gaps.get)
            gap_ratio = current_gaps[overdue_num] / 20  # Expected gap ~20
            
            if gap_ratio > gap_threshold:
                # Bet Big/Small based on overdue number
                prediction = 'Big' if overdue_num >= 5 else 'Small'
                self.place_bet(i, 'big_small', prediction, base_bet, 'GapHunter')
                
        return self._summarize('Gap Hunter')
    
    def strategy_sniper(self, base_bet: int = 2000, confidence_threshold: float = 0.6,
                        start_idx: int = 500):
        """
        Sniper strategy - only bet when multiple signals align.
        Combines: streak, gap, and Markov signals.
        """
        self.reset()
        
        # Build Markov matrix
        train_data = self.df.iloc[:start_idx]
        transitions = np.zeros((10, 10))
        for i in range(len(train_data) - 1):
            transitions[train_data.iloc[i]['Number'], train_data.iloc[i+1]['Number']] += 1
        row_sums = transitions.sum(axis=1, keepdims=True)
        trans_probs = np.divide(transitions, row_sums, where=row_sums!=0)
        
        for i in range(start_idx, len(self.df)):
            if self.balance < base_bet:
                break
            
            signals = {'Big': 0, 'Small': 0}
            
            # Signal 1: Markov
            last_num = self.df.iloc[i-1]['Number']
            big_prob = trans_probs[last_num][5:].sum()
            if big_prob > 0.55:
                signals['Big'] += 1
            elif big_prob < 0.45:
                signals['Small'] += 1
            
            # Signal 2: Recent trend (last 10)
            recent = self.df.iloc[i-10:i]
            big_ratio = recent['IsBig'].mean()
            if big_ratio > 0.6:
                signals['Big'] += 1
            elif big_ratio < 0.4:
                signals['Small'] += 1
            
            # Signal 3: Streak reversal check (after 3+ streak)
            last_3 = self.df.iloc[i-3:i]
            if all(last_3['IsBig'] == 1):
                signals['Small'] += 0.5  # Weak reversal signal
            elif all(last_3['IsBig'] == 0):
                signals['Big'] += 0.5
            
            # Only bet if confidence is high
            total = signals['Big'] + signals['Small']
            if total > 0:
                confidence = max(signals.values()) / (total + 1)
                if confidence >= confidence_threshold:
                    prediction = 'Big' if signals['Big'] > signals['Small'] else 'Small'
                    self.place_bet(i, 'big_small', prediction, base_bet, 'Sniper')
                    
        return self._summarize('Sniper (Multi-Signal)')
    
    def _summarize(self, strategy_name: str) -> Dict:
        """Generate strategy summary."""
        if not self.history:
            return {'strategy': strategy_name, 'total_bets': 0, 'error': 'No bets placed'}
        
        wins = sum(1 for h in self.history if h.won)
        total = len(self.history)
        total_wagered = sum(h.bet_amount for h in self.history)
        net_pnl = self.balance - self.initial_balance
        
        # Find max drawdown
        balances = [self.initial_balance] + [h.balance_after for h in self.history]
        peak = balances[0]
        max_drawdown = 0
        for b in balances:
            if b > peak:
                peak = b
            drawdown = (peak - b) / peak * 100
            max_drawdown = max(max_drawdown, drawdown)
        
        return {
            'strategy': strategy_name,
            'total_bets': total,
            'wins': wins,
            'losses': total - wins,
            'win_rate': wins / total * 100 if total > 0 else 0,
            'total_wagered': total_wagered,
            'net_pnl': net_pnl,
            'roi': net_pnl / total_wagered * 100 if total_wagered > 0 else 0,
            'final_balance': self.balance,
            'max_drawdown': max_drawdown,
            'min_balance': min(balances),
            'max_balance': max(balances),
        }

def run_all_strategies():
    """Run and compare all strategies."""
    print("\n" + "🎰" * 30)
    print("     WINGO BACKTESTING ENGINE")
    print("🎰" * 30)
    
    bt = WingoBacktester(initial_balance=100000)
    bt.load_data()
    
    results = []
    
    print("\n📊 Running Strategies...")
    print("-" * 80)
    
    # Run all strategies
    strategies = [
        ('Flat Big', lambda: bt.strategy_flat_big_small(1000, 100, 'Big')),
        ('Flat Small', lambda: bt.strategy_flat_big_small(1000, 100, 'Small')),
        ('Martingale BS', lambda: bt.strategy_martingale_bs(1000, 64000, 100)),
        ('Anti-Martingale', lambda: bt.strategy_anti_martingale_bs(1000, 16000, 100)),
        ('Streak Follow', lambda: bt.strategy_streak_follow(1000, 3, 100)),
        ('Streak Reverse', lambda: bt.strategy_streak_reverse(1000, 4, 100)),
        ('Markov Predictor', lambda: bt.strategy_markov_predictor(1000, 500)),
        ('Gap Hunter', lambda: bt.strategy_gap_hunter(1000, 1.8, 500)),
        ('Sniper', lambda: bt.strategy_sniper(2000, 0.55, 500)),
    ]
    
    for name, strategy_fn in strategies:
        result = strategy_fn()
        results.append(result)
        
        emoji = "🟢" if result['net_pnl'] > 0 else "🔴"
        print(f"{emoji} {result['strategy']:<30} | Bets: {result['total_bets']:>6} | "
              f"Win%: {result['win_rate']:>5.1f}% | PnL: {result['net_pnl']:>+10,} | "
              f"ROI: {result['roi']:>+6.2f}%")
    
    # Display best strategy
    print("\n" + "=" * 80)
    best = max(results, key=lambda x: x['net_pnl'])
    print(f"\n🏆 BEST STRATEGY: {best['strategy']}")
    print(f"   Net P&L: {best['net_pnl']:+,}")
    print(f"   Win Rate: {best['win_rate']:.1f}%")
    print(f"   ROI: {best['roi']:+.2f}%")
    print(f"   Max Drawdown: {best['max_drawdown']:.1f}%")
    print(f"   Final Balance: {best['final_balance']:,}")
    
    # Generate chart for best strategy
    generate_equity_curve(bt, best['strategy'])
    
    # Save results
    results_df = pd.DataFrame(results)
    results_df.to_csv(OUTPUT_DIR / 'backtest_results.csv', index=False)
    print(f"\n📁 Results saved to: {OUTPUT_DIR / 'backtest_results.csv'}")
    
    print("\n" + "=" * 80)
    print("⚠️  DISCLAIMER: Past performance does NOT guarantee future results.")
    print("   Gambling involves risk. Play responsibly.")
    print("=" * 80)
    
    return results

def generate_equity_curve(bt: WingoBacktester, strategy_name: str):
    """Generate equity curve for a strategy."""
    # Re-run the best strategy to get history
    if 'Sniper' in strategy_name:
        bt.strategy_sniper(2000, 0.55, 500)
    elif 'Markov' in strategy_name:
        bt.strategy_markov_predictor(1000, 500)
    elif 'Anti-Martingale' in strategy_name:
        bt.strategy_anti_martingale_bs(1000, 16000, 100)
    else:
        bt.strategy_flat_big_small(1000, 100, 'Big')
    
    if not bt.history:
        return
    
    plt.style.use('dark_background')
    fig, axes = plt.subplots(2, 1, figsize=(14, 8))
    
    balances = [bt.initial_balance] + [h.balance_after for h in bt.history]
    
    # Equity curve
    axes[0].plot(balances, color='#22c55e' if balances[-1] > bt.initial_balance else '#ef4444', linewidth=1)
    axes[0].axhline(y=bt.initial_balance, color='yellow', linestyle='--', alpha=0.5)
    axes[0].fill_between(range(len(balances)), bt.initial_balance, balances, 
                         alpha=0.3, color='#22c55e' if balances[-1] > bt.initial_balance else '#ef4444')
    axes[0].set_title(f'Equity Curve - {strategy_name}', fontweight='bold', fontsize=14)
    axes[0].set_xlabel('Bet Number')
    axes[0].set_ylabel('Balance')
    axes[0].grid(alpha=0.2)
    
    # Rolling win rate
    window = 100
    wins = [1 if h.won else 0 for h in bt.history]
    rolling_wr = pd.Series(wins).rolling(window).mean() * 100
    axes[1].plot(rolling_wr, color='#3b82f6', linewidth=1)
    axes[1].axhline(y=50, color='yellow', linestyle='--', alpha=0.5)
    axes[1].set_title(f'Rolling {window} Win Rate', fontweight='bold')
    axes[1].set_xlabel('Bet Number')
    axes[1].set_ylabel('Win Rate %')
    axes[1].set_ylim(30, 70)
    axes[1].grid(alpha=0.2)
    
    plt.tight_layout()
    output_path = OUTPUT_DIR / 'equity_curve.png'
    plt.savefig(output_path, dpi=150, bbox_inches='tight', facecolor='#1a1a2e')
    print(f"\n📊 Equity curve saved: {output_path}")
    plt.close()

if __name__ == "__main__":
    run_all_strategies()
