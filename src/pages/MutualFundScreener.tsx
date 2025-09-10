import React, { useState, useEffect } from 'react';
import { 
  Search, 
  TrendingUp, 
  Calculator, 
  Target, 
  PieChart, 
  ArrowRight,
  Brain,
  ArrowUpDown,
  ArrowDownUp,
  Lightbulb,
  AlertCircle
} from 'lucide-react';

const API_BASE = 'https://www.mfapi.in';

interface MutualFund {
  scheme_code: string;
  scheme_name: string;
  nav: string;
  date: string;
  scheme_type?: string;
  fund_house?: string;
  category?: string;
}

interface Category {
  id: string;
  name: string;
  description?: string;
}

interface RiskQuestion {
  id: string;
  question: string;
  options: string[];
}

interface AIInsight {
  strategy: string;
  recommendedFunds: MutualFund[];
  reasoning: string;
  expectedReturn: number;
  riskLevel: string;
  timeHorizon: string;
}

const MutualFundScreener = () => {
  const [activeTab, setActiveTab] = useState('screener');
  const [categories, setCategories] = useState<Category[]>([]);
  const [selectedCategory, setSelectedCategory] = useState('');
  const [topPerformers, setTopPerformers] = useState<MutualFund[]>([]);
  const [searchTerm, setSearchTerm] = useState('');
  const [loading, setLoading] = useState(false);
  const [riskQuestions, setRiskQuestions] = useState<RiskQuestion[]>([]);
  const [riskAnswers, setRiskAnswers] = useState<{[key: string]: number}>({});
  const [riskProfile, setRiskProfile] = useState<string>('');
  const [apiHealth, setApiHealth] = useState<boolean | null>(null);

  // SIP Calculator States
  const [sipAmount, setSipAmount] = useState(5000);
  const [sipTenure, setSipTenure] = useState(10);
  const [sipRate, setSipRate] = useState(12);
  const [sipResult, setSipResult] = useState<any>(null);

  // SWP Calculator States
  const [swpInitialAmount, setSwpInitialAmount] = useState(1000000);
  const [swpMonthlyWithdrawal, setSwpMonthlyWithdrawal] = useState(10000);
  const [swpRate, setSwpRate] = useState(10);
  const [swpResult, setSwpResult] = useState<any>(null);

  // STP Calculator States
  const [stpInitialAmount, setStpInitialAmount] = useState(500000);
  const [stpMonthlyTransfer, setStpMonthlyTransfer] = useState(20000);
  const [stpFromRate, setStpFromRate] = useState(6);
  const [stpToRate, setStpToRate] = useState(12);
  const [stpTenure, setStpTenure] = useState(24);
  const [stpResult, setStpResult] = useState<any>(null);

  // AI Insights States
  const [targetAmount, setTargetAmount] = useState(1000000);
  const [targetTimeframe, setTargetTimeframe] = useState(10);
  const [currentAge, setCurrentAge] = useState(30);
  const [monthlyIncome, setMonthlyIncome] = useState(50000);
  const [investmentGoal, setInvestmentGoal] = useState('retirement');
  const [aiInsights, setAiInsights] = useState<AIInsight | null>(null);
  const [generatingInsights, setGeneratingInsights] = useState(false);

  // Check API health on component mount
  useEffect(() => {
    checkApiHealth();
    fetchCategories();
    fetchRiskQuestions();
  }, []);

  const checkApiHealth = async () => {
    try {
      const response = await fetch(`${API_BASE}/health`);
      setApiHealth(response.ok);
    } catch (error) {
      setApiHealth(false);
    }
  };

  const fetchCategories = async () => {
    try {
      setLoading(true);
      const response = await fetch(`${API_BASE}/mutual-funds/categories`);
      if (response.ok) {
        const data = await response.json();
        setCategories(data);
      }
    } catch (error) {
      console.error('Error fetching categories:', error);
    } finally {
      setLoading(false);
    }
  };

  const fetchTopPerformers = async (category: string) => {
    try {
      setLoading(true);
      const response = await fetch(`${API_BASE}/mutual-funds/top-performers/${category}`);
      if (response.ok) {
        const data = await response.json();
        setTopPerformers(data);
      }
    } catch (error) {
      console.error('Error fetching top performers:', error);
    } finally {
      setLoading(false);
    }
  };

  const fetchRiskQuestions = async () => {
    try {
      const response = await fetch(`${API_BASE}/risk-questionnaire`);
      if (response.ok) {
        const data = await response.json();
        setRiskQuestions(data);
      }
    } catch (error) {
      console.error('Error fetching risk questions:', error);
    }
  };

  const submitRiskProfile = async () => {
    try {
      const response = await fetch(`${API_BASE}/risk-profile`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ answers: riskAnswers })
      });
      if (response.ok) {
        const data = await response.json();
        setRiskProfile(data.risk_level || 'Unknown');
      }
    } catch (error) {
      console.error('Error submitting risk profile:', error);
    }
  };

  const calculateSIP = async () => {
    try {
      const response = await fetch(`${API_BASE}/sip-calculator`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          monthly_amount: sipAmount,
          tenure_years: sipTenure,
          expected_return: sipRate
        })
      });
      if (response.ok) {
        const data = await response.json();
        setSipResult(data);
      }
    } catch (error) {
      console.error('Error calculating SIP:', error);
    }
  };

  const calculateSWP = () => {
    // SWP calculation logic - how long the corpus will last with monthly withdrawals
    const monthlyRate = swpRate / 100 / 12;
    const monthlyWithdrawal = swpMonthlyWithdrawal;
    let remainingAmount = swpInitialAmount;
    let months = 0;
    
    while (remainingAmount > 0 && months < 600) { // max 50 years
      remainingAmount = remainingAmount * (1 + monthlyRate) - monthlyWithdrawal;
      months++;
      if (remainingAmount <= 0) break;
    }
    
    const totalWithdrawn = months * monthlyWithdrawal;
    
    setSwpResult({
      months_sustainable: months,
      years_sustainable: Math.floor(months / 12),
      total_withdrawn: totalWithdrawn,
      corpus_exhausted: remainingAmount <= 0
    });
  };

  const calculateSTP = () => {
    // STP calculation - systematic transfer from one fund to another
    const fromMonthlyRate = stpFromRate / 100 / 12;
    const toMonthlyRate = stpToRate / 100 / 12;
    
    let fromFundAmount = stpInitialAmount;
    let toFundAmount = 0;
    let totalTransferred = 0;
    
    for (let month = 0; month < stpTenure; month++) {
      // Growth in from fund
      fromFundAmount = fromFundAmount * (1 + fromMonthlyRate);
      
      // Transfer amount
      const transferAmount = Math.min(stpMonthlyTransfer, fromFundAmount);
      fromFundAmount -= transferAmount;
      totalTransferred += transferAmount;
      
      // Growth in to fund
      toFundAmount = (toFundAmount + transferAmount) * (1 + toMonthlyRate);
    }
    
    setStpResult({
      final_from_fund_value: fromFundAmount,
      final_to_fund_value: toFundAmount,
      total_transferred: totalTransferred,
      total_final_value: fromFundAmount + toFundAmount
    });
  };

  const generateAIInsights = async () => {
    if (!riskProfile) {
      alert('Please complete the risk profile assessment first.');
      return;
    }

    try {
      setGeneratingInsights(true);
      
      // Create investment plan
      const planResponse = await fetch(`${API_BASE}/investment-plan`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          target_amount: targetAmount,
          timeframe_years: targetTimeframe,
          risk_profile: riskProfile,
          current_age: currentAge,
          monthly_income: monthlyIncome,
          investment_goal: investmentGoal
        })
      });

      if (planResponse.ok) {
        const planData = await planResponse.json();
        
        // Fetch recommended funds based on the plan
        const recommendedFunds: MutualFund[] = [];
        if (planData.recommended_categories) {
          for (const category of planData.recommended_categories) {
            try {
              const fundsResponse = await fetch(`${API_BASE}/mutual-funds/top-performers/${category}`);
              if (fundsResponse.ok) {
                const funds = await fundsResponse.json();
                recommendedFunds.push(...funds.slice(0, 2)); // Top 2 from each category
              }
            } catch (error) {
              console.error(`Error fetching funds for category ${category}:`, error);
            }
          }
        }

        setAiInsights({
          strategy: planData.recommended_strategy || 'Balanced Approach',
          recommendedFunds: recommendedFunds,
          reasoning: planData.reasoning || 'Strategy based on your risk profile and goals',
          expectedReturn: planData.expected_return || 0,
          riskLevel: riskProfile,
          timeHorizon: `${targetTimeframe} years`
        });
      }
    } catch (error) {
      console.error('Error generating AI insights:', error);
    } finally {
      setGeneratingInsights(false);
    }
  };

  const filteredPerformers = topPerformers.filter(fund =>
    fund.scheme_name.toLowerCase().includes(searchTerm.toLowerCase())
  );

  const TabButton = ({ id, label, icon: Icon, isActive, onClick }) => (
    <button
      onClick={onClick}
      className={`flex items-center gap-2 px-4 py-2 rounded-lg font-medium transition-all ${
        isActive 
          ? 'bg-blue-600 text-white shadow-lg' 
          : 'bg-white text-gray-700 hover:bg-gray-50 border border-gray-200'
      }`}
    >
      <Icon size={18} />
      {label}
    </button>
  );

  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-50 via-white to-purple-50">
      {/* Header */}
      <div className="bg-white shadow-sm border-b">
        <div className="max-w-7xl mx-auto px-4 py-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 bg-gradient-to-r from-blue-600 to-purple-600 rounded-lg flex items-center justify-center">
                <TrendingUp className="text-white" size={24} />
              </div>
              <div>
                <h1 className="text-2xl font-bold text-gray-800">MF Screener Pro</h1>
                <p className="text-sm text-gray-600">AI-Powered Investment Analysis</p>
              </div>
            </div>
            <div className="flex items-center gap-2">
              <div className={`w-3 h-3 rounded-full ${apiHealth ? 'bg-green-500' : 'bg-red-500'}`}></div>
              <span className="text-sm text-gray-600">
                API {apiHealth ? 'Connected' : 'Disconnected'}
              </span>
            </div>
          </div>
        </div>
      </div>

      {/* Navigation Tabs */}
      <div className="max-w-7xl mx-auto px-4 py-6">
        <div className="flex flex-wrap gap-3 mb-8">
          <TabButton
            id="screener"
            label="Fund Screener"
            icon={Search}
            isActive={activeTab === 'screener'}
            onClick={() => setActiveTab('screener')}
          />
          <TabButton
            id="risk"
            label="Risk Profile"
            icon={PieChart}
            isActive={activeTab === 'risk'}
            onClick={() => setActiveTab('risk')}
          />
          <TabButton
            id="sip"
            label="SIP Calculator"
            icon={Calculator}
            isActive={activeTab === 'sip'}
            onClick={() => setActiveTab('sip')}
          />
          <TabButton
            id="swp"
            label="SWP Calculator"
            icon={ArrowDownUp}
            isActive={activeTab === 'swp'}
            onClick={() => setActiveTab('swp')}
          />
          <TabButton
            id="stp"
            label="STP Calculator"
            icon={ArrowUpDown}
            isActive={activeTab === 'stp'}
            onClick={() => setActiveTab('stp')}
          />
          <TabButton
            id="ai-insights"
            label="AI Insights"
            icon={Brain}
            isActive={activeTab === 'ai-insights'}
            onClick={() => setActiveTab('ai-insights')}
          />
          <TabButton
            id="goals"
            label="Goal Planning"
            icon={Target}
            isActive={activeTab === 'goals'}
            onClick={() => setActiveTab('goals')}
          />
        </div>

        {/* Fund Screener Tab */}
        {activeTab === 'screener' && (
          <div className="space-y-6">
            <div className="bg-white rounded-xl shadow-lg p-6">
              <h2 className="text-xl font-bold text-gray-800 mb-4">Fund Screener</h2>
              
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mb-6">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-2">
                    Select Category
                  </label>
                  <select
                    value={selectedCategory}
                    onChange={(e) => {
                      setSelectedCategory(e.target.value);
                      if (e.target.value) fetchTopPerformers(e.target.value);
                    }}
                    className="w-full p-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                  >
                    <option value="">Choose a category</option>
                    {categories.map((category) => (
                      <option key={category.id} value={category.id}>
                        {category.name}
                      </option>
                    ))}
                  </select>
                </div>
                
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-2">
                    Search Funds
                  </label>
                  <div className="relative">
                    <Search className="absolute left-3 top-3 text-gray-400" size={20} />
                    <input
                      type="text"
                      placeholder="Search by fund name..."
                      value={searchTerm}
                      onChange={(e) => setSearchTerm(e.target.value)}
                      className="w-full pl-10 pr-4 py-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                    />
                  </div>
                </div>
              </div>

              {loading && (
                <div className="flex items-center justify-center py-12">
                  <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600"></div>
                  <span className="ml-2 text-gray-600">Loading funds...</span>
                </div>
              )}

              {filteredPerformers.length > 0 && (
                <div className="space-y-3">
                  <h3 className="font-semibold text-gray-800">Top Performing Funds</h3>
                  {filteredPerformers.map((fund) => (
                    <div key={fund.scheme_code} className="border border-gray-200 rounded-lg p-4 hover:shadow-md transition-shadow">
                      <div className="flex justify-between items-start">
                        <div className="flex-1">
                          <h4 className="font-medium text-gray-800">{fund.scheme_name}</h4>
                          <p className="text-sm text-gray-600">Code: {fund.scheme_code}</p>
                          {fund.category && <p className="text-sm text-blue-600">{fund.category}</p>}
                        </div>
                        <div className="text-right">
                          <div className="text-lg font-semibold text-green-600">₹{fund.nav}</div>
                          <div className="text-sm text-gray-500">{fund.date}</div>
                        </div>
                      </div>
                    </div>
                  ))}
                </div>
              )}

              {!loading && filteredPerformers.length === 0 && selectedCategory && (
                <div className="text-center py-8 text-gray-500">
                  <AlertCircle size={48} className="mx-auto mb-4 text-gray-400" />
                  <p>No funds found for the selected category.</p>
                </div>
              )}
            </div>
          </div>
        )}

        {/* Risk Profile Tab */}
        {activeTab === 'risk' && (
          <div className="bg-white rounded-xl shadow-lg p-6">
            <h2 className="text-xl font-bold text-gray-800 mb-4">Risk Profile Assessment</h2>
            
            {riskProfile && (
              <div className="mb-6 p-4 bg-blue-50 rounded-lg border border-blue-200">
                <h3 className="font-semibold text-blue-800">Your Risk Profile: {riskProfile}</h3>
              </div>
            )}

            {riskQuestions.length > 0 ? (
              <div className="space-y-6">
                {riskQuestions.map((question, index) => (
                  <div key={question.id} className="border-b border-gray-200 pb-4">
                    <h3 className="font-medium text-gray-800 mb-3">{question.question}</h3>
                    <div className="space-y-2">
                      {question.options.map((option, optionIndex) => (
                        <label key={optionIndex} className="flex items-center">
                          <input
                            type="radio"
                            name={question.id}
                            value={optionIndex}
                            onChange={(e) => setRiskAnswers({
                              ...riskAnswers,
                              [question.id]: parseInt(e.target.value)
                            })}
                            className="mr-3 text-blue-600"
                          />
                          <span className="text-gray-700">{option}</span>
                        </label>
                      ))}
                    </div>
                  </div>
                ))}
                
                <button
                  onClick={submitRiskProfile}
                  disabled={Object.keys(riskAnswers).length < riskQuestions.length}
                  className="bg-blue-600 text-white px-6 py-3 rounded-lg hover:bg-blue-700 disabled:bg-gray-300 disabled:cursor-not-allowed flex items-center gap-2"
                >
                  <PieChart size={18} />
                  Assess Risk Profile
                </button>
              </div>
            ) : (
              <div className="text-center py-8 text-gray-500">
                <AlertCircle size={48} className="mx-auto mb-4 text-gray-400" />
                <p>Unable to load risk assessment questions. Please try again later.</p>
              </div>
            )}
          </div>
        )}

        {/* SIP Calculator Tab */}
        {activeTab === 'sip' && (
          <div className="bg-white rounded-xl shadow-lg p-6">
            <h2 className="text-xl font-bold text-gray-800 mb-4">SIP Calculator</h2>
            
            <div className="grid grid-cols-1 md:grid-cols-2 gap-8">
              <div className="space-y-4">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-2">
                    Monthly SIP Amount (₹)
                  </label>
                  <input
                    type="number"
                    value={sipAmount}
                    onChange={(e) => setSipAmount(parseInt(e.target.value) || 0)}
                    className="w-full p-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500"
                  />
                </div>
                
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-2">
                    Investment Tenure (Years)
                  </label>
                  <input
                    type="number"
                    value={sipTenure}
                    onChange={(e) => setSipTenure(parseInt(e.target.value) || 0)}
                    className="w-full p-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500"
                  />
                </div>
                
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-2">
                    Expected Annual Return (%)
                  </label>
                  <input
                    type="number"
                    value={sipRate}
                    onChange={(e) => setSipRate(parseFloat(e.target.value) || 0)}
                    step="0.1"
                    className="w-full p-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500"
                  />
                </div>
                
                <button
                  onClick={calculateSIP}
                  className="w-full bg-green-600 text-white px-6 py-3 rounded-lg hover:bg-green-700 flex items-center justify-center gap-2"
                >
                  <Calculator size={18} />
                  Calculate SIP
                </button>
              </div>
              
              {sipResult && (
                <div className="space-y-4">
                  <h3 className="font-semibold text-gray-800">SIP Calculation Results</h3>
                  <div className="space-y-3">
                    <div className="p-4 bg-blue-50 rounded-lg">
                      <div className="text-sm text-blue-600">Total Investment</div>
                      <div className="text-2xl font-bold text-blue-800">
                        ₹{sipResult.total_invested?.toLocaleString('en-IN') || '0'}
                      </div>
                    </div>
                    <div className="p-4 bg-green-50 rounded-lg">
                      <div className="text-sm text-green-600">Expected Returns</div>
                      <div className="text-2xl font-bold text-green-800">
                        ₹{sipResult.total_returns?.toLocaleString('en-IN') || '0'}
                      </div>
                    </div>
                    <div className="p-4 bg-purple-50 rounded-lg">
                      <div className="text-sm text-purple-600">Maturity Value</div>
                      <div className="text-2xl font-bold text-purple-800">
                        ₹{sipResult.future_value?.toLocaleString('en-IN') || '0'}
                      </div>
                    </div>
                  </div>
                </div>
              )}
            </div>
          </div>
        )}

        {/* SWP Calculator Tab */}
        {activeTab === 'swp' && (
          <div className="bg-white rounded-xl shadow-lg p-6">
            <h2 className="text-xl font-bold text-gray-800 mb-4">SWP Calculator</h2>
            <p className="text-gray-600 mb-6">Calculate how long your corpus will last with systematic withdrawals</p>
            
            <div className="grid grid-cols-1 md:grid-cols-2 gap-8">
              <div className="space-y-4">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-2">
                    Initial Investment Amount (₹)
                  </label>
                  <input
                    type="number"
                    value={swpInitialAmount}
                    onChange={(e) => setSwpInitialAmount(parseInt(e.target.value) || 0)}
                    className="w-full p-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500"
                  />
                </div>
                
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-2">
                    Monthly Withdrawal (₹)
                  </label>
                  <input
                    type="number"
                    value={swpMonthlyWithdrawal}
                    onChange={(e) => setSwpMonthlyWithdrawal(parseInt(e.target.value) || 0)}
                    className="w-full p-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500"
                  />
                </div>
                
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-2">
                    Expected Annual Return (%)
                  </label>
                  <input
                    type="number"
                    value={swpRate}
                    onChange={(e) => setSwpRate(parseFloat(e.target.value) || 0)}
                    step="0.1"
                    className="w-full p-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500"
                  />
                </div>
                
                <button
                  onClick={calculateSWP}
                  className="w-full bg-orange-600 text-white px-6 py-3 rounded-lg hover:bg-orange-700 flex items-center justify-center gap-2"
                >
                  <ArrowDownUp size={18} />
                  Calculate SWP
                </button>
              </div>
              
              {swpResult && (
                <div className="space-y-4">
                  <h3 className="font-semibold text-gray-800">SWP Analysis Results</h3>
                  <div className="space-y-3">
                    <div className="p-4 bg-orange-50 rounded-lg">
                      <div className="text-sm text-orange-600">Sustainable Duration</div>
                      <div className="text-2xl font-bold text-orange-800">
                        {swpResult.years_sustainable} years {swpResult.months_sustainable % 12} months
                      </div>
                    </div>
                    <div className="p-4 bg-blue-50 rounded-lg">
                      <div className="text-sm text-blue-600">Total Withdrawn</div>
                      <div className="text-2xl font-bold text-blue-800">
                        ₹{swpResult.total_withdrawn?.toLocaleString('en-IN') || '0'}
                      </div>
                    </div>
                    <div className="p-4 bg-gray-50 rounded-lg">
                      <div className="text-sm text-gray-600">Corpus Status</div>
                      <div className="text-lg font-bold text-gray-800">
                        {swpResult.corpus_exhausted ? 'Will be exhausted' : 'Will remain'}
                      </div>
                    </div>
                  </div>
                </div>
              )}
            </div>
          </div>
        )}

        {/* STP Calculator Tab */}
        {activeTab === 'stp' && (
          <div className="bg-white rounded-xl shadow-lg p-6">
            <h2 className="text-xl font-bold text-gray-800 mb-4">STP Calculator</h2>
            <p className="text-gray-600 mb-6">Calculate systematic transfer from one fund to another</p>
            
            <div className="grid grid-cols-1 md:grid-cols-2 gap-8">
              <div className="space-y-4">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-2">
                    Initial Investment (₹)
                  </label>
                  <input
                    type="number"
                    value={stpInitialAmount}
                    onChange={(e) => setStpInitialAmount(parseInt(e.target.value) || 0)}
                    className="w-full p-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500"
                  />
                </div>
                
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-2">
                    Monthly Transfer Amount (₹)
                  </label>
                  <input
                    type="number"
                    value={stpMonthlyTransfer}
                    onChange={(e) => setStpMonthlyTransfer(parseInt(e.target.value) || 0)}
                    className="w-full p-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500"
                  />
                </div>
                
                <div className="grid grid-cols-2 gap-4">
                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-2">
                      From Fund Return (%)
                    </label>
                    <input
                      type="number"
                      value={stpFromRate}
                      onChange={(e) => setStpFromRate(parseFloat(e.target.value) || 0)}
                      step="0.1"
                      className="w-full p-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500"
                    />
                  </div>
                  
                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-2">
                      To Fund Return (%)
                    </label>
                    <input
                      type="number"
                      value={stpToRate}
                      onChange={(e) => setStpToRate(parseFloat(e.target.value) || 0)}
                      step="0.1"
                      className="w-full p-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500"
                    />
                  </div>
                </div>
                
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-2">
                    Transfer Duration (Months)
                  </label>
                  <input
                    type="number"
                    value={stpTenure}
                    onChange={(e) => setStpTenure(parseInt(e.target.value) || 0)}
                    className="w-full p-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500"
                  />
                </div>
                
                <button
                  onClick={calculateSTP}
                  className="w-full bg-purple-600 text-white px-6 py-3 rounded-lg hover:bg-purple-700 flex items-center justify-center gap-2"
                >
                  <ArrowUpDown size={18} />
                  Calculate STP
                </button>
              </div>
              
              {stpResult && (
                <div className="space-y-4">
                  <h3 className="font-semibold text-gray-800">STP Analysis Results</h3>
                  <div className="space-y-3">
                    <div className="p-4 bg-red-50 rounded-lg">
                      <div className="text-sm text-red-600">From Fund Final Value</div>
                      <div className="text-2xl font-bold text-red-800">
                        ₹{stpResult.final_from_fund_value?.toLocaleString('en-IN') || '0'}
                      </div>
                    </div>
                    <div className="p-4 bg-green-50 rounded-lg">
                      <div className="text-sm text-green-600">To Fund Final Value</div>
                      <div className="text-2xl font-bold text-green-800">
                        ₹{stpResult.final_to_fund_value?.toLocaleString('en-IN') || '0'}
                      </div>
                    </div>
                    <div className="p-4 bg-blue-50 rounded-lg">
                      <div className="text-sm text-blue-600">Total Transferred</div>
                      <div className="text-2xl font-bold text-blue-800">
                        ₹{stpResult.total_transferred?.toLocaleString('en-IN') || '0'}
                      </div>
                    </div>
                    <div className="p-4 bg-purple-50 rounded-lg">
                      <div className="text-sm text-purple-600">Combined Final Value</div>
                      <div className="text-2xl font-bold text-purple-800">
                        ₹{stpResult.total_final_value?.toLocaleString('en-IN') || '0'}
                      </div>
                    </div>
                  </div>
                </div>
              )}
            </div>
          </div>
        )}

        {/* AI Insights Tab */}
        {activeTab === 'ai-insights' && (
          <div className="bg-white rounded-xl shadow-lg p-6">
            <h2 className="text-xl font-bold text-gray-800 mb-4">AI-Powered Investment Insights</h2>
            <p className="text-gray-600 mb-6">Get personalized investment strategy recommendations based on your profile and goals</p>
            
            <div className="grid grid-cols-1 md:grid-cols-2 gap-8">
              <div className="space-y-4">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-2">
                    Target Amount (₹)
                  </label>
                  <input
                    type="number"
                    value={targetAmount}
                    onChange={(e) => setTargetAmount(parseInt(e.target.value) || 0)}
                    className="w-full p-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500"
                  />
                </div>
                
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-2">
                    Time Frame (Years)
                  </label>
                  <input
                    type="number"
                    value={targetTimeframe}
                    onChange={(e) => setTargetTimeframe(parseInt(e.target.value) || 0)}
                    className="w-full p-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500"
                  />
                </div>
                
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-2">
                    Current Age
                  </label>
                  <input
                    type="number"
                    value={currentAge}
                    onChange={(e) => setCurrentAge(parseInt(e.target.value) || 0)}
                    className="w-full p-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500"
                  />
                </div>
                
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-2">
                    Monthly Income (₹)
                  </label>
                  <input
                    type="number"
                    value={monthlyIncome}
                    onChange={(e) => setMonthlyIncome(parseInt(e.target.value) || 0)}
                    className="w-full p-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500"
                  />
                </div>
                
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-2">
                    Investment Goal
                  </label>
                  <select
                    value={investmentGoal}
                    onChange={(e) => setInvestmentGoal(e.target.value)}
                    className="w-full p-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500"
                  >
                    <option value="retirement">Retirement</option>
                    <option value="child-education">Child Education</option>
                    <option value="house-purchase">House Purchase</option>
                    <option value="wealth-creation">Wealth Creation</option>
                    <option value="emergency-fund">Emergency Fund</option>
                  </select>
                </div>
                
                <div className="bg-yellow-50 border border-yellow-200 rounded-lg p-4">
                  <div className="flex items-center gap-2 mb-2">
                    <AlertCircle size={16} className="text-yellow-600" />
                    <span className="text-sm font-medium text-yellow-800">Risk Profile Required</span>
                  </div>
                  <p className="text-sm text-yellow-700">
                    {riskProfile ? `Current Profile: ${riskProfile}` : 'Please complete risk assessment first'}
                  </p>
                </div>
                
                <button
                  onClick={generateAIInsights}
                  disabled={!riskProfile || generatingInsights}
                  className="w-full bg-gradient-to-r from-purple-600 to-blue-600 text-white px-6 py-3 rounded-lg hover:from-purple-700 hover:to-blue-700 disabled:from-gray-400 disabled:to-gray-400 disabled:cursor-not-allowed flex items-center justify-center gap-2"
                >
                  {generatingInsights ? (
                    <>
                      <div className="animate-spin rounded-full h-5 w-5 border-b-2 border-white"></div>
                      Analyzing...
                    </>
                  ) : (
                    <>
                      <Brain size={18} />
                      Generate AI Insights
                    </>
                  )}
                </button>
              </div>
              
              {aiInsights && (
                <div className="space-y-4">
                  <div className="bg-gradient-to-r from-purple-50 to-blue-50 rounded-lg p-4">
                    <h3 className="font-semibold text-gray-800 mb-2 flex items-center gap-2">
                      <Lightbulb className="text-purple-600" size={20} />
                      AI Recommendation
                    </h3>
                    <div className="space-y-3">
                      <div>
                        <span className="text-sm font-medium text-gray-600">Strategy:</span>
                        <p className="text-gray-800">{aiInsights.strategy}</p>
                      </div>
                      <div>
                        <span className="text-sm font-medium text-gray-600">Expected Return:</span>
                        <p className="text-green-600 font-semibold">{aiInsights.expectedReturn}% per annum</p>
                      </div>
                      <div>
                        <span className="text-sm font-medium text-gray-600">Risk Level:</span>
                        <p className="text-orange-600">{aiInsights.riskLevel}</p>
                      </div>
                      <div>
                        <span className="text-sm font-medium text-gray-600">Time Horizon:</span>
                        <p className="text-blue-600">{aiInsights.timeHorizon}</p>
                      </div>
                    </div>
                  </div>
                  
                  <div>
                    <h4 className="font-semibold text-gray-800 mb-3">Recommended Funds</h4>
                    {aiInsights.recommendedFunds.length > 0 ? (
                      <div className="space-y-2">
                        {aiInsights.recommendedFunds.map((fund) => (
                          <div key={fund.scheme_code} className="border border-gray-200 rounded-lg p-3">
                            <h5 className="font-medium text-gray-800 text-sm">{fund.scheme_name}</h5>
                            <div className="flex justify-between items-center mt-1">
                              <span className="text-xs text-gray-600">NAV: ₹{fund.nav}</span>
                              <span className="text-xs text-blue-600">{fund.category}</span>
                            </div>
                          </div>
                        ))}
                      </div>
                    ) : (
                      <p className="text-gray-500 text-sm">No specific fund recommendations available</p>
                    )}
                  </div>
                  
                  <div className="bg-blue-50 rounded-lg p-4">
                    <h4 className="font-semibold text-blue-800 mb-2">AI Analysis</h4>
                    <p className="text-blue-700 text-sm">{aiInsights.reasoning}</p>
                  </div>
                </div>
              )}
            </div>
          </div>
        )}

        {/* Goal Planning Tab */}
        {activeTab === 'goals' && (
          <div className="bg-white rounded-xl shadow-lg p-6">
            <h2 className="text-xl font-bold text-gray-800 mb-4">Goal-Based Investment Planning</h2>
            <div className="text-center py-12">
              <Target size={48} className="mx-auto text-gray-400 mb-4" />
              <p className="text-gray-600 mb-4">Track progress towards your financial goals and get personalized recommendations.</p>
              <div className="space-y-4">
                <button className="bg-green-600 text-white px-6 py-3 rounded-lg hover:bg-green-700 mr-4">
                  Create Investment Goal
                </button>
                <button className="bg-blue-600 text-white px-6 py-3 rounded-lg hover:bg-blue-700">
                  Track Goal Progress
                </button>
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};

export default MutualFundScreener;