import React, { useState, useEffect } from 'react';
import { 
  Brain, 
  TrendingUp, 
  AlertTriangle, 
  Lightbulb, 
  BarChart3, 
  Target, 
  Zap,
  Shield,
  PieChart,
  Clock,
  Activity,
  RefreshCw,
  CheckCircle,
  XCircle,
  AlertCircle,
  TrendingDown,
  Info,
  Settings,
  Database,
  Globe,
  Cpu,
  Eye,
  Layers,
  Star,
  DollarSign,
  Percent,
  TrendingUp as Growth,
  ArrowUpRight,
  ArrowDownRight,
  Minus,
  IndianRupee
} from 'lucide-react';

// API configuration - FIXED: Simplified API calls
const API_BASE_URL = process.env.NODE_ENV === 'production' 
  ? 'https://your-api-domain.com' 
  : 'http://localhost:8000';

const api = {
  get: async (url: string) => {
    try {
      console.log(`Making API call to: ${API_BASE_URL}${url}`);
      const response = await fetch(`${API_BASE_URL}${url}`, {
        method: 'GET',
        headers: {
          'Content-Type': 'application/json',
          'Accept': 'application/json',
        },
      });

      console.log(`Response status for ${url}:`, response.status);
      
      if (!response.ok) {
        const errorText = await response.text();
        console.error(`API Error for ${url}:`, response.status, errorText);
        throw new Error(`HTTP ${response.status}: ${errorText}`);
      }

      const data = await response.json();
      console.log(`Response data for ${url}:`, data);
      return data;
    } catch (error) {
      console.error(`API Error for ${url}:`, error);
      throw error;
    }
  },

  post: async (url: string, body: any = null) => {
    try {
      console.log(`Making POST API call to: ${API_BASE_URL}${url}`);
      const response = await fetch(`${API_BASE_URL}${url}`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Accept': 'application/json',
        },
        body: body ? JSON.stringify(body) : null,
      });

      console.log(`POST Response status for ${url}:`, response.status);

      if (!response.ok) {
        const errorText = await response.text();
        console.error(`POST API Error for ${url}:`, response.status, errorText);
        throw new Error(`HTTP ${response.status}: ${errorText}`);
      }

      const data = await response.json();
      console.log(`POST Response data for ${url}:`, data);
      return data;
    } catch (error) {
      console.error(`POST API Error for ${url}:`, error);
      throw error;
    }
  }
};

type ViewType = 'overview' | 'recommendations' | 'risks' | 'opportunities' | 'sectors' | 'themes' | 'risk-assessment' | 'portfolio-advisor';

