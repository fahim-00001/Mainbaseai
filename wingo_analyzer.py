"""
Wingo Data Analyzer - Statistical Analysis & Pattern Discovery
Reverse engineering historical lottery data to find exploitable patterns.
"""

import pandas as pd
import numpy as np
from scipy import stats
from collections import Counter
import matplotlib.pyplot as plt
import seaborn as sns
from pathlib import Path

# Configuration
DATA_FILE = Path(r"d:\2026\Antigravity\databaru_from_api (3).csv")
OUTPUT_DIR = Path(r"d:\2026\Antigravity\analysis_output")
OUTPUT_DIR.mkdir(exist_ok=True)

def load_data():
    """Load and preprocess the CSV data."""
    df = pd.read_csv(DATA_FILE)
    df.columns = ['Period', 'Number', 'BigSmall', 'Color', 'Premium']
    df['Number'] = df['Number'].astype(int)
    df['Premium'] = df['Premium'].astype(int)
    
    # Extract date from period
    df['Date'] = pd.to_datetime(df['Period'].astype(str).str[:8], format='%Y%m%d')
    
    # Binary encodings
    df['IsBig'] = (df['Number'] >= 5).astype(int)
    df['IsGreen'] = df['Color'].str.contains('green', case=False, na=False).astype(int)
    df['IsRed'] = df['Color'].str.contains('red', case=False, na=False).astype(int)
    df['IsViolet'] = df['Color'].str.contains('violet', case=False, na=False).astype(int)
    
    return df

def frequency_analysis(df):
    """Analyze number frequency distribution."""
    print("\n" + "="*60)
    print("📊 NUMBER FREQUENCY ANALYSIS")
    print("="*60)
    
    freq = df['Number'].value_counts().sort_index()
    expected = len(df) / 10
    
    print(f"\nTotal Records: {len(df):,}")
    print(f"Expected per number (uniform): {expected:.0f}")
    print("\nNumber | Count | Deviation% | Bar")
    print("-" * 50)
    
    for num in range(10):
        count = freq[num]
        deviation = ((count - expected) / expected) * 100
        bar = "█" * int(abs(deviation) * 2)
        sign = "+" if deviation > 0 else ""
        print(f"   {num}   | {count:,} | {sign}{deviation:+.2f}%   | {bar}")
    
    # Chi-square test
    chi2, p_value = stats.chisquare(freq.values, [expected] * 10)
    print(f"\n🔬 Chi-Square Test: χ² = {chi2:.2f}, p-value = {p_value:.4f}")
    print(f"   Conclusion: {'UNIFORM (Random)' if p_value > 0.05 else 'NON-UNIFORM (Patterns exist!)'}")
    
    return freq, chi2, p_value

def bigsmall_analysis(df):
    """Analyze Big/Small distribution."""
    print("\n" + "="*60)
    print("📈 BIG/SMALL ANALYSIS")
    print("="*60)
    
    big_count = df['IsBig'].sum()
    small_count = len(df) - big_count
    
    print(f"\nBig (5-9):   {big_count:,} ({big_count/len(df)*100:.2f}%)")
    print(f"Small (0-4): {small_count:,} ({small_count/len(df)*100:.2f}%)")
    
    # Binomial test
    result = stats.binomtest(big_count, len(df), 0.5, alternative='two-sided')
    p_value = result.pvalue
    print(f"\n🔬 Binomial Test: p-value = {p_value:.4f}")
    print(f"   Conclusion: {'BALANCED (50/50)' if p_value > 0.05 else 'BIASED!'}")
    
    return big_count, small_count

def color_analysis(df):
    """Analyze color distribution."""
    print("\n" + "="*60)
    print("🎨 COLOR ANALYSIS")
    print("="*60)
    
    # Color mapping: 0,5 = violet, 1,3,7,9 = green, 2,4,6,8 = red
    green_count = df['IsGreen'].sum()
    red_count = df['IsRed'].sum()
    violet_count = df['IsViolet'].sum()
    
    print(f"\nGreen:  {green_count:,} ({green_count/len(df)*100:.2f}%)")
    print(f"Red:    {red_count:,} ({red_count/len(df)*100:.2f}%)")
    print(f"Violet: {violet_count:,} ({violet_count/len(df)*100:.2f}%)")
    
    return green_count, red_count, violet_count

