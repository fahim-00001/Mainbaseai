import math
import json
import pandas as pd
from pathlib import Path
import logging
from typing import Dict, Any, Tuple, Optional, List
import time
import os
from dataclasses import dataclass
from enum import Enum

# =====================================================================================
# KELAS DARI: datalearning/experiment/adaptive_cap_controller.py
# DESKRIPSI: Replikasi 1:1 dari file sumber. Tidak ada penyederhanaan.
# =====================================================================================
class AdaptiveCapController:
    def __init__(self, cfg: Dict[str, Any]):
        self.cfg = cfg
        self.regime = cfg.get('regime_detection', {})
        self.policy = cfg.get('adaptive_cap', {'default_cap': 6, 'min_cap': 5, 'max_cap': 7})
        self.guard = cfg.get('level4_guard', {'enable': True})
        
        # Hybrid pattern configuration
        self.hybrid_cfg = cfg.get('hybrid_pattern', {
            'confidence_threshold': 0.8,
            'unknown_pattern_cap': 4,
            'ultra_conservative_cap': 3,
            'enable_real_time_learning': False,
            'pattern_similarity_threshold': 0.85
        })
        
        # Unknown pattern tracking
        self.unknown_pattern_stats = {
            'total_unknown': 0,
            'unknown_wins': 0,
            'unknown_losses': 0,
            'consecutive_unknown_losses': 0
        }

    def _safe_get(self, row: Dict[str, Any], key: str, default):
        v = row.get(key, default)
        try:
            if isinstance(v, float) and (math.isnan(v) or math.isinf(v)):
                return default
        except Exception:
            pass
        return v

    def detect_regime(self, row: Dict[str, Any]) -> str:
        w10 = 10
        entropy3 = self._safe_get(row, 'Pattern_Entropy_3', 0.5)
        alt4 = self._safe_get(row, 'Alternation_Score_4', 0.5)
        vol5 = self._safe_get(row, 'Pattern_Volatility_5', 0.5)
        big10 = self._safe_get(row, f'Recent_Big_Count_{w10}', 5)
        small10 = self._safe_get(row, f'Recent_Small_Count_{w10}', 5)
        chaos = self._safe_get(row, 'Chaos_Index', 0.5)
        predict = self._safe_get(row, 'Predictability_Score', 0.5)
        entropy_low = self.regime.get('entropy_low', 0.35)
        alternation_low = self.regime.get('alternation_low', 0.45)
        volatility_low = self.regime.get('volatility_low', 0.35)
        bias_high_10 = self.regime.get('bias_high_10', 7)
        biased = (big10 >= bias_high_10) or (small10 >= bias_high_10)
        calm_like = (entropy3 <= max(0.3, entropy_low)) and (alt4 <= max(0.4, alternation_low)) and (vol5 <= max(0.3, volatility_low))
        volatile_like = (vol5 >= 0.6) or (chaos >= 0.7)
        chaotic_like = (entropy3 >= 0.7 and alt4 >= 0.6) or (predict <= 0.35)
        if chaotic_like: return 'chaotic'
        if volatile_like: return 'volatile'
        if biased and calm_like: return 'biased'
        if calm_like: return 'calm'
        return 'volatile'

    def choose_cap(self, row: Dict[str, Any], current_loss_streak: int, pattern_analysis: Optional['PatternAnalysisResult'] = None) -> int:
        regime = self.detect_regime(row)
        default_cap = self.policy.get('default_cap', 6)
        min_cap = self.policy.get('min_cap', 5)
        max_cap = self.policy.get('max_cap', 7)
        
        # Check if we're in no-skip mode (high cap values)
        if min_cap >= 999 or max_cap >= 999 or default_cap >= 999:
            return 999  # Return very high cap to ensure no skipping
        
        cap = default_cap
        if regime == 'calm' or regime == 'biased': cap = min(default_cap + 1, max_cap)
        elif regime == 'volatile': cap = default_cap
        else: cap = max(default_cap - 1, min_cap)
        if current_loss_streak >= 5: cap = max(min_cap, min(cap, 5))
        elif current_loss_streak == 4: cap = max(min_cap, min(cap, 6))
        
        # Apply hybrid pattern adjustments
        if pattern_analysis is not None:
            cap = self._apply_hybrid_cap_adjustment(cap, current_loss_streak, pattern_analysis, row)
        
        return int(max(min_cap, min(max_cap, cap)))

    def level4_continuation_guard(self, row: Dict[str, Any], current_streak: int) -> bool:
        if not self.guard.get('enable', True): return False
        conditions = self.guard.get('conditions', {})
        entropy3 = self._safe_get(row, 'Pattern_Entropy_3', 0.5)
        biased = (self._safe_get(row, 'Recent_Big_Count_10', 5) >= self.regime.get('bias_high_10', 7)) or \
                 (self._safe_get(row, 'Recent_Small_Count_10', 5) >= self.regime.get('bias_high_10', 7))
        if conditions.get('require_low_entropy', True) and not (entropy3 <= self.regime.get('entropy_low', 0.35)): return False
        if conditions.get('require_bias_domination', True) and not biased: return False
        if conditions.get('require_positive_momentum', True) and not (current_streak >= 4): return False
        if conditions.get('require_low_volatility', True) and not (self._safe_get(row, 'Pattern_Volatility_5', 0.5) <= self.regime.get('volatility_low', 0.35)): return False
        return True
    
    def _apply_hybrid_cap_adjustment(self, base_cap: int, current_loss_streak: int, 
                                   pattern_analysis: 'PatternAnalysisResult', row: Dict[str, Any]) -> int:
        """Apply hybrid pattern-based cap adjustments."""
        try:
            # Start with base cap
            adjusted_cap = base_cap
            
            # Adjustment based on pattern confidence
            if not pattern_analysis.pattern_matched:
                # Unknown pattern detected
                self.unknown_pattern_stats['total_unknown'] += 1
                
                # Apply unknown pattern cap
                unknown_cap = self.hybrid_cfg['unknown_pattern_cap']
                adjusted_cap = min(adjusted_cap, unknown_cap)
            
            # Ultra-conservative mode untuk very low confidence
            if pattern_analysis.confidence < 0.4:
                ultra_cap = self.hybrid_cfg['ultra_conservative_cap']
                adjusted_cap = min(adjusted_cap, ultra_cap)
            
            # Risk-based adjustment
            if pattern_analysis.risk_assessment in ['very_high', 'high']:
                # Reduce cap by 1 untuk high-risk situations
                adjusted_cap = max(3, adjusted_cap - 1)
            
            # Consecutive unknown pattern losses penalty
            if (not pattern_analysis.pattern_matched and 
                self.unknown_pattern_stats['consecutive_unknown_losses'] >= 2):
                # Extra conservative untuk consecutive unknown losses
                adjusted_cap = max(3, adjusted_cap - 1)
            
            return adjusted_cap
            
        except Exception as e:
            return base_cap
    
    def update_unknown_pattern_stats(self, pattern_analysis: 'PatternAnalysisResult', 
                                   prediction_result: Optional[str]):
        """Update statistics untuk unknown pattern performance tracking."""
        try:
            if not pattern_analysis.pattern_matched:
                if prediction_result == 'win':
                    self.unknown_pattern_stats['unknown_wins'] += 1
                    self.unknown_pattern_stats['consecutive_unknown_losses'] = 0
                elif prediction_result == 'loss':
                    self.unknown_pattern_stats['unknown_losses'] += 1
                    self.unknown_pattern_stats['consecutive_unknown_losses'] += 1
                    
        except Exception as e:
            pass
    
    def get_unknown_pattern_metrics(self) -> Dict[str, Any]:
        """Get metrics untuk unknown pattern performance."""
        total = max(1, self.unknown_pattern_stats['total_unknown'])
        return {
            'total_unknown_patterns': self.unknown_pattern_stats['total_unknown'],
            'unknown_pattern_accuracy': self.unknown_pattern_stats['unknown_wins'] / total,
            'consecutive_unknown_losses': self.unknown_pattern_stats['consecutive_unknown_losses'],
            'unknown_win_rate': self.unknown_pattern_stats['unknown_wins'] / total,
            'unknown_loss_rate': self.unknown_pattern_stats['unknown_losses'] / total
        }

