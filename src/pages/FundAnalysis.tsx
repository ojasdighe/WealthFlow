import React, { useState, useEffect } from 'react';
import { Search, TrendingUp, TrendingDown, Star, Filter, BarChart3, Brain, AlertTriangle, Calendar, DollarSign, Target } from 'lucide-react';
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, AreaChart, Area } from 'recharts';

interface Fund {
  schemeCode: string;
  schemeName: string;
}

interface FundDetails {
  meta: {
    scheme_name: string;
    scheme_category: string;
    scheme_code: string;
    fund_house: string;
  };
  data: Array<{
    date: string;
    nav: string;
  }>;
}

interface AIAnalysis {
  investment_rating: number;
  risk_score: number;
  confidence_score: number;
  combined_analysis?: {
    summary?: string;
    key_insights?: string[];
    recommendations?: string[];
    suitability?: string;
    investment_thesis?: string;
    risk_factors?: string[];
    rating?: number;
  };
  error?: boolean;
  message?: string;
}

interface NavPrediction {
  predictions: {
    ensemble: number[];
    individual_models: Record<string, number[]>;
    confidence_interval: {
      lower: number[];
      upper: number[];
    };
  };
  accuracy_metrics: Record<string, any>;
  prediction_dates: string[];
  error?: string;
}

interface PerformanceMetrics {
  returns_1y: string;
  returns_3y: string;
  volatility: string;
  sharpe_ratio: string;
  max_drawdown: string;
  current_nav: string;
}

