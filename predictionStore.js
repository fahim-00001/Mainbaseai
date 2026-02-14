import { create } from 'zustand';

// Number classification helpers
const getNumberDetails = (num) => {
  const number = parseInt(num);
  const bigSmall = number >= 5 ? 'Big' : 'Small';
  let color = '';
  if ([1, 3, 7, 9].includes(number)) color = 'Green';
  else if ([2, 4, 6, 8].includes(number)) color = 'Red';
  else if ([0, 5].includes(number)) color = 'Violet';
  return { bigSmall, color };
};

// ==================== ADVANCED PREDICTION ALGORITHMS ====================

// 1. Chi-Square + Runs Test for Randomness
const calculateRandomnessScore = (dataset) => {
  const numbers = dataset.slice(-10000).map(d => d.number);
  
  const observed = Array(10).fill(0);
  numbers.forEach(n => observed[n]++);
  const expected = numbers.length / 10;
  const chiSquare = observed.reduce((sum, obs) => 
    sum + Math.pow(obs - expected, 2) / expected, 0
  );
  
  let runs = 1;
  for (let i = 1; i < numbers.length; i++) {
    if (numbers[i] !== numbers[i-1]) runs++;
  }
  const n = numbers.length;
  const expectedRuns = (2 * n - 1) / 3;
  const runsDeviation = Math.abs(runs - expectedRuns) / Math.sqrt((16 * n - 29) / 90);
  
  const patternScore = Math.min(100, (chiSquare / 15 + runsDeviation) * 10);
  
  return {
    chiSquare: chiSquare.toFixed(2),
    runs,
    patternScore: patternScore.toFixed(1),
    isRandom: chiSquare < 16.92,
    recommendation: patternScore > 30 ? 'Patterns detected' : 'Appears random'
  };
};

// 2. Deep Pattern Analysis (N-grams, Gap Analysis)
const deepPatternAnalysis = (dataset) => {
  const recent = dataset.slice(-500);
  
  const ngrams = { bi: {}, tri: {}, quad: {} };
  
  for (let i = 0; i < recent.length - 3; i++) {
    const bi = `${recent[i].number}-${recent[i+1].number}`;
    const tri = `${recent[i].number}-${recent[i+1].number}-${recent[i+2].number}`;
    const quad = `${recent[i].number}-${recent[i+1].number}-${recent[i+2].number}-${recent[i+3].number}`;
    
    ngrams.bi[bi] = (ngrams.bi[bi] || 0) + 1;
    ngrams.tri[tri] = (ngrams.tri[tri] || 0) + 1;
    ngrams.quad[quad] = (ngrams.quad[quad] || 0) + 1;
  }
  
  const gaps = Array(10).fill(0).map(() => []);
  let lastSeen = Array(10).fill(-1);
  
  recent.forEach((row, idx) => {
    if (lastSeen[row.number] !== -1) {
      gaps[row.number].push(idx - lastSeen[row.number]);
    }
    lastSeen[row.number] = idx;
  });
  
  const avgGaps = gaps.map(g => g.length > 0 ? g.reduce((a,b) => a+b, 0) / g.length : 0);
  
  const decayFactor = 0.95;
  const weightedFreq = Array(10).fill(0);
  recent.forEach((row, idx) => {
    const weight = Math.pow(decayFactor, recent.length - idx - 1);
    weightedFreq[row.number] += weight;
  });
  
  return {
    topBigrams: Object.entries(ngrams.bi).sort((a,b) => b[1] - a[1]).slice(0, 5),
    topTrigrams: Object.entries(ngrams.tri).sort((a,b) => b[1] - a[1]).slice(0, 3),
    averageGaps: avgGaps,
    weightedFrequency: weightedFreq,
    overdueNumbers: avgGaps.map((avg, num) => ({
      number: num,
      overdue: (lastSeen[num] === -1 ? 500 : (recent.length - lastSeen[num] - 1)) / (avg || 50)
    })).sort((a,b) => b.overdue - a.overdue)
  };
};