export default function AIInsights() {
  const [insights, setInsights] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [selectedView, setSelectedView] = useState<ViewType>('overview');
  const [modelStatus, setModelStatus] = useState<any>(null);
  const [performance, setPerformance] = useState<any>(null);
  const [marketData, setMarketData] = useState<any>(null);
  const [sectorAnalysis, setSectorAnalysis] = useState<any>(null);
  const [riskAssessment, setRiskAssessment] = useState<any>(null);
  const [investmentThemes, setInvestmentThemes] = useState<any>(null);
  const [healthStatus, setHealthStatus] = useState<any>(null);
  const [refreshing, setRefreshing] = useState(false);
  const [lastUpdated, setLastUpdated] = useState<string>('');

  useEffect(() => {
    initializeData();
  }, []);

  const initializeData = async () => {
    console.log('Initializing data...');
    await checkHealth();
    await loadAllData();
  };

  const checkHealth = async () => {
    try {
      console.log('Checking API health...');
      const response = await api.get('/health'); // FIXED: Corrected endpoint path
      console.log('Health check response:', response);
      setHealthStatus(response);
    } catch (err: any) {
      console.error('Health check failed:', err);
      setHealthStatus({ status: 'unhealthy', error: err.message });
    }
  };

  const loadAllData = async () => {
    try {
      setLoading(true);
      setError(null);
      console.log('Loading all data...');
      
      // FIXED: Load data sequentially with better error handling
      const results = await Promise.allSettled([
        api.get('/api/v1/insights').catch(err => {
          console.warn('Insights API failed:', err);
          return null;
        }),
        api.get('/api/v1/models-status').catch(err => {
          console.warn('Models status API failed:', err);
          return null;
        }),
        api.get('/api/v1/performance').catch(err => {
          console.warn('Performance API failed:', err);
          return null;
        }),
        api.get('/api/v1/market-data').catch(err => {
          console.warn('Market data API failed:', err);
          return null;
        })
      ]);

      console.log('All API results:', results);

      // FIXED: Better result handling
      const [insightsResult, statusResult, performanceResult, marketResult] = results;

      if (insightsResult.status === 'fulfilled' && insightsResult.value) {
        console.log('Setting insights:', insightsResult.value);
        setInsights(insightsResult.value);
        setLastUpdated(new Date().toLocaleString());
      } else {
        console.log('No insights data available');
      }

      if (statusResult.status === 'fulfilled' && statusResult.value) {
        console.log('Setting model status:', statusResult.value);
        setModelStatus(statusResult.value);
      }

      if (performanceResult.status === 'fulfilled' && performanceResult.value) {
        console.log('Setting performance:', performanceResult.value);
        setPerformance(performanceResult.value);
      }

      if (marketResult.status === 'fulfilled' && marketResult.value) {
        console.log('Setting market data:', marketResult.value);
        setMarketData(marketResult.value);
      }

    } catch (err: any) {
      console.error('Error in loadAllData:', err);
      setError('Failed to load AI insights. Please check your API connection.');
    } finally {
      setLoading(false);
    }
  };

  const loadSectorAnalysis = async () => {
    try {
      const response = await api.get('/api/v1/sectors/analysis');
      setSectorAnalysis(response);
    } catch (err) {
      console.error('Error loading sector analysis:', err);
    }
  };

  const loadRiskAssessment = async () => {
    try {
      const response = await api.get('/api/v1/risk-assessment');
      setRiskAssessment(response);
    } catch (err) {
      console.error('Error loading risk assessment:', err);
    }
  };

  const loadInvestmentThemes = async () => {
    try {
      const response = await api.get('/api/v1/investment-themes');
      setInvestmentThemes(response);
    } catch (err) {
      console.error('Error loading investment themes:', err);
    }
  };

  const handleRefresh = async () => {
    setRefreshing(true);
    await loadAllData();
    
    // Refresh additional data based on current view
    if (selectedView === 'sectors') {
      await loadSectorAnalysis();
    } else if (selectedView === 'risk-assessment') {
      await loadRiskAssessment();
    } else if (selectedView === 'themes') {
      await loadInvestmentThemes();
    }
    
    setRefreshing(false);
  };

  const forceRefreshInsights = async () => {
    try {
      setRefreshing(true);
      const response = await api.post('/api/v1/insights/refresh');
      if (response) {
        setInsights(response);
        setLastUpdated(new Date().toLocaleString());
      }
    } catch (err) {
      console.error('Error refreshing insights:', err);
    } finally {
      setRefreshing(false);
    }
  };

  const getStatusIcon = (status: string) => {
    switch (status?.toLowerCase()) {
      case 'ok':
      case 'active':
      case 'configured':
      case 'healthy':
        return <CheckCircle className="h-4 w-4 text-green-500" />;
      case 'error':
        return <XCircle className="h-4 w-4 text-red-500" />;
      case 'timeout':
        return <Clock className="h-4 w-4 text-yellow-500" />;
      case 'not_configured':
        return <AlertCircle className="h-4 w-4 text-gray-400" />;
      default:
        return <AlertCircle className="h-4 w-4 text-gray-500" />;
    }
  };

  const getModelDetails = (modelName: string) => {
    const modelMap: { [key: string]: { icon: string; provider: string; description: string } } = {
      'OpenAI GPT-4 Turbo': { icon: '🤖', provider: 'OpenAI', description: 'Advanced reasoning and analysis' },
      'Google Gemini Pro': { icon: '🔮', provider: 'Google', description: 'Multimodal AI capabilities' },
      'Anthropic Claude 3 Sonnet': { icon: '🧠', provider: 'Anthropic', description: 'Balanced performance and safety' },
      'Mistral Large': { icon: '🌪️', provider: 'Mistral AI', description: 'European AI excellence' },
      'Groq Mixtral-8x7B': { icon: '⚡', provider: 'Groq', description: 'Ultra-fast inference' },
      'DeepSeek V3': { icon: '🔍', provider: 'DeepSeek', description: 'Advanced reasoning model' },
      'HuggingFace Claude 3': { icon: '📈', provider: 'Hugging Face', description: 'Open-source AI platform' },
    };

    return modelMap[modelName] || { icon: '🔹', provider: 'Unknown', description: 'AI Model' };
  };

  const getRiskColor = (level: string) => {
    switch (level?.toLowerCase()) {
      case 'high':
        return 'bg-red-50 border-red-200 text-red-800';
      case 'medium':
        return 'bg-yellow-50 border-yellow-200 text-yellow-800';
      case 'low':
        return 'bg-green-50 border-green-200 text-green-800';
      default:
        return 'bg-gray-50 border-gray-200 text-gray-800';
    }
  };

  const getConfidenceColor = (confidence: number) => {
    if (confidence >= 80) return 'text-green-600 bg-green-100';
    if (confidence >= 60) return 'text-yellow-600 bg-yellow-100';
    return 'text-red-600 bg-red-100';
  };

  const getMarketTrendIcon = (change: number) => {
    if (change > 0) return <ArrowUpRight className="h-4 w-4 text-green-600" />;
    if (change < 0) return <ArrowDownRight className="h-4 w-4 text-red-600" />;
    return <Minus className="h-4 w-4 text-gray-600" />;
  };

  const formatCurrency = (amount: number, currency: string = '₹') => {
    if (typeof amount !== 'number' || isNaN(amount)) return 'N/A';
    return `${currency}${amount.toFixed(2)}`;
  };

  const formatPercentage = (value: number, showSign: boolean = true) => {
    if (typeof value !== 'number' || isNaN(value)) return 'N/A';
    const sign = showSign && value > 0 ? '+' : '';
    return `${sign}${value.toFixed(2)}%`;
  };

  // Load additional data when view changes
  useEffect(() => {
    if (selectedView === 'sectors' && !sectorAnalysis) {
      loadSectorAnalysis();
    } else if (selectedView === 'risk-assessment' && !riskAssessment) {
      loadRiskAssessment();
    } else if (selectedView === 'themes' && !investmentThemes) {
      loadInvestmentThemes();
    }
  }, [selectedView, sectorAnalysis, riskAssessment, investmentThemes]);

  // FIXED: Better loading state display
  if (loading) {
    return (
      <div className="min-h-screen bg-gradient-to-br from-blue-50 to-indigo-100 flex items-center justify-center">
        <div className="text-center">
          <div className="animate-spin rounded-full h-16 w-16 border-4 border-blue-600 border-t-transparent mx-auto mb-6"></div>
          <h3 className="text-xl font-semibold text-gray-800 mb-2">Loading AI Market Insights</h3>
          <p className="text-gray-600 mb-2">Connecting to backend services...</p>
          <p className="text-sm text-gray-500">Health check and data loading in progress</p>
        </div>
      </div>
    );
  }

  // FIXED: Better error handling with more specific conditions
  if (error && !healthStatus) {
    return (
      <div className="min-h-screen bg-gradient-to-br from-red-50 to-orange-100 flex items-center justify-center">
        <div className="text-center max-w-md">
          <div className="bg-white rounded-2xl shadow-lg p-8">
            <AlertTriangle className="h-16 w-16 text-red-500 mx-auto mb-4" />
            <h3 className="text-xl font-semibold text-gray-900 mb-3">Connection Error</h3>
            <p className="text-gray-600 mb-6">{error}</p>
            <div className="space-y-3">
              <button
                onClick={loadAllData}
                className="w-full px-6 py-3 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition-colors font-medium"
              >
                Retry Connection
              </button>
              <button
                onClick={checkHealth}
                className="w-full px-6 py-3 bg-gray-100 text-gray-700 rounded-lg hover:bg-gray-200 transition-colors font-medium"
              >
                Check System Status
              </button>
            </div>
            <div className="mt-4 text-xs text-gray-500">
              Make sure your backend server is running at {API_BASE_URL}
            </div>
          </div>
        </div>
      </div>
    );
  }

  // FIXED: Show health status even when insights are loading
  const showHealthStatus = () => (
    <div className="bg-white rounded-2xl shadow-lg border border-gray-200 p-6 mb-8">
      <div className="flex items-center justify-between">
        <div className="flex items-center space-x-3">
          <div className="p-2 bg-gradient-to-r from-green-600 to-emerald-600 rounded-lg">
            {getStatusIcon(healthStatus?.status)}
          </div>
          <div>
            <h3 className="text-lg font-semibold text-gray-900">System Status</h3>
            <p className="text-sm text-gray-600">
              API Status: <span className="font-medium capitalize">{healthStatus?.status || 'Unknown'}</span>
            </p>
          </div>
        </div>
        <div className="text-right">
          <p className="text-sm text-gray-500">Version: {healthStatus?.version || 'N/A'}</p>
          <p className="text-xs text-gray-400">
            {healthStatus?.timestamp ? new Date(healthStatus.timestamp).toLocaleString() : 'No timestamp'}
          </p>
        </div>
      </div>
      
      {healthStatus?.components && (
        <div className="mt-4 grid grid-cols-2 md:grid-cols-4 gap-3">
          {Object.entries(healthStatus.components).map(([key, status]) => (
            <div key={key} className="flex items-center space-x-2 text-sm">
              {getStatusIcon(status as string)}
              <span className="text-gray-700 capitalize">{key.replace('_', ' ')}</span>
            </div>
          ))}
        </div>
      )}
    </div>
  );

  // FIXED: Better condition for showing "no models configured" message
  const mergedInsights = insights?.merged_insights;
  const performanceMetrics = insights?.performance_metrics || {};

  // Show configuration message only if we have insights response but no actual insight data
  if (insights && !mergedInsights && modelStatus?.data?.every((m: any) => m.status !== 'configured')) {
    return (
      <div className="min-h-screen bg-gradient-to-br from-yellow-50 to-orange-100 p-6">
        <div className="max-w-5xl mx-auto">
          {healthStatus && showHealthStatus()}
          
          <div className="bg-white rounded-2xl shadow-lg border border-gray-200 p-8">
            <div className="text-center">
              <div className="bg-yellow-100 rounded-full p-4 w-24 h-24 mx-auto mb-6 flex items-center justify-center">
                <Settings className="h-12 w-12 text-yellow-600" />
              </div>
              <h3 className="text-2xl font-semibold text-gray-900 mb-3">AI Models Configuration Required</h3>
              <p className="text-gray-600 mb-8 max-w-2xl mx-auto">
                The API is running successfully, but no AI models are properly configured. 
                Please set up your API keys to start generating personalized investment insights.
              </p>
              
              {modelStatus?.data && (
                <div className="text-left bg-gray-50 rounded-xl p-6 mb-8">
                  <h4 className="font-semibold text-lg mb-4 text-center">Model Configuration Status</h4>
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                    {modelStatus.data.map((model: any, index: number) => (
                      <div key={index} className="flex items-center justify-between py-3 px-4 bg-white rounded-lg border">
                        <div className="flex items-center space-x-3">
                          <span className="text-xl">{getModelDetails(model.model).icon}</span>
                          <div>
                            <span className="font-medium text-gray-900">{model.model}</span>
                            <p className="text-xs text-gray-500">{getModelDetails(model.model).description}</p>
                          </div>
                        </div>
                        <span className={`px-3 py-1 text-xs font-medium rounded-full ${
                          model.status === 'configured' ? 'bg-green-100 text-green-800' : 'bg-red-100 text-red-800'
                        }`}>
                          {model.status}
                        </span>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              <button
                onClick={loadAllData}
                className="px-8 py-4 bg-blue-600 text-white rounded-xl hover:bg-blue-700 transition-colors font-semibold text-lg"
              >
                Retry After Configuration
              </button>
            </div>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-gray-50 to-blue-50">
      {/* Header */}
      <div className="bg-white border-b border-gray-200 shadow-sm">
        <div className="px-6 py-6">
          <div className="flex items-center justify-between">
            <div>
              <div className="flex items-center space-x-3 mb-2">
                <div className="p-2 bg-gradient-to-r from-blue-600 to-indigo-600 rounded-lg">
                  <Brain className="h-8 w-8 text-white" />
                </div>
                <div>
                  <h1 className="text-3xl font-bold text-gray-900">AI Market Insights</h1>
                  <p className="text-blue-600 font-medium">Powered by Advanced AI Models</p>
                </div>
              </div>
              <p className="text-gray-600 flex items-center space-x-2">
                <IndianRupee className="h-4 w-4" />
                <span>Personalized insights for Indian retail investors</span>
                {lastUpdated && (
                  <>
                    <span className="text-gray-400">•</span>
                    <Clock className="h-4 w-4" />
                    <span className="text-sm">Updated: {lastUpdated}</span>
                  </>
                )}
              </p>
            </div>
            <div className="flex space-x-3">
              <button
                onClick={handleRefresh}
                disabled={refreshing}
                className="flex items-center space-x-2 px-6 py-3 bg-gray-100 text-gray-700 rounded-xl hover:bg-gray-200 disabled:opacity-50 transition-all hover:shadow-md"
              >
                <RefreshCw className={`h-5 w-5 ${refreshing ? 'animate-spin' : ''}`} />
                <span className="font-medium">Refresh Data</span>
              </button>
              <button
                onClick={forceRefreshInsights}
                disabled={refreshing}
                className="flex items-center space-x-2 px-6 py-3 bg-gradient-to-r from-blue-600 to-indigo-600 text-white rounded-xl hover:from-blue-700 hover:to-indigo-700 disabled:opacity-50 transition-all hover:shadow-lg"
              >
                <Brain className="h-5 w-5" />
                <span className="font-medium">Generate New Insights</span>
              </button>
            </div>
          </div>

          {/* Navigation Tabs */}
          <div className="mt-8 border-b border-gray-200">
            <nav className="-mb-px flex space-x-8 overflow-x-auto">
              {[
                { id: 'overview', label: 'Market Overview', icon: BarChart3, color: 'blue' },
                { id: 'recommendations', label: 'AI Recommendations', icon: Lightbulb, color: 'green' },
                { id: 'risks', label: 'Risk Analysis', icon: AlertTriangle, color: 'red' },
                { id: 'opportunities', label: 'Opportunities', icon: Target, color: 'purple' }
              ].map((tab) => {
                const Icon = tab.icon;
                return (
                  <button
                    key={tab.id}
                    onClick={() => setSelectedView(tab.id as ViewType)}
                    className={`flex items-center space-x-2 py-4 px-2 border-b-3 font-semibold text-sm whitespace-nowrap transition-all ${
                      selectedView === tab.id
                        ? `border-${tab.color}-500 text-${tab.color}-600`
                        : 'border-transparent text-gray-500 hover:text-gray-700 hover:border-gray-300'
                    }`}
                  >
                    <Icon className="h-5 w-5" />
                    <span>{tab.label}</span>
                  </button>
                );
              })}
            </nav>
          </div>
        </div>
      </div>

      <div className="px-6 py-8">
        {/* Show health status */}
        {healthStatus && showHealthStatus()}

        {/* Show market data if available */}
        {marketData?.data && (
          <div className="bg-white rounded-2xl shadow-lg border border-gray-200 p-6 mb-8">
            <div className="flex items-center justify-between mb-6">
              <h3 className="text-lg font-semibold text-gray-900 flex items-center">
                <Globe className="h-6 w-6 mr-3 text-blue-600" />
                Live Indian Market Data
              </h3>
            </div>
            <div className="grid grid-cols-2 md:grid-cols-4 gap-6">
              <div className="text-center p-4 bg-gradient-to-br from-blue-50 to-blue-100 rounded-xl">
                <p className="text-sm font-medium text-gray-600 mb-1">Nifty 50</p>
                <p className={`text-lg font-bold ${marketData.data.nifty_50_change >= 0 ? 'text-green-600' : 'text-red-600'}`}>
                  {formatPercentage(marketData.data.nifty_50_change)}
                </p>
              </div>
              <div className="text-center p-4 bg-gradient-to-br from-green-50 to-green-100 rounded-xl">
                <p className="text-sm font-medium text-gray-600 mb-1">Bank Nifty</p>
                <p className={`text-lg font-bold ${marketData.data.bank_nifty_change >= 0 ? 'text-green-600' : 'text-red-600'}`}>
                  {formatPercentage(marketData.data.bank_nifty_change)}
                </p>
              </div>
              <div className="text-center p-4 bg-gradient-to-br from-purple-50 to-purple-100 rounded-xl">
                <p className="text-sm font-medium text-gray-600 mb-1">Sensex</p>
                <p className={`text-lg font-bold ${marketData.data.sensex_change >= 0 ? 'text-green-600' : 'text-red-600'}`}>
                  {formatPercentage(marketData.data.sensex_change)}
                </p>
              </div>
              <div className="text-center p-4 bg-gradient-to-br from-yellow-50 to-yellow-100 rounded-xl">
                <p className="text-sm font-medium text-gray-600 mb-1">USD/INR</p>
                <p className="text-lg font-bold text-gray-900">{formatCurrency(marketData.data.dollar_inr, '$')}</p>
              </div>
            </div>
          </div>
        )}

        {/* Main Content */}
        {selectedView === 'overview' && (
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
            <div className="lg:col-span-2">
              {/* Market Outlook */}
              <div className="bg-white rounded-2xl shadow-lg border border-gray-200 p-8 mb-8">
                <div className="flex items-center space-x-4 mb-6">
                  <div className="p-3 bg-gradient-to-r from-blue-500 to-indigo-500 rounded-xl">
                    <BarChart3 className="h-8 w-8 text-white" />
                  </div>
                  <div>
                    <h2 className="text-2xl font-bold text-gray-900">AI Market Outlook</h2>
                    <p className="text-gray-600">
                      {insights ? 'Analysis complete' : 'Analyzing market conditions...'}
                    </p>
                  </div>
                </div>
                
                {mergedInsights?.market_outlook ? (
                  <div className="bg-gradient-to-r from-blue-50 to-indigo-50 rounded-xl p-6 border-l-4 border-blue-500">
                    <p className="text-gray-800">{mergedInsights.market_outlook}</p>
                  </div>
                ) : (
                  <div className="text-center py-8">
                    <Brain className="h-12 w-12 text-gray-400 mx-auto mb-3" />
                    <p className="text-gray-500">
                      {insights ? 'No market outlook available' : 'Market outlook is being generated...'}
                    </p>
                    {!insights && (
                      <button
                        onClick={loadAllData}
                        className="mt-4 px-6 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700"
                      >
                        Retry Loading
                      </button>
                    )}
                  </div>
                )}
              </div>

              {/* Recommendations */}
              <div className="bg-white rounded-2xl shadow-lg border border-gray-200 p-8">
                <h3 className="text-xl font-bold text-gray-900 mb-6">AI-Powered Recommendations</h3>
                
                {mergedInsights?.recommendations?.length > 0 ? (
                  <div className="space-y-6">
                    {mergedInsights.recommendations.slice(0, 3).map((rec: any, index: number) => (
                      <div key={index} className="p-6 bg-gradient-to-r from-gray-50 to-blue-50 rounded-xl border">
                        <div className="flex items-start justify-between mb-4">
                          <h4 className="font-bold text-gray-900 text-lg">{rec.title}</h4>
                          <span className={`px-3 py-1 text-xs font-bold rounded-full ${getConfidenceColor(rec.avg_confidence || rec.confidence || 50)}`}>
                            {(rec.avg_confidence || rec.confidence || 50).toFixed(0)}% confidence
                          </span>
                        </div>
                        <p className="text-gray-700 mb-4">{rec.detail}</p>
                      </div>
                    ))}
                  </div>
                ) : (
                  <div className="text-center py-8">
                    <Lightbulb className="h-12 w-12 text-gray-400 mx-auto mb-3" />
                    <p className="text-gray-500">
                      {insights ? 'No recommendations available' : 'AI recommendations are being generated...'}
                    </p>
                    {!insights && (
                      <button
                        onClick={loadAllData}
                        className="mt-4 px-6 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700"
                      >
                        Retry Loading
                      </button>
                    )}
                  </div>
                )}
              </div>
            </div>

            {/* Sidebar */}
            <div className="space-y-8">
              {/* Debug Information */}
              <div className="bg-white rounded-2xl shadow-lg border border-gray-200 p-6">
                <h3 className="text-lg font-bold text-gray-900 mb-4">Debug Information</h3>
                <div className="text-sm space-y-2 bg-gray-50 p-4 rounded-lg">
                  <p><strong>API Base:</strong> {API_BASE_URL}</p>
                  <p><strong>Health Status:</strong> {healthStatus?.status || 'Unknown'}</p>
                  <p><strong>Insights Available:</strong> {insights ? 'Yes' : 'No'}</p>
                  <p><strong>Merged Insights:</strong> {mergedInsights ? 'Yes' : 'No'}</p>
                  <p><strong>Market Data:</strong> {marketData ? 'Yes' : 'No'}</p>
                  <p><strong>Model Status:</strong> {modelStatus ? 'Yes' : 'No'}</p>
                  <p><strong>Last Updated:</strong> {lastUpdated || 'Never'}</p>
                </div>
              </div>

              {/* Model Status */}
              {modelStatus?.data && (
                <div className="bg-white rounded-2xl shadow-lg border border-gray-200 p-6">
                  <h3 className="text-lg font-bold text-gray-900 mb-4">AI Models Status</h3>
                  <div className="space-y-3">
                    {modelStatus.data.map((model: any, index: number) => (
                      <div key={index} className="flex items-center justify-between p-3 bg-gray-50 rounded-lg">
                        <div className="flex items-center space-x-3">
                          {getStatusIcon(model.status)}
                          <span className="font-medium text-gray-900">{model.model}</span>
                        </div>
                        <span className={`px-2 py-1 text-xs font-medium rounded ${
                          model.status === 'configured' ? 'bg-green-100 text-green-800' : 'bg-red-100 text-red-800'
                        }`}>
                          {model.status}
                        </span>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* Quick Stats */}
              <div className="bg-white rounded-2xl shadow-lg border border-gray-200 p-6">
                <h3 className="text-lg font-bold text-gray-900 mb-4">Insights Summary</h3>
                <div className="space-y-3">
                  <div className="flex items-center justify-between p-3 bg-green-50 rounded-lg">
                    <span className="font-medium text-green-800">Recommendations</span>
                    <span className="text-green-900 font-bold">
                      {mergedInsights?.recommendations?.length || 0}
                    </span>
                  </div>
                  <div className="flex items-center justify-between p-3 bg-red-50 rounded-lg">
                    <span className="font-medium text-red-800">Risk Factors</span>
                    <span className="text-red-900 font-bold">
                      {mergedInsights?.risks?.length || 0}
                    </span>
                  </div>
                  <div className="flex items-center justify-between p-3 bg-purple-50 rounded-lg">
                    <span className="font-medium text-purple-800">Opportunities</span>
                    <span className="text-purple-900 font-bold">
                      {mergedInsights?.opportunities?.length || 0}
                    </span>
                  </div>
                </div>
              </div>
            </div>
          </div>
        )}

        {/* Recommendations View */}
        {selectedView === 'recommendations' && (
          <div className="bg-white rounded-2xl shadow-lg border border-gray-200 p-8">
            <h2 className="text-2xl font-bold text-gray-900 mb-6">AI Investment Recommendations</h2>
            
            {mergedInsights?.recommendations?.length > 0 ? (
              <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                {mergedInsights.recommendations.map((rec: any, index: number) => (
                  <div key={index} className="border border-gray-200 rounded-xl p-6 hover:shadow-lg transition-all">
                    <div className="flex items-start justify-between mb-4">
                      <h3 className="font-bold text-gray-900 text-lg">{rec.title}</h3>
                      <span className={`px-3 py-1 text-xs font-bold rounded-full ${getConfidenceColor(rec.avg_confidence || rec.confidence || 50)}`}>
                        {(rec.avg_confidence || rec.confidence || 50).toFixed(0)}% confidence
                      </span>
                    </div>
                    <p className="text-gray-700 mb-4">{rec.detail}</p>
                    <div className="grid grid-cols-2 gap-4 text-sm bg-gray-50 rounded-lg p-4">
                      <div>
                        <span className="font-medium text-gray-600">Sector:</span>
                        <span className="ml-2 text-gray-900">{rec.sector || 'N/A'}</span>
                      </div>
                      <div>
                        <span className="font-medium text-gray-600">Risk:</span>
                        <span className="ml-2 text-gray-900">{rec.risk_level || 'N/A'}</span>
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            ) : (
              <div className="text-center py-16">
                <Lightbulb className="h-16 w-16 text-gray-400 mx-auto mb-4" />
                <h3 className="text-lg font-semibold text-gray-600 mb-2">No Recommendations Available</h3>
                <p className="text-gray-500 mb-6">
                  {insights ? 'No recommendations found in the current dataset' : 'AI models are analyzing current market conditions'}
                </p>
                <button
                  onClick={forceRefreshInsights}
                  disabled={refreshing}
                  className="px-6 py-3 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition-colors disabled:opacity-50"
                >
                  {refreshing ? 'Generating...' : 'Generate New Insights'}
                </button>
              </div>
            )}
          </div>
        )}

        {/* Risk Analysis View */}
        {selectedView === 'risks' && (
          <div className="bg-white rounded-2xl shadow-lg border border-gray-200 p-8">
            <h2 className="text-2xl font-bold text-gray-900 mb-6">Market Risk Analysis</h2>
            
            {mergedInsights?.risks?.length > 0 ? (
              <div className="space-y-6">
                {mergedInsights.risks.map((risk: any, index: number) => (
                  <div key={index} className={`rounded-xl p-6 border-2 ${getRiskColor(risk.impact)}`}>
                    <div className="flex items-start justify-between mb-4">
                      <h3 className="font-bold text-xl">{risk.title}</h3>
                      <span className="px-4 py-2 text-sm font-bold rounded-full border-2 border-current">
                        {risk.impact || 'medium'} impact
                      </span>
                    </div>
                    <p className="mb-4 leading-relaxed">{risk.reason}</p>
                    {risk.mitigation && (
                      <div className="bg-white/60 rounded-xl p-4 border border-current border-opacity-30">
                        <h4 className="font-bold mb-2">Mitigation Strategy:</h4>
                        <p>{risk.mitigation}</p>
                      </div>
                    )}
                  </div>
                ))}
              </div>
            ) : (
              <div className="text-center py-16">
                <Shield className="h-16 w-16 text-gray-400 mx-auto mb-4" />
                <h3 className="text-lg font-semibold text-gray-600 mb-2">No Risk Factors Identified</h3>
                <p className="text-gray-500">
                  {insights ? 'Current market conditions appear stable' : 'Risk analysis in progress'}
                </p>
              </div>
            )}
          </div>
        )}

        {/* Opportunities View */}
        {selectedView === 'opportunities' && (
          <div className="bg-white rounded-2xl shadow-lg border border-gray-200 p-8">
            <h2 className="text-2xl font-bold text-gray-900 mb-6">Market Opportunities</h2>
            
            {mergedInsights?.opportunities?.length > 0 ? (
              <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                {mergedInsights.opportunities.map((opp: any, index: number) => (
                  <div key={index} className="border border-gray-200 rounded-xl p-6 hover:shadow-lg transition-all bg-gradient-to-br from-green-50 to-emerald-50">
                    <h3 className="font-bold text-gray-900 text-lg mb-4">{opp.title}</h3>
                    <p className="text-gray-700 mb-4">{opp.detail || opp.reason}</p>
                    {opp.potential_return && (
                      <div className="bg-green-100 rounded-lg p-3">
                        <span className="font-medium text-green-800">Potential Return: </span>
                        <span className="text-green-900 font-bold">{opp.potential_return}</span>
                      </div>
                    )}
                  </div>
                ))}
              </div>
            ) : (
              <div className="text-center py-16">
                <Target className="h-16 w-16 text-gray-400 mx-auto mb-4" />
                <h3 className="text-lg font-semibold text-gray-600 mb-2">No Opportunities Identified</h3>
                <p className="text-gray-500">
                  {insights ? 'No specific opportunities found' : 'Opportunity analysis in progress'}
                </p>
              </div>
            )}
          </div>
        )}

        {/* Raw Data Debug Section */}
        <div className="mt-8 bg-white rounded-2xl shadow-lg border border-gray-200 p-8">
          <h3 className="text-lg font-bold text-gray-900 mb-4">Raw Data Debug</h3>
          <div className="bg-gray-50 rounded-lg p-4 text-sm">
            <pre className="whitespace-pre-wrap text-xs overflow-auto max-h-96">
              {JSON.stringify({
                insights: insights ? 'Available' : 'Not Available',
                merged_insights: mergedInsights ? 'Available' : 'Not Available',
                health_status: healthStatus,
                market_data: marketData ? 'Available' : 'Not Available',
                model_status: modelStatus ? 'Available' : 'Not Available',
                recommendations_count: mergedInsights?.recommendations?.length || 0,
                risks_count: mergedInsights?.risks?.length || 0,
                opportunities_count: mergedInsights?.opportunities?.length || 0
              }, null, 2)}
            </pre>
          </div>
        </div>
      </div>
    </div>
  );
}