# =====================================================================================
# KELAS DARI: datalearning/enhanced_surgical_max7.py (REPLIKASI PENUH)
# DESKRIPSI: Ini adalah replikasi 1:1 dari logika strategi inti.
# =====================================================================================
class BulletproofCachedSurgicalAnalyzer:
    def __init__(self, cache_dir='branch'):
        # Handle both absolute and relative paths correctly
        if os.path.isabs(cache_dir):
            self.cache_dir = Path(cache_dir)
        else:
            # If we're already in the branch directory, use current directory
            current_dir = Path.cwd()
            if current_dir.name == 'branch':
                self.cache_dir = current_dir
            else:
                self.cache_dir = Path(cache_dir)
        
        # Use uncompressed surgical_patterns_static.json as requested by user
        self.static_cache_path = self.cache_dir / 'surgical_patterns_static.json'
        self.critical_4_to_5_transitions = []   # Level 7: 4->5 prevention
        self.critical_5_to_6_transitions = []   # Level 6: 5->6 prevention
        self.critical_6_to_7_transitions = []   # Level 5: 6->7 prevention
        self.critical_7_to_8_transitions = []   # Level 4: 7->8 prevention
        self.critical_8_to_9_transitions = []   # Level 3: 8->9 prevention
        self.critical_9_to_10_transitions = []  # Level 2: 9->10 prevention
        self.critical_10_to_11_transitions = [] # Level 1: 10->11 prevention
        
        # Initialize empty DataFrame for compatibility with main version
        self.df = pd.DataFrame()
        
        self._load_from_cache()

    def _load_from_cache(self):
        """Load trained surgical patterns from uncompressed JSON cache."""
        if self.static_cache_path.exists():
            try:
                with open(self.static_cache_path, 'r', encoding='utf-8') as f:
                    cache_data = json.load(f)
                
                # Extract transitions data with proper type handling
                data = cache_data.get('data', {})
                
                # Load transition patterns with validation
                # Extract content from cache structure: {"type": "primitive", "content": [...]}
                transitions_4_5 = data.get('critical_4_to_5_transitions', {})
                transitions_5_6 = data.get('critical_5_to_6_transitions', {})
                transitions_6_7 = data.get('critical_6_to_7_transitions', {})
                transitions_7_8 = data.get('critical_7_to_8_transitions', {})
                transitions_8_9 = data.get('critical_8_to_9_transitions', {})
                transitions_9_10 = data.get('critical_9_to_10_transitions', {})
                transitions_10_11 = data.get('critical_10_to_11_transitions', {})
                
                self.critical_4_to_5_transitions = self._load_transitions_safely(
                    transitions_4_5.get('content', []) if isinstance(transitions_4_5, dict) else transitions_4_5
                )
                self.critical_5_to_6_transitions = self._load_transitions_safely(
                    transitions_5_6.get('content', []) if isinstance(transitions_5_6, dict) else transitions_5_6
                )
                self.critical_6_to_7_transitions = self._load_transitions_safely(
                    transitions_6_7.get('content', []) if isinstance(transitions_6_7, dict) else transitions_6_7
                )
                self.critical_7_to_8_transitions = self._load_transitions_safely(
                    transitions_7_8.get('content', []) if isinstance(transitions_7_8, dict) else transitions_7_8
                )
                self.critical_8_to_9_transitions = self._load_transitions_safely(
                    transitions_8_9.get('content', []) if isinstance(transitions_8_9, dict) else transitions_8_9
                )
                self.critical_9_to_10_transitions = self._load_transitions_safely(
                    transitions_9_10.get('content', []) if isinstance(transitions_9_10, dict) else transitions_9_10
                )
                self.critical_10_to_11_transitions = self._load_transitions_safely(
                    transitions_10_11.get('content', []) if isinstance(transitions_10_11, dict) else transitions_10_11
                )
                
                # Load DataFrame if available
                df_data = data.get('df')
                if df_data and isinstance(df_data, dict):
                    self.df = pd.DataFrame(df_data)
                elif df_data and isinstance(df_data, list):
                    self.df = pd.DataFrame(df_data)
                else:
                    # Fallback: load from data_path if df not in cache
                    data_path = "D:/2025/GithubSpace/reinforcement-learning-game-agent-main/data/databaru_from_api.csv"
                    if os.path.exists(data_path):
                        self.df = pd.read_csv(data_path)
                        logging.info(f"Loaded DataFrame from {data_path} ({len(self.df)} rows)")
                    else:
                        self.df = pd.DataFrame()
                        logging.warning("No DataFrame available in cache or data path")
                
                logging.info(f"[SUCCESS] Surgical patterns cache loaded successfully!")
                logging.info(f"   - 4->5 transitions: {len(self.critical_4_to_5_transitions)}")
                logging.info(f"   - 5->6 transitions: {len(self.critical_5_to_6_transitions)}")
                logging.info(f"   - 6->7 transitions: {len(self.critical_6_to_7_transitions)}")
                logging.info(f"   - 7->8 transitions: {len(self.critical_7_to_8_transitions)}")
                logging.info(f"   - 8->9 transitions: {len(self.critical_8_to_9_transitions)}")
                logging.info(f"   - 9->10 transitions: {len(self.critical_9_to_10_transitions)}")
                logging.info(f"   - 10->11 transitions: {len(self.critical_10_to_11_transitions)}")
                logging.info(f"   - DataFrame shape: {self.df.shape if hasattr(self, 'df') else 'N/A'}")
                
            except (json.JSONDecodeError, KeyError, FileNotFoundError) as e:
                logging.error(f"❌ Error reading cache file: {e}")
                self._fallback_empty_cache()
        else:
            logging.warning(f"❌ Cache file not found: {self.static_cache_path}")
            self._fallback_empty_cache()
    
    def _load_transitions_safely(self, transitions_data):
        """Safely load transition patterns with proper type validation."""
        if not transitions_data:
            return []
        
        safe_transitions = []
        for i, transition in enumerate(transitions_data):
            try:
                # If transition is a string, try to parse it as JSON
                if isinstance(transition, str):
                    try:
                        transition = json.loads(transition)
                    except json.JSONDecodeError:
                        logging.warning(f"Failed to parse transition {i} as JSON, skipping")
                        continue
                
                # Validate that transition is now a dictionary
                if isinstance(transition, dict):
                    # Validate required structure
                    if 'to_loss_context' in transition and isinstance(transition['to_loss_context'], dict):
                        safe_transitions.append(transition)
                    else:
                        logging.warning(f"Transition {i} missing required 'to_loss_context' structure")
                else:
                    logging.warning(f"Transition {i} is not a dictionary after processing: {type(transition)}")
                    
            except Exception as e:
                logging.warning(f"Error processing transition {i}: {e}")
                continue
        
        logging.info(f"Loaded {len(safe_transitions)} valid transitions from {len(transitions_data)} raw entries")
        return safe_transitions
    
    def _fallback_empty_cache(self):
        """Fallback when cache loading fails."""
        logging.warning("Using empty transitions as fallback")
        self.critical_4_to_5_transitions = []
        self.critical_5_to_6_transitions = []
        self.critical_6_to_7_transitions = []
        self.critical_7_to_8_transitions = []
        self.critical_8_to_9_transitions = []
        self.critical_9_to_10_transitions = []
        self.critical_10_to_11_transitions = []

    def original_strategy(self, row):
        """Original strategy with enhanced error handling."""
        try:
            # Safety checks for required fields with type validation
            current_streak = row.get('Current_Streak', 0)
            streak_type = row.get('Current_Streak_Type', 1)
            
            # Ensure numeric types
            try:
                current_streak = int(current_streak) if current_streak is not None else 0
                streak_type = int(streak_type) if streak_type is not None else 1
            except (ValueError, TypeError):
                # If conversion fails, use defaults
                current_streak = 0
                streak_type = 1
            
            if current_streak >= 4:
                return 'Small' if streak_type == 1 else 'Big'
            elif current_streak >= 2:
                recent_big = row.get('Recent_Big_Count_10', 5)
                recent_small = row.get('Recent_Small_Count_10', 5)
                
                # Ensure numeric types for counts
                try:
                    recent_big = int(recent_big) if recent_big is not None else 5
                    recent_small = int(recent_small) if recent_small is not None else 5
                except (ValueError, TypeError):
                    recent_big = 5
                    recent_small = 5
                
                if recent_big > 7: 
                    return 'Small'
                elif recent_small > 7: 
                    return 'Big'
            
            return 'Big' if streak_type == 1 else 'Small'
            
        except Exception as e:
            logging.error(f"Error in original_strategy: {e}")
            # Ultimate fallback
            return 'Big'

    def _match_transition_pattern_theoretical(self, row, transition, level=1):
        """Pattern matching with enhanced error handling."""
        try:
            # Safety checks
            if not isinstance(row, dict) or not isinstance(transition, dict):
                logging.warning(f"Invalid data types in pattern matching: row={type(row)}, transition={type(transition)}")
                return False
                
            if 'to_loss_context' not in transition:
                logging.warning("Missing 'to_loss_context' in transition data")
                return False
                
            target_context = transition['to_loss_context']
            if not isinstance(target_context, dict):
                logging.warning(f"Invalid target_context type: {type(target_context)}")
                return False
            
            match_score = 0
            total_criteria = 20
            
            # Basic pattern matching with safe access
            if row.get('Current_Streak_Type') == target_context.get('streak_type'): 
                match_score += 4
            if abs(row.get('Current_Streak', 0) - target_context.get('current_streak', 0)) <= 1: 
                match_score += 4
                
            # Window-based feature matching
            for window in [3, 5, 7, 10]:
                if abs(row.get(f'Recent_Big_Count_{window}', 0) - target_context.get(f'recent_big_{window}', 0)) <= 1: 
                    match_score += 0.5
                if abs(row.get(f'Recent_Small_Count_{window}', 0) - target_context.get(f'recent_small_{window}', 0)) <= 1: 
                    match_score += 0.5
                if abs(row.get(f'Pattern_Entropy_{window}', 0.5) - target_context.get(f'pattern_entropy_{window}', 0.5)) < 0.15: 
                    match_score += 0.5
                    
            # Micro-pattern matching
            for window in range(2, 6):
                if abs(row.get(f'Micro_Pattern_{window}', 0.5) - target_context.get(f'micro_pattern_{window}', 0.5)) < 0.1: 
                    match_score += 0.5
                if abs(row.get(f'Sequence_Hash_{window}', 0.5) - target_context.get(f'sequence_hash_{window}', 0.5)) < 0.1: 
                    match_score += 0.5
                    
            # Advanced feature matching
            if abs(row.get('Chaos_Index', 0.5) - target_context.get('chaos_index', 0.5)) < 0.2: 
                match_score += 1
            if abs(row.get('Predictability_Score', 0.5) - target_context.get('predictability_score', 0.5)) < 0.2: 
                match_score += 1
            if abs(row.get('Fractal_Dimension', 1.5) - target_context.get('fractal_dimension', 1.5)) < 0.3: 
                match_score += 1
            
            thresholds = {1: 90, 2: 88, 3: 87, 4: 95, 5: 85, 6: 82, 7: 80}
            match_percentage = (match_score / total_criteria) * 100
            threshold = thresholds.get(level, 95)
            
            return match_percentage >= threshold
            
        except Exception as e:
            logging.error(f"Error in pattern matching: {e}")
            return False

    def absolute_ultimate_surgical_strategy(self, row, current_loss_streak):
        """Surgical strategy with enhanced error handling."""
        try:
            # Safety check: ensure row is a dictionary
            if not isinstance(row, dict):
                logging.warning(f"Row is not a dictionary in surgical strategy: {type(row)}")
                return self.original_strategy({}) if hasattr(self, 'original_strategy') else 'Big'
            
            # Check for required fields
            if 'Current_Streak' not in row or 'Current_Streak_Type' not in row:
                logging.warning("Missing Current_Streak or Current_Streak_Type in row data")
                return self.original_strategy(row)
            
            # Apply surgical interventions based on loss streak
            if current_loss_streak == 10:
                for t in self.critical_10_to_11_transitions:
                    if self._match_transition_pattern_theoretical(row, t, level=1):
                        print("🚨 LEVEL 1 INTERVENTION: Preventing 10->11 transition!")
                        pred = self.original_strategy(row)
                        return 'Small' if pred == 'Big' else 'Big'
                        
            if current_loss_streak == 9:
                for t in self.critical_9_to_10_transitions:
                    if self._match_transition_pattern_theoretical(row, t, level=2):
                        print("🚨 LEVEL 2 INTERVENTION: Preventing 9->10 transition!")
                        pred = self.original_strategy(row)
                        return 'Small' if pred == 'Big' else 'Big'
                        
            if current_loss_streak == 8:
                for t in self.critical_8_to_9_transitions:
                    if self._match_transition_pattern_theoretical(row, t, level=3):
                        print("🚨 LEVEL 3 INTERVENTION: Preventing 8->9 transition!")
                        pred = self.original_strategy(row)
                        return 'Small' if pred == 'Big' else 'Big'
                        
            if current_loss_streak == 7:
                for t in self.critical_7_to_8_transitions:
                    if self._match_transition_pattern_theoretical(row, t, level=4):
                        print("🚨 LEVEL 4 INTERVENTION: Preventing 7->8 transition!")
                        pred = self.original_strategy(row)
                        return 'Small' if pred == 'Big' else 'Big'
                        
            # Level 5 intervention: 6->7 prevention (85% threshold)
            if current_loss_streak == 6:
                for t in self.critical_6_to_7_transitions:
                    if self._match_transition_pattern_theoretical(row, t, level=5):
                        print("🚨 LEVEL 5 INTERVENTION: Preventing 6->7 transition!")
                        pred = self.original_strategy(row)
                        return 'Small' if pred == 'Big' else 'Big'
                        
            # Level 6 intervention: 5->6 prevention (82% threshold)
            if current_loss_streak == 5:
                for t in self.critical_5_to_6_transitions:
                    if self._match_transition_pattern_theoretical(row, t, level=6):
                        print("🚨 LEVEL 6 INTERVENTION: Preventing 5->6 transition!")
                        pred = self.original_strategy(row)
                        return 'Small' if pred == 'Big' else 'Big'
                        
            # Level 7 intervention: 4->5 prevention (80% threshold)
            if current_loss_streak == 4:
                for t in self.critical_4_to_5_transitions:
                    if self._match_transition_pattern_theoretical(row, t, level=7):
                        print("🚨 LEVEL 7 INTERVENTION: Preventing 4->5 transition!")
                        pred = self.original_strategy(row)
                        return 'Small' if pred == 'Big' else 'Big'
                        
            return self.original_strategy(row)
            
        except Exception as e:
            logging.error(f"Error in absolute_ultimate_surgical_strategy: {e}")
            # Fallback to basic strategy
            return 'Big'
    
    def calculate_pattern_confidence(self, row: Dict[str, Any], current_loss_streak: int) -> float:
        """Calculate confidence score for surgical pattern matching."""
        try:
            confidence = 0.0
            
            # Base confidence from pattern matching
            base_confidence = self._calculate_base_surgical_confidence(row, current_loss_streak)
            confidence += base_confidence * 0.6
            
            # Streak-based confidence adjustment
            streak_factor = self._calculate_streak_confidence_factor(current_loss_streak)
            confidence += streak_factor * 0.2
            
            # Pattern specificity factor
            specificity_factor = self._calculate_pattern_specificity(row, current_loss_streak)
            confidence += specificity_factor * 0.2
            
            return min(max(confidence, 0.0), 1.0)
            
        except Exception as e:
            logging.error(f"Error calculating pattern confidence: {e}")
            return 0.3  # Default low confidence
    
    def _calculate_base_surgical_confidence(self, row: Dict[str, Any], current_loss_streak: int) -> float:
        """Calculate base confidence from surgical pattern matching."""
        confidence = 0.0
        pattern_matches = 0
        total_patterns = 0
        
        # Check critical transitions based on loss streak
        if current_loss_streak == 10:
            total_patterns = len(self.critical_10_to_11_transitions)
            for t in self.critical_10_to_11_transitions:
                if self._match_transition_pattern_theoretical(row, t, level=1):
                    pattern_matches += 1
                    confidence += 0.9  # High confidence for level 10 matches
                    
        elif current_loss_streak == 9:
            total_patterns = len(self.critical_9_to_10_transitions)
            for t in self.critical_9_to_10_transitions:
                if self._match_transition_pattern_theoretical(row, t, level=2):
                    pattern_matches += 1
                    confidence += 0.8  # High confidence for level 9 matches
                    
        elif current_loss_streak == 8:
            total_patterns = len(self.critical_8_to_9_transitions)
            for t in self.critical_8_to_9_transitions:
                if self._match_transition_pattern_theoretical(row, t, level=3):
                    pattern_matches += 1
                    confidence += 0.7  # Medium-high confidence
                    
        elif current_loss_streak == 7:
            total_patterns = len(self.critical_7_to_8_transitions)
            for t in self.critical_7_to_8_transitions:
                if self._match_transition_pattern_theoretical(row, t, level=4):
                    pattern_matches += 1
                    confidence += 0.6  # Medium confidence
                    
        elif current_loss_streak == 6:
            total_patterns = len(self.critical_6_to_7_transitions)
            for t in self.critical_6_to_7_transitions:
                if self._match_transition_pattern_theoretical(row, t, level=5):
                    pattern_matches += 1
                    confidence += 0.5  # Medium confidence for Level 5
                    
        elif current_loss_streak == 5:
            total_patterns = len(self.critical_5_to_6_transitions)
            for t in self.critical_5_to_6_transitions:
                if self._match_transition_pattern_theoretical(row, t, level=6):
                    pattern_matches += 1
                    confidence += 0.4  # Medium-low confidence for Level 6
                    
        elif current_loss_streak == 4:
            total_patterns = len(self.critical_4_to_5_transitions)
            for t in self.critical_4_to_5_transitions:
                if self._match_transition_pattern_theoretical(row, t, level=7):
                    pattern_matches += 1
                    confidence += 0.3  # Lower confidence for Level 7
        
        # Normalize confidence based on pattern matches
        if pattern_matches > 0:
            confidence = confidence / pattern_matches
        elif total_patterns > 0:
            confidence = 0.2  # Low confidence when no patterns match
        else:
            confidence = 0.1  # Very low confidence when no patterns available
            
        return min(confidence, 1.0)
    
    def _calculate_streak_confidence_factor(self, current_loss_streak: int) -> float:
        """Calculate confidence factor based on loss streak."""
        if current_loss_streak >= 10:
            return 0.9  # Very high confidence for extreme streaks
        elif current_loss_streak >= 8:
            return 0.7  # High confidence
        elif current_loss_streak >= 6:
            return 0.5  # Medium confidence
        elif current_loss_streak >= 4:
            return 0.3  # Low confidence
        else:
            return 0.1  # Very low confidence for short streaks
    
    def _calculate_pattern_specificity(self, row: Dict[str, Any], current_loss_streak: int) -> float:
        """Calculate confidence based on pattern specificity."""
        try:
            specificity = 0.0
            
            # Check for specific pattern indicators
            if 'Current_Streak' in row and 'Current_Streak_Type' in row:
                specificity += 0.3
                
            # Additional specificity checks based on available data
            if 'Payout' in row:
                specificity += 0.2
                
            if 'Multiplier' in row:
                specificity += 0.2
                
            # Pattern consistency check
            if current_loss_streak >= 7:
                specificity += 0.3  # Higher specificity for critical streaks
                
            return min(specificity, 1.0)
            
        except Exception as e:
            logging.error(f"Error calculating pattern specificity: {e}")
            return 0.2