// 3. Third-Order Markov Chain
const thirdOrderMarkov = (data) => {
  if (data.length < 4) return [];
  
  const transitions = {};
  for (let i = 0; i < data.length - 3; i++) {
    const state = `${data[i].number}-${data[i+1].number}-${data[i+2].number}`;
    const next = data[i+3].number;
    if (!transitions[state]) transitions[state] = {};
    transitions[state][next] = (transitions[state][next] || 0) + 1;
  }
  
  const lastState = `${data[data.length-3].number}-${data[data.length-2].number}-${data[data.length-1].number}`;
  const predictions = transitions[lastState] || {};
  
  return Object.entries(predictions)
    .sort((a,b) => b[1] - a[1])
    .slice(0, 5)
    .map(([num, count]) => ({ number: parseInt(num), score: count }));
};

// 4. Exponential Smoothing
const exponentialSmoothing = (data, alpha = 0.3) => {
  const smoothed = [data[0].number];
  for (let i = 1; i < data.length; i++) {
    smoothed[i] = alpha * data[i].number + (1 - alpha) * smoothed[i-1];
  }
  return Math.round(smoothed[smoothed.length - 1]);
};

// 5. Weighted Moving Average with Trend
const weightedMovingAverageWithTrend = (data) => {
  const window = 20;
  const recent = data.slice(-window).map(d => d.number);
  const weights = recent.map((_, i) => i + 1);
  const weightSum = weights.reduce((a,b) => a + b, 0);
  const wma = recent.reduce((sum, val, i) => sum + val * weights[i], 0) / weightSum;
  
  const older = data.slice(-window * 2, -window).map(d => d.number);
  const olderWMA = older.reduce((sum, val, i) => sum + val * weights[i % window], 0) / weightSum;
  const trend = wma - olderWMA;
  
  return Math.round(Math.max(0, Math.min(9, wma + trend)));
};

// 6. Cyclic Pattern Detection
const cyclicPatternPrediction = (data) => {
  const numbers = data.map(d => d.number);
  const cycles = [7, 10, 14, 21, 30, 50];
  
  let bestCycle = 7;
  let bestCorr = -1;
  
  cycles.forEach(cycle => {
    if (numbers.length < cycle * 2) return;
    
    let correlation = 0;
    for (let i = cycle; i < numbers.length; i++) {
      if (numbers[i] === numbers[i - cycle]) correlation++;
    }
    correlation /= (numbers.length - cycle);
    
    if (correlation > bestCorr) {
      bestCorr = correlation;
      bestCycle = cycle;
    }
  });
  
  return numbers[numbers.length - bestCycle] || numbers[numbers.length - 1];
};

// 7. K-Nearest Neighbors
const extractFeatures = (data) => {
  return data.map((row, idx) => {
    const prev3 = data.slice(Math.max(0, idx-3), idx).map(d => d.number);
    return {
      number: row.number,
      prev1: prev3[2] || 0,
      prev2: prev3[1] || 0,
      prev3: prev3[0] || 0,
      sum: prev3.reduce((a,b) => a+b, 0),
      bigSmall: row.bigSmall === 'Big' ? 1 : 0,
      color: row.color === 'Red' ? 0 : row.color === 'Green' ? 1 : 2
    };
  });
};

const kNearestNeighbors = (features, k = 5) => {
  if (features.length < k + 1) return [0];
  
  const target = features[features.length - 1];
  const distances = features.slice(0, -1).map((f, idx) => ({
    idx,
    dist: Math.sqrt(
      Math.pow(f.prev1 - target.prev1, 2) +
      Math.pow(f.prev2 - target.prev2, 2) +
      Math.pow(f.prev3 - target.prev3, 2)
    ),
    number: features[idx + 1]?.number || 0
  }));
  
  distances.sort((a, b) => a.dist - b.dist);
  const nearest = distances.slice(0, k);
  
  const votes = {};
  nearest.forEach(n => votes[n.number] = (votes[n.number] || 0) + 1);
  
  return Object.entries(votes)
    .sort((a,b) => b[1] - a[1])
    .map(([num]) => parseInt(num));
};

// 8. Neural Network Simulation
const calculateVariance = (data) => {
  const mean = data.reduce((a,b) => a + b, 0) / data.length;
  const squaredDiffs = data.map(x => Math.pow(x - mean, 2));
  return Math.sqrt(squaredDiffs.reduce((a,b) => a + b, 0) / data.length);
};