def streak_analysis(df):
    """Find consecutive patterns (streaks)."""
    print("\n" + "="*60)
    print("🔥 STREAK ANALYSIS")
    print("="*60)
    
    # Big/Small streaks
    bs_streaks = []
    current_streak = 1
    
    for i in range(1, len(df)):
        if df.iloc[i]['IsBig'] == df.iloc[i-1]['IsBig']:
            current_streak += 1
        else:
            bs_streaks.append(current_streak)
            current_streak = 1
    bs_streaks.append(current_streak)
    
    # Number repeat streaks
    num_streaks = []
    current_streak = 1
    
    for i in range(1, len(df)):
        if df.iloc[i]['Number'] == df.iloc[i-1]['Number']:
            current_streak += 1
        else:
            num_streaks.append(current_streak)
            current_streak = 1
    num_streaks.append(current_streak)
    
    print(f"\n📌 Big/Small Streaks:")
    print(f"   Max streak: {max(bs_streaks)}")
    print(f"   Avg streak: {np.mean(bs_streaks):.2f}")
    print(f"   Streaks ≥5: {sum(1 for s in bs_streaks if s >= 5)}")
    print(f"   Streaks ≥7: {sum(1 for s in bs_streaks if s >= 7)}")
    print(f"   Streaks ≥10: {sum(1 for s in bs_streaks if s >= 10)}")
    
    print(f"\n📌 Same Number Repeats:")
    print(f"   Max repeat: {max(num_streaks)}")
    print(f"   Doubles: {sum(1 for s in num_streaks if s == 2)}")
    print(f"   Triples+: {sum(1 for s in num_streaks if s >= 3)}")
    
    return bs_streaks, num_streaks

def autocorrelation_analysis(df):
    """Calculate autocorrelation at various lags."""
    print("\n" + "="*60)
    print("📉 AUTOCORRELATION ANALYSIS")
    print("="*60)
    
    numbers = df['Number'].values
    lags = [1, 2, 3, 5, 10, 20, 50, 100]
    
    print("\n Lag | Autocorr | Interpretation")
    print("-" * 45)
    
    autocorrs = []
    for lag in lags:
        if lag < len(numbers):
            corr = np.corrcoef(numbers[:-lag], numbers[lag:])[0, 1]
            autocorrs.append(corr)
            significance = "🔴 SIGNIFICANT" if abs(corr) > 0.05 else "⚪ Random"
            print(f" {lag:3d} | {corr:+.4f}  | {significance}")
    
    # Runs test for randomness
    median = np.median(numbers)
    runs = np.diff(numbers > median).sum() + 1
    n = len(numbers)
    expected_runs = (2 * n - 1) / 3
    print(f"\n🔬 Runs Test: {runs} runs (expected: {expected_runs:.0f})")
    
    return autocorrs

def gap_analysis(df):
    """Analyze gaps between same number occurrences."""
    print("\n" + "="*60)
    print("⏱️ GAP/OVERDUE ANALYSIS")
    print("="*60)
    
    gaps = {i: [] for i in range(10)}
    last_seen = {i: -1 for i in range(10)}
    
    for idx, row in df.iterrows():
        num = row['Number']
        if last_seen[num] != -1:
            gaps[num].append(idx - last_seen[num])
        last_seen[num] = idx
    
    print("\nNumber | Avg Gap | Max Gap | Current Gap | Status")
    print("-" * 55)
    
    last_idx = len(df) - 1
    overdue_numbers = []
    
    for num in range(10):
        if gaps[num]:
            avg_gap = np.mean(gaps[num])
            max_gap = max(gaps[num])
            current_gap = last_idx - last_seen[num]
            ratio = current_gap / avg_gap
            
            status = "🔥 OVERDUE" if ratio > 1.5 else "✅ Normal"
            if ratio > 2.0:
                status = "🚨 VERY OVERDUE"
                overdue_numbers.append((num, ratio))
            
            print(f"   {num}   | {avg_gap:6.1f} | {max_gap:6d} | {current_gap:11d} | {status}")
    
    if overdue_numbers:
        print(f"\n🎯 Overdue Numbers to Watch: {[n for n, _ in sorted(overdue_numbers, key=lambda x: -x[1])]}")
    
    return gaps