# =====================================================================================
# REAL-TIME MONITORING SYSTEM - Alert System for Unknown Patterns
# =====================================================================================

class RealTimeMonitoringSystem:
    """Real-time monitoring and alert system for hybrid pattern analysis."""
    
    def __init__(self, cfg: Dict[str, Any]):
        self.cfg = cfg
        self.monitoring_cfg = cfg.get('hybrid_pattern', {}).get('monitoring', {})
        
        # Alert thresholds
        self.alert_thresholds = {
            'unknown_pattern_rate': self.monitoring_cfg.get('unknown_pattern_rate_threshold', 0.3),
            'low_confidence_rate': self.monitoring_cfg.get('low_confidence_rate_threshold', 0.4),
            'fallback_activation_rate': self.monitoring_cfg.get('fallback_activation_rate_threshold', 0.25),
            'consecutive_unknown_limit': self.monitoring_cfg.get('consecutive_unknown_limit', 5),
            'confidence_drop_threshold': self.monitoring_cfg.get('confidence_drop_threshold', 0.2)
        }
        
        # Monitoring windows
        self.monitoring_windows = {
            'short_term': self.monitoring_cfg.get('short_term_window', 20),
            'medium_term': self.monitoring_cfg.get('medium_term_window', 50),
            'long_term': self.monitoring_cfg.get('long_term_window', 100)
        }
        
        # Alert history and state
        self.alert_history = []
        self.last_alert_time = {}
        self.alert_cooldown = self.monitoring_cfg.get('alert_cooldown_seconds', 300)  # 5 minutes
        
        # Performance tracking
        self.performance_history = {
            'confidence_scores': [],
            'pattern_matches': [],
            'unknown_patterns': [],
            'fallback_activations': [],
            'prediction_results': [],
            'timestamps': []
        }
        
        # Real-time metrics
        self.current_metrics = {
            'consecutive_unknown_patterns': 0,
            'recent_confidence_trend': 0.0,
            'alert_count': 0,
            'last_update_time': time.time()
        }
        
        logging.info("RealTimeMonitoringSystem initialized with alert thresholds")
    
    def update_metrics(self, pattern_analysis: 'PatternAnalysisResult', prediction_result: Optional[str] = None):
        """Update real-time metrics with new pattern analysis."""
        current_time = time.time()
        
        # Update performance history
        self.performance_history['confidence_scores'].append(pattern_analysis.confidence)
        self.performance_history['pattern_matches'].append(pattern_analysis.pattern_matched)
        self.performance_history['unknown_patterns'].append(not pattern_analysis.pattern_matched)
        self.performance_history['fallback_activations'].append(pattern_analysis.fallback_used)
        self.performance_history['timestamps'].append(current_time)
        
        if prediction_result:
            self.performance_history['prediction_results'].append(prediction_result)
        
        # Maintain window size
        max_history = self.monitoring_windows['long_term']
        for key in self.performance_history:
            if len(self.performance_history[key]) > max_history:
                self.performance_history[key] = self.performance_history[key][-max_history:]
        
        # Update consecutive unknown patterns
        if not pattern_analysis.pattern_matched:
            self.current_metrics['consecutive_unknown_patterns'] += 1
        else:
            self.current_metrics['consecutive_unknown_patterns'] = 0
        
        # Update confidence trend
        self._update_confidence_trend()
        
        # Check for alerts
        self._check_alerts(pattern_analysis)
        
        self.current_metrics['last_update_time'] = current_time
    
    def _update_confidence_trend(self):
        """Calculate recent confidence trend."""
        confidence_scores = self.performance_history['confidence_scores']
        window_size = min(self.monitoring_windows['short_term'], len(confidence_scores))
        
        if window_size >= 5:
            recent_scores = confidence_scores[-window_size:]
            early_avg = sum(recent_scores[:window_size//2]) / (window_size//2)
            late_avg = sum(recent_scores[window_size//2:]) / (window_size - window_size//2)
            self.current_metrics['recent_confidence_trend'] = late_avg - early_avg
    
    def _check_alerts(self, pattern_analysis: 'PatternAnalysisResult'):
        """Check for alert conditions and trigger alerts."""
        current_time = time.time()
        alerts_triggered = []
        
        # Check unknown pattern rate
        unknown_rate = self._calculate_unknown_pattern_rate()
        if unknown_rate > self.alert_thresholds['unknown_pattern_rate']:
            if self._should_trigger_alert('unknown_pattern_rate', current_time):
                alerts_triggered.append({
                    'type': 'unknown_pattern_rate',
                    'severity': 'warning',
                    'message': f"High unknown pattern rate: {unknown_rate:.2%}",
                    'value': unknown_rate,
                    'threshold': self.alert_thresholds['unknown_pattern_rate']
                })
        
        # Check low confidence rate
        low_confidence_rate = self._calculate_low_confidence_rate()
        if low_confidence_rate > self.alert_thresholds['low_confidence_rate']:
            if self._should_trigger_alert('low_confidence_rate', current_time):
                alerts_triggered.append({
                    'type': 'low_confidence_rate',
                    'severity': 'warning',
                    'message': f"High low confidence rate: {low_confidence_rate:.2%}",
                    'value': low_confidence_rate,
                    'threshold': self.alert_thresholds['low_confidence_rate']
                })
        
        # Check fallback activation rate
        fallback_rate = self._calculate_fallback_activation_rate()
        if fallback_rate > self.alert_thresholds['fallback_activation_rate']:
            if self._should_trigger_alert('fallback_activation_rate', current_time):
                alerts_triggered.append({
                    'type': 'fallback_activation_rate',
                    'severity': 'warning',
                    'message': f"High fallback activation rate: {fallback_rate:.2%}",
                    'value': fallback_rate,
                    'threshold': self.alert_thresholds['fallback_activation_rate']
                })
        
        # Check consecutive unknown patterns
        consecutive_unknown = self.current_metrics['consecutive_unknown_patterns']
        if consecutive_unknown >= self.alert_thresholds['consecutive_unknown_limit']:
            if self._should_trigger_alert('consecutive_unknown', current_time):
                alerts_triggered.append({
                    'type': 'consecutive_unknown',
                    'severity': 'critical',
                    'message': f"Consecutive unknown patterns: {consecutive_unknown}",
                    'value': consecutive_unknown,
                    'threshold': self.alert_thresholds['consecutive_unknown_limit']
                })
        
        # Check confidence drop
        confidence_trend = self.current_metrics['recent_confidence_trend']
        if confidence_trend < -self.alert_thresholds['confidence_drop_threshold']:
            if self._should_trigger_alert('confidence_drop', current_time):
                alerts_triggered.append({
                    'type': 'confidence_drop',
                    'severity': 'warning',
                    'message': f"Significant confidence drop: {confidence_trend:.3f}",
                    'value': confidence_trend,
                    'threshold': -self.alert_thresholds['confidence_drop_threshold']
                })
        
        # Process triggered alerts
        for alert in alerts_triggered:
            self._process_alert(alert, current_time)
    
    def _should_trigger_alert(self, alert_type: str, current_time: float) -> bool:
        """Check if alert should be triggered based on cooldown."""
        last_alert = self.last_alert_time.get(alert_type, 0)
        return (current_time - last_alert) >= self.alert_cooldown
    
    def _process_alert(self, alert: Dict[str, Any], current_time: float):
        """Process and log alert."""
        alert['timestamp'] = current_time
        alert['id'] = len(self.alert_history)
        
        self.alert_history.append(alert)
        self.last_alert_time[alert['type']] = current_time
        self.current_metrics['alert_count'] += 1
        
        # Log alert
        severity_level = logging.WARNING if alert['severity'] == 'warning' else logging.CRITICAL
        logging.log(severity_level, f"HYBRID PATTERN ALERT [{alert['severity'].upper()}]: {alert['message']}")
        
        # Maintain alert history size
        if len(self.alert_history) > 100:
            self.alert_history = self.alert_history[-100:]
    
    def _calculate_unknown_pattern_rate(self) -> float:
        """Calculate rate of unknown patterns in recent window."""
        window_size = min(self.monitoring_windows['short_term'], len(self.performance_history['unknown_patterns']))
        if window_size == 0:
            return 0.0
        
        recent_unknown = self.performance_history['unknown_patterns'][-window_size:]
        return sum(recent_unknown) / len(recent_unknown)
    
    def _calculate_low_confidence_rate(self) -> float:
        """Calculate rate of low confidence predictions in recent window."""
        window_size = min(self.monitoring_windows['short_term'], len(self.performance_history['confidence_scores']))
        if window_size == 0:
            return 0.0
        
        recent_scores = self.performance_history['confidence_scores'][-window_size:]
        low_confidence_count = sum(1 for score in recent_scores if score < 0.5)
        return low_confidence_count / len(recent_scores)
    
    def _calculate_fallback_activation_rate(self) -> float:
        """Calculate rate of fallback activations in recent window."""
        window_size = min(self.monitoring_windows['short_term'], len(self.performance_history['fallback_activations']))
        if window_size == 0:
            return 0.0
        
        recent_fallbacks = self.performance_history['fallback_activations'][-window_size:]
        return sum(recent_fallbacks) / len(recent_fallbacks)
    
    def get_monitoring_status(self) -> Dict[str, Any]:
        """Get current monitoring status and metrics."""
        return {
            'current_metrics': self.current_metrics.copy(),
            'recent_rates': {
                'unknown_pattern_rate': self._calculate_unknown_pattern_rate(),
                'low_confidence_rate': self._calculate_low_confidence_rate(),
                'fallback_activation_rate': self._calculate_fallback_activation_rate()
            },
            'alert_summary': {
                'total_alerts': len(self.alert_history),
                'recent_alerts': len([a for a in self.alert_history if time.time() - a['timestamp'] < 3600]),  # Last hour
                'critical_alerts': len([a for a in self.alert_history if a['severity'] == 'critical'])
            },
            'performance_summary': {
                'avg_confidence': sum(self.performance_history['confidence_scores'][-20:]) / min(20, len(self.performance_history['confidence_scores'])) if self.performance_history['confidence_scores'] else 0.0,
                'pattern_match_rate': sum(self.performance_history['pattern_matches'][-20:]) / min(20, len(self.performance_history['pattern_matches'])) if self.performance_history['pattern_matches'] else 0.0,
                'data_points': len(self.performance_history['confidence_scores'])
            },
            'alert_status': {
                'active_alerts': len([a for a in self.alert_history if time.time() - a['timestamp'] < 300]),  # Last 5 minutes
                'last_alert_time': max([a['timestamp'] for a in self.alert_history]) if self.alert_history else 0
            },
            'confidence_trend': {
                'current_trend': self.current_metrics.get('confidence_trend', 'stable'),
                'trend_duration': self.current_metrics.get('trend_duration', 0)
            }
        }
    
    def get_recent_alerts(self, hours: int = 1) -> List[Dict[str, Any]]:
        """Get alerts from the last N hours."""
        cutoff_time = time.time() - (hours * 3600)
        return [alert for alert in self.alert_history if alert['timestamp'] >= cutoff_time]
    
    def reset_alerts(self):
        """Reset alert history and counters."""
        self.alert_history.clear()
        self.last_alert_time.clear()
        self.current_metrics['alert_count'] = 0
        logging.info("Monitoring alerts reset")

# =====================================================================================
# HYBRID PATTERN ANALYZER - Enhanced Pattern Recognition with Confidence Scoring
# =====================================================================================

class PatternConfidenceLevel(Enum):
    """Enum untuk level confidence pattern recognition."""
    VERY_HIGH = "very_high"  # 0.9+
    HIGH = "high"           # 0.8-0.89
    MEDIUM = "medium"       # 0.6-0.79
    LOW = "low"             # 0.4-0.59
    VERY_LOW = "very_low"   # <0.4

@dataclass
class PatternAnalysisResult:
    """Result dari pattern analysis dengan confidence scoring."""
    prediction: str
    confidence: float
    confidence_level: PatternConfidenceLevel
    pattern_matched: bool
    pattern_type: str
    fallback_used: bool
    risk_assessment: str

class HybridPatternAnalyzer:
    """Enhanced pattern analyzer dengan confidence scoring dan multi-layer fallback."""
    
    def __init__(self, base_analyzer: 'BulletproofCachedSurgicalAnalyzer', cfg: Dict[str, Any]):
        self.base_analyzer = base_analyzer
        self.cfg = cfg
        self.hybrid_cfg = cfg.get('hybrid_pattern', {
            'confidence_threshold': 0.8,
            'unknown_pattern_cap': 4,
            'ultra_conservative_cap': 3,
            'enable_real_time_learning': False,
            'pattern_similarity_threshold': 0.85
        })
        
        # Pattern confidence cache untuk performance
        self.pattern_confidence_cache = {}
        
        # Metrics untuk monitoring
        self.metrics = {
            'total_predictions': 0,
            'high_confidence_predictions': 0,
            'unknown_patterns_detected': 0,
            'fallback_activations': 0
        }
    
    def calculate_pattern_confidence(self, row: Dict[str, Any], current_loss_streak: int) -> float:
        """Calculate confidence score untuk pattern recognition."""
        try:
            # Base confidence dari pattern matching
            base_confidence = self._calculate_base_pattern_confidence(row, current_loss_streak)
            
            # Regime stability factor
            regime_stability = self._calculate_regime_stability(row)
            
            # Historical accuracy factor
            historical_factor = self._calculate_historical_accuracy_factor(row)
            
            # Loss streak penalty
            streak_penalty = self._calculate_streak_penalty(current_loss_streak)
            
            # Combined confidence score
            confidence = (base_confidence * 0.4 + 
                         regime_stability * 0.3 + 
                         historical_factor * 0.2 + 
                         streak_penalty * 0.1)
            
            return max(0.0, min(1.0, confidence))
            
        except Exception as e:
            logging.warning(f"Error calculating pattern confidence: {e}")
            return 0.3  # Low confidence fallback
    
    def _calculate_base_pattern_confidence(self, row: Dict[str, Any], current_loss_streak: int) -> float:
        """Calculate base confidence dari pattern matching quality."""
        try:
            # Check if pattern exists in surgical cache
            pattern_key = self._generate_pattern_key(row, current_loss_streak)
            
            if pattern_key in self.pattern_confidence_cache:
                return self.pattern_confidence_cache[pattern_key]
            
            # Analyze pattern characteristics
            entropy = row.get('Pattern_Entropy_3', 0.5)
            volatility = row.get('Pattern_Volatility_5', 0.5)
            alternation = row.get('Alternation_Score_4', 0.5)
            predictability = row.get('Predictability_Score', 0.5)
            
            # Higher confidence untuk stable patterns
            stability_score = (1 - entropy) * 0.3 + (1 - volatility) * 0.3 + predictability * 0.4
            
            # Check surgical pattern match quality
            surgical_match_quality = self._assess_surgical_pattern_match(row, current_loss_streak)
            
            base_confidence = (stability_score * 0.6 + surgical_match_quality * 0.4)
            
            # Cache result
            self.pattern_confidence_cache[pattern_key] = base_confidence
            
            return base_confidence
            
        except Exception as e:
            logging.warning(f"Error in base pattern confidence calculation: {e}")
            return 0.4
    
    def _calculate_regime_stability(self, row: Dict[str, Any]) -> float:
        """Calculate regime stability factor."""
        try:
            # Analyze regime consistency
            big_count = row.get('Recent_Big_Count_10', 5)
            small_count = row.get('Recent_Small_Count_10', 5)
            
            # Balanced regime = lower confidence, biased regime = higher confidence
            bias_strength = abs(big_count - small_count) / 10.0
            
            # Momentum consistency
            momentum = row.get('Momentum_Score_5', 0.5)
            
            regime_stability = (bias_strength * 0.7 + momentum * 0.3)
            
            return min(1.0, regime_stability)
            
        except Exception as e:
            logging.warning(f"Error calculating regime stability: {e}")
            return 0.5
    
    def _calculate_historical_accuracy_factor(self, row: Dict[str, Any]) -> float:
        """Calculate historical accuracy factor untuk similar patterns."""
        try:
            # Simplified historical factor based on recent performance indicators
            chaos_index = row.get('Chaos_Index', 0.5)
            predictability = row.get('Predictability_Score', 0.5)
            
            # Lower chaos + higher predictability = higher confidence
            historical_factor = (1 - chaos_index) * 0.5 + predictability * 0.5
            
            return historical_factor
            
        except Exception as e:
            logging.warning(f"Error calculating historical accuracy factor: {e}")
            return 0.5
    
    def _calculate_streak_penalty(self, current_loss_streak: int) -> float:
        """Calculate penalty based on current loss streak."""
        if current_loss_streak == 0:
            return 1.0
        elif current_loss_streak <= 2:
            return 0.9
        elif current_loss_streak <= 4:
            return 0.7
        elif current_loss_streak <= 6:
            return 0.5
        else:
            return 0.3
    
    def _generate_pattern_key(self, row: Dict[str, Any], current_loss_streak: int) -> str:
        """Generate unique key untuk pattern caching."""
        try:
            streak = row.get('Current_Streak', 0)
            streak_type = row.get('Current_Streak_Type', 'Unknown')
            big_count = row.get('Recent_Big_Count_10', 5)
            small_count = row.get('Recent_Small_Count_10', 5)
            
            return f"{streak}_{streak_type}_{big_count}_{small_count}_{current_loss_streak}"
        except:
            return f"fallback_{current_loss_streak}"
    
    def _assess_surgical_pattern_match(self, row: Dict[str, Any], current_loss_streak: int) -> float:
        """Assess quality of surgical pattern matching."""
        try:
            # Check if current situation matches any surgical patterns
            if current_loss_streak >= 7:
                # High-risk situation, check surgical pattern availability
                transitions = getattr(self.base_analyzer, f'critical_{current_loss_streak}_to_{current_loss_streak+1}_transitions', [])
                
                if transitions:
                    # Pattern tersedia, assess match quality
                    for transition in transitions[:3]:  # Check top 3 patterns
                        if self.base_analyzer._match_transition_pattern_theoretical(row, transition, level=1):
                            return 0.9  # High confidence untuk exact match
                    return 0.6  # Medium confidence untuk partial match
                else:
                    return 0.2  # Low confidence, no surgical pattern available
            else:
                # Normal situation, rely on base strategy confidence
                return 0.7
                
        except Exception as e:
            logging.warning(f"Error assessing surgical pattern match: {e}")
            return 0.5
    
    def get_confidence_level(self, confidence: float) -> PatternConfidenceLevel:
        """Convert confidence score ke confidence level enum."""
        if confidence >= 0.9:
            return PatternConfidenceLevel.VERY_HIGH
        elif confidence >= 0.8:
            return PatternConfidenceLevel.HIGH
        elif confidence >= 0.6:
            return PatternConfidenceLevel.MEDIUM
        elif confidence >= 0.4:
            return PatternConfidenceLevel.LOW
        else:
            return PatternConfidenceLevel.VERY_LOW
    
    def analyze_pattern(self, row: Dict[str, Any], current_loss_streak: int) -> PatternAnalysisResult:
        """Main method untuk pattern analysis dengan confidence scoring."""
        try:
            self.metrics['total_predictions'] += 1
            
            # Calculate confidence score
            confidence = self.calculate_pattern_confidence(row, current_loss_streak)
            confidence_level = self.get_confidence_level(confidence)
            
            # Get base prediction
            base_prediction = self.base_analyzer.absolute_ultimate_surgical_strategy(row, current_loss_streak)
            
            # Determine if this is a known or unknown pattern
            pattern_matched = confidence >= self.hybrid_cfg['confidence_threshold']
            
            if not pattern_matched:
                self.metrics['unknown_patterns_detected'] += 1
            
            if confidence >= 0.8:
                self.metrics['high_confidence_predictions'] += 1
            
            # Risk assessment
            risk_assessment = self._assess_risk_level(confidence, current_loss_streak, row)
            
            # Determine final prediction dengan fallback logic
            final_prediction, fallback_used = self._apply_fallback_logic(
                base_prediction, confidence, current_loss_streak, row
            )
            
            if fallback_used:
                self.metrics['fallback_activations'] += 1
            
            return PatternAnalysisResult(
                prediction=final_prediction,
                confidence=confidence,
                confidence_level=confidence_level,
                pattern_matched=pattern_matched,
                pattern_type="surgical" if current_loss_streak >= 7 else "base",
                fallback_used=fallback_used,
                risk_assessment=risk_assessment
            )
            
        except Exception as e:
            logging.error(f"Error in pattern analysis: {e}")
            # Emergency fallback
            return PatternAnalysisResult(
                prediction="Big",
                confidence=0.1,
                confidence_level=PatternConfidenceLevel.VERY_LOW,
                pattern_matched=False,
                pattern_type="emergency_fallback",
                fallback_used=True,
                risk_assessment="high"
            )
    
    def _assess_risk_level(self, confidence: float, current_loss_streak: int, row: Dict[str, Any]) -> str:
        """Assess risk level untuk current situation."""
        if current_loss_streak >= 6 and confidence < 0.6:
            return "very_high"
        elif current_loss_streak >= 4 and confidence < 0.7:
            return "high"
        elif current_loss_streak >= 2 and confidence < 0.8:
            return "medium"
        elif confidence < 0.5:
            return "medium"
        else:
            return "low"
    
    def _apply_fallback_logic(self, base_prediction: str, confidence: float, 
                             current_loss_streak: int, row: Dict[str, Any]) -> Tuple[str, bool]:
        """Apply multi-layer fallback logic based on confidence and risk."""
        try:
            # Layer 1: High confidence - use base prediction
            if confidence >= self.hybrid_cfg['confidence_threshold']:
                return base_prediction, False
            
            # Layer 2: Medium confidence dengan conservative approach
            elif confidence >= 0.6:
                # Use base prediction but mark as fallback untuk monitoring
                return base_prediction, True
            
            # Layer 3: Low confidence - apply conservative fallback
            elif confidence >= 0.4:
                # Conservative bias-based prediction
                big_count = row.get('Recent_Big_Count_10', 5)
                small_count = row.get('Recent_Small_Count_10', 5)
                
                if big_count > small_count + 2:
                    return "Small", True  # Counter-bias
                elif small_count > big_count + 2:
                    return "Big", True    # Counter-bias
                else:
                    return base_prediction, True  # Neutral, use base
            
            # Layer 4: Very low confidence - ultra-conservative
            else:
                # Momentum-based fallback
                momentum = row.get('Momentum_Score_5', 0.5)
                if momentum > 0.6:
                    # Strong momentum, follow trend
                    streak_type = row.get('Current_Streak_Type', 'Big')
                    return streak_type, True
                else:
                    # Weak momentum, counter-trend
                    streak_type = row.get('Current_Streak_Type', 'Big')
                    return "Small" if streak_type == "Big" else "Big", True
                    
        except Exception as e:
            logging.error(f"Error in fallback logic: {e}")
            return "Big", True  # Ultimate fallback
    
    def get_metrics(self) -> Dict[str, Any]:
        """Get current metrics untuk monitoring."""
        total = max(1, self.metrics['total_predictions'])
        return {
            'total_predictions': self.metrics['total_predictions'],
            'high_confidence_rate': self.metrics['high_confidence_predictions'] / total,
            'unknown_pattern_rate': self.metrics['unknown_patterns_detected'] / total,
            'fallback_activation_rate': self.metrics['fallback_activations'] / total,
            'pattern_confidence_cache_size': len(self.pattern_confidence_cache)
        }

# =====================================================================================
# KELAS DARI: datalearning/experiment/v2_policy_engine.py (REPLIKASI PENUH)
# =====================================================================================
class V2PolicyEngine:
    """
    Enhanced V2 Policy Engine dengan hybrid pattern integration.
    """
    
    def __init__(self, cfg: Dict[str, Any]):
        self.cfg = cfg
        self.controller = AdaptiveCapController(cfg)
        self.cache_dir = cfg.get('cache_dir', 'branch')
        self.data_path = cfg.get('data_path')
        self.acceptance = cfg.get('acceptance_gates', {})
        self.eval_cfg = cfg.get('evaluation', {})
        
        # instantiate analyzer; rely on its internal cache loading
        self.analyzer = BulletproofCachedSurgicalAnalyzer(cache_dir=self.cache_dir)
        
        # Initialize hybrid pattern analyzer
        self.hybrid_analyzer = HybridPatternAnalyzer(self.analyzer, cfg)
        
        # Initialize real-time monitoring system
        self.monitoring_system = RealTimeMonitoringSystem(cfg)
        
        # Performance tracking
        self.total_predictions = 0
        self.correct_predictions = 0
        self.skip_count = 0
        
        # Hybrid-specific metrics
        self.hybrid_metrics = {
            'high_confidence_predictions': 0,
            'unknown_pattern_predictions': 0,
            'fallback_activations': 0,
            'pattern_confidence_sum': 0.0
        }
        
        logging.info("Enhanced V2PolicyEngine initialized with hybrid pattern integration and real-time monitoring")
    
    def _load_data(self) -> pd.DataFrame:
        """Use analyzer's prepared dataframe with all engineered features."""
        df = self.analyzer.df.copy()
        # Ensure Period exists as string for proper lexical range filtering
        if 'Period' in df.columns:
            df['Period'] = df['Period'].astype(str)
        return df
    
    def _slice_period(self, df: pd.DataFrame) -> pd.DataFrame:
        """Filter dataframe by period range if specified in evaluation config."""
        start = self.eval_cfg.get('period_start')
        end = self.eval_cfg.get('period_end')
        period_col = 'Period' if 'Period' in df.columns else 'period'
        
        if start and period_col in df.columns:
            mask = df[period_col] >= start
            df = df.loc[mask]  # Use .loc for proper DataFrame indexing
        if end and period_col in df.columns:
            mask = df[period_col] <= end
            df = df.loc[mask]   # Use .loc for proper DataFrame indexing
        
        return df.reset_index(drop=True)

    def _predict_label(self, row: Dict[str, Any], current_loss_streak: int) -> int:
        """Use analyzer's absolute_ultimate_surgical_strategy to get base prediction (1=Big,0=Small)."""
        try:
            # Ensure row is a proper dictionary and contains required fields
            if not isinstance(row, dict):
                logging.error(f"Row is not a dictionary: {type(row)}. Converting...")
                row = dict(row) if hasattr(row, 'to_dict') else {}
            
            # Validate required fields exist
            required_fields = ['Current_Streak', 'Current_Streak_Type', 'Recent_Big_Count_10', 'Recent_Small_Count_10']
            missing_fields = [field for field in required_fields if field not in row]
            
            if missing_fields:
                logging.warning(f"Missing required fields: {missing_fields}. Using fallback prediction.")
                # Use fallback immediately if critical fields are missing
                rb10 = row.get('Recent_Big_Count_10', 5)
                rs10 = row.get('Recent_Small_Count_10', 5)
                return 1 if rb10 >= rs10 else 0
            
            pred_str = self.analyzer.absolute_ultimate_surgical_strategy(row, current_loss_streak)
            return 1 if str(pred_str).lower() == 'big' else 0
            
        except Exception as e:
            logging.error(f"Error during prediction: {e}. Using fallback.")
            # Enhanced fallback with error handling
            try:
                rb10 = row.get('Recent_Big_Count_10', 5) if isinstance(row, dict) else 5
                rs10 = row.get('Recent_Small_Count_10', 5) if isinstance(row, dict) else 5
                return 1 if rb10 >= rs10 else 0
            except:
                # Ultimate fallback
                return 1
    
    def _actual_label(self, row: Dict[str, Any]) -> Optional[int]:
        """Extract actual outcome from row data."""
        if 'Size_Binary' in row:
            return row.get('Size_Binary')
        size = row.get('Size')
        if size is None:
            return None
        return 1 if str(size).lower() == 'big' else 0
    
    def run_eval(self) -> Dict[str, Any]:
        """Run complete evaluation on dataset with V2 adaptive cap logic."""
        try:
            df_full = self._load_data()
            df = self._slice_period(df_full)
            total = len(df)
            
            if total == 0:
                return {"error": "No rows in selected period"}
            
            results: List[Dict[str, Any]] = []
            correct = 0
            taken = 0
            blocked = 0
            blocked_correct = 0
            current_loss_streak = 0
            max_loss_streak = 0
            start_ts = time.time()
            
            for i, row in enumerate(df.to_dict('records')):
                # Adaptive cap selection based on current context
                cap = self.controller.choose_cap(row, current_loss_streak)
                
                # Compute base prediction regardless to evaluate false-blocks
                pred = self._predict_label(row, current_loss_streak)
                actual = self._actual_label(row)
                
                # Level4 continuation guard check
                should_block = (self.controller.level4_continuation_guard(row, current_loss_streak) 
                               and current_loss_streak >= 4)
                
                # Take decision only if streak < cap and not guard-blocked
                # Special handling for no-skip mode (cap >= 999)
                if cap >= 999:
                    take = True  # Never skip in no-skip mode
                else:
                    take = (current_loss_streak < cap) and (not should_block)
                
                if take:
                    taken += 1
                    if actual is not None and pred == actual:
                        correct += 1
                        current_loss_streak = 0  # Reset streak on win
                    else:
                        current_loss_streak += 1
                        max_loss_streak = max(max_loss_streak, current_loss_streak)
                else:
                    blocked += 1
                    if actual is not None and pred == actual:
                        blocked_correct += 1
                    # Do not change current_loss_streak when blocked
                
                results.append({
                    'i': i,
                    'cap': cap,
                    'blocked': not take,
                    'pred': pred,
                    'actual': actual,
                    'loss_streak': current_loss_streak,
                })
            
            # Calculate performance metrics
            duration = time.time() - start_ts
            acc = (correct / taken) if taken > 0 else 0.0
            participation = (taken / total) if total > 0 else 0.0
            false_block_rate = (blocked_correct / blocked) if blocked > 0 else 0.0
            
            summary = {
                'version': '2.0',
                'total_rows': total,
                'taken': taken,
                'blocked': blocked,
                'accuracy': acc,
                'participation_rate': participation,
                'false_block_rate': false_block_rate,
                'max_consecutive_losses': max_loss_streak,
                'runtime_sec': duration,
            }
            
            return {"summary": summary, "results": results}
            
        except Exception as e:
            logging.error(f"Evaluation error: {e}")
            return {"error": str(e)}
    
    def _update_hybrid_metrics(self, pattern_analysis: 'PatternAnalysisResult'):
        """Update hybrid-specific metrics."""
        try:
            self.hybrid_metrics['pattern_confidence_sum'] += pattern_analysis.confidence
            
            if pattern_analysis.confidence >= 0.8:
                self.hybrid_metrics['high_confidence_predictions'] += 1
            
            if not pattern_analysis.pattern_matched:
                self.hybrid_metrics['unknown_pattern_predictions'] += 1
            
            if pattern_analysis.fallback_used:
                self.hybrid_metrics['fallback_activations'] += 1
                
        except Exception as e:
            logging.error(f"Error updating hybrid metrics: {e}")
    
    def _enhanced_level4_guard(self, row: Dict[str, Any], current_loss_streak: int, 
                              pattern_analysis: 'PatternAnalysisResult') -> bool:
        """Enhanced Level4 Guard dengan pattern analysis consideration."""
        try:
            # Original Level4 Guard logic
            original_guard = self.controller.level4_continuation_guard(row, current_loss_streak)
            
            # Additional hybrid-based guards
            hybrid_guard = False
            
            # Guard untuk very low confidence patterns
            if pattern_analysis.confidence < 0.3 and current_loss_streak >= 2:
                hybrid_guard = True
                logging.info(f"Hybrid guard activated: very low confidence ({pattern_analysis.confidence:.3f}) "
                           f"with loss streak {current_loss_streak}")
            
            # Guard untuk consecutive unknown pattern losses
            if (not pattern_analysis.pattern_matched and 
                self.controller.unknown_pattern_stats['consecutive_unknown_losses'] >= 3):
                hybrid_guard = True
                logging.info(f"Hybrid guard activated: consecutive unknown pattern losses "
                           f"({self.controller.unknown_pattern_stats['consecutive_unknown_losses']})")
            
            # Guard untuk very high risk assessment
            if pattern_analysis.risk_assessment == 'very_high' and current_loss_streak >= 3:
                hybrid_guard = True
                logging.info(f"Hybrid guard activated: very high risk with loss streak {current_loss_streak}")
            
            return original_guard or hybrid_guard
            
        except Exception as e:
            logging.error(f"Error in enhanced Level4 guard: {e}")
            return self.controller.level4_continuation_guard(row, current_loss_streak)
    
    def get_performance_metrics(self) -> Dict[str, Any]:
        """Get comprehensive performance metrics dengan hybrid analysis."""
        total_decisions = max(1, self.total_predictions + self.skip_count)
        accuracy = self.correct_predictions / max(1, self.total_predictions)
        avg_confidence = self.hybrid_metrics['pattern_confidence_sum'] / max(1, self.total_predictions)
        
        # Get hybrid analyzer metrics
        hybrid_analyzer_metrics = self.hybrid_analyzer.get_metrics()
        
        # Get cap controller metrics
        cap_controller_metrics = self.controller.get_unknown_pattern_metrics()
        
        # Get monitoring system status
        monitoring_status = self.monitoring_system.get_monitoring_status()
        
        return {
            # Basic metrics
            'total_predictions': self.total_predictions,
            'correct_predictions': self.correct_predictions,
            'accuracy': accuracy,
            'skip_count': self.skip_count,
            'skip_rate': self.skip_count / total_decisions,
            
            # Hybrid-specific metrics
            'average_confidence': avg_confidence,
            'high_confidence_rate': self.hybrid_metrics['high_confidence_predictions'] / max(1, self.total_predictions),
            'unknown_pattern_rate': self.hybrid_metrics['unknown_pattern_predictions'] / max(1, self.total_predictions),
            'fallback_activation_rate': self.hybrid_metrics['fallback_activations'] / max(1, self.total_predictions),
            
            # Detailed metrics dari sub-components
            'hybrid_analyzer_metrics': hybrid_analyzer_metrics,
            'cap_controller_metrics': cap_controller_metrics,
            'monitoring_status': monitoring_status
        }
    
    def get_prediction(self, row: Dict[str, Any], current_loss_streak: int) -> Dict[str, Any]:
        """Get detailed prediction with pattern analysis results."""
        try:
            # Perform hybrid pattern analysis
            pattern_analysis = self.hybrid_analyzer.analyze_pattern(row, current_loss_streak)
            
            # Update hybrid metrics
            self._update_hybrid_metrics(pattern_analysis)
            
            # Update monitoring system metrics
            self.monitoring_system.update_metrics(pattern_analysis)
            
            # Get adaptive cap dengan pattern analysis
            cap = self.controller.choose_cap(row, current_loss_streak, pattern_analysis)
            
            # Enhanced Level4 Guard check dengan pattern analysis
            should_block_guard = self._enhanced_level4_guard(row, current_loss_streak, pattern_analysis)
            
            # Special handling for no-skip mode (cap >= 999)
            if cap >= 999:
                should_bet = True  # Never skip in no-skip mode
            else:
                should_bet = (current_loss_streak < cap) and (not should_block_guard)
            
            return {
                'prediction': pattern_analysis.prediction,
                'confidence': pattern_analysis.confidence,
                'confidence_level': pattern_analysis.confidence_level.value,
                'pattern_matched': pattern_analysis.pattern_matched,
                'pattern_type': pattern_analysis.pattern_type,
                'fallback_used': pattern_analysis.fallback_used,
                'risk_assessment': pattern_analysis.risk_assessment,
                'should_bet': should_bet,
                'cap': cap,
                'guard_blocked': should_block_guard,
                'current_loss_streak': current_loss_streak
            }
            
        except Exception as e:
            logging.error(f"Error in get_prediction: {e}")
            # Fallback to basic prediction
            cap = self.controller.choose_cap(row, current_loss_streak)
            pred_binary = self._predict_label(row, current_loss_streak)
            prediction_label = "Big" if pred_binary == 1 else "Small"
            
            should_block_guard = (self.controller.level4_continuation_guard(row, current_loss_streak) 
                                 and current_loss_streak >= 4)
            
            if cap >= 999:
                should_bet = True
            else:
                should_bet = (current_loss_streak < cap) and (not should_block_guard)
            
            return {
                'prediction': prediction_label,
                'confidence': 0.5,  # Default confidence
                'confidence_level': 'medium',
                'pattern_matched': False,
                'pattern_type': 'fallback',
                'fallback_used': True,
                'risk_assessment': 'medium',
                'should_bet': should_bet,
                'cap': cap,
                'guard_blocked': should_block_guard,
                'current_loss_streak': current_loss_streak
            }
    
    def update_prediction_result(self, pattern_analysis: 'PatternAnalysisResult', 
                               prediction_result: str):
        """Update prediction result untuk performance tracking."""
        try:
            if prediction_result == 'win':
                self.correct_predictions += 1
            
            # Update cap controller stats
            self.controller.update_unknown_pattern_stats(pattern_analysis, prediction_result)
            
            # Update monitoring system with prediction result
            self.monitoring_system.update_metrics(pattern_analysis, prediction_result)
            
        except Exception as e:
            logging.error(f"Error updating prediction result: {e}")

    def get_decision(self, row: Dict[str, Any], current_loss_streak: int) -> Tuple[bool, str]:
        """Enhanced betting decision dengan hybrid pattern analysis."""
        try:
            # Perform hybrid pattern analysis
            pattern_analysis = self.hybrid_analyzer.analyze_pattern(row, current_loss_streak)
            
            # Update hybrid metrics
            self._update_hybrid_metrics(pattern_analysis)
            
            # Update monitoring system metrics
            self.monitoring_system.update_metrics(pattern_analysis)
            
            # Get adaptive cap dengan pattern analysis
            cap = self.controller.choose_cap(row, current_loss_streak, pattern_analysis)
            prediction_label = "BESAR" if pattern_analysis.prediction == "Big" else "KECIL"
            
            # Enhanced Level4 Guard check dengan pattern analysis
            should_block_guard = self._enhanced_level4_guard(row, current_loss_streak, pattern_analysis)
            
            # Special handling for no-skip mode (cap >= 999)
            if cap >= 999:
                should_bet = True  # Never skip in no-skip mode
            else:
                should_bet = (current_loss_streak < cap) and (not should_block_guard)
            
            return should_bet, prediction_label
            
        except Exception as e:
            logging.error(f"Error in enhanced get_decision: {e}")
            # Fallback to original logic
            cap = self.controller.choose_cap(row, current_loss_streak)
            pred_binary = self._predict_label(row, current_loss_streak)
            prediction_label = "BESAR" if pred_binary == 1 else "KECIL"
            
            should_block_guard = (self.controller.level4_continuation_guard(row, current_loss_streak) 
                                 and current_loss_streak >= 4)
            
            if cap >= 999:
                should_bet = True
            else:
                should_bet = (current_loss_streak < cap) and (not should_block_guard)
            
            return should_bet, prediction_label
