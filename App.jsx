import { useState, useEffect } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import {
  Brain, TrendingUp, Activity, Zap, Target, Cpu, Sparkles,
  ChartBar, LineChart, Settings, Crown, Bell, Upload, Moon,
  BarChart3, PieChart, Gauge, RefreshCw
} from 'lucide-react';
import {
  BarChart, Bar, LineChart as RechartsLine, Line, XAxis, YAxis, 
  CartesianGrid, Tooltip, ResponsiveContainer, RadialBarChart, RadialBar
} from 'recharts';
import usePredictionStore from './store/predictionStore';
import './App.css';

// Animated Background Component
const AnimatedBackground = () => (
  <div className="animated-bg">
    <div className="orbs">
      {[...Array(5)].map((_, i) => (
        <motion.div
          key={i}
          className="orb"
          style={{
            left: `${20 + i * 15}%`,
            top: `${10 + (i % 3) * 30}%`,
            width: `${100 + i * 50}px`,
            height: `${100 + i * 50}px`,
          }}
          animate={{
            x: [0, 30, -30, 0],
            y: [0, -30, 30, 0],
            scale: [1, 1.1, 0.9, 1],
          }}
          transition={{
            duration: 10 + i * 2,
            repeat: Infinity,
            ease: "easeInOut"
          }}
        />
      ))}
    </div>
  </div>
);

// Confidence Meter Component
const ConfidenceMeter = ({ value }) => {
  const circumference = 2 * Math.PI * 45;
  const progress = (parseFloat(value) / 100) * circumference;
  
  return (
    <div className="confidence-meter">
      <svg width="120" height="120" viewBox="0 0 120 120">
        <defs>
          <linearGradient id="meterGradient" x1="0%" y1="0%" x2="100%" y2="100%">
            <stop offset="0%" stopColor="#667eea" />
            <stop offset="100%" stopColor="#f093fb" />
          </linearGradient>
        </defs>
        <circle cx="60" cy="60" r="45" className="meter-bg" />
        <motion.circle
          cx="60"
          cy="60"
          r="45"
          className="meter-fill"
          stroke="url(#meterGradient)"
          strokeDasharray={circumference}
          initial={{ strokeDashoffset: circumference }}
          animate={{ strokeDashoffset: circumference - progress }}
          transition={{ duration: 1.5, ease: "easeOut" }}
        />
      </svg>
      <motion.div 
        className="meter-value"
        initial={{ opacity: 0 }}
        animate={{ opacity: 1 }}
        transition={{ delay: 0.5 }}
      >
        {value}%
      </motion.div>
    </div>
  );
};

// Number Orb Component
const NumberOrb = ({ number, rank, size = 'normal', delay = 0 }) => {
  const store = usePredictionStore();
  const details = store.getNumberDetails(number);
  
  const colorMap = {
    'Red': 'linear-gradient(135deg, #f87171 0%, #dc2626 100%)',
    'Green': 'linear-gradient(135deg, #34d399 0%, #059669 100%)',
    'Violet': 'linear-gradient(135deg, #a78bfa 0%, #7c3aed 100%)'
  };
  
  return (
    <motion.div
      className={`prediction-orb ${size}`}
      initial={{ scale: 0, opacity: 0 }}
      animate={{ scale: 1, opacity: 1 }}
      transition={{ delay, type: "spring", stiffness: 200 }}
      whileHover={{ scale: 1.1, boxShadow: '0 0 40px rgba(139, 92, 246, 0.6)' }}
    >
      <div className="orb-inner" style={{ background: colorMap[details.color] }}>
        <span className="orb-number">{number}</span>
      </div>
      <div className="orb-info">
        <span className="orb-rank">#{rank}</span>
        <span className="orb-category">{details.bigSmall} • {details.color}</span>
      </div>
    </motion.div>
  );
};