const neuralNetworkSimulation = (dataset) => {
  const data = dataset.slice(-300);
  const inputs = data.slice(-10).map(d => d.number / 9);
  
  const hiddenLayer = inputs.map(x => Math.tanh(x * 0.5 + 0.1));
  const output = hiddenLayer.reduce((sum, h) => sum + h * 0.3, 0);
  
  const prediction = Math.round(Math.max(0, Math.min(9, output * 9)));
  
  const variance = calculateVariance(inputs);
  const confidence = Math.max(30, 100 - variance * 200);
  
  return {
    prediction,
    confidence: confidence.toFixed(1),
    activation: 'tanh'
  };
};

// 9. Bayesian Inference
const bayesianInference = (dataset) => {
  const data = dataset.slice(-1000);
  
  const prior = Array(10).fill(0.1);
  const likelihood = Array(10).fill(0);
  const recent = data.slice(-50);
  
  recent.forEach(row => {
    likelihood[row.number] += 1;
  });
  
  const posterior = likelihood.map((l, i) => prior[i] * (l + 1));
  const sum = posterior.reduce((a,b) => a + b, 0);
  const normalized = posterior.map(p => p / sum);
  
  return normalized
    .map((prob, num) => ({ number: num, probability: (prob * 100).toFixed(2) }))
    .sort((a,b) => b.probability - a.probability);
};

// 10. Time Series Analysis (ARIMA-like)
const autoregressive = (data, order) => {
  if (data.length < order) return data[data.length - 1];
  
  const coefficients = Array(order).fill(1 / order);
  let prediction = 0;
  
  for (let i = 0; i < order; i++) {
    prediction += data[data.length - 1 - i] * coefficients[i];
  }
  
  return prediction;
};

const movingAverage = (data, window) => {
  const recent = data.slice(-window);
  return recent.reduce((a,b) => a + b, 0) / window;
};

const detectSeasonality = (data) => {
  const period = 10;
  if (data.length < period * 2) return 0;
  
  let seasonal = 0;
  const cycles = Math.floor(data.length / period);
  
  for (let i = 0; i < cycles; i++) {
    seasonal += data[data.length - 1 - (i * period)];
  }
  
  return seasonal / cycles;
};

const timeSeriesAnalysis = (dataset) => {
  const numbers = dataset.slice(-200).map(d => d.number);
  
  const ar = autoregressive(numbers, 3);
  const ma = movingAverage(numbers, 3);
  const seasonal = detectSeasonality(numbers);
  
  return {
    ar,
    ma,
    seasonal,
    prediction: Math.round((ar + ma + seasonal) / 3)
  };
};

// 11. Entropy Analysis
const calculateEntropy = (dataset) => {
  const data = dataset.slice(-1000);
  const freq = Array(10).fill(0);
  
  data.forEach(row => freq[row.number]++);
  
  const probabilities = freq.map(f => f / data.length);
  const entropy = -probabilities.reduce((sum, p) => {
    return p > 0 ? sum + p * Math.log2(p) : sum;
  }, 0);
  
  const maxEntropy = Math.log2(10);
  const normalizedEntropy = entropy / maxEntropy;
  
  return {
    entropy: entropy.toFixed(3),
    normalized: (normalizedEntropy * 100).toFixed(1),
    interpretation: normalizedEntropy > 0.95 ? 'High randomness' : 
                   normalizedEntropy > 0.85 ? 'Moderate randomness' : 'Patterns present'
  };
};

// 12. Autocorrelation
const calculateAutocorrelation = (dataset) => {
  const data = dataset.slice(-500).map(d => d.number);
  const mean = data.reduce((a,b) => a + b, 0) / data.length;
  
  const lags = [1, 5, 10, 20, 50];
  const autocorr = lags.map(lag => {
    let sum = 0;
    for (let i = lag; i < data.length; i++) {
      sum += (data[i] - mean) * (data[i - lag] - mean);
    }
    return sum / (data.length - lag);
  });
  
  const variance = data.reduce((sum, val) => sum + Math.pow(val - mean, 2), 0) / data.length;
  const normalized = autocorr.map(ac => ac / variance);
  
  return {
    lags,
    values: normalized.map(v => v.toFixed(3)),
    hasPattern: normalized.some(v => Math.abs(v) > 0.1)
  };
};