def entropy_analysis(df):
    """Calculate Shannon entropy of the sequence."""
    print("\n" + "="*60)
    print("🧮 ENTROPY ANALYSIS")
    print("="*60)
    
    freq = df['Number'].value_counts(normalize=True)
    entropy = stats.entropy(freq, base=2)
    max_entropy = np.log2(10)  # Maximum possible entropy for 10 outcomes
    normalized = entropy / max_entropy
    
    print(f"\nShannon Entropy: {entropy:.4f} bits")
    print(f"Maximum Entropy: {max_entropy:.4f} bits")
    print(f"Normalized: {normalized*100:.2f}%")
    print(f"\nInterpretation: {'Highly Random' if normalized > 0.99 else 'Some patterns present' if normalized > 0.95 else 'Significant patterns!'}")
    
    return entropy, normalized

def markov_transition_matrix(df):
    """Build and analyze Markov transition probabilities."""
    print("\n" + "="*60)
    print("🔄 MARKOV CHAIN ANALYSIS")
    print("="*60)
    
    numbers = df['Number'].values
    transitions = np.zeros((10, 10))
    
    for i in range(len(numbers) - 1):
        transitions[numbers[i], numbers[i+1]] += 1
    
    # Normalize to probabilities
    row_sums = transitions.sum(axis=1, keepdims=True)
    transition_probs = np.divide(transitions, row_sums, where=row_sums!=0)
    
    print("\n📊 Transition Matrix (row = current, col = next):")
    print("    ", end="")
    for j in range(10):
        print(f"  {j}  ", end="")
    print("\n" + "-" * 60)
    
    for i in range(10):
        print(f" {i} |", end="")
        for j in range(10):
            prob = transition_probs[i, j] * 100
            if prob > 12:  # Above uniform (10%)
                print(f" {prob:4.1f}*", end="")
            elif prob < 8:
                print(f" {prob:4.1f}-", end="")
            else:
                print(f" {prob:4.1f} ", end="")
        print()
    
    # Find strongest transitions
    print("\n🎯 Strongest Transitions (>12%):")
    for i in range(10):
        for j in range(10):
            if transition_probs[i, j] > 0.12:
                print(f"   {i} → {j}: {transition_probs[i, j]*100:.1f}%")
    
    return transition_probs

def premium_analysis(df):
    """Analyze correlation between premium and outcomes."""
    print("\n" + "="*60)
    print("💰 PREMIUM COLUMN ANALYSIS")
    print("="*60)
    
    print(f"\nPremium Statistics:")
    print(f"   Min: {df['Premium'].min():,}")
    print(f"   Max: {df['Premium'].max():,}")
    print(f"   Mean: {df['Premium'].mean():,.0f}")
    print(f"   Std: {df['Premium'].std():,.0f}")
    
    # Correlation with number
    corr = df['Premium'].corr(df['Number'])
    print(f"\n📊 Correlation with Number: {corr:.4f}")
    print(f"   Interpretation: {'No correlation' if abs(corr) < 0.05 else 'Weak correlation' if abs(corr) < 0.1 else 'Correlation detected!'}")
    
    return corr