// Metric Card Component
const MetricCard = ({ icon: Icon, label, value, sublabel, color = 'purple', delay = 0 }) => (
  <motion.div
    className={`metric-card metric-${color}`}
    initial={{ opacity: 0, y: 20 }}
    animate={{ opacity: 1, y: 0 }}
    transition={{ delay }}
  >
    <div className="metric-icon">
      <Icon size={24} />
    </div>
    <div className="metric-value">{value}</div>
    <div className="metric-label">{label}</div>
    {sublabel && <div className="metric-sublabel">{sublabel}</div>}
  </motion.div>
);

// Main App Component
function App() {
  const store = usePredictionStore();
  const [csvLoaded, setCsvLoaded] = useState(false);
  
  // Load sample/demo data on mount
  useEffect(() => {
    // Generate demo data if no CSV loaded
    if (!csvLoaded && store.data.length === 0) {
      generateDemoData();
    }
  }, []);
  
  const generateDemoData = () => {
    const demoData = [];
    const baseTime = Date.now();
    
    for (let i = 0; i < 5000; i++) {
      const number = Math.floor(Math.random() * 10);
      demoData.push({
        Period: 20250101001 + i,
        Number: number,
        'Big/Small': number >= 5 ? 'Big' : 'Small',
        Color: [1,3,7,9].includes(number) ? 'Green' : [2,4,6,8].includes(number) ? 'Red' : 'Violet'
      });
    }
    
    const csvString = 'Period,Number,Big/Small,Color\n' + 
      demoData.map(d => `${d.Period},${d.Number},${d['Big/Small']},${d.Color}`).join('\n');
    
    store.loadData(csvString);
    setCsvLoaded(true);
  };
  
  const handleFileUpload = (e) => {
    const file = e.target.files[0];
    if (file) {
      const reader = new FileReader();
      reader.onload = (event) => {
        store.loadData(event.target.result);
        setCsvLoaded(true);
      };
      reader.readAsText(file);
    }
  };
  
  const handleAddEntry = () => {
    const result = store.addLiveEntry();
    if (!result.success) {
      alert(result.error);
    }
  };
  
  const handleKeyPress = (e) => {
    if (e.key === 'Enter') handleAddEntry();
  };

  if (store.loading) {
    return (
      <div className="loading-screen">
        <AnimatedBackground />
        <motion.div 
          className="loading-content"
          initial={{ opacity: 0, scale: 0.9 }}
          animate={{ opacity: 1, scale: 1 }}
        >
          <motion.div
            className="loading-icon"
            animate={{ rotate: 360 }}
            transition={{ duration: 2, repeat: Infinity, ease: "linear" }}
          >
            <Brain size={60} />
          </motion.div>
          <h2>Initializing Neural Oracle</h2>
          <p>Loading advanced AI prediction engine...</p>
          <div className="loading-bar">
            <motion.div
              className="loading-progress"
              initial={{ width: 0 }}
              animate={{ width: '100%' }}
              transition={{ duration: 2 }}
            />
          </div>
        </motion.div>
      </div>
    );
  }

  return (
    <div className="app">
      <AnimatedBackground />
      
      {/* Header */}
      <motion.header 
        className="app-header glass-card"
        initial={{ opacity: 0, y: -20 }}
        animate={{ opacity: 1, y: 0 }}
      >
        <div className="header-left">
          <div className="logo">
            <Cpu className="logo-icon" />
            <div className="logo-text">
              <h1>Neural<span className="text-gradient-pink">Oracle</span></h1>
              <span className="logo-tagline">AI Prediction Engine</span>
            </div>
          </div>
        </div>
        
        <div className="header-center">
          {store.recentEntries.length > 0 && (
            <motion.div 
              className="live-indicator"
              initial={{ scale: 0 }}
              animate={{ scale: 1 }}
            >
              <span>LIVE</span>
              <span className="live-count">+{store.recentEntries.length}</span>
            </motion.div>
          )}
        </div>
        
        <div className="header-right">
          <div className="header-stats">
            <div className="stat-item">
              <span className="stat-value">{store.data.length.toLocaleString()}</span>
              <span className="stat-label">Records</span>
            </div>
            <div className="stat-divider" />
            <div className="stat-item">
              <span className="stat-value">8</span>
              <span className="stat-label">AI Models</span>
            </div>
          </div>
          <label className="upload-btn btn-glass">
            <Upload size={18} />
            <span>Import CSV</span>
            <input type="file" accept=".csv" onChange={handleFileUpload} hidden />
          </label>
        </div>
      </motion.header>

      <main className="app-main container">
        {/* Confidence Banner */}
        {store.advancedMetrics && (
          <motion.section 
            className="confidence-section"
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.1 }}
          >
            <div className="metrics-grid grid-4">
              <MetricCard
                icon={Gauge}
                label="Pattern Score"
                value={`${store.advancedMetrics.randomnessScore.patternScore}%`}
                sublabel={store.advancedMetrics.randomnessScore.recommendation}
                color="purple"
                delay={0.1}
              />
              <MetricCard
                icon={Activity}
                label="Entropy"
                value={`${store.advancedMetrics.entropy.normalized}%`}
                sublabel={store.advancedMetrics.entropy.interpretation}
                color="blue"
                delay={0.2}
              />
              <MetricCard
                icon={BarChart3}
                label="Chi-Square"
                value={store.advancedMetrics.randomnessScore.chiSquare}
                sublabel={store.advancedMetrics.randomnessScore.isRandom ? 'Uniform distribution' : 'Pattern detected'}
                color="green"
                delay={0.3}
              />
              <MetricCard
                icon={LineChart}
                label="Autocorrelation"
                value={store.advancedMetrics.autocorrelation.hasPattern ? 'Detected' : 'None'}
                sublabel={`Lag-1: ${store.advancedMetrics.autocorrelation.values[0]}`}
                color="pink"
                delay={0.4}
              />
            </div>
          </motion.section>
        )}

        {/* Tab Navigation */}
        <motion.nav 
          className="tab-nav"
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          transition={{ delay: 0.2 }}
        >
          {['live', 'predictions', 'methods', 'analysis'].map((tab) => (
            <button
              key={tab}
              className={`tab-btn ${store.activeTab === tab ? 'active' : ''}`}
              onClick={() => store.setActiveTab(tab)}
            >
              {tab.charAt(0).toUpperCase() + tab.slice(1)}
            </button>
          ))}
        </motion.nav>

        {/* Tab Content */}
        <AnimatePresence mode="wait">
          {/* LIVE TAB */}
          {store.activeTab === 'live' && (
            <motion.section
              key="live"
              className="tab-content"
              initial={{ opacity: 0, x: 20 }}
              animate={{ opacity: 1, x: 0 }}
              exit={{ opacity: 0, x: -20 }}
            >
              <div className="live-grid">
                {/* Live API Connection Panel */}
                <div className="glass-card live-entry-card">
                  <h2 className="card-title">
                    <Zap className="icon-glow" />
                    Live Data Feed
                  </h2>
                  
                  {/* Connection Status */}
                  <div className="connection-status" style={{
                    display: 'flex',
                    alignItems: 'center',
                    gap: '0.75rem',
                    padding: '1rem',
                    borderRadius: '0.75rem',
                    marginBottom: '1rem',
                    background: store.isLiveConnected 
                      ? 'rgba(34, 197, 94, 0.15)' 
                      : 'rgba(239, 68, 68, 0.15)',
                    border: `1px solid ${store.isLiveConnected ? 'rgba(34, 197, 94, 0.3)' : 'rgba(239, 68, 68, 0.3)'}`
                  }}>
                    <div style={{
                      width: '12px',
                      height: '12px',
                      borderRadius: '50%',
                      background: store.isLiveConnected ? '#22c55e' : '#ef4444',
                      boxShadow: store.isLiveConnected 
                        ? '0 0 10px #22c55e' 
                        : '0 0 10px #ef4444',
                      animation: store.isLiveConnected ? 'pulse 2s infinite' : 'none'
                    }} />
                    <div>
                      <div style={{ fontWeight: 'bold' }}>
                        {store.isLiveConnected ? '🟢 Connected to Live API' : '🔴 Disconnected'}
                      </div>
                      {store.lastRefresh && (
                        <div style={{ fontSize: '0.75rem', opacity: 0.7 }}>
                          Last update: {new Date(store.lastRefresh).toLocaleTimeString()}
                        </div>
                      )}
                    </div>
                  </div>
                  
                  {/* API URL Input */}
                  <div className="form-group">
                    <label>API Server URL</label>
                    <input
                      type="text"
                      className="input"
                      value={store.apiUrl}
                      onChange={(e) => store.setApiUrl(e.target.value)}
                      placeholder="http://localhost:5000"
                    />
                  </div>
                  
                  {/* Control Buttons */}
                  <div style={{ display: 'flex', gap: '0.75rem', marginBottom: '1rem' }}>
                    <motion.button
                      className="btn btn-primary"
                      onClick={() => store.loadFromAPI()}
                      whileHover={{ scale: 1.02 }}
                      whileTap={{ scale: 0.98 }}
                      disabled={store.loading}
                      style={{ flex: 1 }}
                    >
                      <RefreshCw size={18} className={store.loading ? 'animate-spin' : ''} />
                      {store.loading ? 'Loading...' : 'Fetch Now'}
                    </motion.button>
                    
                    <motion.button
                      className={`btn ${store.autoRefreshInterval ? 'btn-danger' : 'btn-success'}`}
                      onClick={() => store.autoRefreshInterval 
                        ? store.stopAutoRefresh() 
                        : store.startAutoRefresh(30)}
                      whileHover={{ scale: 1.02 }}
                      whileTap={{ scale: 0.98 }}
                      style={{ flex: 1 }}
                    >
                      {store.autoRefreshInterval ? '⏹️ Stop Auto' : '▶️ Auto (30s)'}
                    </motion.button>
                  </div>
                  
                  {/* Error Display */}
                  {store.error && (
                    <div style={{
                      padding: '0.75rem',
                      background: 'rgba(239, 68, 68, 0.15)',
                      borderRadius: '0.5rem',
                      color: '#fca5a5',
                      fontSize: '0.875rem',
                      marginBottom: '1rem'
                    }}>
                      ⚠️ {store.error}
                    </div>
                  )}
                  
                  <div className="category-legend">
                    <h4>📊 Real Payouts</h4>
                    <p>Number: 9x | Big/Small: 2x</p>
                    <p>Red/Green: 2x | Violet: 4.5x</p>
                  </div>
                </div>

                {/* Live Results Feed */}
                <div className="glass-card recent-entries-card">
                  <div className="card-header">
                    <h2 className="card-title">📋 Live Results ({store.liveData.length})</h2>
                    {store.liveData.length > 0 && (
                      <span style={{ fontSize: '0.75rem', opacity: 0.7 }}>
                        Latest: Period {store.liveData[0]?.period}
                      </span>
                    )}
                  </div>
                  
                  {store.liveData.length === 0 ? (
                    <div className="empty-state">
                      <p>No live data yet</p>
                      <span>Click "Fetch Now" or start auto-refresh</span>
                    </div>
                  ) : (
                    <div className="entries-list" style={{ maxHeight: '400px', overflowY: 'auto' }}>
                      {store.liveData.map((entry, idx) => (
                        <motion.div
                          key={entry.period}
                          className="entry-item"
                          initial={{ opacity: 0, x: -20 }}
                          animate={{ opacity: 1, x: 0 }}
                          transition={{ delay: idx * 0.03 }}
                          style={{
                            background: idx === 0 
                              ? 'linear-gradient(135deg, rgba(139, 92, 246, 0.2), rgba(236, 72, 153, 0.2))' 
                              : undefined,
                            border: idx === 0 ? '1px solid rgba(139, 92, 246, 0.4)' : undefined
                          }}
                        >
                          <div className="entry-number" style={{
                            background: entry.number >= 5 
                              ? 'linear-gradient(135deg, #3b82f6, #1d4ed8)' 
                              : 'linear-gradient(135deg, #22c55e, #16a34a)',
                            width: '48px',
                            height: '48px',
                            fontSize: '1.25rem'
                          }}>
                            {entry.number}
                          </div>
                          <div className="entry-details">
                            <span className="entry-period">Period: {entry.period}</span>
                            <div className="entry-badges">
                              <span className="badge badge-blue">{entry.bigSmall}</span>
                              <span className={`badge badge-${entry.color.split(',')[0].toLowerCase()}`}>
                                {entry.color.includes(',') ? 'Violet' : entry.color}
                              </span>
                            </div>
                          </div>
                          {idx === 0 && (
                            <span style={{ 
                              fontSize: '0.7rem', 
                              background: 'linear-gradient(135deg, #f59e0b, #d97706)',
                              padding: '0.25rem 0.5rem',
                              borderRadius: '0.25rem',
                              fontWeight: 'bold'
                            }}>
                              LATEST
                            </span>
                          )}
                        </motion.div>
                      ))}
                    </div>
                  )}
                </div>
              </div>

              {/* OPTIMAL BET RECOMMENDATION */}
              {store.betRecommendation && (
                <motion.div
                  className="glass-card-glow optimal-bet-banner"
                  initial={{ opacity: 0, scale: 0.95 }}
                  animate={{ opacity: 1, scale: 1 }}
                  transition={{ delay: 0.2 }}
                  style={{
                    background: 'linear-gradient(135deg, rgba(139, 92, 246, 0.3) 0%, rgba(236, 72, 153, 0.3) 100%)',
                    border: '2px solid rgba(236, 72, 153, 0.5)',
                    padding: '1.5rem',
                    marginBottom: '1.5rem',
                    textAlign: 'center'
                  }}
                >
                  <div style={{ fontSize: '0.875rem', opacity: 0.8, marginBottom: '0.5rem' }}>
                    🎯 OPTIMAL BET (Based on 105K Round Backtest)
                  </div>
                  <div style={{ 
                    fontSize: '2.5rem', 
                    fontWeight: 'bold',
                    background: 'linear-gradient(135deg, #ec4899, #8b5cf6)',
                    WebkitBackgroundClip: 'text',
                    WebkitTextFillColor: 'transparent'
                  }}>
                    {store.betRecommendation.betType.toUpperCase()}
                    {store.betRecommendation.target !== null && ` ${store.betRecommendation.target}`}
                  </div>
                  <div style={{ 
                    display: 'flex', 
                    justifyContent: 'center', 
                    gap: '1rem', 
                    marginTop: '0.75rem',
                    fontSize: '0.875rem'
                  }}>
                    <span>Confidence: <strong>{store.betRecommendation.confidence}%</strong></span>
                    <span>•</span>
                    <span>Expected ROI: <strong style={{ color: store.betRecommendation.expectedROI > 0 ? '#34d399' : '#f87171' }}>
                      {store.betRecommendation.expectedROI > 0 ? '+' : ''}{store.betRecommendation.expectedROI?.toFixed(2)}%
                    </strong></span>
                  </div>
                  <div style={{ 
                    marginTop: '0.75rem', 
                    fontSize: '0.8rem', 
                    opacity: 0.7,
                    fontStyle: 'italic'
                  }}>
                    {store.betRecommendation.reasoning}
                  </div>
                </motion.div>
              )}

              {/* Top Predictions */}
              {store.predictions && (
                <motion.div
                  className="predictions-hero glass-card-glow"
                  initial={{ opacity: 0, y: 20 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ delay: 0.3 }}
                >
                  <div className="predictions-header">
                    <h2>
                      <Target className="animate-pulse" />
                      Top 5 AI Predictions
                    </h2>
                    <div className="predictions-meta">
                      <span>Confidence: <strong>{store.advancedMetrics?.confidenceMetrics.overall}%</strong></span>
                      <span>•</span>
                      <span>8 Algorithms Active</span>
                    </div>
                  </div>
                  
                  <div className="predictions-grid">
                    {store.predictions.topPredictions.map((num, idx) => (
                      <NumberOrb key={idx} number={num} rank={idx + 1} delay={idx * 0.1} />
                    ))}
                  </div>
                  
                  <div style={{ 
                    marginTop: '1rem', 
                    padding: '0.75rem', 
                    background: 'rgba(251, 191, 36, 0.1)', 
                    borderRadius: '0.5rem',
                    fontSize: '0.8rem',
                    color: '#fbbf24'
                  }}>
                    ⚠️ <strong>Backtest Warning:</strong> Number bets showed NEGATIVE ROI in 105K round test. 
                    Consider Big/Small or Color bets instead.
                  </div>
                </motion.div>
              )}
            </motion.section>
          )}

          {/* PREDICTIONS TAB */}
          {store.activeTab === 'predictions' && store.predictions && (
            <motion.section
              key="predictions"
              className="tab-content"
              initial={{ opacity: 0, x: 20 }}
              animate={{ opacity: 1, x: 0 }}
              exit={{ opacity: 0, x: -20 }}
            >
              <div className="predictions-detail-grid">
                <div className="glass-card">
                  <h2 className="card-title">
                    <Brain />
                    Ensemble Predictions (Weighted Vote)
                  </h2>
                  <div className="vote-list">
                    {store.predictions.scores.map((item, idx) => (
                      <motion.div 
                        key={idx} 
                        className="vote-item"
                        initial={{ opacity: 0, x: -20 }}
                        animate={{ opacity: 1, x: 0 }}
                        transition={{ delay: idx * 0.1 }}
                      >
                        <div className="vote-rank">#{idx + 1}</div>
                        <div className="vote-number">{item.number}</div>
                        <div className="vote-bar">
                          <motion.div
                            className="vote-fill"
                            initial={{ width: 0 }}
                            animate={{ width: `${parseFloat(item.score) * 100}%` }}
                            transition={{ delay: idx * 0.1 + 0.2 }}
                          />
                        </div>
                        <div className="vote-score">{item.score}</div>
                      </motion.div>
                    ))}
                  </div>
                </div>

                <div className="glass-card">
                  <h2 className="card-title">Individual Method Predictions</h2>
                  <div className="method-list">
                    {Object.entries(store.predictions.methods).map(([method, value], idx) => (
                      value !== undefined && (
                        <motion.div
                          key={method}
                          className="method-item"
                          initial={{ opacity: 0 }}
                          animate={{ opacity: 1 }}
                          transition={{ delay: idx * 0.1 }}
                        >
                          <span className="method-name">{method.replace(/([A-Z])/g, ' $1')}</span>
                          <span className="method-value">{value}</span>
                        </motion.div>
                      )
                    ))}
                  </div>
                </div>

                <div className="glass-card full-width">
                  <h2 className="card-title">Vote Score Comparison</h2>
                  <div className="chart-container">
                    <ResponsiveContainer width="100%" height={300}>
                      <BarChart data={store.predictions.scores}>
                        <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.1)" />
                        <XAxis dataKey="number" stroke="rgba(255,255,255,0.7)" />
                        <YAxis stroke="rgba(255,255,255,0.7)" />
                        <Tooltip 
                          contentStyle={{ 
                            backgroundColor: '#1e1e3f', 
                            border: '1px solid rgba(139, 92, 246, 0.5)',
                            borderRadius: '8px'
                          }} 
                        />
                        <Bar dataKey="score" fill="url(#barGradient)" radius={[8, 8, 0, 0]} />
                        <defs>
                          <linearGradient id="barGradient" x1="0" y1="0" x2="0" y2="1">
                            <stop offset="0%" stopColor="#667eea" />
                            <stop offset="100%" stopColor="#764ba2" />
                          </linearGradient>
                        </defs>
                      </BarChart>
                    </ResponsiveContainer>
                  </div>
                </div>
              </div>
            </motion.section>
          )}

          {/* METHODS TAB */}
          {store.activeTab === 'methods' && store.advancedMetrics && (
            <motion.section
              key="methods"
              className="tab-content"
              initial={{ opacity: 0, x: 20 }}
              animate={{ opacity: 1, x: 0 }}
              exit={{ opacity: 0, x: -20 }}
            >
              <div className="methods-grid">
                <div className="glass-card">
                  <h2 className="card-title">Statistical Tests</h2>
                  <div className="stat-grid">
                    <div className="stat-box">
                      <div className="stat-box-label">Chi-Square Test</div>
                      <div className="stat-box-value">{store.advancedMetrics.randomnessScore.chiSquare}</div>
                      <div className="stat-box-hint">
                        {store.advancedMetrics.randomnessScore.isRandom ? '✓ Uniform distribution' : '⚠ Pattern detected'}
                      </div>
                    </div>
                    <div className="stat-box">
                      <div className="stat-box-label">Runs Test</div>
                      <div className="stat-box-value">{store.advancedMetrics.randomnessScore.runs}</div>
                      <div className="stat-box-hint">Independence measure</div>
                    </div>
                    <div className="stat-box">
                      <div className="stat-box-label">Entropy Analysis</div>
                      <div className="stat-box-value">{store.advancedMetrics.entropy.normalized}%</div>
                      <div className="stat-box-hint">{store.advancedMetrics.entropy.interpretation}</div>
                    </div>
                  </div>
                </div>

                <div className="glass-card">
                  <h2 className="card-title">Autocorrelation Analysis</h2>
                  <div className="autocorr-list">
                    {store.advancedMetrics.autocorrelation.lags.map((lag, idx) => (
                      <div key={idx} className="autocorr-item">
                        <span className="autocorr-label">Lag {lag}</span>
                        <div className="autocorr-bar">
                          <motion.div
                            className="autocorr-fill"
                            initial={{ width: 0 }}
                            animate={{ width: `${Math.abs(parseFloat(store.advancedMetrics.autocorrelation.values[idx])) * 100}%` }}
                          />
                        </div>
                        <span className="autocorr-value">{store.advancedMetrics.autocorrelation.values[idx]}</span>
                      </div>
                    ))}
                  </div>
                  <p className="card-footer-note">
                    {store.advancedMetrics.autocorrelation.hasPattern ? '⚠ Temporal patterns detected' : '✓ No significant autocorrelation'}
                  </p>
                </div>

                <div className="glass-card full-width">
                  <h2 className="card-title">N-Gram Pattern Analysis</h2>
                  <div className="ngram-grid">
                    <div>
                      <h3>Top Bigrams (2-sequences)</h3>
                      <div className="ngram-list">
                        {store.advancedMetrics.patterns.topBigrams.map(([pattern, count], idx) => (
                          <div key={idx} className="ngram-item">
                            <span className="ngram-pattern">{pattern}</span>
                            <span className="ngram-count">{count}×</span>
                          </div>
                        ))}
                      </div>
                    </div>
                    <div>
                      <h3>Top Trigrams (3-sequences)</h3>
                      <div className="ngram-list">
                        {store.advancedMetrics.patterns.topTrigrams.map(([pattern, count], idx) => (
                          <div key={idx} className="ngram-item">
                            <span className="ngram-pattern">{pattern}</span>
                            <span className="ngram-count">{count}×</span>
                          </div>
                        ))}
                      </div>
                    </div>
                  </div>
                </div>

                <div className="glass-card full-width">
                  <h2 className="card-title">Overdue Number Analysis</h2>
                  <div className="overdue-grid">
                    {store.advancedMetrics.patterns.overdueNumbers.slice(0, 10).map((item, idx) => (
                      <motion.div
                        key={idx}
                        className="overdue-item"
                        initial={{ opacity: 0, scale: 0.9 }}
                        animate={{ opacity: 1, scale: 1 }}
                        transition={{ delay: idx * 0.05 }}
                      >
                        <div className="overdue-number">{item.number}</div>
                        <div className="overdue-score">{item.overdue.toFixed(1)}× overdue</div>
                      </motion.div>
                    ))}
                  </div>
                </div>
              </div>
            </motion.section>
          )}

          {/* ANALYSIS TAB */}
          {store.activeTab === 'analysis' && store.analysis && (
            <motion.section
              key="analysis"
              className="tab-content"
              initial={{ opacity: 0, x: 20 }}
              animate={{ opacity: 1, x: 0 }}
              exit={{ opacity: 0, x: -20 }}
            >
              <div className="analysis-grid">
                <div className="glass-card">
                  <h2 className="card-title">🔥 Hot Numbers</h2>
                  <div className="chart-container">
                    <ResponsiveContainer width="100%" height={300}>
                      <BarChart data={store.analysis.hotNumbers}>
                        <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.1)" />
                        <XAxis dataKey="number" stroke="rgba(255,255,255,0.7)" />
                        <YAxis stroke="rgba(255,255,255,0.7)" />
                        <Tooltip contentStyle={{ backgroundColor: '#1e1e3f', border: '1px solid #ef4444', borderRadius: '8px' }} />
                        <Bar dataKey="frequency" fill="#ef4444" radius={[8, 8, 0, 0]} />
                      </BarChart>
                    </ResponsiveContainer>
                  </div>
                </div>

                <div className="glass-card">
                  <h2 className="card-title">❄️ Cold Numbers</h2>
                  <div className="chart-container">
                    <ResponsiveContainer width="100%" height={300}>
                      <BarChart data={store.analysis.coldNumbers}>
                        <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.1)" />
                        <XAxis dataKey="number" stroke="rgba(255,255,255,0.7)" />
                        <YAxis stroke="rgba(255,255,255,0.7)" />
                        <Tooltip contentStyle={{ backgroundColor: '#1e1e3f', border: '1px solid #3b82f6', borderRadius: '8px' }} />
                        <Bar dataKey="frequency" fill="#3b82f6" radius={[8, 8, 0, 0]} />
                      </BarChart>
                    </ResponsiveContainer>
                  </div>
                </div>

                <div className="glass-card full-width">
                  <h2 className="card-title">Overall Frequency Distribution</h2>
                  <div className="chart-container">
                    <ResponsiveContainer width="100%" height={350}>
                      <BarChart data={store.analysis.numberFreq.map((freq, num) => ({ number: num, frequency: freq }))}>
                        <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.1)" />
                        <XAxis dataKey="number" stroke="rgba(255,255,255,0.7)" />
                        <YAxis stroke="rgba(255,255,255,0.7)" />
                        <Tooltip contentStyle={{ backgroundColor: '#1e1e3f', border: '1px solid #8b5cf6', borderRadius: '8px' }} />
                        <Bar dataKey="frequency" fill="url(#freqGradient)" radius={[8, 8, 0, 0]} />
                        <defs>
                          <linearGradient id="freqGradient" x1="0" y1="0" x2="0" y2="1">
                            <stop offset="0%" stopColor="#8b5cf6" />
                            <stop offset="100%" stopColor="#ec4899" />
                          </linearGradient>
                        </defs>
                      </BarChart>
                    </ResponsiveContainer>
                  </div>
                </div>
              </div>
            </motion.section>
          )}
        </AnimatePresence>
      </main>

      {/* Footer */}
      <footer className="app-footer glass-card">
        <div className="footer-content">
          <p>⚠️ <strong>Disclaimer:</strong> This engine uses professional quantitative analysis but cannot guarantee outcomes for random games.</p>
          <p>Designed for analytical entertainment and data exploration. 🎲</p>
        </div>
      </footer>
    </div>
  );
}

export default App;