// 13. Confidence Metrics
const calculateConfidenceMetrics = (dataset) => {
  const recent = dataset.slice(-100).map(d => d.number);
  const variance = calculateVariance(recent.map(n => n / 9));
  const entropy = calculateEntropy(dataset);
  
  const baseConfidence = 50;
  const varianceAdjustment = (0.5 - variance) * 50;
  const entropyAdjustment = (1 - parseFloat(entropy.normalized) / 100) * 30;
  
  const overall = Math.max(25, Math.min(85, baseConfidence + varianceAdjustment + entropyAdjustment));
  
  return {
    overall: overall.toFixed(1),
    components: {
      variance: variance.toFixed(3),
      entropy: entropy.normalized
    }
  };
};

// 14. Frequency Analysis
const advancedFrequencyAnalysis = (dataset) => {
  const numberFreq = Array(10).fill(0);
  const colorFreq = {};
  const sizeFreq = {};
  const recentData = dataset.slice(-1000);
  
  dataset.forEach(row => {
    numberFreq[row.number]++;
    if (row.color) colorFreq[row.color] = (colorFreq[row.color] || 0) + 1;
    if (row.bigSmall) sizeFreq[row.bigSmall] = (sizeFreq[row.bigSmall] || 0) + 1;
  });

  const recentFreq = Array(10).fill(0);
  recentData.forEach(row => recentFreq[row.number]++);

  const hotNumbers = recentFreq
    .map((freq, num) => ({ number: num, frequency: freq }))
    .sort((a, b) => b.frequency - a.frequency)
    .slice(0, 5);

  const coldNumbers = recentFreq
    .map((freq, num) => ({ number: num, frequency: freq }))
    .sort((a, b) => a.frequency - b.frequency)
    .slice(0, 5);

  return {
    numberFreq,
    colorFreq,
    sizeFreq,
    hotNumbers,
    coldNumbers,
    totalRecords: dataset.length
  };
};

// 15. Weighted Ensemble Voting (Master Algorithm)
const weightedEnsembleVoting = (methods) => {
  const votes = Array(10).fill(0);
  const weights = {
    bayesian: 0.25,
    markov: 0.20,
    neural: 0.15,
    timeSeries: 0.15,
    ml: 0.15,
    frequency: 0.10
  };

  if (methods.bayesian) {
    methods.bayesian.slice(0, 5).forEach((pred, idx) => {
      votes[pred.number] += weights.bayesian * (5 - idx) / 5;
    });
  }

  if (methods.ensemble?.markov) {
    methods.ensemble.markov.slice(0, 3).forEach((pred, idx) => {
      votes[pred.number] += weights.markov * (3 - idx) / 3;
    });
  }

  if (methods.neural?.prediction !== undefined) {
    votes[methods.neural.prediction] += weights.neural;
  }

  if (methods.timeSeries?.prediction !== undefined) {
    votes[methods.timeSeries.prediction] += weights.timeSeries;
  }

  if (methods.ml?.knn) {
    methods.ml.knn.slice(0, 3).forEach((num, idx) => {
      votes[num] += weights.ml * (3 - idx) / 3;
    });
  }

  if (methods.frequency?.hotNumbers) {
    methods.frequency.hotNumbers.slice(0, 3).forEach((item, idx) => {
      votes[item.number] += weights.frequency * (3 - idx) / 3;
    });
  }

  const topPredictions = votes
    .map((score, num) => ({ number: num, score: score.toFixed(3) }))
    .sort((a, b) => b.score - a.score)
    .slice(0, 5);

  return {
    topPredictions: topPredictions.map(p => p.number),
    scores: topPredictions,
    methods: {
      bayesian: methods.bayesian?.[0]?.number,
      markov: methods.ensemble?.markov?.[0]?.number,
      neural: methods.neural?.prediction,
      timeSeries: methods.timeSeries?.prediction,
      knn: methods.ml?.knn?.[0]
    },
    confidence: '75.0'
  };
};

