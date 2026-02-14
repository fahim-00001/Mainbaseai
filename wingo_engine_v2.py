"""
Wingo Engine v2 - Advanced Multi-Bet Optimizer
Finds the BEST bet type based on expected value and edge detection.
"""

import pandas as pd
import numpy as np
from scipy import stats
from collections import Counter, defaultdict
from dataclasses import dataclass
from typing import List, Dict, Tuple, Optional
from pathlib import Path
import json

# Configuration
DATA_FILE = Path(r"d:\2026\Antigravity\databaru_from_api (3).csv")

# ==================== PAYOUT STRUCTURE ====================
# Real Wingo payouts (multiplier includes stake return)
PAYOUTS = {
    'number': 9.0,        # 0-9 exact match
    'big': 2.0,           # 5-9
    'small': 2.0,         # 0-4
    'red': 2.0,           # 2,4,6,8 (lose half if 0 or 5)
    'green': 2.0,         # 1,3,7,9 (lose half if 0 or 5)
    'violet': 4.5,        # 0,5 only
}

# Number classifications
NUMBER_MAP = {
    0: {'big_small': 'Small', 'colors': ['red', 'violet']},
    1: {'big_small': 'Small', 'colors': ['green']},
    2: {'big_small': 'Small', 'colors': ['red']},
    3: {'big_small': 'Small', 'colors': ['green']},
    4: {'big_small': 'Small', 'colors': ['red']},
    5: {'big_small': 'Big', 'colors': ['green', 'violet']},
    6: {'big_small': 'Big', 'colors': ['red']},
    7: {'big_small': 'Big', 'colors': ['green']},
    8: {'big_small': 'Big', 'colors': ['red']},
    9: {'big_small': 'Big', 'colors': ['green']},
}

RED_NUMBERS = [2, 4, 6, 8]
GREEN_NUMBERS = [1, 3, 7, 9]
VIOLET_NUMBERS = [0, 5]
BIG_NUMBERS = [5, 6, 7, 8, 9]
SMALL_NUMBERS = [0, 1, 2, 3, 4]

@dataclass
class BetOption:
    bet_type: str           # 'number', 'big', 'small', 'red', 'green', 'violet'
    target: any             # specific number or None
    probability: float      # predicted probability of winning
    payout: float           # multiplier
    expected_value: float   # EV per 1 unit bet
    confidence: float       # 0-100 confidence score
    reasoning: str          # Why this bet is recommended

