"""
Database Manager for V2 Live Prediction Engine

This module provides SQLite database operations specifically for the live prediction system
in the branch directory. Optimized for real-time betting analytics and performance tracking.
"""

import sqlite3
import json
import os
from datetime import datetime, timedelta
from typing import Optional, Dict, List, Any, Tuple
from pathlib import Path
import logging

class V2DatabaseManager:
    """Database manager specifically designed for V2 live prediction engine."""
    
    def __init__(self, db_path: Optional[str] = None):
        """Initialize V2 database manager.
        
        Args:
            db_path: Path to SQLite database file. If None, uses default in branch directory.
        """
        if db_path is None:
            branch_dir = Path(__file__).parent
            db_path = str(branch_dir / "v2_live_predictions.db")
        
        self.db_path = str(db_path)
        
        # Ensure the directory exists
        db_dir = Path(self.db_path).parent
        db_dir.mkdir(parents=True, exist_ok=True)
        
        self.init_database()
    
    def init_database(self):
        """Initialize database with V2-specific schema."""
        schema_sql = """
        -- Live prediction results from V2 engine
        CREATE TABLE IF NOT EXISTS v2_predictions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
            period_id TEXT NOT NULL,
            predicted_outcome TEXT NOT NULL, -- 'BESAR' or 'KECIL'
            actual_number INTEGER,
            actual_outcome TEXT, -- 'BESAR' or 'KECIL'
            is_correct BOOLEAN,
            confidence_regime TEXT, -- 'calm', 'volatile', 'chaotic', 'biased'
            current_loss_streak INTEGER DEFAULT 0,
            adaptive_cap INTEGER DEFAULT 6,
            should_bet BOOLEAN DEFAULT TRUE,
            bet_amount INTEGER DEFAULT 0,
            balance_before INTEGER DEFAULT 0,
            balance_after INTEGER DEFAULT 0,
            profit_loss INTEGER DEFAULT 0,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        );
        
        -- V2 engine decision logs with detailed context
        CREATE TABLE IF NOT EXISTS v2_decisions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
            period_id TEXT NOT NULL,
            decision_type TEXT NOT NULL, -- 'BET' or 'SKIP'
            prediction TEXT NOT NULL,
            loss_streak INTEGER DEFAULT 0,
            adaptive_cap INTEGER DEFAULT 6,
            regime_detected TEXT,
            level4_guard_active BOOLEAN DEFAULT FALSE,
            
            -- Feature context (key metrics)
            pattern_entropy_3 REAL,
            alternation_score_4 REAL,
            pattern_volatility_5 REAL,
            recent_big_count_10 INTEGER,
            recent_small_count_10 INTEGER,
            chaos_index REAL,
            predictability_score REAL,
            current_streak INTEGER,
            current_streak_type INTEGER,
            
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        );
        
        -- Live game data from API
        CREATE TABLE IF NOT EXISTS live_game_data (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
            period_id TEXT UNIQUE NOT NULL,
            number INTEGER NOT NULL,
            size TEXT NOT NULL, -- 'Big' or 'Small'
            color TEXT,
            premium INTEGER,
            api_response_time REAL, -- Response time in seconds
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        );
        
        -- Session performance tracking
        CREATE TABLE IF NOT EXISTS v2_sessions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_start DATETIME DEFAULT CURRENT_TIMESTAMP,
            session_end DATETIME,
            starting_balance INTEGER DEFAULT 3150000,
            ending_balance INTEGER,
            total_bets INTEGER DEFAULT 0,
            winning_bets INTEGER DEFAULT 0,
            losing_bets INTEGER DEFAULT 0,
            skipped_periods INTEGER DEFAULT 0,
            max_loss_streak INTEGER DEFAULT 0,
            total_profit_loss INTEGER DEFAULT 0,
            session_notes TEXT,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        );
        
        -- Performance analytics cache
        CREATE TABLE IF NOT EXISTS v2_analytics_cache (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            cache_key TEXT UNIQUE NOT NULL,
            cache_data TEXT NOT NULL, -- JSON format
            calculation_time REAL,
            expires_at DATETIME,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        );
        
        -- Configuration tracking
        CREATE TABLE IF NOT EXISTS v2_config_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
            config_type TEXT NOT NULL, -- 'yaml_update', 'engine_param', etc.
            config_key TEXT,
            old_value TEXT,
            new_value TEXT,
            change_reason TEXT,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        );
        
        -- Create indexes for performance
        CREATE INDEX IF NOT EXISTS idx_v2_predictions_period ON v2_predictions(period_id);
        CREATE INDEX IF NOT EXISTS idx_v2_predictions_timestamp ON v2_predictions(timestamp);
        CREATE INDEX IF NOT EXISTS idx_v2_decisions_period ON v2_decisions(period_id);
        CREATE INDEX IF NOT EXISTS idx_v2_decisions_timestamp ON v2_decisions(timestamp);
        CREATE INDEX IF NOT EXISTS idx_live_game_data_period ON live_game_data(period_id);
        CREATE INDEX IF NOT EXISTS idx_v2_sessions_start ON v2_sessions(session_start);
        CREATE INDEX IF NOT EXISTS idx_v2_analytics_cache_key ON v2_analytics_cache(cache_key);
        CREATE INDEX IF NOT EXISTS idx_v2_analytics_cache_expires ON v2_analytics_cache(expires_at);
        """
        
        with sqlite3.connect(self.db_path) as conn:
            conn.executescript(schema_sql)
            print(f"✅ V2 Database initialized at: {self.db_path}")
    
    def log_live_game_data(self, period_id: str, number: int, color: Optional[str] = None, 
                          premium: Optional[int] = None, api_response_time: Optional[float] = None) -> int:
        """Log live game data from API response."""
        size = 'Big' if number >= 5 else 'Small'
        
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT OR REPLACE INTO live_game_data 
                (period_id, number, size, color, premium, api_response_time)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (period_id, number, size, color, premium, api_response_time))
            return cursor.lastrowid or 0
    
    def log_v2_decision(self, period_id: str, decision_type: str, prediction: str,
                       loss_streak: int, adaptive_cap: int, regime_detected: str,
                       level4_guard_active: bool = False, feature_context: Optional[Dict] = None) -> int:
        """Log V2 engine decision with full context."""
        
        # Extract key features from context
        features = feature_context or {}
        
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO v2_decisions 
                (period_id, decision_type, prediction, loss_streak, adaptive_cap, 
                 regime_detected, level4_guard_active, pattern_entropy_3, alternation_score_4,
                 pattern_volatility_5, recent_big_count_10, recent_small_count_10,
                 chaos_index, predictability_score, current_streak, current_streak_type)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                period_id, decision_type, prediction, loss_streak, adaptive_cap,
                regime_detected, level4_guard_active,
                features.get('Pattern_Entropy_3'),
                features.get('Alternation_Score_4'),
                features.get('Pattern_Volatility_5'),
                features.get('Recent_Big_Count_10'),
                features.get('Recent_Small_Count_10'),
                features.get('Chaos_Index'),
                features.get('Predictability_Score'),
                features.get('Current_Streak'),
                features.get('Current_Streak_Type')
            ))
            return cursor.lastrowid or 0
    
    def log_prediction_result(self, period_id: str, predicted_outcome: str,
                             actual_number: int, bet_amount: int = 0,
                             balance_before: int = 0, balance_after: int = 0,
                             confidence_regime: Optional[str] = None, loss_streak: int = 0,
                             adaptive_cap: int = 6, should_bet: bool = True) -> int:
        """Log prediction result and betting outcome."""
        
        actual_outcome = 'BESAR' if actual_number >= 5 else 'KECIL'
        is_correct = predicted_outcome == actual_outcome
        profit_loss = balance_after - balance_before
        
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO v2_predictions 
                (period_id, predicted_outcome, actual_number, actual_outcome, is_correct,
                 confidence_regime, current_loss_streak, adaptive_cap, should_bet,
                 bet_amount, balance_before, balance_after, profit_loss)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                period_id, predicted_outcome, actual_number, actual_outcome, is_correct,
                confidence_regime, loss_streak, adaptive_cap, should_bet,
                bet_amount, balance_before, balance_after, profit_loss
            ))
            return cursor.lastrowid or 0
    
    def start_session(self, starting_balance: int = 3150000, session_notes: Optional[str] = None) -> int:
        """Start a new prediction session."""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO v2_sessions (starting_balance, session_notes)
                VALUES (?, ?)
            """, (starting_balance, session_notes))
            return cursor.lastrowid or 0
    
    def end_session(self, session_id: int, ending_balance: int,
                   total_bets: int, winning_bets: int, losing_bets: int,
                   skipped_periods: int, max_loss_streak: int) -> None:
        """End a prediction session with final statistics."""
        total_profit_loss = ending_balance - self.get_session_starting_balance(session_id)
        
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                UPDATE v2_sessions 
                SET session_end = CURRENT_TIMESTAMP,
                    ending_balance = ?,
                    total_bets = ?,
                    winning_bets = ?,
                    losing_bets = ?,
                    skipped_periods = ?,
                    max_loss_streak = ?,
                    total_profit_loss = ?
                WHERE id = ?
            """, (ending_balance, total_bets, winning_bets, losing_bets,
                  skipped_periods, max_loss_streak, total_profit_loss, session_id))
    
    def get_session_starting_balance(self, session_id: int) -> int:
        """Get starting balance for a session."""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT starting_balance FROM v2_sessions WHERE id = ?", (session_id,))
            result = cursor.fetchone()
            return result[0] if result else 3150000
    
    def get_live_performance_stats(self, hours: int = 24) -> Dict[str, Any]:
        """Get real-time performance statistics."""
        cutoff_time = datetime.now() - timedelta(hours=hours)
        
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            
            # Get prediction accuracy
            cursor.execute("""
                SELECT 
                    COUNT(*) as total_predictions,
                    SUM(CASE WHEN is_correct THEN 1 ELSE 0 END) as correct_predictions,
                    SUM(CASE WHEN should_bet THEN 1 ELSE 0 END) as actual_bets,
                    SUM(CASE WHEN NOT should_bet THEN 1 ELSE 0 END) as skipped,
                    SUM(profit_loss) as total_profit_loss,
                    MAX(current_loss_streak) as max_loss_streak,
                    AVG(bet_amount) as avg_bet_amount
                FROM v2_predictions 
                WHERE timestamp >= ?
            """, (cutoff_time.isoformat(),))
            
            stats = dict(cursor.fetchone())
            
            # Calculate accuracy percentage
            if stats['total_predictions'] > 0:
                stats['accuracy_percentage'] = (stats['correct_predictions'] / stats['total_predictions']) * 100
            else:
                stats['accuracy_percentage'] = 0
                
            # Get regime distribution
            cursor.execute("""
                SELECT confidence_regime, COUNT(*) as count
                FROM v2_predictions 
                WHERE timestamp >= ? AND confidence_regime IS NOT NULL
                GROUP BY confidence_regime
            """, (cutoff_time.isoformat(),))
            
            regime_stats = {row['confidence_regime']: row['count'] for row in cursor.fetchall()}
            stats['regime_distribution'] = regime_stats
            
            return stats
    
    def get_recent_predictions(self, limit: int = 50) -> List[Dict]:
        """Get recent predictions with outcomes."""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute("""
                SELECT * FROM v2_predictions 
                ORDER BY timestamp DESC 
                LIMIT ?
            """, (limit,))
            return [dict(row) for row in cursor.fetchall()]
    
    def cache_analytics(self, cache_key: str, data: Dict, expiry_hours: int = 6) -> None:
        """Cache analytics calculations."""
        expires_at = datetime.now() + timedelta(hours=expiry_hours)
        
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT OR REPLACE INTO v2_analytics_cache 
                (cache_key, cache_data, expires_at)
                VALUES (?, ?, ?)
            """, (cache_key, json.dumps(data), expires_at.isoformat()))
    
    def get_cached_analytics(self, cache_key: str) -> Optional[Dict]:
        """Get cached analytics if not expired."""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT cache_data FROM v2_analytics_cache 
                WHERE cache_key = ? AND expires_at > CURRENT_TIMESTAMP
            """, (cache_key,))
            result = cursor.fetchone()
            return json.loads(result[0]) if result else None
    
    def cleanup_old_data(self, days_to_keep: int = 30) -> Tuple[int, int, int]:
        """Clean up old data to maintain performance."""
        cutoff_date = datetime.now() - timedelta(days=days_to_keep)
        
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            # Clean old predictions
            cursor.execute("DELETE FROM v2_predictions WHERE timestamp < ?", (cutoff_date.isoformat(),))
            predictions_deleted = cursor.rowcount
            
            # Clean old decisions
            cursor.execute("DELETE FROM v2_decisions WHERE timestamp < ?", (cutoff_date.isoformat(),))
            decisions_deleted = cursor.rowcount
            
            # Clean expired cache
            cursor.execute("DELETE FROM v2_analytics_cache WHERE expires_at <= CURRENT_TIMESTAMP")
            cache_deleted = cursor.rowcount
            
            return predictions_deleted, decisions_deleted, cache_deleted
    
    def export_session_data(self, session_id: int) -> Dict[str, Any]:
        """Export complete session data for analysis."""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            
            # Get session info
            cursor.execute("SELECT * FROM v2_sessions WHERE id = ?", (session_id,))
            session_info = dict(cursor.fetchone())
            
            # Get session predictions
            cursor.execute("""
                SELECT * FROM v2_predictions 
                WHERE timestamp >= ? AND timestamp <= COALESCE(?, CURRENT_TIMESTAMP)
                ORDER BY timestamp
            """, (session_info['session_start'], session_info['session_end']))
            
            predictions = [dict(row) for row in cursor.fetchall()]
            
            return {
                'session_info': session_info,
                'predictions': predictions,
                'export_timestamp': datetime.now().isoformat()
            }


# Singleton instance for easy access in the branch directory
v2_db = V2DatabaseManager()