def generate_visualizations(df, freq):
    """Generate and save analysis charts."""
    print("\n" + "="*60)
    print("📈 GENERATING VISUALIZATIONS")
    print("="*60)
    
    plt.style.use('dark_background')
    fig, axes = plt.subplots(2, 2, figsize=(14, 10))
    fig.suptitle('Wingo Data Analysis', fontsize=16, fontweight='bold', color='white')
    
    # 1. Number frequency
    colors = ['#ef4444' if i in [2,4,6,8] else '#22c55e' if i in [1,3,7,9] else '#a855f7' for i in range(10)]
    axes[0,0].bar(range(10), freq.values, color=colors, edgecolor='white', linewidth=0.5)
    axes[0,0].axhline(y=len(df)/10, color='yellow', linestyle='--', label='Expected')
    axes[0,0].set_title('Number Frequency Distribution', fontweight='bold')
    axes[0,0].set_xlabel('Number')
    axes[0,0].set_ylabel('Count')
    axes[0,0].legend()
    
    # 2. Daily trend
    daily = df.groupby('Date')['Number'].mean()
    axes[0,1].plot(daily.index, daily.values, color='#3b82f6', linewidth=1)
    axes[0,1].axhline(y=4.5, color='yellow', linestyle='--', alpha=0.5)
    axes[0,1].set_title('Daily Average Number Trend', fontweight='bold')
    axes[0,1].set_xlabel('Date')
    axes[0,1].set_ylabel('Avg Number')
    axes[0,1].tick_params(axis='x', rotation=45)
    
    # 3. Big/Small pie
    big_count = df['IsBig'].sum()
    small_count = len(df) - big_count
    axes[1,0].pie([big_count, small_count], labels=['Big (5-9)', 'Small (0-4)'], 
                  colors=['#3b82f6', '#f59e0b'], autopct='%1.1f%%', startangle=90,
                  explode=(0.02, 0.02))
    axes[1,0].set_title('Big vs Small Distribution', fontweight='bold')
    
    # 4. Rolling win rate simulation
    rolling_window = 100
    df['BigCorrect'] = (df['IsBig'] == df['IsBig'].shift(-1)).astype(int)
    rolling_accuracy = df['BigCorrect'].rolling(rolling_window).mean() * 100
    axes[1,1].plot(rolling_accuracy.values[-2000:], color='#10b981', linewidth=1)
    axes[1,1].axhline(y=50, color='yellow', linestyle='--', alpha=0.5)
    axes[1,1].set_title(f'Rolling {rolling_window} Big/Small Continuation Rate', fontweight='bold')
    axes[1,1].set_xlabel('Recent Rounds')
    axes[1,1].set_ylabel('Accuracy %')
    axes[1,1].set_ylim(30, 70)
    
    plt.tight_layout()
    output_path = OUTPUT_DIR / 'wingo_analysis.png'
    plt.savefig(output_path, dpi=150, bbox_inches='tight', facecolor='#1a1a2e')
    print(f"✅ Saved: {output_path}")
    plt.close()

def predict_next(df, transition_matrix):
    """Generate predictions for the next round."""
    print("\n" + "="*60)
    print("🎯 NEXT ROUND PREDICTIONS")
    print("="*60)
    
    last_number = df.iloc[-1]['Number']
    probs = transition_matrix[last_number]
    
    # Top 3 predictions based on Markov chain
    top_indices = np.argsort(probs)[-3:][::-1]
    
    print(f"\nLast number was: {last_number}")
    print(f"\n📊 Top Predictions (Markov-based):")
    for i, idx in enumerate(top_indices, 1):
        print(f"   {i}. Number {idx} - {probs[idx]*100:.1f}% probability")
    
    # Big/Small prediction based on recent trend
    recent = df.tail(20)['IsBig']
    big_ratio = recent.mean()
    
    print(f"\n📊 Big/Small Prediction:")
    if big_ratio > 0.55:
        print(f"   Trend: Big dominant ({big_ratio*100:.0f}%)")
        print(f"   Prediction: Consider SMALL (mean reversion)")
    elif big_ratio < 0.45:
        print(f"   Trend: Small dominant ({(1-big_ratio)*100:.0f}%)")
        print(f"   Prediction: Consider BIG (mean reversion)")
    else:
        print(f"   Trend: Balanced ({big_ratio*100:.0f}% Big)")
        print(f"   Prediction: Follow last result (continuation)")
    
    return top_indices, probs

def main():
    """Run complete analysis pipeline."""
    print("\n" + "🚀" * 30)
    print("     WINGO REVERSE ENGINEERING ANALYSIS")
    print("🚀" * 30)
    
    # Load data
    print("\n📂 Loading data...")
    df = load_data()
    print(f"✅ Loaded {len(df):,} records from {df['Date'].min()} to {df['Date'].max()}")
    
    # Run all analyses
    freq, chi2, p_value = frequency_analysis(df)
    bigsmall_analysis(df)
    color_analysis(df)
    streak_analysis(df)
    autocorrelation_analysis(df)
    gap_analysis(df)
    entropy_analysis(df)
    transition_matrix = markov_transition_matrix(df)
    premium_analysis(df)
    
    # Generate visualizations
    generate_visualizations(df, freq)
    
    # Predictions
    predict_next(df, transition_matrix)
    
    print("\n" + "="*60)
    print("✅ ANALYSIS COMPLETE")
    print("="*60)
    print(f"\n📁 Output saved to: {OUTPUT_DIR}")
    print("\n⚠️  DISCLAIMER: Lottery games are designed to be random.")
    print("   Past patterns do NOT guarantee future results.")
    print("   This analysis is for EDUCATIONAL purposes only.")

if __name__ == "__main__":
    main()
