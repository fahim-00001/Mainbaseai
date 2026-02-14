"""
Wingo Backtest v2 - Multi-Bet Strategy Simulator
Tests all bet types with real payout structure to find the best strategy.
"""

import pandas as pd
import numpy as np
from pathlib import Path
from dataclasses import dataclass, field
from typing import List, Dict, Optional
from collections import defaultdict
import matplotlib.pyplot as plt

# Configuration
DATA_FILE = Path(r"d:\2026\Antigravity\databaru_from_api (3).csv")
OUTPUT_DIR = Path(r"d:\2026\Antigravity\backtest_output")
OUTPUT_DIR.mkdir(exist_ok=True)

# Real Wingo Payouts
PAYOUTS = {
    'number': 9.0,
    'big': 2.0,
    'small': 2.0,
    'red': 2.0,
    'green': 2.0,
    'violet': 4.5,
}

# Number Classifications
RED_NUMBERS = [0, 2, 4, 6, 8]    # 0 is red+violet
GREEN_NUMBERS = [1, 3, 5, 7, 9]  # 5 is green+violet
VIOLET_NUMBERS = [0, 5]
BIG_NUMBERS = [5, 6, 7, 8, 9]
SMALL_NUMBERS = [0, 1, 2, 3, 4]

@dataclass
class BetResult:
    round_id: int
    bet_type: str
    target: any
    bet_amount: int
    actual_number: int
    won: bool
    payout_multiplier: float
    net_pnl: int
    balance_after: int