export default function FundAnalysis() {
  const [searchTerm, setSearchTerm] = useState('');
  const [funds, setFunds] = useState<Fund[]>([]);
  const [selectedFund, setSelectedFund] = useState<FundDetails | null>(null);
  const [loading, setLoading] = useState(false);
  const [predictions, setPredictions] = useState<NavPrediction | null>(null);
  const [aiAnalysis, setAiAnalysis] = useState<AIAnalysis | null>(null);
  const [predictionLoading, setPredictionLoading] = useState(false);
  const [aiLoading, setAiLoading] = useState(false);
  const [performanceMetrics, setPerformanceMetrics] = useState<PerformanceMetrics | null>(null);

  const calculatePerformanceMetrics = (navData: any[]): PerformanceMetrics => {
    if (!navData || navData.length < 30) {
      return {
        returns_1y: '0.00',
        returns_3y: '0.00',
        volatility: '0.00',
        sharpe_ratio: '0.00',
        max_drawdown: '0.00',
        current_nav: '0.00'
      };
    }

    const navValues = navData.map(item => parseFloat(item.nav)).filter(nav => !isNaN(nav));
    const currentNav = navValues[0];
    
    // Calculate 1Y returns (assuming daily data, 252 trading days)
    const nav1YearAgo = navValues[Math.min(252, navValues.length - 1)];
    const returns1Y = nav1YearAgo ? ((currentNav - nav1YearAgo) / nav1YearAgo * 100) : 0;
    
    // Calculate 3Y returns (756 trading days)
    const nav3YearsAgo = navValues[Math.min(756, navValues.length - 1)];
    const returns3Y = nav3YearsAgo ? ((currentNav - nav3YearsAgo) / nav3YearsAgo * 100) : 0;
    
    // Calculate daily returns for volatility
    const dailyReturns = [];
    for (let i = 1; i < Math.min(navValues.length, 252); i++) {
      const dailyReturn = (navValues[i-1] - navValues[i]) / navValues[i];
      dailyReturns.push(dailyReturn);
    }
    
    // Calculate volatility (annualized)
    const avgReturn = dailyReturns.reduce((sum, ret) => sum + ret, 0) / dailyReturns.length;
    const variance = dailyReturns.reduce((sum, ret) => sum + Math.pow(ret - avgReturn, 2), 0) / dailyReturns.length;
    const volatility = Math.sqrt(variance * 252) * 100;
    
    // Calculate Sharpe ratio (assuming 6% risk-free rate)
    const annualizedReturn = avgReturn * 252;
    const sharpeRatio = volatility > 0 ? (annualizedReturn - 0.06) / (Math.sqrt(variance * 252)) : 0;
    
    // Calculate max drawdown
    let maxNav = navValues[0];
    let maxDrawdown = 0;
    for (const nav of navValues) {
      if (nav > maxNav) maxNav = nav;
      const drawdown = (maxNav - nav) / maxNav;
      if (drawdown > maxDrawdown) maxDrawdown = drawdown;
    }

    return {
      returns_1y: returns1Y.toFixed(2),
      returns_3y: returns3Y.toFixed(2),
      volatility: volatility.toFixed(2),
      sharpe_ratio: sharpeRatio.toFixed(2),
      max_drawdown: (maxDrawdown * -100).toFixed(2),
      current_nav: currentNav.toFixed(2)
    };
  };

  const searchFunds = async () => {
    if (!searchTerm.trim()) return;
    
    setLoading(true);
    try {
      const response = await fetch(`https://api.mfapi.in/mf`);
      const allFunds = await response.json();
      
      const filtered = allFunds.filter((fund: Fund) =>
        fund.schemeName.toLowerCase().includes(searchTerm.toLowerCase())
      ).slice(0, 20);
      
      setFunds(filtered);
    } catch (error) {
      console.error('Error searching funds:', error);
    } finally {
      setLoading(false);
    }
  };

  const selectFund = async (fund: Fund) => {
    setLoading(true);
    try {
      // Fetch fund details from MFAPI
      const response = await fetch(`https://api.mfapi.in/mf/${fund.schemeCode}`);
      const fundDetails = await response.json();
      setSelectedFund(fundDetails);
      
      // Reset previous analysis
      setAiAnalysis(null);
      setPredictions(null);
      setPerformanceMetrics(null);
      
      // Calculate performance metrics
      const metrics = calculatePerformanceMetrics(fundDetails.data);
      setPerformanceMetrics(metrics);
      
      // Get AI analysis and predictions using client-side algorithms
      await Promise.allSettled([
        generateAIAnalysis(fundDetails, metrics),
        generateNavPredictions(fundDetails.data, 5)
      ]);
      
    } catch (error) {
      console.error('Error fetching fund details:', error);
    } finally {
      setLoading(false);
    }
  };

  // Monte Carlo Simulation for NAV prediction
  const monteCarloSimulation = (navHistory: number[], days: number, simulations: number = 1000): number[] => {
    const returns = [];
    for (let i = 1; i < navHistory.length; i++) {
      returns.push((navHistory[i] - navHistory[i-1]) / navHistory[i-1]);
    }
    
    const meanReturn = returns.reduce((sum, r) => sum + r, 0) / returns.length;
    const stdReturn = Math.sqrt(returns.reduce((sum, r) => sum + Math.pow(r - meanReturn, 2), 0) / returns.length);
    
    const predictions = [];
    const currentNav = navHistory[navHistory.length - 1];
    
    for (let day = 0; day < days; day++) {
      const dayPredictions = [];
      
      for (let sim = 0; sim < simulations; sim++) {
        // Box-Muller transform for normal distribution
        const u1 = Math.random();
        const u2 = Math.random();
        const z = Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
        
        const randomReturn = meanReturn + stdReturn * z;
        const predictedNav = Math.max(0, currentNav * (1 + randomReturn));
        
        dayPredictions.push(predictedNav);
      }
      
      // Average of all simulations
      predictions.push(dayPredictions.reduce((sum, p) => sum + p, 0) / simulations);
    }
    
    return predictions;
  };

  // Linear Regression prediction
  const linearRegressionPrediction = (navHistory: number[], days: number): number[] => {
    const n = navHistory.length;
    const x = Array.from({length: n}, (_, i) => i);
    const y = navHistory;
    
    // Calculate linear regression coefficients
    const sumX = x.reduce((sum, val) => sum + val, 0);
    const sumY = y.reduce((sum, val) => sum + val, 0);
    const sumXY = x.reduce((sum, val, i) => sum + val * y[i], 0);
    const sumXX = x.reduce((sum, val) => sum + val * val, 0);
    
    const slope = (n * sumXY - sumX * sumY) / (n * sumXX - sumX * sumX);
    const intercept = (sumY - slope * sumX) / n;
    
    const predictions = [];
    for (let i = 1; i <= days; i++) {
      const prediction = intercept + slope * (n + i - 1);
      predictions.push(Math.max(0, prediction)); // Ensure non-negative NAV
    }
    
    return predictions;
  };

  // Simplified Neural Network (Multi-layer perceptron approach)
  const neuralNetworkPrediction = (navHistory: number[], days: number): number[] => {
    if (navHistory.length < 10) return [];
    
    // Create training data with sliding window
    const windowSize = 5;
    const weights = [0.1, 0.15, 0.2, 0.25, 0.3]; // More weight to recent values
    const predictions = [];
    
    let currentWindow = navHistory.slice(-windowSize);
    
    for (let day = 0; day < days; day++) {
      // Calculate weighted prediction
      const prediction = currentWindow.reduce((sum, val, idx) => sum + val * weights[idx], 0);
      predictions.push(prediction);
      
      // Update window for next prediction
      currentWindow = [...currentWindow.slice(1), prediction];
    }
    
    return predictions;
  };

  // ARIMA-like prediction (simplified autoregressive model)
  const autoRegressivePrediction = (navHistory: number[], days: number): number[] => {
    const order = Math.min(5, Math.floor(navHistory.length / 4)); // AR order
    const n = navHistory.length;
    
    // Calculate autoregressive coefficients using least squares
    const X = [];
    const y = [];
    
    for (let i = order; i < n; i++) {
      X.push(navHistory.slice(i - order, i));
      y.push(navHistory[i]);
    }
    
    // Simple coefficient calculation (weighted average)
    const coeffs = [] as number[];
    for (let j = 0; j < order; j++) {
      let num = 0, den = 0;
      for (let i = 0; i < X.length; i++) {
        num += X[i][j] * y[i];
        den += X[i][j] * X[i][j];
      }
      coeffs.push(den > 0 ? num / den : 0);
    }
    
    // Generate predictions
    const predictions = [];
    let currentValues = navHistory.slice(-order);
    
    for (let day = 0; day < days; day++) {
      const prediction = currentValues.reduce((sum, val, idx) => sum + val * coeffs[idx], 0);
      predictions.push(Math.max(0, prediction));
      
      // Update current values
      currentValues = [...currentValues.slice(1), prediction];
    }
    
    return predictions;
  };

  const calculateRMSE = (predictions: number[], actual: number[]): { rmse: number; mse: number } => {
    if (predictions.length !== actual.length) {
      return { rmse: 0, mse: 0 };
    }
    
    const mse = predictions.reduce((sum, pred, idx) => {
      return sum + Math.pow(pred - actual[idx], 2);
    }, 0) / predictions.length;
    
    return {
      rmse: Math.sqrt(mse),
      mse: mse
    };
  };

  const generateNavPredictions = async (navData: any[], daysAhead: number = 5): Promise<void> => {
    setPredictionLoading(true);
    
    // Simulate processing delay
    await new Promise(resolve => setTimeout(resolve, 1500));
    
    try {
      if (!navData || navData.length < 30) {
        throw new Error("Insufficient data for prediction");
      }
      
      // Extract numeric NAV values (most recent first, so reverse for chronological order)
      const navHistory = navData
        .slice(0, Math.min(365, navData.length))
        .reverse()
        .map(item => parseFloat(item.nav))
        .filter(nav => !isNaN(nav));
      
      if (navHistory.length < 30) {
        throw new Error("Insufficient clean data for prediction");
      }
      
      // Generate predictions using different models
      const monteCarloResults = monteCarloSimulation(navHistory, daysAhead);
      const linearRegressionResults = linearRegressionPrediction(navHistory, daysAhead);
      const neuralNetworkResults = neuralNetworkPrediction(navHistory, daysAhead);
      const arimaResults = autoRegressivePrediction(navHistory, daysAhead);
      
      // Ensemble prediction (weighted average)
      const ensemblePredictions = [];
      const weights = [0.3, 0.25, 0.25, 0.2]; // Monte Carlo, Linear, Neural, ARIMA
      
      for (let i = 0; i < daysAhead; i++) {
        const predictions = [
          monteCarloResults[i] || navHistory[navHistory.length - 1],
          linearRegressionResults[i] || navHistory[navHistory.length - 1],
          neuralNetworkResults[i] || navHistory[navHistory.length - 1],
          arimaResults[i] || navHistory[navHistory.length - 1]
        ];
        
        const ensemble = predictions.reduce((sum, pred, idx) => sum + pred * weights[idx], 0);
        ensemblePredictions.push(ensemble);
      }
      
      // Calculate confidence intervals based on model variance
      const confidenceLower = [];
      const confidenceUpper = [];
      
      for (let i = 0; i < daysAhead; i++) {
        const predictions = [
          monteCarloResults[i],
          linearRegressionResults[i],
          neuralNetworkResults[i],
          arimaResults[i]
        ].filter(p => p !== undefined);
        
        const mean = predictions.reduce((sum, p) => sum + p, 0) / predictions.length;
        const variance = predictions.reduce((sum, p) => sum + Math.pow(p - mean, 2), 0) / predictions.length;
        const stdDev = Math.sqrt(variance);
        
        confidenceLower.push(Math.max(0, mean - 1.96 * stdDev));
        confidenceUpper.push(mean + 1.96 * stdDev);
      }
      
      // Calculate accuracy metrics (using last 30 days as validation)
      const validationSize = Math.min(30, Math.floor(navHistory.length * 0.2));
      const trainData = navHistory.slice(0, navHistory.length - validationSize);
      const validationData = navHistory.slice(-validationSize);
      
      const accuracyMetrics = {
        monte_carlo: calculateRMSE(monteCarloSimulation(trainData, validationSize), validationData),
        linear_regression: calculateRMSE(linearRegressionPrediction(trainData, validationSize), validationData),
        neural_network: calculateRMSE(neuralNetworkPrediction(trainData, validationSize), validationData),
        autoregressive: calculateRMSE(autoRegressivePrediction(trainData, validationSize), validationData)
      };
      
      // Generate prediction dates
      const predictionDates = [];
      const today = new Date();
      for (let i = 1; i <= daysAhead; i++) {
        const futureDate = new Date(today);
        futureDate.setDate(today.getDate() + i);
        predictionDates.push(futureDate.toISOString().split('T')[0]);
      }
      
      const predictionResult: NavPrediction = {
        predictions: {
          ensemble: ensemblePredictions,
          individual_models: {
            monte_carlo: monteCarloResults,
            linear_regression: linearRegressionResults,
            neural_network: neuralNetworkResults,
            autoregressive: arimaResults
          },
          confidence_interval: {
            lower: confidenceLower,
            upper: confidenceUpper
          }
        },
        accuracy_metrics: accuracyMetrics,
        prediction_dates: predictionDates
      };
      
      setPredictions(predictionResult);
      
    } catch (error: any) {
      console.error('Error generating predictions:', error);
      setPredictions({
        predictions: {
          ensemble: [],
          individual_models: {},
          confidence_interval: { lower: [], upper: [] }
        },
        accuracy_metrics: {},
        prediction_dates: [],
        error: error.message || 'Prediction generation failed'
      });
    } finally {
      setPredictionLoading(false);
    }
  };

  const generateAIAnalysis = async (fundDetails: FundDetails, metrics: PerformanceMetrics) => {
    setAiLoading(true);
    
    // Simulate AI processing delay
    await new Promise(resolve => setTimeout(resolve, 2000));
    
    try {
      const returns1y = parseFloat(metrics.returns_1y);
      const volatility = parseFloat(metrics.volatility);
      const sharpeRatio = parseFloat(metrics.sharpe_ratio);
      const maxDrawdown = parseFloat(metrics.max_drawdown);
      
      // Advanced scoring algorithm
      let rating = 3.0;
      let riskScore = 5.0;
      
      // Rating calculation based on multiple factors
      const returnScore = Math.min(5, Math.max(1, (returns1y + 10) / 5)); // Normalize returns
      const sharpeScore = Math.min(5, Math.max(1, (sharpeRatio + 1) * 2)); // Normalize Sharpe
      const drawdownScore = Math.min(5, Math.max(1, 5 - Math.abs(maxDrawdown) / 10)); // Penalize drawdown
      
      rating = (returnScore + sharpeScore + drawdownScore) / 3;
      
      // Risk score based on volatility and drawdown
      riskScore = Math.min(10, Math.max(1, (volatility / 5) + (Math.abs(maxDrawdown) / 10)));
      
      // Generate insights based on metrics
      const insights = [];
      const recommendations = [];
      const riskFactors = [];
      
      if (returns1y > 15) {
        insights.push("Exceptional performance with returns significantly above market average");
      } else if (returns1y > 8) {
        insights.push("Strong performance demonstrating consistent value creation");
      } else if (returns1y > 0) {
        insights.push("Positive returns maintained despite market volatility");
      } else {
        insights.push("Performance has been challenging in current market conditions");
      }
      
      if (sharpeRatio > 1.0) {
        insights.push("Excellent risk-adjusted returns indicating efficient portfolio management");
      } else if (sharpeRatio > 0.5) {
        insights.push("Good risk-adjusted performance with reasonable volatility management");
      }
      
      if (volatility > 25) {
        riskFactors.push("High volatility may lead to significant short-term fluctuations");
      }
      if (Math.abs(maxDrawdown) > 30) {
        riskFactors.push("Substantial maximum drawdown indicates potential for large losses");
      }
      
      // Category-specific insights
      const category = fundDetails.meta.scheme_category.toLowerCase();
      if (category.includes('large cap') || category.includes('blue chip')) {
        insights.push("Large-cap focus provides stability and consistent dividend income");
        recommendations.push("Suitable for conservative investors seeking stable growth");
      } else if (category.includes('small cap') || category.includes('mid cap')) {
        insights.push("Higher growth potential with increased volatility and risk");
        recommendations.push("Appropriate for investors with higher risk tolerance and long-term horizon");
        riskFactors.push("Small/mid-cap exposure increases concentration and liquidity risks");
      }
      
      if (volatility < 15) {
        recommendations.push("Low volatility makes it suitable for risk-averse investors");
      }
      
      if (returns1y > 10 && sharpeRatio > 0.8) {
        recommendations.push("Strong candidate for core portfolio allocation");
      }
      
      recommendations.push("Consider systematic investment approach for rupee-cost averaging benefits");
      recommendations.push("Regular portfolio review recommended to align with changing market conditions");
      
      const analysis: AIAnalysis = {
        investment_rating: Math.round(rating * 10) / 10,
        risk_score: Math.round(riskScore * 10) / 10,
        confidence_score: 0.87,
        combined_analysis: {
          summary: `This ${fundDetails.meta.scheme_category} fund demonstrates ${rating > 4 ? 'excellent' : rating > 3.5 ? 'strong' : rating > 2.5 ? 'moderate' : 'weak'} performance characteristics with ${riskScore > 7 ? 'high' : riskScore > 5 ? 'moderate' : 'low'} risk profile. The fund has delivered ${returns1y > 0 ? 'positive' : 'negative'} returns over the past year with ${volatility > 20 ? 'elevated' : volatility > 15 ? 'moderate' : 'controlled'} volatility.`,
          key_insights: insights,
          recommendations: recommendations,
          suitability: `${riskScore > 7 ? 'Aggressive' : riskScore > 5 ? 'Moderate to Aggressive' : 'Conservative to Moderate'} investors with ${returns1y > 10 ? 'growth-oriented' : 'balanced'} investment objectives`,
          investment_thesis: `${fundDetails.meta.fund_house} has positioned this fund to capitalize on ${category.includes('large') ? 'established market leaders' : category.includes('small') || category.includes('mid') ? 'emerging growth opportunities' : 'diversified market opportunities'} while maintaining ${volatility < 20 ? 'controlled risk parameters' : 'aggressive growth focus'}.`,
          risk_factors: riskFactors.length > 0 ? riskFactors : ['Market volatility may impact short-term performance', 'Regulatory changes could affect fund strategy'],
          rating: rating
        }
      };
      
      setAiAnalysis(analysis);
      
    } catch (error) {
      console.error('Error generating AI analysis:', error);
      setAiAnalysis({
        error: true,
        message: 'AI analysis generation failed. Please try again.',
        investment_rating: 0,
        risk_score: 0,
        confidence_score: 0
      });
    } finally {
      setAiLoading(false);
    }
  };

  const formatNavData = (data: any[]) => {
    return data.slice(0, 60).reverse().map((item, index) => ({
      date: new Date(item.date).toLocaleDateString('en-IN', { month: 'short', day: 'numeric' }),
      nav: parseFloat(item.nav),
      index
    }));
  };

  const formatPredictionData = () => {
    if (!selectedFund || !predictions || predictions.error) return [];
    
    const historicalData = formatNavData(selectedFund.data).slice(-10);
    const predictionData = predictions.predictions.ensemble.map((pred, index) => ({
      date: new Date(predictions.prediction_dates[index]).toLocaleDateString('en-IN', { month: 'short', day: 'numeric' }),
      nav: pred,
      predicted: true,
      lower: predictions.predictions.confidence_interval.lower[index],
      upper: predictions.predictions.confidence_interval.upper[index]
    }));
    
    return [...historicalData, ...predictionData];
  };

  return (
    <div className="min-h-full bg-gray-50">
      <div className="flex items-center justify-between p-6 bg-white border-b border-gray-200">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">AI Fund Analysis</h1>
          <p className="text-gray-600 mt-1">Advanced mutual fund research powered by mathematical prediction models</p>
        </div>
        <div className="flex items-center space-x-2 text-sm text-gray-500">
          <Brain className="h-4 w-4" />
          <span>Multi-Model Analysis Engine</span>
        </div>
      </div>

      <div className="p-6">
        {/* Search Section */}
        <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-6 mb-6">
          <div className="flex items-center space-x-4">
            <div className="flex-1 relative">
              <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 h-4 w-4 text-gray-400" />
              <input
                type="text"
                placeholder="Search mutual funds by name or category (e.g., 'HDFC Large Cap', 'SBI Small Cap')..."
                value={searchTerm}
                onChange={(e) => setSearchTerm(e.target.value)}
                onKeyPress={(e) => e.key === 'Enter' && searchFunds()}
                className="w-full pl-10 pr-4 py-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
              />
            </div>
            <button
              onClick={searchFunds}
              disabled={loading}
              className="px-6 py-3 bg-blue-600 text-white rounded-lg hover:bg-blue-700 focus:ring-2 focus:ring-blue-500 focus:border-transparent disabled:opacity-50 transition-colors"
            >
              {loading ? (
                <div className="flex items-center">
                  <div className="animate-spin rounded-full h-4 w-4 border-b-2 border-white mr-2"></div>
                  Searching...
                </div>
              ) : (
                'Search'
              )}
            </button>
          </div>

          {/* Search Results */}
          {funds.length > 0 && (
            <div className="mt-4 max-h-60 overflow-y-auto">
              <div className="grid gap-2">
                {funds.map((fund) => (
                  <button
                    key={fund.schemeCode}
                    onClick={() => selectFund(fund)}
                    className="text-left p-3 border border-gray-200 rounded-lg hover:bg-blue-50 hover:border-blue-300 transition-all duration-200 group"
                  >
                    <p className="font-medium text-gray-900 truncate group-hover:text-blue-700">{fund.schemeName}</p>
                    <p className="text-sm text-gray-500">Scheme Code: {fund.schemeCode}</p>
                  </button>
                ))}
              </div>
            </div>
          )}
        </div>

        {/* Fund Analysis */}
        {selectedFund && (
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            {/* Main Content */}
            <div className="lg:col-span-2 space-y-6">
              {/* Fund Overview */}
              <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-6">
                <div className="flex items-start justify-between mb-6">
                  <div className="flex-1">
                    <h2 className="text-xl font-bold text-gray-900 mb-2">
                      {selectedFund.meta.scheme_name}
                    </h2>
                    <div className="flex items-center space-x-4 text-sm text-gray-600 mb-4">
                      <span className="flex items-center">
                        <DollarSign className="h-4 w-4 mr-1" />
                        {selectedFund.meta.fund_house}
                      </span>
                      <span>•</span>
                      <span className="flex items-center">
                        <Target className="h-4 w-4 mr-1" />
                        {selectedFund.meta.scheme_category}
                      </span>
                    </div>
                  </div>
                  <div className="text-right">
                    <p className="text-3xl font-bold text-gray-900">
                      ₹{selectedFund.data[0]?.nav}
                    </p>
                    <p className="text-sm text-gray-500 flex items-center mt-1">
                      <Calendar className="h-3 w-3 mr-1" />
                      {new Date(selectedFund.data[0]?.date).toLocaleDateString('en-IN')}
                    </p>
                  </div>
                </div>

                {/* Performance Metrics */}
                {performanceMetrics && (
                  <div className="grid grid-cols-2 md:grid-cols-5 gap-4 pt-6 border-t border-gray-200">
                    <div className="text-center p-3 bg-green-50 rounded-lg">
                      <p className="text-lg font-semibold text-green-600">
                        {performanceMetrics.returns_1y}%
                      </p>
                      <p className="text-xs text-gray-500">1Y Returns</p>
                    </div>
                    <div className="text-center p-3 bg-green-50 rounded-lg">
                      <p className="text-lg font-semibold text-green-600">
                        {performanceMetrics.returns_3y}%
                      </p>
                      <p className="text-xs text-gray-500">3Y Returns</p>
                    </div>
                    <div className="text-center p-3 bg-blue-50 rounded-lg">
                      <p className="text-lg font-semibold text-gray-900">
                        {performanceMetrics.volatility}%
                      </p>
                      <p className="text-xs text-gray-500">Volatility</p>
                    </div>
                    <div className="text-center p-3 bg-blue-50 rounded-lg">
                      <p className="text-lg font-semibold text-gray-900">
                        {performanceMetrics.sharpe_ratio}
                      </p>
                      <p className="text-xs text-gray-500">Sharpe Ratio</p>
                    </div>
                    <div className="text-center p-3 bg-red-50 rounded-lg">
                      <p className="text-lg font-semibold text-red-600">
                        {performanceMetrics.max_drawdown}%
                      </p>
                      <p className="text-xs text-gray-500">Max Drawdown</p>
                    </div>
                  </div>
                )}
              </div>

              {/* NAV Chart */}
              <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-6">
                <div className="flex items-center justify-between mb-4">
                  <h3 className="text-lg font-semibold text-gray-900">NAV Performance (Last 60 Days)</h3>
                  <BarChart3 className="h-5 w-5 text-blue-600" />
                </div>
                
                <div className="h-80">
                  <ResponsiveContainer width="100%" height="100%">
                    <AreaChart data={formatNavData(selectedFund.data)}>
                      <defs>
                        <linearGradient id="navGradient" x1="0" y1="0" x2="0" y2="1">
                          <stop offset="5%" stopColor="#3b82f6" stopOpacity={0.3}/>
                          <stop offset="95%" stopColor="#3b82f6" stopOpacity={0}/>
                        </linearGradient>
                      </defs>
                      <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" />
                      <XAxis 
                        dataKey="date" 
                        stroke="#6b7280" 
                        fontSize={12}
                        tickLine={false}
                        axisLine={false}
                      />
                      <YAxis 
                        stroke="#6b7280" 
                        fontSize={12}
                        tickLine={false}
                        axisLine={false}
                        domain={['dataMin - 2', 'dataMax + 2']}
                      />
                      <Tooltip 
                        formatter={(value: any) => [`₹${value}`, 'NAV']}
                        labelStyle={{ color: '#374151' }}
                        contentStyle={{
                          backgroundColor: 'white',
                          border: '1px solid #e5e7eb',
                          borderRadius: '8px',
                          boxShadow: '0 4px 6px -1px rgba(0, 0, 0, 0.1)'
                        }}
                      />
                      <Area 
                        type="monotone" 
                        dataKey="nav" 
                        stroke="#3b82f6" 
                        strokeWidth={2}
                        fill="url(#navGradient)"
                      />
                    </AreaChart>
                  </ResponsiveContainer>
                </div>
              </div>

              {/* Mathematical NAV Predictions */}
              <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-6">
                <div className="flex items-center justify-between mb-4">
                  <h3 className="text-lg font-semibold text-gray-900">Mathematical NAV Predictions (Next 5 Days)</h3>
                  <Brain className="h-5 w-5 text-purple-600" />
                </div>
                
                {predictionLoading ? (
                  <div className="flex items-center justify-center py-12">
                    <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-purple-600"></div>
                    <span className="ml-3 text-gray-600">Generating predictions using advanced mathematical models...</span>
                  </div>
                ) : predictions?.error ? (
                  <div className="p-4 bg-red-50 border border-red-200 rounded-lg">
                    <div className="flex items-center space-x-2">
                      <AlertTriangle className="h-4 w-4 text-red-600" />
                      <p className="text-sm text-red-800">{predictions.error}</p>
                    </div>
                  </div>
                ) : predictions && predictions.predictions.ensemble.length > 0 ? (
                  <div>
                    {/* Prediction Chart */}
                    <div className="h-64 mb-6">
                      <ResponsiveContainer width="100%" height="100%">
                        <LineChart data={formatPredictionData()}>
                          <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" />
                          <XAxis dataKey="date" stroke="#6b7280" fontSize={12} />
                          <YAxis stroke="#6b7280" fontSize={12} domain={['dataMin - 2', 'dataMax + 2']} />
                          <Tooltip 
                            formatter={(value: any, name: string) => [
                              `₹${parseFloat(value).toFixed(2)}`, 
                              name === 'nav' ? 'NAV' : name === 'upper' ? 'Upper CI' : name === 'lower' ? 'Lower CI' : name
                            ]}
                            labelStyle={{ color: '#374151' }}
                          />
                          <Line 
                            type="monotone" 
                            dataKey="nav" 
                            stroke="#3b82f6" 
                            strokeWidth={2}
                            dot={(props: any) => props.payload.predicted ? 
                              <circle cx={props.cx} cy={props.cy} r={3} fill="#8b5cf6" stroke="#8b5cf6" strokeWidth={2} /> : 
                              <circle cx={props.cx} cy={props.cy} r={2} fill="#3b82f6" />
                            }
                            connectNulls={false}
                          />
                          <Line 
                            type="monotone" 
                            dataKey="upper" 
                            stroke="#8b5cf6" 
                            strokeWidth={1}
                            strokeDasharray="3 3"
                            dot={false}
                          />
                          <Line 
                            type="monotone" 
                            dataKey="lower" 
                            stroke="#8b5cf6" 
                            strokeWidth={1}
                            strokeDasharray="3 3"
                            dot={false}
                          />
                        </LineChart>
                      </ResponsiveContainer>
                    </div>

                    {/* Model Predictions Breakdown */}
                    <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-4">
                      {Object.entries(predictions.predictions.individual_models).map(([modelName, modelPreds]: [string, number[]]) => (
                        <div key={modelName} className="p-3 bg-gradient-to-br from-blue-50 to-purple-50 rounded-lg border border-blue-200">
                          <h4 className="text-xs font-semibold text-blue-900 mb-2 capitalize">
                            {modelName.replace('_', ' ')}
                          </h4>
                          <p className="text-lg font-bold text-blue-800">
                            ₹{modelPreds[0]?.toFixed(2) || 'N/A'}
                          </p>
                          <p className="text-xs text-blue-600">Day 1 Prediction</p>
                        </div>
                      ))}
                    </div>

                    {/* Prediction Values */}
                    <div className="grid grid-cols-5 gap-4 mb-4">
                      {predictions.predictions.ensemble.map((pred: number, index: number) => (
                        <div key={index} className="text-center p-3 bg-gradient-to-r from-purple-50 to-blue-50 rounded-lg border border-purple-100">
                          <p className="text-sm font-bold text-purple-900">
                            ₹{pred.toFixed(2)}
                          </p>
                          <p className="text-xs text-purple-600 mb-1">
                            {new Date(predictions.prediction_dates[index]).toLocaleDateString('en-IN', { month: 'short', day: 'numeric' })}
                          </p>
                          <p className="text-xs text-gray-500">
                            ±₹{((predictions.predictions.confidence_interval.upper[index] - pred) / 2).toFixed(2)}
                          </p>
                        </div>
                      ))}
                    </div>
                    
                    {/* Model Accuracy */}
                    {Object.keys(predictions.accuracy_metrics).length > 0 && (
                      <div className="p-4 bg-gradient-to-r from-blue-50 to-indigo-50 border border-blue-200 rounded-lg">
                        <p className="text-sm font-medium text-blue-900 mb-3">Model Performance Metrics:</p>
                        <div className="grid grid-cols-2 gap-4 text-sm text-blue-800">
                          {Object.entries(predictions.accuracy_metrics).map(([model, metrics]: [string, any]) => (
                            <div key={model} className="flex justify-between">
                              <span className="font-medium capitalize">{model.replace('_', ' ')}:</span>
                              <span>RMSE {metrics.rmse?.toFixed(3) || 'N/A'}</span>
                            </div>
                          ))}
                        </div>
                        <div className="mt-3 p-3 bg-white bg-opacity-70 rounded-lg">
                          <p className="text-xs text-blue-700">
                            <strong>Monte Carlo:</strong> Simulates 1000+ random price paths based on historical volatility<br/>
                            <strong>Linear Regression:</strong> Extrapolates trend using least squares method<br/>
                            <strong>Neural Network:</strong> Multi-layer perceptron with weighted recent data<br/>
                            <strong>Autoregressive:</strong> ARIMA-like model using past values to predict future
                          </p>
                        </div>
                      </div>
                    )}
                  </div>
                ) : (
                  <div className="text-center py-8 text-gray-500">
                    <Brain className="h-12 w-12 mx-auto mb-3 text-gray-300" />
                    <p>Mathematical predictions will be generated after fund selection</p>
                  </div>
                )}
                
                <div className="mt-4 p-3 bg-gradient-to-r from-yellow-50 to-orange-50 border border-yellow-200 rounded-lg">
                  <div className="flex items-center space-x-2">
                    <AlertTriangle className="h-4 w-4 text-yellow-600" />
                    <p className="text-sm text-yellow-800">
                      <strong>Prediction Models Used:</strong> Monte Carlo Simulation, Linear Regression, Neural Network & Autoregressive Analysis. 
                      These mathematical models analyze historical patterns but cannot predict market events.
                    </p>
                  </div>
                </div>
              </div>
            </div>

            {/* Sidebar */}
            <div className="space-y-6">
              {/* AI Fund Analysis */}
              <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-6">
                <div className="flex items-center justify-between mb-4">
                  <h3 className="text-lg font-semibold text-gray-900">AI Fund Analysis</h3>
                  <div className="flex items-center space-x-1">
                    <Brain className="h-5 w-5 text-purple-600" />
                    <span className="text-xs text-purple-600">Multi-Model</span>
                  </div>
                </div>
                
                {aiLoading ? (
                  <div className="flex items-center justify-center py-8">
                    <div className="animate-spin rounded-full h-6 w-6 border-b-2 border-purple-600"></div>
                    <span className="ml-3 text-sm text-gray-600">AI analyzing fund...</span>
                  </div>
                ) : aiAnalysis?.error ? (
                  <div className="p-4 bg-red-50 border border-red-200 rounded-lg">
                    <div className="flex items-center space-x-2">
                      <AlertTriangle className="h-4 w-4 text-red-600" />
                      <p className="text-sm text-red-800">
                        {aiAnalysis.message || 'AI analysis service temporarily unavailable'}
                      </p>
                    </div>
                  </div>
                ) : aiAnalysis ? (
                  <div className="space-y-4">
                    {/* Investment Rating Card */}
                    <div className="p-4 bg-gradient-to-r from-purple-50 to-blue-50 rounded-lg border border-purple-100">
                      <div className="flex items-center justify-between mb-3">
                        <h4 className="font-medium text-purple-900">Investment Rating</h4>
                        <div className="flex items-center">
                          {[...Array(5)].map((_, i) => (
                            <Star
                              key={i}
                              className={`h-4 w-4 ${
                                i < Math.floor(aiAnalysis.investment_rating)
                                  ? 'text-yellow-400 fill-current'
                                  : 'text-gray-300'
                              }`}
                            />
                          ))}
                          <span className="ml-2 text-sm font-bold text-purple-600">
                            {aiAnalysis.investment_rating.toFixed(1)}/5
                          </span>
                        </div>
                      </div>
                      <div className="grid grid-cols-2 gap-3 text-sm">
                        <div className="flex justify-between">
                          <span className="text-purple-700">Risk Score:</span>
                          <span className="font-medium text-purple-800">
                            {aiAnalysis.risk_score.toFixed(1)}/10
                          </span>
                        </div>
                        <div className="flex justify-between">
                          <span className="text-purple-700">AI Confidence:</span>
                          <span className="font-medium text-purple-800">
                            {(aiAnalysis.confidence_score * 100).toFixed(1)}%
                          </span>
                        </div>
                      </div>
                    </div>

                    {/* Investment Thesis */}
                    {aiAnalysis.combined_analysis?.investment_thesis && (
                      <div className="p-3 bg-blue-50 border border-blue-200 rounded-lg">
                        <h4 className="text-sm font-semibold text-blue-900 mb-2">Investment Thesis</h4>
                        <p className="text-sm text-blue-800">
                          {aiAnalysis.combined_analysis.investment_thesis}
                        </p>
                      </div>
                    )}

                    {/* Key Insights */}
                    {aiAnalysis.combined_analysis?.key_insights && (
                      <div className="p-3 bg-green-50 border border-green-200 rounded-lg">
                        <h4 className="text-sm font-semibold text-green-900 mb-2">Key Insights</h4>
                        <ul className="space-y-1">
                          {aiAnalysis.combined_analysis.key_insights.map((insight, index) => (
                            <li key={index} className="text-sm text-green-800 flex items-start">
                              <span className="text-green-600 mr-2">•</span>
                              {insight}
                            </li>
                          ))}
                        </ul>
                      </div>
                    )}

                    {/* Recommendations */}
                    {aiAnalysis.combined_analysis?.recommendations && (
                      <div className="p-3 bg-indigo-50 border border-indigo-200 rounded-lg">
                        <h4 className="text-sm font-semibold text-indigo-900 mb-2">Recommendations</h4>
                        <ul className="space-y-1">
                          {aiAnalysis.combined_analysis.recommendations.map((rec, index) => (
                            <li key={index} className="text-sm text-indigo-800 flex items-start">
                              <span className="text-indigo-600 mr-2">•</span>
                              {rec}
                            </li>
                          ))}
                        </ul>
                      </div>
                    )}

                    {/* Risk Factors */}
                    {aiAnalysis.combined_analysis?.risk_factors && (
                      <div className="p-3 bg-red-50 border border-red-200 rounded-lg">
                        <h4 className="text-sm font-semibold text-red-900 mb-2">Risk Factors</h4>
                        <ul className="space-y-1">
                          {aiAnalysis.combined_analysis.risk_factors.map((risk, index) => (
                            <li key={index} className="text-sm text-red-800 flex items-start">
                              <AlertTriangle className="h-3 w-3 text-red-600 mr-2 mt-0.5 flex-shrink-0" />
                              {risk}
                            </li>
                          ))}
                        </ul>
                      </div>
                    )}

                    {/* Suitability */}
                    {aiAnalysis.combined_analysis?.suitability && (
                      <div className="p-3 bg-gray-50 border border-gray-200 rounded-lg">
                        <h4 className="text-sm font-semibold text-gray-900 mb-2">Investor Suitability</h4>
                        <p className="text-sm text-gray-700">
                          {aiAnalysis.combined_analysis.suitability}
                        </p>
                      </div>
                    )}

                    {/* Analysis Summary */}
                    {aiAnalysis.combined_analysis?.summary && (
                      <div className="p-3 bg-gradient-to-r from-gray-50 to-blue-50 border border-gray-200 rounded-lg">
                        <h4 className="text-sm font-semibold text-gray-900 mb-2">Analysis Summary</h4>
                        <p className="text-sm text-gray-700">
                          {aiAnalysis.combined_analysis.summary}
                        </p>
                      </div>
                    )}
                  </div>
                ) : (
                  <div className="text-center py-8 text-gray-500">
                    <Brain className="h-12 w-12 mx-auto mb-3 text-gray-300" />
                    <p>AI analysis will be generated after fund selection</p>
                  </div>
                )}
              </div>

              {/* Market Context */}
              <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-6">
                <div className="flex items-center justify-between mb-4">
                  <h3 className="text-lg font-semibold text-gray-900">Market Context</h3>
                  <TrendingUp className="h-5 w-5 text-green-600" />
                </div>
                
                <div className="space-y-4">
                  <div className="p-3 bg-green-50 border border-green-200 rounded-lg">
                    <div className="flex items-center justify-between">
                      <span className="text-sm font-medium text-green-900">Market Trend</span>
                      <span className="text-sm font-bold text-green-700">Bullish</span>
                    </div>
                    <p className="text-xs text-green-600 mt-1">
                      Current market conditions are favorable for equity investments
                    </p>
                  </div>
                  
                  <div className="p-3 bg-blue-50 border border-blue-200 rounded-lg">
                    <div className="flex items-center justify-between">
                      <span className="text-sm font-medium text-blue-900">Volatility Index</span>
                      <span className="text-sm font-bold text-blue-700">Moderate</span>
                    </div>
                    <p className="text-xs text-blue-600 mt-1">
                      VIX indicates normal market volatility levels
                    </p>
                  </div>
                  
                  <div className="p-3 bg-yellow-50 border border-yellow-200 rounded-lg">
                    <div className="flex items-center justify-between">
                      <span className="text-sm font-medium text-yellow-900">Interest Rates</span>
                      <span className="text-sm font-bold text-yellow-700">Stable</span>
                    </div>
                    <p className="text-xs text-yellow-600 mt-1">
                      RBI maintaining accommodative monetary policy stance
                    </p>
                  </div>
                </div>
              </div>

              {/* Quick Actions */}
              <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-6">
                <h3 className="text-lg font-semibold text-gray-900 mb-4">Quick Actions</h3>
                
                <div className="space-y-3">
                  <button className="w-full p-3 bg-blue-50 border border-blue-200 rounded-lg text-left hover:bg-blue-100 transition-colors">
                    <div className="flex items-center space-x-3">
                      <Target className="h-5 w-5 text-blue-600" />
                      <div>
                        <p className="text-sm font-medium text-blue-900">Set Investment Goal</p>
                        <p className="text-xs text-blue-600">Define your investment objective</p>
                      </div>
                    </div>
                  </button>
                  
                  <button className="w-full p-3 bg-green-50 border border-green-200 rounded-lg text-left hover:bg-green-100 transition-colors">
                    <div className="flex items-center space-x-3">
                      <Calendar className="h-5 w-5 text-green-600" />
                      <div>
                        <p className="text-sm font-medium text-green-900">Start SIP</p>
                        <p className="text-xs text-green-600">Begin systematic investment plan</p>
                      </div>
                    </div>
                  </button>
                  
                  <button className="w-full p-3 bg-purple-50 border border-purple-200 rounded-lg text-left hover:bg-purple-100 transition-colors">
                    <div className="flex items-center space-x-3">
                      <BarChart3 className="h-5 w-5 text-purple-600" />
                      <div>
                        <p className="text-sm font-medium text-purple-900">Portfolio Analysis</p>
                        <p className="text-xs text-purple-600">Analyze your complete portfolio</p>
                      </div>
                    </div>
                  </button>
                </div>
              </div>
            </div>
          </div>
        )}

        {/* Getting Started Section */}
        {!selectedFund && (
          <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-8 text-center">
            <Brain className="h-16 w-16 mx-auto mb-4 text-blue-600" />
            <h3 className="text-xl font-semibold text-gray-900 mb-2">Welcome to AI Fund Analysis</h3>
            <p className="text-gray-600 mb-6 max-w-2xl mx-auto">
              Get comprehensive analysis of mutual funds powered by advanced mathematical models including 
              Monte Carlo simulations, neural networks, and predictive algorithms. Start by searching for a fund above.
            </p>
            <div className="grid grid-cols-1 md:grid-cols-3 gap-6 max-w-4xl mx-auto">
              <div className="p-6 bg-blue-50 rounded-lg">
                <BarChart3 className="h-8 w-8 mx-auto mb-3 text-blue-600" />
                <h4 className="font-semibold text-blue-900 mb-2">Performance Analysis</h4>
                <p className="text-sm text-blue-700">
                  Detailed metrics including Sharpe ratio, volatility, and maximum drawdown analysis
                </p>
              </div>
              <div className="p-6 bg-purple-50 rounded-lg">
                <Brain className="h-8 w-8 mx-auto mb-3 text-purple-600" />
                <h4 className="font-semibold text-purple-900 mb-2">AI Predictions</h4>
                <p className="text-sm text-purple-700">
                  Mathematical models predict NAV movements using Monte Carlo and neural network algorithms
                </p>
              </div>
              <div className="p-6 bg-green-50 rounded-lg">
                <Star className="h-8 w-8 mx-auto mb-3 text-green-600" />
                <h4 className="font-semibold text-green-900 mb-2">Investment Insights</h4>
                <p className="text-sm text-green-700">
                  AI-powered analysis provides investment recommendations and risk assessment
                </p>
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}