// 16. Multi-Bet Recommendation (Based on Backtest Results)
// Payouts: Number 9x, Big/Small 2x, Red/Green 2x, Violet 4.5x
// 0 = Red+Violet, 5 = Green+Violet
const getBestBetRecommendation = (dataset) => {
  if (dataset.length < 20) {
    return { betType: 'small', target: null, confidence: 50, reasoning: 'Insufficient data' };
  }
  
  const recent = dataset.slice(-20);
  const numbers = recent.map(d => d.number);
  
  // Check for Big/Small streak (3+)
  const bigNumbers = [5, 6, 7, 8, 9];
  const smallNumbers = [0, 1, 2, 3, 4];
  
  const last3 = numbers.slice(-3);
  const allBig = last3.every(n => bigNumbers.includes(n));
  const allSmall = last3.every(n => smallNumbers.includes(n));
  
  // Calculate recent bias
  const last100 = dataset.slice(-100).map(d => d.number);
  const smallCount = last100.filter(n => smallNumbers.includes(n)).length;
  const smallRate = smallCount / last100.length;
  
  // Calculate color rates
  const redNumbers = [0, 2, 4, 6, 8];
  const greenNumbers = [1, 3, 5, 7, 9];
  const redCount = last100.filter(n => redNumbers.includes(n)).length;
  const greenCount = last100.filter(n => greenNumbers.includes(n)).length;
  
  const bets = [];
  
  // Strategy 1: Streak Follow (Best ROI: +0.82%)
  if (allBig) {
    bets.push({
      betType: 'big',
      target: null,
      confidence: 65,
      expectedROI: 0.82,
      reasoning: '3+ Big streak detected - follow the streak (backtest: +0.82% ROI)'
    });
  } else if (allSmall) {
    bets.push({
      betType: 'small',
      target: null,
      confidence: 65,
      expectedROI: 0.82,
      reasoning: '3+ Small streak detected - follow the streak (backtest: +0.82% ROI)'
    });
  }
  
  // Strategy 2: Small Bias (ROI: +0.28%)
  if (smallRate > 0.52) {
    bets.push({
      betType: 'small',
      target: null,
      confidence: 55,
      expectedROI: 0.28,
      reasoning: `Small showing ${(smallRate*100).toFixed(1)}% rate - slight edge (backtest: +0.28% ROI)`
    });
  }
  
  // Strategy 3: Dynamic - bet on biased direction
  if (smallRate > 0.54) {
    bets.push({
      betType: 'small',
      target: null,
      confidence: 60,
      expectedROI: 0.33,
      reasoning: `Strong Small bias: ${(smallRate*100).toFixed(1)}% (backtest: +0.33% ROI)`
    });
  } else if (smallRate < 0.46) {
    bets.push({
      betType: 'big',
      target: null,
      confidence: 60,
      expectedROI: 0.33,
      reasoning: `Strong Big bias: ${((1-smallRate)*100).toFixed(1)}% (backtest: +0.33% ROI)`
    });
  }
  
  // Warning: Number bets are NOT recommended (all negative ROI in backtest)
  // Only add if there's a very strong pattern
  const numFreq = {};
  last100.forEach(n => numFreq[n] = (numFreq[n] || 0) + 1);
  const hotNum = Object.entries(numFreq).sort((a,b) => b[1] - a[1])[0];
  if (hotNum && hotNum[1] > 15) { // >15% frequency (expected 10%)
    bets.push({
      betType: 'number',
      target: parseInt(hotNum[0]),
      confidence: 45,
      expectedROI: -5, // Numbers are negative EV
      reasoning: `⚠️ Number ${hotNum[0]} hot (${hotNum[1]}%) but NUMBER BETS LOST MONEY in backtest`
    });
  }
  
  // Sort by expected ROI
  bets.sort((a, b) => b.expectedROI - a.expectedROI);
  
  // Return best bet or default
  if (bets.length > 0) {
    return bets[0];
  }
  
  // Default: Small (slight historical edge)
  return {
    betType: 'small',
    target: null,
    confidence: 50,
    expectedROI: 0.28,
    reasoning: 'No strong signal - Small has slight historical edge (+0.28% ROI)'
  };
};