class WingoBacktestV2:
    """Multi-bet backtesting engine with real payouts."""
    
    def __init__(self, initial_balance: int = 100000):
        self.initial_balance = initial_balance
        self.balance = initial_balance
        self.history: List[BetResult] = []
        self.df = None
        
    def load_data(self) -> 'WingoBacktestV2':
        """Load historical data."""
        self.df = pd.read_csv(DATA_FILE)
        self.df.columns = ['Period', 'Number', 'BigSmall', 'Color', 'Premium']
        self.df['Number'] = self.df['Number'].astype(int)
        print(f"✅ Loaded {len(self.df):,} rounds")
        return self
    
    def reset(self):
        """Reset balance and history."""
        self.balance = self.initial_balance
        self.history = []
    
    def check_win(self, bet_type: str, target: any, actual_number: int) -> tuple:
        """Check if bet wins and return (won, payout_multiplier)."""
        if bet_type == 'number':
            won = (target == actual_number)
            return won, PAYOUTS['number'] if won else 0
        
        elif bet_type == 'big':
            won = actual_number in BIG_NUMBERS
            return won, PAYOUTS['big'] if won else 0
        
        elif bet_type == 'small':
            won = actual_number in SMALL_NUMBERS
            return won, PAYOUTS['small'] if won else 0
        
        elif bet_type == 'red':
            # Red wins on 2,4,6,8 (full) or 0 (half - but we count as win)
            if actual_number in [2, 4, 6, 8]:
                return True, PAYOUTS['red']
            elif actual_number == 0:  # Red+Violet - half payout
                return True, PAYOUTS['red'] / 2
            elif actual_number == 5:  # Green+Violet - lose half
                return False, 0.5  # Get half back
            else:  # Pure green (1,3,7,9) - lose all
                return False, 0
        
        elif bet_type == 'green':
            # Green wins on 1,3,7,9 (full) or 5 (half)
            if actual_number in [1, 3, 7, 9]:
                return True, PAYOUTS['green']
            elif actual_number == 5:  # Green+Violet - half payout
                return True, PAYOUTS['green'] / 2
            elif actual_number == 0:  # Red+Violet - lose half
                return False, 0.5  # Get half back
            else:  # Pure red (2,4,6,8) - lose all
                return False, 0
        
        elif bet_type == 'violet':
            won = actual_number in VIOLET_NUMBERS
            return won, PAYOUTS['violet'] if won else 0
        
        return False, 0
    
    def place_bet(self, round_idx: int, bet_type: str, target: any, 
                  bet_amount: int, strategy_name: str = '') -> Optional[BetResult]:
        """Place a bet and calculate result."""
        if bet_amount > self.balance or bet_amount <= 0:
            return None
        
        actual_number = self.df.iloc[round_idx]['Number']
        won, payout_mult = self.check_win(bet_type, target, actual_number)
        
        # Calculate net P&L
        if won:
            net_pnl = int(bet_amount * payout_mult - bet_amount)
        elif payout_mult == 0.5:  # Half back (violet edge case)
            net_pnl = -int(bet_amount / 2)
        else:
            net_pnl = -bet_amount
        
        self.balance += net_pnl
        
        result = BetResult(
            round_id=round_idx,
            bet_type=bet_type,
            target=target,
            bet_amount=bet_amount,
            actual_number=actual_number,
            won=won,
            payout_multiplier=payout_mult,
            net_pnl=net_pnl,
            balance_after=self.balance
        )
        self.history.append(result)
        return result
    
    # ==================== STRATEGIES ====================
    
    def strategy_flat_bet(self, bet_type: str, target: any = None, 
                          bet_amount: int = 1000, start_idx: int = 100) -> Dict:
        """Flat betting on any bet type."""
        self.reset()
        
        for i in range(start_idx, len(self.df)):
            if self.balance < bet_amount:
                break
            self.place_bet(i, bet_type, target, bet_amount)
        
        return self._summarize(f'Flat_{bet_type}_{target or ""}')
    
    def strategy_small_bias(self, bet_amount: int = 1000, start_idx: int = 100) -> Dict:
        """Bet on Small exploiting observed bias."""
        return self.strategy_flat_bet('small', None, bet_amount, start_idx)
    
    def strategy_number_sniper(self, numbers: List[int], bet_amount: int = 1000, 
                               start_idx: int = 100) -> Dict:
        """Bet on specific numbers with edge."""
        self.reset()
        
        for i in range(start_idx, len(self.df)):
            for num in numbers:
                if self.balance < bet_amount:
                    break
                self.place_bet(i, 'number', num, bet_amount)
        
        return self._summarize(f'Sniper_{numbers}')
    
    def strategy_streak_follower(self, bet_type: str, streak_len: int = 3, 
                                  bet_amount: int = 1000, start_idx: int = 100) -> Dict:
        """Follow streaks in Big/Small."""
        self.reset()
        
        for i in range(start_idx, len(self.df)):
            if self.balance < bet_amount:
                break
            
            # Check for streak
            if i >= streak_len:
                recent = self.df.iloc[i-streak_len:i]
                
                if bet_type in ['big', 'small']:
                    all_big = all(n in BIG_NUMBERS for n in recent['Number'])
                    all_small = all(n in SMALL_NUMBERS for n in recent['Number'])
                    
                    if all_big:
                        self.place_bet(i, 'big', None, bet_amount)
                    elif all_small:
                        self.place_bet(i, 'small', None, bet_amount)
        
        return self._summarize(f'StreakFollow_{bet_type}_{streak_len}')
    
    def strategy_streak_reversal(self, streak_len: int = 4, 
                                  bet_amount: int = 1000, start_idx: int = 100) -> Dict:
        """Bet against long streaks (mean reversion)."""
        self.reset()
        
        for i in range(start_idx, len(self.df)):
            if self.balance < bet_amount:
                break
            
            if i >= streak_len:
                recent = self.df.iloc[i-streak_len:i]
                
                all_big = all(n in BIG_NUMBERS for n in recent['Number'])
                all_small = all(n in SMALL_NUMBERS for n in recent['Number'])
                
                if all_big:
                    self.place_bet(i, 'small', None, bet_amount)
                elif all_small:
                    self.place_bet(i, 'big', None, bet_amount)
        
        return self._summarize(f'StreakReversal_{streak_len}')
    
    def strategy_violet_hunter(self, bet_amount: int = 2000, start_idx: int = 100) -> Dict:
        """Bet on Violet (0,5) with 4.5x payout."""
        return self.strategy_flat_bet('violet', None, bet_amount, start_idx)
    
    def strategy_combined_edge(self, bet_amount: int = 1000, start_idx: int = 100) -> Dict:
        """Combine multiple edges: Small bias + Number 4 when confident."""
        self.reset()
        
        for i in range(start_idx, len(self.df)):
            if self.balance < bet_amount:
                break
            
            # Always bet on Small (observed edge)
            self.place_bet(i, 'small', None, bet_amount)
            
            # Also bet on Number 4 (slight edge) with smaller stake
            if self.balance >= bet_amount // 2:
                self.place_bet(i, 'number', 4, bet_amount // 2)
        
        return self._summarize('CombinedEdge')
    
    def strategy_dynamic_bet_type(self, lookback: int = 100, bet_amount: int = 1000,
                                   start_idx: int = 500) -> Dict:
        """Dynamically choose best bet type based on recent data."""
        self.reset()
        
        for i in range(start_idx, len(self.df)):
            if self.balance < bet_amount:
                break
            
            # Analyze last 'lookback' rounds
            recent = self.df.iloc[max(0, i-lookback):i]
            
            # Calculate recent probabilities
            n = len(recent)
            small_rate = sum(x in SMALL_NUMBERS for x in recent['Number']) / n
            big_rate = 1 - small_rate
            
            # Choose the biased direction
            if small_rate > 0.52:
                self.place_bet(i, 'small', None, bet_amount)
            elif big_rate > 0.52:
                self.place_bet(i, 'big', None, bet_amount)
            # Otherwise skip this round
        
        return self._summarize('DynamicBetType')
    
    def _summarize(self, strategy_name: str) -> Dict:
        """Generate strategy summary."""
        if not self.history:
            return {'strategy': strategy_name, 'total_bets': 0, 'error': 'No bets placed'}
        
        wins = sum(1 for h in self.history if h.won)
        total = len(self.history)
        total_wagered = sum(h.bet_amount for h in self.history)
        net_pnl = self.balance - self.initial_balance
        
        # Max drawdown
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
    print("     WINGO BACKTEST v2 - MULTI-BET")
    print("🎰" * 30)
    
    bt = WingoBacktestV2(initial_balance=100000)
    bt.load_data()
    
    results = []
    
    print("\n📊 Running Strategies...")
    print("-" * 100)
    print(f"{'Strategy':<35} | {'Bets':>8} | {'Win%':>7} | {'Net PnL':>12} | {'ROI':>8} | {'Drawdown':>8}")
    print("-" * 100)
    
    # Define all strategies
    strategies = [
        # Basic flat bets
        ('Flat Big', lambda: bt.strategy_flat_bet('big')),
        ('Flat Small', lambda: bt.strategy_flat_bet('small')),
        ('Flat Red', lambda: bt.strategy_flat_bet('red')),
        ('Flat Green', lambda: bt.strategy_flat_bet('green')),
        ('Flat Violet', lambda: bt.strategy_violet_hunter(2000)),
        
        # Number bets
        ('Number 3 (Edge)', lambda: bt.strategy_flat_bet('number', 3, 500)),
        ('Number 4 (Edge)', lambda: bt.strategy_flat_bet('number', 4, 500)),
        ('Number 8 (Edge)', lambda: bt.strategy_flat_bet('number', 8, 500)),
        
        # Pattern strategies
        ('Streak Follow (3)', lambda: bt.strategy_streak_follower('big', 3)),
        ('Streak Follow (4)', lambda: bt.strategy_streak_follower('big', 4)),
        ('Streak Reversal (4)', lambda: bt.strategy_streak_reversal(4)),
        ('Streak Reversal (5)', lambda: bt.strategy_streak_reversal(5)),
        
        # Combined strategies
        ('Combined Edge', lambda: bt.strategy_combined_edge()),
        ('Dynamic Bet Type', lambda: bt.strategy_dynamic_bet_type(100)),
    ]
    
    for name, strategy_fn in strategies:
        result = strategy_fn()
        results.append(result)
        
        emoji = "🟢" if result['net_pnl'] > 0 else "🔴"
        print(f"{emoji} {result['strategy']:<33} | {result['total_bets']:>8,} | "
              f"{result['win_rate']:>6.1f}% | {result['net_pnl']:>+11,} | "
              f"{result['roi']:>+7.2f}% | {result['max_drawdown']:>7.1f}%")
    
    # Summary
    print("\n" + "=" * 100)
    
    profitable = [r for r in results if r['net_pnl'] > 0]
    if profitable:
        best = max(profitable, key=lambda x: x['net_pnl'])
        print(f"\n🏆 MOST PROFITABLE: {best['strategy']}")
        print(f"   Net P&L: {best['net_pnl']:+,}")
        print(f"   ROI: {best['roi']:+.2f}%")
        print(f"   Win Rate: {best['win_rate']:.1f}%")
        
        best_roi = max(profitable, key=lambda x: x['roi'])
        print(f"\n📈 BEST ROI: {best_roi['strategy']}")
        print(f"   ROI: {best_roi['roi']:+.2f}%")
    else:
        print("\n❌ No profitable strategies found")
    
    # Save results
    results_df = pd.DataFrame(results)
    results_df.to_csv(OUTPUT_DIR / 'backtest_v2_results.csv', index=False)
    print(f"\n📁 Results saved to: {OUTPUT_DIR / 'backtest_v2_results.csv'}")
    
    print("\n" + "=" * 100)
    print("⚠️  DISCLAIMER: Past performance does NOT guarantee future results.")
    print("=" * 100)
    
    return results

if __name__ == "__main__":
    run_all_strategies()