class WingoEngineV2:
    """Advanced prediction engine with multi-bet optimization."""
    
    def __init__(self):
        self.df = None
        self.analysis_cache = {}
        
    def load_data(self) -> 'WingoEngineV2':
        """Load and preprocess data."""
        self.df = pd.read_csv(DATA_FILE)
        self.df.columns = ['Period', 'Number', 'BigSmall', 'Color', 'Premium']
        self.df['Number'] = self.df['Number'].astype(int)
        self.df['Premium'] = self.df['Premium'].astype(int)
        
        # Extract time features
        self.df['Date'] = pd.to_datetime(self.df['Period'].astype(str).str[:8], format='%Y%m%d')
        self.df['Round'] = self.df['Period'].astype(str).str[-3:].astype(int)
        
        # Binary features
        self.df['IsBig'] = (self.df['Number'] >= 5).astype(int)
        self.df['IsRed'] = self.df['Number'].isin(RED_NUMBERS + [0]).astype(int)
        self.df['IsGreen'] = self.df['Number'].isin(GREEN_NUMBERS + [5]).astype(int)
        self.df['IsViolet'] = self.df['Number'].isin(VIOLET_NUMBERS).astype(int)
        
        print(f"✅ Loaded {len(self.df):,} records")
        return self
    
    # ==================== EDGE DETECTION ====================
    
    def calculate_all_probabilities(self, lookback: int = 1000) -> Dict:
        """Calculate real probabilities for all bet types.
        
        Color Win Rules:
        - Red bet wins on: 2,4,6,8 (full win) or 0 (half win - but still counts as win)
        - Green bet wins on: 1,3,7,9 (full win) or 5 (half win - but still counts as win)
        - Violet bet wins on: 0,5
        
        Theoretical Probabilities:
        - Big (5-9): 50%
        - Small (0-4): 50%
        - Red (2,4,6,8 + 0): 50% (4 pure + 1 dual)
        - Green (1,3,7,9 + 5): 50% (4 pure + 1 dual)
        - Violet (0,5): 20%
        """
        recent = self.df.tail(lookback)
        n = len(recent)
        
        # Number frequencies
        num_freq = recent['Number'].value_counts().sort_index()
        num_probs = {i: num_freq.get(i, 0) / n for i in range(10)}
        
        # Category probabilities
        big_prob = recent['IsBig'].mean()
        small_prob = 1 - big_prob
        
        # Color probabilities - CORRECT calculation
        # Red wins on 2,4,6,8 (pure red) AND 0 (red+violet)
        red_wins = recent[recent['Number'].isin([0, 2, 4, 6, 8])].shape[0]
        # Green wins on 1,3,7,9 (pure green) AND 5 (green+violet)
        green_wins = recent[recent['Number'].isin([1, 3, 5, 7, 9])].shape[0]
        # Violet wins on 0,5 only
        violet_wins = recent[recent['Number'].isin([0, 5])].shape[0]
        
        return {
            'numbers': num_probs,
            'big': big_prob,
            'small': small_prob,
            'red': red_wins / n,      # Should be ~50%
            'green': green_wins / n,  # Should be ~50%
            'violet': violet_wins / n,  # Should be ~20%
            'sample_size': n
        }
    
    def calculate_expected_value(self, bet_type: str, probability: float) -> float:
        """Calculate expected value for a bet."""
        payout = PAYOUTS.get(bet_type, 1.0)
        # EV = (prob * payout) - 1
        return (probability * payout) - 1
    
    def detect_biases(self, lookback: int = 5000) -> Dict:
        """Find statistically significant biases."""
        probs = self.calculate_all_probabilities(lookback)
        biases = {}
        n = probs['sample_size']
        
        # Expected probabilities
        expected = {
            'big': 0.5,
            'small': 0.5,
            'red': 0.5,  # 4 numbers + half of 0
            'green': 0.5,  # 4 numbers + half of 5
            'violet': 0.2,
        }
        
        for bet_type in ['big', 'small', 'red', 'green', 'violet']:
            observed = probs[bet_type]
            exp = expected[bet_type]
            
            # Z-test for proportion
            se = np.sqrt(exp * (1 - exp) / n)
            z_score = (observed - exp) / se if se > 0 else 0
            p_value = 2 * (1 - stats.norm.cdf(abs(z_score)))
            
            biases[bet_type] = {
                'observed': observed,
                'expected': exp,
                'deviation': observed - exp,
                'z_score': z_score,
                'p_value': p_value,
                'significant': p_value < 0.05,
                'edge': (observed - exp) * PAYOUTS[bet_type]
            }
        
        # Check individual numbers
        expected_num = 0.1
        for num in range(10):
            observed = probs['numbers'][num]
            se = np.sqrt(expected_num * (1 - expected_num) / n)
            z_score = (observed - expected_num) / se if se > 0 else 0
            p_value = 2 * (1 - stats.norm.cdf(abs(z_score)))
            
            biases[f'number_{num}'] = {
                'observed': observed,
                'expected': expected_num,
                'deviation': observed - expected_num,
                'z_score': z_score,
                'p_value': p_value,
                'significant': p_value < 0.05,
                'edge': (observed - expected_num) * PAYOUTS['number']
            }
        
        return biases
    
    def find_streak_patterns(self, lookback: int = 2000) -> Dict:
        """Analyze streak patterns for edge opportunities."""
        recent = self.df.tail(lookback)
        
        results = {}
        
        # Big/Small streak analysis
        for category in ['IsBig']:
            values = recent[category].values
            
            # Find streaks of 3, 4, 5+
            for streak_len in [3, 4, 5, 6]:
                continuations = 0
                reversals = 0
                
                for i in range(streak_len, len(values)):
                    # Check if previous streak_len are all same
                    if len(set(values[i-streak_len:i])) == 1:
                        if values[i] == values[i-1]:
                            continuations += 1
                        else:
                            reversals += 1
                
                total = continuations + reversals
                if total > 0:
                    cont_rate = continuations / total
                    results[f'big_small_streak_{streak_len}'] = {
                        'continuation_rate': cont_rate,
                        'reversal_rate': 1 - cont_rate,
                        'sample_size': total,
                        'bet_on_continuation': cont_rate > 0.5,
                        'edge': abs(cont_rate - 0.5) * 2  # Potential edge
                    }
        
        return results
    
    def analyze_premium_correlation(self) -> Dict:
        """Check if Premium column predicts outcomes."""
        df = self.df.copy()
        
        # Bucket premium into quintiles
        df['PremiumQ'] = pd.qcut(df['Premium'], 5, labels=[1,2,3,4,5], duplicates='drop')
        
        correlations = {}
        
        for q in df['PremiumQ'].dropna().unique():
            subset = df[df['PremiumQ'] == q]
            if len(subset) > 100:
                big_rate = subset['IsBig'].mean()
                correlations[f'quintile_{q}'] = {
                    'big_rate': big_rate,
                    'deviation_from_50': big_rate - 0.5,
                    'sample_size': len(subset)
                }
        
        return correlations
    
    def analyze_time_patterns(self) -> Dict:
        """Check for time-of-day patterns (RNG seeding)."""
        df = self.df.copy()
        
        # Round number within day (1-1440)
        patterns = {}
        
        # Group by round number modulo (cycle detection)
        for cycle in [10, 50, 100, 144]:
            df['Cycle'] = df['Round'] % cycle
            
            cycle_stats = df.groupby('Cycle')['IsBig'].agg(['mean', 'count'])
            
            # Find max deviation
            max_dev = (cycle_stats['mean'] - 0.5).abs().max()
            best_cycle = (cycle_stats['mean'] - 0.5).abs().idxmax()
            
            patterns[f'cycle_{cycle}'] = {
                'max_deviation': max_dev,
                'best_position': best_cycle,
                'best_big_rate': cycle_stats.loc[best_cycle, 'mean'],
            }
        
        return patterns
    
    # ==================== PREDICTION ENGINE ====================
    
    def get_all_bet_options(self, lookback: int = 500) -> List[BetOption]:
        """Generate all possible bets with EV calculations."""
        probs = self.calculate_all_probabilities(lookback)
        biases = self.detect_biases(lookback * 10)  # Longer lookback for bias
        streaks = self.find_streak_patterns(lookback)
        
        options = []
        
        # Big/Small bets
        for bet_type in ['big', 'small']:
            prob = probs[bet_type]
            ev = self.calculate_expected_value(bet_type, prob)
            bias_info = biases[bet_type]
            
            confidence = 50 + (bias_info['z_score'] * 10)
            confidence = max(0, min(100, confidence))
            
            options.append(BetOption(
                bet_type=bet_type,
                target=None,
                probability=prob,
                payout=PAYOUTS[bet_type],
                expected_value=ev,
                confidence=confidence,
                reasoning=f"Observed {prob*100:.1f}% vs expected 50%. Z-score: {bias_info['z_score']:.2f}"
            ))
        
        # Color bets
        for bet_type in ['red', 'green', 'violet']:
            prob = probs[bet_type]
            ev = self.calculate_expected_value(bet_type, prob)
            bias_info = biases[bet_type]
            
            # Adjust confidence based on significance
            confidence = 50 + (bias_info['z_score'] * 10)
            confidence = max(0, min(100, confidence))
            
            options.append(BetOption(
                bet_type=bet_type,
                target=None,
                probability=prob,
                payout=PAYOUTS[bet_type],
                expected_value=ev,
                confidence=confidence,
                reasoning=f"Observed {prob*100:.1f}% vs expected {bias_info['expected']*100:.0f}%. Z-score: {bias_info['z_score']:.2f}"
            ))
        
        # Number bets (top 3 most likely)
        num_probs = probs['numbers']
        sorted_nums = sorted(num_probs.items(), key=lambda x: x[1], reverse=True)
        
        for num, prob in sorted_nums[:5]:
            ev = self.calculate_expected_value('number', prob)
            bias_info = biases[f'number_{num}']
            
            confidence = 50 + (bias_info['z_score'] * 10)
            confidence = max(0, min(100, confidence))
            
            options.append(BetOption(
                bet_type='number',
                target=num,
                probability=prob,
                payout=PAYOUTS['number'],
                expected_value=ev,
                confidence=confidence,
                reasoning=f"Number {num}: {prob*100:.1f}% frequency. Z-score: {bias_info['z_score']:.2f}"
            ))
        
        # Sort by expected value
        options.sort(key=lambda x: x.expected_value, reverse=True)
        
        return options
    
    def get_best_bet(self, lookback: int = 500) -> BetOption:
        """Return the single best bet based on EV."""
        options = self.get_all_bet_options(lookback)
        return options[0] if options else None
    
    def recommend_bets(self, lookback: int = 500, min_confidence: float = 55) -> List[BetOption]:
        """Return ranked list of recommended bets above confidence threshold."""
        options = self.get_all_bet_options(lookback)
        
        # Filter by confidence and positive EV
        good_bets = [opt for opt in options if opt.confidence >= min_confidence or opt.expected_value > 0]
        
        return good_bets[:5]  # Top 5
    
    # ==================== CONTINUOUS EDGE FINDER ====================
    
    def find_all_edges(self) -> Dict:
        """Comprehensive edge search across all dimensions."""
        print("\n" + "="*60)
        print("🔍 SEARCHING FOR EXPLOITABLE EDGES")
        print("="*60)
        
        edges_found = []
        
        # 1. Statistical Biases
        print("\n📊 Checking statistical biases...")
        biases = self.detect_biases(len(self.df))
        for key, info in biases.items():
            if info['significant']:
                edges_found.append({
                    'type': 'bias',
                    'target': key,
                    'edge': info['edge'],
                    'p_value': info['p_value'],
                    'description': f"{key} shows {info['deviation']*100:.2f}% deviation (p={info['p_value']:.4f})"
                })
                print(f"  ⚠️ SIGNIFICANT: {key} - {info['edge']*100:.2f}% edge")
        
        # 2. Streak Patterns
        print("\n📈 Analyzing streak patterns...")
        streaks = self.find_streak_patterns(len(self.df))
        for key, info in streaks.items():
            edge = info['edge']
            if edge > 0.03:  # 3% edge threshold
                edges_found.append({
                    'type': 'streak',
                    'target': key,
                    'edge': edge,
                    'description': f"After {key}: continuation rate {info['continuation_rate']*100:.1f}%"
                })
                print(f"  ⚠️ STREAK EDGE: {key} - {edge*100:.1f}% edge")
        
        # 3. Premium Correlation
        print("\n💰 Analyzing premium correlation...")
        premium = self.analyze_premium_correlation()
        for key, info in premium.items():
            if abs(info['deviation_from_50']) > 0.03:
                edges_found.append({
                    'type': 'premium',
                    'target': key,
                    'edge': abs(info['deviation_from_50']),
                    'description': f"{key}: Big rate = {info['big_rate']*100:.1f}%"
                })
                print(f"  ⚠️ PREMIUM EDGE: {key}")
        
        # 4. Time Patterns
        print("\n⏰ Analyzing time patterns...")
        time_patterns = self.analyze_time_patterns()
        for key, info in time_patterns.items():
            if info['max_deviation'] > 0.05:
                edges_found.append({
                    'type': 'time',
                    'target': key,
                    'edge': info['max_deviation'],
                    'description': f"{key}: position {info['best_position']} shows {info['max_deviation']*100:.1f}% deviation"
                })
                print(f"  ⚠️ TIME EDGE: {key}")
        
        print("\n" + "="*60)
        if edges_found:
            print(f"🎯 FOUND {len(edges_found)} POTENTIAL EDGES")
            best_edge = max(edges_found, key=lambda x: x['edge'])
            print(f"   Best edge: {best_edge['description']}")
        else:
            print("❌ NO SIGNIFICANT EDGES FOUND")
            print("   The data appears to be truly random.")
        print("="*60)
        
        return {'edges': edges_found, 'count': len(edges_found)}
    
    def generate_recommendations(self) -> str:
        """Generate final bet recommendations."""
        print("\n" + "🎰"*30)
        print("     WINGO ENGINE v2 - RECOMMENDATIONS")
        print("🎰"*30)
        
        best_bets = self.recommend_bets(lookback=1000, min_confidence=50)
        
        output = []
        output.append("\n📊 TOP BET OPTIONS (Ranked by Expected Value):\n")
        output.append("-" * 70)
        output.append(f"{'Rank':<6}{'Type':<12}{'Target':<10}{'Prob':<10}{'Payout':<10}{'EV':<12}{'Conf':<8}")
        output.append("-" * 70)
        
        for i, bet in enumerate(best_bets, 1):
            target = str(bet.target) if bet.target is not None else '-'
            output.append(
                f"{i:<6}{bet.bet_type:<12}{target:<10}{bet.probability*100:>6.1f}%   "
                f"{bet.payout}x       {bet.expected_value*100:>+6.2f}%    {bet.confidence:>5.1f}%"
            )
        
        output.append("-" * 70)
        
        if best_bets:
            best = best_bets[0]
            output.append(f"\n🏆 RECOMMENDED BET: {best.bet_type.upper()}", )
            if best.target is not None:
                output.append(f"   Target: Number {best.target}")
            output.append(f"   Expected Value: {best.expected_value*100:+.2f}%")
            output.append(f"   Confidence: {best.confidence:.1f}%")
            output.append(f"   Reasoning: {best.reasoning}")
        
        result = "\n".join(output)
        print(result)
        
        return result


def main():
    """Run the engine analysis."""
    engine = WingoEngineV2()
    engine.load_data()
    
    # Find all edges
    edges = engine.find_all_edges()
    
    # Generate recommendations
    engine.generate_recommendations()
    
    print("\n" + "="*60)
    print("⚠️  IMPORTANT DISCLAIMER")
    print("="*60)
    print("This analysis is for EDUCATIONAL purposes only.")
    print("Gambling involves risk. No system can guarantee profits.")
    print("="*60)

if __name__ == "__main__":
    main()