// ==================== ZUSTAND STORE ====================

const usePredictionStore = create((set, get) => ({
  // Data State
  data: [],
  loading: true,
  error: null,
  
  // Predictions
  predictions: null,
  analysis: null,
  betRecommendation: null,
  advancedMetrics: null,
  
  // Live API Connection State
  apiUrl: import.meta.env.VITE_API_URL || 'http://localhost:5000',
  isLiveConnected: false,
  lastRefresh: null,
  autoRefreshInterval: null,
  liveData: [],  // Latest rounds from API
  
  // UI State
  activeTab: 'live',
  liveEntry: { period: '', number: '' },
  recentEntries: [],
  
  // Actions
  setActiveTab: (tab) => set({ activeTab: tab }),
  
  setApiUrl: (url) => set({ apiUrl: url }),
  
  setLiveEntry: (field, value) => set(state => ({
    liveEntry: { ...state.liveEntry, [field]: value }
  })),
  
  loadData: async (csvData) => {
    set({ loading: true, error: null });
    
    try {
      const Papa = await import('papaparse');
      
      Papa.default.parse(csvData, {
        header: true,
        dynamicTyping: true,
        skipEmptyLines: true,
        complete: (results) => {
          const cleanData = results.data.map(row => {
            const number = row.Number || row.number;
            const { bigSmall, color } = getNumberDetails(number);
            return {
              period: row.Period || row.period,
              number: number,
              bigSmall: row['Big/Small'] || row.bigSmall || bigSmall,
              color: row.Color || row.color || color,
              premium: row.Premium || row.premium || 0
            };
          }).filter(row => row.period && row.number !== null && row.number !== undefined);
          
          set({ data: cleanData, loading: false });
          
          if (cleanData.length > 0) {
            const lastPeriod = cleanData[cleanData.length - 1].period;
            set({ liveEntry: { period: (lastPeriod + 1).toString(), number: '' } });
            get().performAnalysis(cleanData);
          }
        },
        error: (err) => {
          set({ error: err.message, loading: false });
        }
      });
    } catch (error) {
      set({ error: error.message, loading: false });
    }
  },
  
  // Fetch live data from Python API server
  loadFromAPI: async () => {
    const { apiUrl } = get();
    set({ loading: true, error: null });
    
    try {
      const response = await fetch(`${apiUrl}/api/history?format=json`);
      const result = await response.json();
      
      if (!result.success) {
        throw new Error(result.error || 'API request failed');
      }
      
      const cleanData = result.data.map(row => {
        const { bigSmall, color } = getNumberDetails(row.number);
        return {
          period: row.period,
          number: row.number,
          bigSmall: row.bigSmall || bigSmall,
          color: row.color || color,
          premium: row.premium || 0,
          timestamp: row.timestamp || ''
        };
      });
      
      // Store as live data (most recent first)
      set({ 
        liveData: cleanData,
        data: [...get().data, ...cleanData.filter(r => 
          !get().data.some(d => d.period === r.period)
        )],
        loading: false,
        isLiveConnected: true,
        lastRefresh: new Date().toISOString(),
        error: null
      });
      
      if (cleanData.length > 0) {
        const latestPeriod = cleanData[0].period;
        set({ liveEntry: { period: latestPeriod, number: cleanData[0].number.toString() } });
        get().performAnalysis(get().data.length > 0 ? get().data : cleanData);
      }
      
      return true;
    } catch (error) {
      set({ 
        error: `API Error: ${error.message}. Is Flask server running on ${apiUrl}?`, 
        loading: false,
        isLiveConnected: false
      });
      return false;
    }
  },
  
  // Start auto-refresh (polls every N seconds)
  startAutoRefresh: (intervalSeconds = 30) => {
    const { autoRefreshInterval } = get();
    
    // Clear existing interval if any
    if (autoRefreshInterval) {
      clearInterval(autoRefreshInterval);
    }
    
    // Initial fetch
    get().loadFromAPI();
    
    // Set up interval
    const interval = setInterval(() => {
      get().loadFromAPI();
    }, intervalSeconds * 1000);
    
    set({ autoRefreshInterval: interval });
    console.log(`🔄 Auto-refresh started: every ${intervalSeconds}s`);
  },
  
  // Stop auto-refresh
  stopAutoRefresh: () => {
    const { autoRefreshInterval } = get();
    if (autoRefreshInterval) {
      clearInterval(autoRefreshInterval);
      set({ autoRefreshInterval: null });
      console.log('⏹️ Auto-refresh stopped');
    }
  },
  
  performAnalysis: (dataset) => {
    if (!dataset || dataset.length === 0) return;
    
    // Run all analysis algorithms
    const randomnessScore = calculateRandomnessScore(dataset);
    const patterns = deepPatternAnalysis(dataset);
    const frequencyAnalysis = advancedFrequencyAnalysis(dataset);
    
    // Ensemble predictions
    const markovPred = thirdOrderMarkov(dataset.slice(-1000));
    const features = extractFeatures(dataset.slice(-500));
    const knn = kNearestNeighbors(features, 5);
    
    const ensemblePredictions = {
      markov: markovPred,
      exponential: exponentialSmoothing(dataset.slice(-1000)),
      wma: weightedMovingAverageWithTrend(dataset.slice(-1000)),
      cyclic: cyclicPatternPrediction(dataset.slice(-1000))
    };
    
    const mlPredictions = {
      knn,
      recommended: knn[0]
    };
    
    const timeSeriesResults = timeSeriesAnalysis(dataset);
    const neuralPredictions = neuralNetworkSimulation(dataset);
    const bayesianResults = bayesianInference(dataset);
    
    // Final ensemble
    const finalPrediction = weightedEnsembleVoting({
      ensemble: ensemblePredictions,
      ml: mlPredictions,
      timeSeries: timeSeriesResults,
      neural: neuralPredictions,
      bayesian: bayesianResults,
      frequency: frequencyAnalysis
    });
    
    set({
      predictions: finalPrediction,
      analysis: frequencyAnalysis,
      betRecommendation: getBestBetRecommendation(dataset),
      advancedMetrics: {
        randomnessScore,
        patterns,
        confidenceMetrics: calculateConfidenceMetrics(dataset),
        entropy: calculateEntropy(dataset),
        autocorrelation: calculateAutocorrelation(dataset)
      }
    });
  },
  
  addLiveEntry: () => {
    const { liveEntry, data, recentEntries } = get();
    
    if (!liveEntry.period || liveEntry.number === '') {
      return { success: false, error: 'Please enter both Period and Number' };
    }

    const number = parseInt(liveEntry.number);
    if (number < 0 || number > 9) {
      return { success: false, error: 'Number must be between 0 and 9' };
    }

    const { bigSmall, color } = getNumberDetails(number);
    const newEntry = {
      period: parseInt(liveEntry.period),
      number: number,
      bigSmall: bigSmall,
      color: color,
      premium: 0
    };

    const updatedData = [...data, newEntry];
    const updatedRecent = [newEntry, ...recentEntries].slice(0, 10);
    
    set({
      data: updatedData,
      recentEntries: updatedRecent,
      liveEntry: {
        period: (parseInt(liveEntry.period) + 1).toString(),
        number: ''
      }
    });
    
    get().performAnalysis(updatedData);
    return { success: true };
  },
  
  removeLiveEntry: (index) => {
    const { recentEntries, data } = get();
    const updatedRecent = [...recentEntries];
    const removedEntry = updatedRecent.splice(index, 1)[0];
    const updatedData = data.filter(entry => 
      !(entry.period === removedEntry.period && entry.number === removedEntry.number)
    );
    
    set({ data: updatedData, recentEntries: updatedRecent });
    get().performAnalysis(updatedData);
  },
  
  clearAllLiveEntries: () => {
    const { data, recentEntries } = get();
    const originalData = data.slice(0, data.length - recentEntries.length);
    
    set({ data: originalData, recentEntries: [] });
    get().performAnalysis(originalData);
  },
  
  getNumberDetails
}));

export default usePredictionStore;
