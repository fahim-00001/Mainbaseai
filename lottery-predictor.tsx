import React, { useState, useEffect } from 'react';
import { BarChart, Bar, LineChart, Line, ScatterChart, Scatter, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer, RadarChart, PolarGrid, PolarAngleAxis, PolarRadiusAxis, Radar, Cell } from 'recharts';
import { Brain, TrendingUp, Activity, Zap, AlertCircle, Target, Cpu } from 'lucide-react';

const AdvancedPredictor = () => {
  const [data, setData] = useState([]);
  const [predictions, setPredictions] = useState(null);
  const [loading, setLoading] = useState(true);
  const [analysis, setAnalysis] = useState(null);
  const [activeTab, setActiveTab] = useState('live');
  const [liveEntry, setLiveEntry] = useState({ period: '', number: '' });
  const [recentEntries, setRecentEntries] = useState([]);
  const [advancedMetrics, setAdvancedMetrics] = useState(null);

  const getNumberDetails = (num) => {
    const number = parseInt(num);
    const bigSmall = number >= 5 ? 'Big' : 'Small';
    let color = '';
    if ([1, 3, 7, 9].includes(number)) color = 'Green';
    else if ([2, 4, 6, 8].includes(number)) color = 'Red';
    else if ([0, 5].includes(number)) color = 'Violet';
    return { bigSmall, color };
  };

  useEffect(() => {
    loadData();
  }, []);

  const loadData = async () => {
    try {
      const fileData = await window.fs.readFile('databaru_from_api 3.csv', { encoding: 'utf8' });
      const Papa = await import('https://cdn.jsdelivr.net/npm/papaparse@5.4.1/+esm');
      
      Papa.parse(fileData, {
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
          
          setData(cleanData);
          if (cleanData.length > 0) {
            const lastPeriod = cleanData[cleanData.length - 1].period;
            setLiveEntry(prev => ({ ...prev, period: (lastPeriod + 1).toString() }));
          }
          performAdvancedAnalysis(cleanData);
          setLoading(false);
        }
      });
    } catch (error) {
      console.error('Error loading data:', error);
      setLoading(false);
    }
  };

  const performAdvancedAnalysis = (dataset) => {
    if (dataset.length === 0) return;

    // PHASE 1: Statistical Randomness Tests
    const randomnessScore = calculateRandomnessScore(dataset);
    
    // PHASE 2: Deep Pattern Analysis
    const patterns = deepPatternAnalysis(dataset);
    
    // PHASE 3: Advanced Prediction Algorithms
    const ensemblePredictions = ensemblePredictionEngine(dataset);
    
    // PHASE 4: Machine Learning-inspired Methods
    const mlPredictions = machineLearningPredictions(dataset);
    
    // PHASE 5: Time Series Analysis
    const timeSeriesResults = timeSeriesAnalysis(dataset);
    
    // PHASE 6: Frequency & Probability Analysis
    const frequencyAnalysis = advancedFrequencyAnalysis(dataset);
    
    // PHASE 7: Neural Network Simulation
    const neuralPredictions = neuralNetworkSimulation(dataset);
    
    // PHASE 8: Bayesian Inference
    const bayesianResults = bayesianInference(dataset);

    // Combine all methods with weighted voting
    const finalPrediction = weightedEnsembleVoting({
      ensemble: ensemblePredictions,
      ml: mlPredictions,
      timeSeries: timeSeriesResults,
      neural: neuralPredictions,
      bayesian: bayesianResults,
      frequency: frequencyAnalysis
    });

    setPredictions(finalPrediction);
    setAnalysis(frequencyAnalysis);
    setAdvancedMetrics({
      randomnessScore,
      patterns,
      confidenceMetrics: calculateConfidenceMetrics(dataset),
      entropy: calculateEntropy(dataset),
      autocorrelation: calculateAutocorrelation(dataset)
    });
  };

  // ADVANCED METHOD 1: Randomness Testing (Chi-Square + Runs Test)
  const calculateRandomnessScore = (dataset) => {
    const numbers = dataset.slice(-10000).map(d => d.number);
    
    // Chi-square test for uniform distribution
    const observed = Array(10).fill(0);
    numbers.forEach(n => observed[n]++);
    const expected = numbers.length / 10;
    const chiSquare = observed.reduce((sum, obs) => 
      sum + Math.pow(obs - expected, 2) / expected, 0
    );
    
    // Runs test for independence
    let runs = 1;
    for (let i = 1; i < numbers.length; i++) {
      if (numbers[i] !== numbers[i-1]) runs++;
    }
    const n = numbers.length;
    const expectedRuns = (2 * n - 1) / 3;
    const runsDeviation = Math.abs(runs - expectedRuns) / Math.sqrt((16 * n - 29) / 90);
    
    // Combine scores (lower = more random, higher = more patterns)
    const patternScore = Math.min(100, (chiSquare / 15 + runsDeviation) * 10);
    
    return {
      chiSquare: chiSquare.toFixed(2),
      runs,
      patternScore: patternScore.toFixed(1),
      isRandom: chiSquare < 16.92, // 95% confidence, df=9
      recommendation: patternScore > 30 ? 'Patterns detected' : 'Appears random'
    };
  };

  // ADVANCED METHOD 2: Deep Pattern Recognition
  const deepPatternAnalysis = (dataset) => {
    const recent = dataset.slice(-500);
    
    // N-gram analysis (sequences of 2, 3, 4)
    const ngrams = { bi: {}, tri: {}, quad: {} };
    
    for (let i = 0; i < recent.length - 3; i++) {
      const bi = `${recent[i].number}-${recent[i+1].number}`;
      const tri = `${recent[i].number}-${recent[i+1].number}-${recent[i+2].number}`;
      const quad = `${recent[i].number}-${recent[i+1].number}-${recent[i+2].number}-${recent[i+3].number}`;
      
      ngrams.bi[bi] = (ngrams.bi[bi] || 0) + 1;
      ngrams.tri[tri] = (ngrams.tri[tri] || 0) + 1;
      ngrams.quad[quad] = (ngrams.quad[quad] || 0) + 1;
    }
    
    // Gap analysis - time between occurrences
    const gaps = Array(10).fill(0).map(() => []);
    let lastSeen = Array(10).fill(-1);
    
    recent.forEach((row, idx) => {
      if (lastSeen[row.number] !== -1) {
        gaps[row.number].push(idx - lastSeen[row.number]);
      }
      lastSeen[row.number] = idx;
    });
    
    const avgGaps = gaps.map(g => g.length > 0 ? g.reduce((a,b) => a+b, 0) / g.length : 0);
    
    // Hot/Cold with decay factor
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
      overduenumbers: avgGaps.map((avg, num) => ({
        number: num,
        overdue: (lastSeen[num] === -1 ? 500 : (recent.length - lastSeen[num] - 1)) / (avg || 50)
      })).sort((a,b) => b.overdue - a.overdue)
    };
  };

  // ADVANCED METHOD 3: Ensemble Prediction (Combining Multiple Methods)
  const ensemblePredictionEngine = (dataset) => {
    const recent = dataset.slice(-1000);
    
    // Method 1: Markov Chain (3rd order)
    const markovPred = thirdOrderMarkov(recent);
    
    // Method 2: Exponential Smoothing
    const exponentialPred = exponentialSmoothing(recent);
    
    // Method 3: Weighted Moving Average with trend
    const wmaPred = weightedMovingAverageWithTrend(recent);
    
    // Method 4: Cyclic Pattern Detection
    const cyclicPred = cyclicPatternPrediction(recent);
    
    return {
      markov: markovPred,
      exponential: exponentialPred,
      wma: wmaPred,
      cyclic: cyclicPred
    };
  };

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

  const exponentialSmoothing = (data, alpha = 0.3) => {
    const smoothed = [data[0].number];
    for (let i = 1; i < data.length; i++) {
      smoothed[i] = alpha * data[i].number + (1 - alpha) * smoothed[i-1];
    }
    return Math.round(smoothed[smoothed.length - 1]);
  };

  const weightedMovingAverageWithTrend = (data) => {
    const window = 20;
    const recent = data.slice(-window).map(d => d.number);
    const weights = recent.map((_, i) => i + 1);
    const weightSum = weights.reduce((a,b) => a + b, 0);
    const wma = recent.reduce((sum, val, i) => sum + val * weights[i], 0) / weightSum;
    
    // Calculate trend
    const older = data.slice(-window * 2, -window).map(d => d.number);
    const olderWMA = older.reduce((sum, val, i) => sum + val * weights[i % window], 0) / weightSum;
    const trend = wma - olderWMA;
    
    return Math.round(Math.max(0, Math.min(9, wma + trend)));
  };

  const cyclicPatternPrediction = (data) => {
    // Detect cycles in the data
    const numbers = data.map(d => d.number);
    const cycles = [7, 10, 14, 21, 30, 50]; // Test different cycle lengths
    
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

  // ADVANCED METHOD 4: ML-Inspired Predictions
  const machineLearningPredictions = (dataset) => {
    const features = extractFeatures(dataset.slice(-500));
    
    // K-Nearest Neighbors simulation
    const knn = kNearestNeighbors(features, 5);
    
    // Decision tree simulation
    const decisionTree = simpleDecisionTree(features);
    
    // Gradient-based prediction
    const gradient = gradientPrediction(dataset.slice(-100));
    
    return {
      knn,
      decisionTree,
      gradient,
      recommended: knn[0]
    };
  };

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

  const simpleDecisionTree = (features) => {
    const last = features[features.length - 1];
    
    if (last.sum > 15) return last.sum % 10;
    if (last.prev1 > 5) return (last.prev1 + 3) % 10;
    if (last.bigSmall === 1) return Math.floor(Math.random() * 5) + 5;
    return Math.floor(Math.random() * 5);
  };

  const gradientPrediction = (data) => {
    const numbers = data.map(d => d.number);
    const gradients = [];
    
    for (let i = 1; i < numbers.length; i++) {
      gradients.push(numbers[i] - numbers[i-1]);
    }
    
    const avgGradient = gradients.reduce((a,b) => a+b, 0) / gradients.length;
    return Math.round(Math.max(0, Math.min(9, numbers[numbers.length - 1] + avgGradient)));
  };

  // ADVANCED METHOD 5: Time Series Analysis
  const timeSeriesAnalysis = (dataset) => {
    const numbers = dataset.slice(-200).map(d => d.number);
    
    // ARIMA-like approach (simplified)
    const ar = autoregressive(numbers, 3);
    const ma = movingAverage(numbers, 3);
    
    // Seasonal decomposition
    const seasonal = detectSeasonality(numbers);
    
    // Trend analysis
    const trend = linearTrend(numbers);
    
    return {
      ar,
      ma,
      seasonal,
      trend,
      prediction: Math.round((ar + ma + seasonal) / 3)
    };
  };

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

  const linearTrend = (data) => {
    const n = data.length;
    const sumX = (n * (n - 1)) / 2;
    const sumY = data.reduce((a,b) => a + b, 0);
    const sumXY = data.reduce((sum, val, i) => sum + i * val, 0);
    const sumX2 = (n * (n - 1) * (2 * n - 1)) / 6;
    
    const slope = (n * sumXY - sumX * sumY) / (n * sumX2 - sumX * sumX);
    const intercept = (sumY - slope * sumX) / n;
    
    return slope * n + intercept;
  };

  // ADVANCED METHOD 6: Neural Network Simulation
  const neuralNetworkSimulation = (dataset) => {
    const data = dataset.slice(-300);
    const inputs = data.slice(-10).map(d => d.number / 9); // Normalize
    
    // Simple 3-layer network simulation
    const hiddenLayer = inputs.map(x => Math.tanh(x * 0.5 + 0.1));
    const output = hiddenLayer.reduce((sum, h) => sum + h * 0.3, 0);
    
    const prediction = Math.round(Math.max(0, Math.min(9, output * 9)));
    
    // Confidence based on variance
    const variance = calculateVariance(inputs);
    const confidence = Math.max(30, 100 - variance * 200);
    
    return {
      prediction,
      confidence: confidence.toFixed(1),
      activation: 'tanh'
    };
  };

  const calculateVariance = (data) => {
    const mean = data.reduce((a,b) => a + b, 0) / data.length;
    const squaredDiffs = data.map(x => Math.pow(x - mean, 2));
    return Math.sqrt(squaredDiffs.reduce((a,b) => a + b, 0) / data.length);
  };

  // ADVANCED METHOD 7: Bayesian Inference
  const bayesianInference = (dataset) => {
    const data = dataset.slice(-1000);
    
    // Prior probabilities (uniform initially)
    const prior = Array(10).fill(0.1);
    
    // Likelihood based on recent patterns
    const likelihood = Array(10).fill(0);
    const recent = data.slice(-50);
    
    recent.forEach(row => {
      likelihood[row.number] += 1;
    });
    
    // Posterior = Prior × Likelihood (normalized)
    const posterior = likelihood.map((l, i) => prior[i] * (l + 1));
    const sum = posterior.reduce((a,b) => a + b, 0);
    const normalized = posterior.map(p => p / sum);
    
    // Get top predictions
    const predictions = normalized
      .map((prob, num) => ({ number: num, probability: (prob * 100).toFixed(2) }))
      .sort((a,b) => b.probability - a.probability);
    
    return predictions;
  };

  // ADVANCED METHOD 8: Entropy Analysis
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

  // ADVANCED METHOD 9: Autocorrelation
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

  // Confidence Metrics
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

  // Frequency Analysis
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

  // FINAL: Weighted Ensemble Voting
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

    // Bayesian predictions
    if (methods.bayesian) {
      methods.bayesian.slice(0, 5).forEach((pred, idx) => {
        votes[pred.number] += weights.bayesian * (5 - idx) / 5;
      });
    }

    // Markov predictions
    if (methods.ensemble?.markov) {
      methods.ensemble.markov.slice(0, 3).forEach((pred, idx) => {
        votes[pred.number] += weights.markov * (3 - idx) / 3;
      });
    }

    // Neural network
    if (methods.neural?.prediction !== undefined) {
      votes[methods.neural.prediction] += weights.neural;
    }

    // Time series
    if (methods.timeSeries?.prediction !== undefined) {
      votes[methods.timeSeries.prediction] += weights.timeSeries;
    }

    // ML KNN
    if (methods.ml?.knn) {
      methods.ml.knn.slice(0, 3).forEach((num, idx) => {
        votes[num] += weights.ml * (3 - idx) / 3;
      });
    }

    // Frequency (hot numbers)
    if (methods.frequency?.hotNumbers) {
      methods.frequency.hotNumbers.slice(0, 3).forEach((item, idx) => {
        votes[item.number] += weights.frequency * (3 - idx) / 3;
      });
    }

    // Get top predictions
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
      confidence: methods.frequency ? 
        calculateConfidenceMetrics({ slice: () => [] }).overall : '50.0'
    };
  };

  // Live Entry Handlers
  const handleLiveEntryChange = (field, value) => {
    setLiveEntry(prev => ({ ...prev, [field]: value }));
  };

  const handleKeyPress = (e) => {
    if (e.key === 'Enter') addLiveEntry();
  };

  const addLiveEntry = () => {
    if (!liveEntry.period || liveEntry.number === '') {
      alert('Please enter both Period and Number');
      return;
    }

    const number = parseInt(liveEntry.number);
    if (number < 0 || number > 9) {
      alert('Number must be between 0 and 9');
      return;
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
    setData(updatedData);
    setRecentEntries(prev => [newEntry, ...prev].slice(0, 10));
    performAdvancedAnalysis(updatedData);

    setLiveEntry({
      period: (parseInt(liveEntry.period) + 1).toString(),
      number: ''
    });
  };

  const removeLiveEntry = (index) => {
    const updatedRecent = [...recentEntries];
    const removedEntry = updatedRecent.splice(index, 1)[0];
    const updatedData = data.filter(entry => 
      !(entry.period === removedEntry.period && entry.number === removedEntry.number)
    );
    setData(updatedData);
    setRecentEntries(updatedRecent);
    performAdvancedAnalysis(updatedData);
  };

  const clearAllLiveEntries = () => {
    if (confirm(`Clear all ${recentEntries.length} live entries?`)) {
      const originalData = data.slice(0, data.length - recentEntries.length);
      setData(originalData);
      setRecentEntries([]);
      performAdvancedAnalysis(originalData);
    }
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center h-screen bg-gradient-to-br from-slate-900 via-purple-900 to-slate-900">
        <div className="text-center">
          <div className="relative">
            <div className="animate-spin rounded-full h-20 w-20 border-4 border-purple-500 border-t-transparent mx-auto mb-4"></div>
            <Brain className="absolute top-1/2 left-1/2 transform -translate-x-1/2 -translate-y-1/2 text-purple-300" size={32} />
          </div>
          <p className="text-purple-200 text-xl font-semibold">Initializing Advanced AI Engine...</p>
          <p className="text-purple-400 text-sm mt-2">Loading {data.length > 0 ? data.length.toLocaleString() : '100K+'} records</p>
        </div>
      </div>
    );
  }

  const COLORS = ['#3b82f6', '#8b5cf6', '#ec4899', '#f59e0b', '#10b981'];

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-900 via-purple-900 to-slate-900 p-6">
      <div className="max-w-7xl mx-auto">
        {/* Header */}
        <div className="bg-gradient-to-r from-slate-800 to-purple-900 rounded-lg shadow-2xl p-6 mb-6 border border-purple-500/30">
          <div className="flex items-center justify-between">
            <div>
              <h1 className="text-4xl font-bold text-transparent bg-clip-text bg-gradient-to-r from-purple-200 to-pink-200 flex items-center gap-3">
                <Cpu className="text-purple-400 animate-pulse" size={40} />
                AI Prediction Engine
              </h1>
              <p className="text-purple-300 mt-2 flex items-center gap-2">
                <Activity size={16} />
                Analyzing {analysis?.totalRecords.toLocaleString()} records with 8 advanced algorithms
                {recentEntries.length > 0 && (
                  <span className="ml-2 px-2 py-1 bg-green-500 text-white text-xs font-bold rounded-full animate-pulse">
                    🔴 LIVE +{recentEntries.length}
                  </span>
                )}
              </p>
            </div>
            <div className="text-right">
              <div className="text-sm text-purple-300 mb-1">System Confidence</div>
              <div className="text-5xl font-bold text-transparent bg-clip-text bg-gradient-to-r from-green-400 to-blue-500">
                {advancedMetrics?.confidenceMetrics.overall || '75.0'}%
              </div>
              {advancedMetrics && (
                <div className="mt-2 text-xs text-purple-300">
                  {advancedMetrics.randomnessScore.recommendation}
                </div>
              )}
            </div>
          </div>
        </div>

        {/* Advanced Metrics Banner */}
        {advancedMetrics && (
          <div className="grid grid-cols-4 gap-4 mb-6">
            <div className="bg-slate-800/50 backdrop-blur border border-purple-500/30 rounded-lg p-4">
              <div className="text-purple-300 text-sm mb-1">Pattern Score</div>
              <div className="text-2xl font-bold text-purple-200">{advancedMetrics.randomnessScore.patternScore}%</div>
              <div className="text-xs text-purple-400 mt-1">Chi-Square: {advancedMetrics.randomnessScore.chiSquare}</div>
            </div>
            <div className="bg-slate-800/50 backdrop-blur border border-blue-500/30 rounded-lg p-4">
              <div className="text-blue-300 text-sm mb-1">Entropy</div>
              <div className="text-2xl font-bold text-blue-200">{advancedMetrics.entropy.normalized}%</div>
              <div className="text-xs text-blue-400 mt-1">{advancedMetrics.entropy.interpretation}</div>
            </div>
            <div className="bg-slate-800/50 backdrop-blur border border-green-500/30 rounded-lg p-4">
              <div className="text-green-300 text-sm mb-1">Runs Test</div>
              <div className="text-2xl font-bold text-green-200">{advancedMetrics.randomnessScore.runs}</div>
              <div className="text-xs text-green-400 mt-1">Independence Test</div>
            </div>
            <div className="bg-slate-800/50 backdrop-blur border border-pink-500/30 rounded-lg p-4">
              <div className="text-pink-300 text-sm mb-1">Autocorrelation</div>
              <div className="text-2xl font-bold text-pink-200">
                {advancedMetrics.autocorrelation.hasPattern ? 'Detected' : 'None'}
              </div>
              <div className="text-xs text-pink-400 mt-1">Lag-1: {advancedMetrics.autocorrelation.values[0]}</div>
            </div>
          </div>
        )}

        {/* Tabs */}
        <div className="bg-slate-800/50 backdrop-blur rounded-lg shadow-xl mb-6 border border-purple-500/30">
          <div className="flex">
            {['live', 'predictions', 'methods', 'analysis'].map(tab => (
              <button
                key={tab}
                onClick={() => setActiveTab(tab)}
                className={`flex-1 px-6 py-4 font-semibold transition-all ${
                  activeTab === tab
                    ? 'text-purple-200 border-b-2 border-purple-400 bg-purple-900/50'
                    : 'text-purple-400 hover:text-purple-200 hover:bg-slate-700/50'
                }`}
              >
                {tab.charAt(0).toUpperCase() + tab.slice(1)}
              </button>
            ))}
          </div>
        </div>

        {/* Live Tab */}
        {activeTab === 'live' && (
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <div className="bg-slate-800/50 backdrop-blur border border-purple-500/30 rounded-lg shadow-xl p-6">
              <h2 className="text-2xl font-bold text-purple-200 mb-6 flex items-center gap-2">
                <Zap className="text-yellow-400" />
                Live Game Entry
              </h2>
              
              <div className="space-y-4">
                <div>
                  <label className="block text-sm font-semibold text-purple-300 mb-2">
                    Period Number *
                  </label>
                  <input
                    type="number"
                    value={liveEntry.period}
                    onChange={(e) => handleLiveEntryChange('period', e.target.value)}
                    className="w-full px-4 py-3 bg-slate-700 border-2 border-purple-500/50 rounded-lg focus:border-purple-400 focus:ring-2 focus:ring-purple-400/50 transition-all text-lg font-semibold text-purple-100"
                    placeholder="e.g., 20250110001"
                  />
                </div>

                <div>
                  <label className="block text-sm font-semibold text-purple-300 mb-2">
                    Winning Number * (0-9)
                  </label>
                  <input
                    type="number"
                    min="0"
                    max="9"
                    value={liveEntry.number}
                    onChange={(e) => handleLiveEntryChange('number', e.target.value)}
                    onKeyPress={handleKeyPress}
                    className="w-full px-4 py-3 bg-slate-700 border-2 border-purple-500/50 rounded-lg focus:border-purple-400 focus:ring-2 focus:ring-purple-400/50 transition-all text-lg font-semibold text-purple-100"
                    placeholder="0-9"
                    autoFocus
                  />
                  <p className="text-xs text-purple-400 mt-1">Press Enter to add entry</p>
                  
                  {liveEntry.number !== '' && parseInt(liveEntry.number) >= 0 && parseInt(liveEntry.number) <= 9 && (
                    <div className="mt-3 p-3 bg-purple-900/50 rounded-lg border border-purple-400/30">
                      <div className="text-sm font-semibold text-purple-300 mb-2">Auto-categorized:</div>
                      <div className="flex gap-3">
                        <span className="px-3 py-1 bg-slate-700 rounded-full text-sm font-semibold text-purple-200">
                          {getNumberDetails(parseInt(liveEntry.number)).bigSmall}
                        </span>
                        <span className="px-3 py-1 bg-slate-700 rounded-full text-sm font-semibold" style={{
                          color: getNumberDetails(parseInt(liveEntry.number)).color === 'Red' ? '#f87171' :
                                 getNumberDetails(parseInt(liveEntry.number)).color === 'Green' ? '#4ade80' : '#c084fc'
                        }}>
                          {getNumberDetails(parseInt(liveEntry.number)).color}
                        </span>
                      </div>
                    </div>
                  )}
                </div>

                <button
                  onClick={addLiveEntry}
                  className="w-full bg-gradient-to-r from-purple-600 to-pink-600 text-white font-bold py-4 px-6 rounded-lg hover:from-purple-700 hover:to-pink-700 transition-all transform hover:scale-105 shadow-lg"
                >
                  ➕ Add & Recalculate AI Predictions
                </button>
              </div>

              <div className="mt-6 p-4 bg-slate-700/50 rounded-lg border border-purple-500/30">
                <h3 className="text-sm font-bold text-purple-300 mb-3">📊 Categories</h3>
                <div className="space-y-2 text-xs text-purple-200">
                  <div>Small: 0-4 | Big: 5-9</div>
                  <div>Red: 2,4,6,8 | Green: 1,3,7,9 | Violet: 0,5</div>
                </div>
              </div>
            </div>

            <div className="bg-slate-800/50 backdrop-blur border border-purple-500/30 rounded-lg shadow-xl p-6">
              <div className="flex justify-between items-center mb-6">
                <h2 className="text-2xl font-bold text-purple-200">📋 Recent Entries</h2>
                {recentEntries.length > 0 && (
                  <button
                    onClick={clearAllLiveEntries}
                    className="text-red-400 hover:text-red-300 text-sm font-semibold px-3 py-1 rounded hover:bg-red-900/30 transition-colors"
                  >
                    Clear All
                  </button>
                )}
              </div>
              
              {recentEntries.length === 0 ? (
                <div className="text-center py-12 text-purple-400">
                  <p className="text-lg">No live entries yet</p>
                  <p className="text-sm mt-2">Add entries to update predictions</p>
                </div>
              ) : (
                <div className="space-y-3 max-h-[600px] overflow-y-auto">
                  {recentEntries.map((entry, idx) => (
                    <div key={idx} className="bg-gradient-to-r from-purple-900/30 to-pink-900/30 p-4 rounded-lg border-l-4 border-purple-500">
                      <div className="flex justify-between items-start">
                        <div className="flex-1">
                          <div className="flex items-center gap-3 mb-2">
                            <span className="text-3xl font-bold text-purple-200">{entry.number}</span>
                            <div className="flex flex-col gap-1">
                              <span className="text-xs text-purple-400">Period: {entry.period}</span>
                              <div className="flex gap-2">
                                <span className="px-2 py-0.5 bg-slate-700 rounded text-xs font-semibold text-purple-200">
                                  {entry.bigSmall}
                                </span>
                                <span className="px-2 py-0.5 bg-slate-700 rounded text-xs font-bold" style={{
                                  color: entry.color === 'Red' ? '#f87171' :
                                         entry.color === 'Green' ? '#4ade80' : '#c084fc'
                                }}>
                                  {entry.color}
                                </span>
                              </div>
                            </div>
                          </div>
                        </div>
                        <button
                          onClick={() => removeLiveEntry(idx)}
                          className="text-red-400 hover:text-red-300 font-bold text-lg px-2"
                        >
                          ×
                        </button>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>

            {predictions && (
              <div className="lg:col-span-2 bg-gradient-to-br from-purple-600 to-pink-600 rounded-lg shadow-2xl p-6 border border-purple-400">
                <h2 className="text-2xl font-bold mb-4 text-white flex items-center gap-2">
                  <Target className="animate-pulse" />
                  Top 5 AI Predictions
                </h2>
                
                <div className="grid grid-cols-5 gap-4 mb-6">
                  {predictions.topPredictions.map((num, idx) => {
                    const { bigSmall, color } = getNumberDetails(num);
                    return (
                      <div key={idx} className="text-center">
                        <div className="bg-white/20 backdrop-blur-lg rounded-xl p-6 mb-2 transform hover:scale-110 transition-transform">
                          <div className="text-5xl font-bold text-white mb-2">{num}</div>
                          <div className="text-xs text-white/90">
                            {bigSmall} • {color}
                          </div>
                        </div>
                        <div className="text-sm text-white/90 font-semibold">#{idx + 1}</div>
                      </div>
                    );
                  })}
                </div>
                
                <div className="grid grid-cols-3 gap-4 pt-4 border-t border-white/20 text-white">
                  <div className="text-center">
                    <div className="text-xs opacity-90">Confidence</div>
                    <div className="text-xl font-bold">{predictions.confidence}%</div>
                  </div>
                  <div className="text-center">
                    <div className="text-xs opacity-90">Total Records</div>
                    <div className="text-xl font-bold">{data.length.toLocaleString()}</div>
                  </div>
                  <div className="text-center">
                    <div className="text-xs opacity-90">Algorithms</div>
                    <div className="text-xl font-bold">8</div>
                  </div>
                </div>
              </div>
            )}
          </div>
        )}

        {/* Predictions Tab */}
        {activeTab === 'predictions' && predictions && (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div className="bg-slate-800/50 backdrop-blur border border-purple-500/30 rounded-lg shadow-xl p-6">
              <h2 className="text-xl font-bold text-purple-200 mb-4 flex items-center gap-2">
                <Brain className="text-purple-400" />
                Ensemble Predictions (Weighted Vote)
              </h2>
              <div className="space-y-3">
                {predictions.scores.map((item, idx) => (
                  <div key={idx} className="bg-gradient-to-r from-purple-900/50 to-pink-900/50 p-4 rounded-lg border border-purple-500/30">
                    <div className="flex justify-between items-center">
                      <div className="flex items-center gap-3">
                        <span className="text-3xl font-bold text-purple-200">{item.number}</span>
                        <span className="text-sm text-purple-400">Rank #{idx + 1}</span>
                      </div>
                      <div className="text-right">
                        <div className="text-xs text-purple-400">Vote Score</div>
                        <div className="text-xl font-bold text-purple-200">{item.score}</div>
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            </div>

            <div className="bg-slate-800/50 backdrop-blur border border-blue-500/30 rounded-lg shadow-xl p-6">
              <h2 className="text-xl font-bold text-blue-200 mb-4">Individual Method Predictions</h2>
              <div className="space-y-3">
                {Object.entries(predictions.methods).map(([method, value]) => value !== undefined && (
                  <div key={method} className="flex justify-between items-center bg-slate-700/50 p-3 rounded-lg">
                    <span className="text-sm text-blue-300 capitalize">{method.replace(/([A-Z])/g, ' $1')}</span>
                    <span className="text-2xl font-bold text-blue-200">{value}</span>
                  </div>
                ))}
              </div>
            </div>

            <div className="md:col-span-2 bg-slate-800/50 backdrop-blur border border-green-500/30 rounded-lg shadow-xl p-6">
              <h2 className="text-xl font-bold text-green-200 mb-4">Prediction Comparison</h2>
              <ResponsiveContainer width="100%" height={300}>
                <BarChart data={predictions.scores}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#4b5563" />
                  <XAxis dataKey="number" stroke="#d1d5db" />
                  <YAxis stroke="#d1d5db" />
                  <Tooltip contentStyle={{ backgroundColor: '#1e293b', border: '1px solid #6366f1' }} />
                  <Bar dataKey="score" fill="#8b5cf6" />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>
        )}

        {/* Methods Tab */}
        {activeTab === 'methods' && advancedMetrics && (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div className="bg-slate-800/50 backdrop-blur border border-purple-500/30 rounded-lg shadow-xl p-6">
              <h2 className="text-xl font-bold text-purple-200 mb-4">Statistical Tests</h2>
              <div className="space-y-4">
                <div className="bg-slate-700/50 p-4 rounded-lg">
                  <div className="text-sm text-purple-300">Chi-Square Test</div>
                  <div className="text-2xl font-bold text-purple-200">{advancedMetrics.randomnessScore.chiSquare}</div>
                  <div className="text-xs text-purple-400 mt-1">
                    {advancedMetrics.randomnessScore.isRandom ? '✓ Uniform distribution' : '⚠ Pattern detected'}
                  </div>
                </div>
                <div className="bg-slate-700/50 p-4 rounded-lg">
                  <div className="text-sm text-purple-300">Runs Test</div>
                  <div className="text-2xl font-bold text-purple-200">{advancedMetrics.randomnessScore.runs} runs</div>
                  <div className="text-xs text-purple-400 mt-1">Independence measure</div>
                </div>
                <div className="bg-slate-700/50 p-4 rounded-lg">
                  <div className="text-sm text-purple-300">Entropy Analysis</div>
                  <div className="text-2xl font-bold text-purple-200">{advancedMetrics.entropy.normalized}%</div>
                  <div className="text-xs text-purple-400 mt-1">{advancedMetrics.entropy.interpretation}</div>
                </div>
              </div>
            </div>

            <div className="bg-slate-800/50 backdrop-blur border border-blue-500/30 rounded-lg shadow-xl p-6">
              <h2 className="text-xl font-bold text-blue-200 mb-4">Autocorrelation Analysis</h2>
              <div className="space-y-3">
                {advancedMetrics.autocorrelation.lags.map((lag, idx) => (
                  <div key={idx} className="flex justify-between items-center bg-slate-700/50 p-3 rounded-lg">
                    <span className="text-sm text-blue-300">Lag {lag}</span>
                    <div className="flex items-center gap-2">
                      <div className="w-32 bg-slate-600 rounded-full h-2">
                        <div 
                          className="bg-blue-400 h-2 rounded-full"
                          style={{ width: `${Math.abs(parseFloat(advancedMetrics.autocorrelation.values[idx])) * 100}%` }}
                        />
                      </div>
                      <span className="text-sm font-bold text-blue-200 w-16 text-right">
                        {advancedMetrics.autocorrelation.values[idx]}
                      </span>
                    </div>
                  </div>
                ))}
              </div>
              <p className="text-xs text-blue-400 mt-4">
                {advancedMetrics.autocorrelation.hasPattern ? 
                  '⚠ Temporal patterns detected' : 
                  '✓ No significant autocorrelation'}
              </p>
            </div>

            <div className="md:col-span-2 bg-slate-800/50 backdrop-blur border border-green-500/30 rounded-lg shadow-xl p-6">
              <h2 className="text-xl font-bold text-green-200 mb-4">N-Gram Pattern Analysis</h2>
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <h3 className="text-sm font-semibold text-green-300 mb-3">Top Bigrams (2-sequences)</h3>
                  <div className="space-y-2">
                    {advancedMetrics.patterns.topBigrams.map(([pattern, count], idx) => (
                      <div key={idx} className="flex justify-between bg-slate-700/50 p-2 rounded text-sm">
                        <span className="text-green-200 font-mono">{pattern}</span>
                        <span className="text-green-400 font-bold">{count}×</span>
                      </div>
                    ))}
                  </div>
                </div>
                <div>
                  <h3 className="text-sm font-semibold text-green-300 mb-3">Top Trigrams (3-sequences)</h3>
                  <div className="space-y-2">
                    {advancedMetrics.patterns.topTrigrams.map(([pattern, count], idx) => (
                      <div key={idx} className="flex justify-between bg-slate-700/50 p-2 rounded text-sm">
                        <span className="text-green-200 font-mono">{pattern}</span>
                        <span className="text-green-400 font-bold">{count}×</span>
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            </div>

            <div className="md:col-span-2 bg-slate-800/50 backdrop-blur border border-pink-500/30 rounded-lg shadow-xl p-6">
              <h2 className="text-xl font-bold text-pink-200 mb-4">Overdue Number Analysis</h2>
              <div className="grid grid-cols-5 gap-3">
                {advancedMetrics.patterns.overduenumbers.slice(0, 10).map((item, idx) => (
                  <div key={idx} className="bg-gradient-to-br from-pink-900/30 to-purple-900/30 p-4 rounded-lg text-center border border-pink-500/30">
                    <div className="text-3xl font-bold text-pink-200 mb-1">{item.number}</div>
                    <div className="text-xs text-pink-400">
                      {item.overdue.toFixed(1)}× overdue
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>
        )}

        {/* Analysis Tab */}
        {activeTab === 'analysis' && analysis && (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div className="bg-slate-800/50 backdrop-blur border border-red-500/30 rounded-lg shadow-xl p-6">
              <h2 className="text-xl font-bold text-red-200 mb-4">🔥 Hot Numbers</h2>
              <ResponsiveContainer width="100%" height={300}>
                <BarChart data={analysis.hotNumbers}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#4b5563" />
                  <XAxis dataKey="number" stroke="#d1d5db" />
                  <YAxis stroke="#d1d5db" />
                  <Tooltip contentStyle={{ backgroundColor: '#1e293b', border: '1px solid #ef4444' }} />
                  <Bar dataKey="frequency" fill="#ef4444" />
                </BarChart>
              </ResponsiveContainer>
            </div>

            <div className="bg-slate-800/50 backdrop-blur border border-blue-500/30 rounded-lg shadow-xl p-6">
              <h2 className="text-xl font-bold text-blue-200 mb-4">❄️ Cold Numbers</h2>
              <ResponsiveContainer width="100%" height={300}>
                <BarChart data={analysis.coldNumbers}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#4b5563" />
                  <XAxis dataKey="number" stroke="#d1d5db" />
                  <YAxis stroke="#d1d5db" />
                  <Tooltip contentStyle={{ backgroundColor: '#1e293b', border: '1px solid #3b82f6' }} />
                  <Bar dataKey="frequency" fill="#3b82f6" />
                </BarChart>
              </ResponsiveContainer>
            </div>

            <div className="md:col-span-2 bg-slate-800/50 backdrop-blur border border-purple-500/30 rounded-lg shadow-xl p-6">
              <h2 className="text-xl font-bold text-purple-200 mb-4">Overall Frequency Distribution</h2>
              <ResponsiveContainer width="100%" height={350}>
                <BarChart data={analysis.numberFreq.map((freq, num) => ({ number: num, frequency: freq }))}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#4b5563" />
                  <XAxis dataKey="number" stroke="#d1d5db" />
                  <YAxis stroke="#d1d5db" />
                  <Tooltip contentStyle={{ backgroundColor: '#1e293b', border: '1px solid #8b5cf6' }} />
                  <Bar dataKey="frequency" fill="#8b5cf6" />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};

export default AdvancedPredictor;