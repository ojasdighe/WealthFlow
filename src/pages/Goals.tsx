import React, { useState, useEffect } from 'react';
import { 
  Calculator, Target, TrendingUp, Shield, Zap, CheckCircle, AlertCircle, Plus, Trash2, Clock,
  Info, Download, PieChart, RefreshCw, X, BarChart3, Wifi, WifiOff, CreditCard, AlertTriangle,
  DollarSign, User, Briefcase
} from 'lucide-react';

// API Configuration
const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000';

// API Service with real endpoints
const apiService = {
  checkHealth: async () => {
    try {
      const response = await fetch(`${API_BASE_URL}/api/v1/health`, {
        method: 'GET',
        headers: { 'Content-Type': 'application/json' },
      });
      if (!response.ok) throw new Error(`HTTP error! status: ${response.status}`);
      return await response.json();
    } catch (error) {
      console.error('Health check failed:', error);
      throw error;
    }
  },

  getRiskQuestionnaire: async () => {
    try {
      const response = await fetch(`${API_BASE_URL}/api/v1/risk-questionnaire`, {
        method: 'GET',
        headers: { 'Content-Type': 'application/json' },
      });
      if (!response.ok) throw new Error(`HTTP error! status: ${response.status}`);
      return await response.json();
    } catch (error) {
      console.error('Failed to fetch risk questionnaire:', error);
      throw error;
    }
  },

  calculateRiskProfile: async (responses: { [key: string]: string }) => {
    try {
      const response = await fetch(`${API_BASE_URL}/api/v1/risk-profile`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ responses }),
      });
      if (!response.ok) throw new Error(`HTTP error! status: ${response.status}`);
      return await response.json();
    } catch (error) {
      console.error('Failed to calculate risk profile:', error);
      throw error;
    }
  },

  generateInvestmentPlan: async (income: any, goals: any[], liabilities: any, riskProfile: any, preferences: any) => {
    try {
      console.log('Investment Plan Request Data:', {
        income,
        goals,
        liabilities,
        riskProfile,
        preferences
      });

      // Validate goals before sending
      if (!goals || !Array.isArray(goals) || goals.length === 0) {
        throw new Error('At least one financial goal is required');
      }

      // Validate each goal has required fields
      for (let i = 0; i < goals.length; i++) {
        const goal = goals[i];
        if (!goal.name || !goal.target_amount || !goal.target_date) {
          throw new Error(`Goal ${i + 1} is missing required fields (name, target_amount, target_date)`);
        }
      }

      // Validate income profile
      if (!income || !income.monthly_income) {
        throw new Error('Income profile with monthly_income is required');
      }

      // Validate risk profile
      if (!riskProfile) {
        throw new Error('Risk profile assessment is required');
      }

      const requestBody = {
        income_profile: income,
        financial_goals: goals,
        liabilities: liabilities || {},
        risk_profile: riskProfile,
        preferences: preferences || {
          include_market_analysis: true,
          ai_models_to_use: ["OpenAI", "Claude", "Gemini"],
          detailed_analysis: true
        }
      };

      console.log('Final request body:', JSON.stringify(requestBody, null, 2));

      const response = await fetch(`${API_BASE_URL}/api/v1/investment-plan`, {
        method: 'POST',
        headers: { 
          'Content-Type': 'application/json',
          'Accept': 'application/json'
        },
        body: JSON.stringify(requestBody),
      });

      if (!response.ok) {
        let errorMessage;
        let errorData;
        
        try {
          errorData = await response.json();
          console.error('API Error Response:', errorData);
          
          if (errorData.detail) {
            if (typeof errorData.detail === 'string') {
              errorMessage = errorData.detail;
            } else if (errorData.detail.message) {
              errorMessage = errorData.detail.message;
            } else if (Array.isArray(errorData.detail)) {
              errorMessage = errorData.detail.map((err: { msg?: string; message?: string }) => err.msg || err.message || JSON.stringify(err)).join(', ');
            } else {
              errorMessage = JSON.stringify(errorData.detail);
            }
          } else if (errorData.message) {
            errorMessage = errorData.message;
          } else if (errorData.error) {
            errorMessage = errorData.error;
          } else {
            errorMessage = `HTTP ${response.status}: ${response.statusText}`;
          }
        } catch (parseError) {
          console.error('Failed to parse error response:', parseError);
          errorMessage = `HTTP ${response.status}: ${response.statusText} (Unable to parse error details)`;
        }
        
        throw new Error(errorMessage);
      }

      const result = await response.json();
      console.log('Investment plan generated successfully:', result);
      return result;
      
    } catch (error: any) {
      console.error('Failed to generate investment plan:', error);
      
      let errorMessage;
      if (error.message) {
        errorMessage = error.message;
      } else if (typeof error === 'string') {
        errorMessage = error;
      } else {
        errorMessage = 'An unexpected error occurred while generating the investment plan';
      }
      
      throw new Error(errorMessage);
    }
  }
};

// Utility functions
const formatCurrency = (amount: number) => {
  return new Intl.NumberFormat('en-IN', {
    style: 'currency',
    currency: 'INR',
    minimumFractionDigits: 0,
    maximumFractionDigits: 0
  }).format(amount);
};

const calculateMonthsToGoal = (targetDate: Date) => {
  const today = new Date();
  const target = new Date(targetDate);
  const diffTime = Math.abs(target.getTime() - today.getTime());
  const diffDays = Math.ceil(diffTime / (1000 * 60 * 60 * 24));
  return Math.ceil(diffDays / 30);
};

const goalTemplates = [
  { name: 'Emergency Fund', typical_amount: 500000, timeline: '1' },
  { name: 'Child Education', typical_amount: 2500000, timeline: '15' },
  { name: 'Home Purchase', typical_amount: 5000000, timeline: '7' },
  { name: 'Retirement Planning', typical_amount: 10000000, timeline: '25' },
  { name: 'Car Purchase', typical_amount: 1000000, timeline: '3' },
  { name: 'Vacation Fund', typical_amount: 200000, timeline: '2' }
];

const priorityOptions = [
  { value: 'high', label: 'High Priority', color: 'bg-red-100 text-red-800' },
  { value: 'medium', label: 'Medium Priority', color: 'bg-yellow-100 text-yellow-800' },
  { value: 'low', label: 'Low Priority', color: 'bg-blue-100 text-blue-800' }
];

const liabilityTypes = [
  { value: 'home_loan', label: 'Home Loan' },
  { value: 'personal_loan', label: 'Personal Loan' },
  { value: 'car_loan', label: 'Car Loan' },
  { value: 'education_loan', label: 'Education Loan' },
  { value: 'credit_card', label: 'Credit Card' },
  { value: 'other', label: 'Other' }
];

// Income Profile Tab Component
const IncomeProfileTab = ({ onComplete }) => {
  const [incomeData, setIncomeData] = useState({
    gross_monthly_income: '',
    net_monthly_income: '',
    monthly_expenses: '',
    emergency_fund: '',
    age: '',
    dependents: '',
    employment_type: 'salaried'
  });
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  const handleSubmit = () => {
    if (!incomeData.net_monthly_income || !incomeData.monthly_expenses) {
      setError('Please fill in all required fields');
      return;
    }

    const monthlyIncome = parseFloat(incomeData.net_monthly_income);
    const monthlyExpenses = parseFloat(incomeData.monthly_expenses);

    if (monthlyExpenses >= monthlyIncome) {
      setError('Monthly expenses should be less than monthly income');
      return;
    }

    setLoading(true);
    setTimeout(() => {
      const profile = {
        gross_monthly_income: parseFloat(incomeData.gross_monthly_income) || monthlyIncome,
        net_monthly_income: monthlyIncome,
        monthly_expenses: monthlyExpenses,
        emergency_fund: parseFloat(incomeData.emergency_fund) || 0,
        age: parseInt(incomeData.age) || 30,
        dependents: parseInt(incomeData.dependents) || 0,
        employment_type: incomeData.employment_type,
        surplus: monthlyIncome - monthlyExpenses
      };
      
      onComplete(profile);
      setLoading(false);
    }, 500);
  };

  const getSavingsRate = () => {
    if (!incomeData.net_monthly_income || !incomeData.monthly_expenses) return 0;
    const income = parseFloat(incomeData.net_monthly_income);
    const expenses = parseFloat(incomeData.monthly_expenses);
    return Math.round(((income - expenses) / income) * 100);
  };

  const getHealthStatus = () => {
    const rate = getSavingsRate();
    if (rate >= 30) return { text: 'Excellent', color: 'text-green-600', bg: 'bg-green-50' };
    if (rate >= 20) return { text: 'Good', color: 'text-blue-600', bg: 'bg-blue-50' };
    if (rate >= 10) return { text: 'Average', color: 'text-yellow-600', bg: 'bg-yellow-50' };
    return { text: 'Needs Improvement', color: 'text-red-600', bg: 'bg-red-50' };
  };

  return (
    <div className="max-w-4xl mx-auto space-y-6">
      <div className="text-center mb-8">
        <h2 className="text-3xl font-bold text-gray-900 mb-2">Income & Expense Profile</h2>
        <p className="text-gray-600">Help us understand your financial situation to create a personalized plan</p>
      </div>

      <div className="bg-white rounded-lg border p-6 space-y-6">
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">
              Gross Monthly Income (₹) *
            </label>
            <input
              type="number"
              value={incomeData.gross_monthly_income}
              onChange={(e) => setIncomeData({...incomeData, gross_monthly_income: e.target.value})}
              className="w-full border rounded-md px-3 py-2 focus:ring-2 focus:ring-blue-500"
              placeholder="150000"
            />
            <p className="text-xs text-gray-500 mt-1">Before tax and deductions</p>
          </div>

          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">
              Net Monthly Income (₹) *
            </label>
            <input
              type="number"
              value={incomeData.net_monthly_income}
              onChange={(e) => setIncomeData({...incomeData, net_monthly_income: e.target.value})}
              className="w-full border rounded-md px-3 py-2 focus:ring-2 focus:ring-blue-500"
              placeholder="120000"
            />
            <p className="text-xs text-gray-500 mt-1">After tax take-home amount</p>
          </div>

          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">
              Monthly Expenses (₹) *
            </label>
            <input
              type="number"
              value={incomeData.monthly_expenses}
              onChange={(e) => setIncomeData({...incomeData, monthly_expenses: e.target.value})}
              className="w-full border rounded-md px-3 py-2 focus:ring-2 focus:ring-blue-500"
              placeholder="80000"
            />
            <p className="text-xs text-gray-500 mt-1">Including rent, food, utilities, transport</p>
          </div>

          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">
              Current Emergency Fund (₹)
            </label>
            <input
              type="number"
              value={incomeData.emergency_fund}
              onChange={(e) => setIncomeData({...incomeData, emergency_fund: e.target.value})}
              className="w-full border rounded-md px-3 py-2 focus:ring-2 focus:ring-blue-500"
              placeholder="300000"
            />
            <p className="text-xs text-gray-500 mt-1">Money set aside for emergencies</p>
          </div>

          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">Age</label>
            <input
              type="number"
              value={incomeData.age}
              onChange={(e) => setIncomeData({...incomeData, age: e.target.value})}
              className="w-full border rounded-md px-3 py-2 focus:ring-2 focus:ring-blue-500"
              placeholder="30"
              min="18"
              max="80"
            />
          </div>

          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">
              Number of Dependents
            </label>
            <input
              type="number"
              value={incomeData.dependents}
              onChange={(e) => setIncomeData({...incomeData, dependents: e.target.value})}
              className="w-full border rounded-md px-3 py-2 focus:ring-2 focus:ring-blue-500"
              placeholder="2"
              min="0"
            />
            <p className="text-xs text-gray-500 mt-1">Spouse, children, parents dependent on you</p>
          </div>
        </div>

        <div>
          <label className="block text-sm font-medium text-gray-700 mb-2">Employment Type</label>
          <select
            value={incomeData.employment_type}
            onChange={(e) => setIncomeData({...incomeData, employment_type: e.target.value})}
            className="w-full border rounded-md px-3 py-2 focus:ring-2 focus:ring-blue-500"
          >
            <option value="salaried">Salaried Employee</option>
            <option value="business">Business Owner</option>
            <option value="freelancer">Freelancer/Consultant</option>
            <option value="professional">Professional Practice</option>
          </select>
        </div>

        {/* Financial Health Indicators */}
        {incomeData.net_monthly_income && incomeData.monthly_expenses && (
          <div className="bg-blue-50 border border-blue-200 rounded-lg p-4">
            <h3 className="text-lg font-semibold text-blue-900 mb-3">Financial Health Analysis</h3>
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
              <div className="text-center">
                <div className="text-2xl font-bold text-blue-700">{getSavingsRate()}%</div>
                <div className="text-sm text-blue-600">Savings Rate</div>
              </div>
              <div className="text-center">
                <div className={`text-lg font-semibold ${getHealthStatus().color}`}>
                  {getHealthStatus().text}
                </div>
                <div className="text-sm text-gray-600">Financial Health</div>
              </div>
              <div className="text-center">
                <div className="text-2xl font-bold text-green-700">
                  {formatCurrency(parseFloat(incomeData.net_monthly_income || 0) - parseFloat(incomeData.monthly_expenses || 0))}
                </div>
                <div className="text-sm text-green-600">Monthly Surplus</div>
              </div>
            </div>
          </div>
        )}

        {error && (
          <div className="bg-red-50 border border-red-200 rounded-lg p-4 flex items-center">
            <AlertCircle className="w-5 h-5 text-red-600 mr-2" />
            <span className="text-red-800">{error}</span>
          </div>
        )}

        <div className="flex justify-end">
          <button
            onClick={handleSubmit}
            disabled={loading}
            className="bg-blue-600 text-white px-8 py-3 rounded-md font-medium hover:bg-blue-700 disabled:opacity-50 flex items-center"
          >
            {loading ? (
              <>
                <RefreshCw className="w-4 h-4 mr-2 animate-spin" />
                Processing...
              </>
            ) : (
              <>
                Continue to Risk Assessment
                <CheckCircle className="w-4 h-4 ml-2" />
              </>
            )}
          </button>
        </div>
      </div>
    </div>
  );
};

// Risk Profile Tab Component
const RiskProfileTab = ({ onComplete }) => {
  const [questionnaire, setQuestionnaire] = useState([]);
  const [responses, setResponses] = useState({});
  const [loading, setLoading] = useState(true);
  const [calculating, setCalculating] = useState(false);
  const [error, setError] = useState(null);

  useEffect(() => {
    const loadQuestionnaire = async () => {
      try {
        setLoading(true);
        setError(null);
        const data = await apiService.getRiskQuestionnaire();
        
        // Handle different possible response structures
        if (data.questionnaire) {
          setQuestionnaire(data.questionnaire);
        } else if (Array.isArray(data)) {
          setQuestionnaire(data);
        } else if (data.questions) {
          setQuestionnaire(data.questions);
        } else {
          throw new Error('Invalid questionnaire format received');
        }
        
        setLoading(false);
      } catch (error) {
        console.error('Error loading questionnaire:', error);
        setError('Failed to load risk assessment questions. Please try again.');
        setLoading(false);
      }
    };
    loadQuestionnaire();
  }, []);

  const handleResponse = (questionId, score) => {
    setResponses(prev => ({
      ...prev,
      [questionId]: score
    }));
  };

  const handleSubmit = async () => {
    if (Object.keys(responses).length < questionnaire.length) {
      setError('Please answer all questions before proceeding.');
      return;
    }

    setCalculating(true);
    setError(null);
    
    try {
      const profile = await apiService.calculateRiskProfile(responses);
      onComplete(profile);
    } catch (error) {
      console.error('Error calculating risk profile:', error);
      setError('Failed to calculate risk profile. Please try again.');
    } finally {
      setCalculating(false);
    }
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center py-12">
        <RefreshCw className="w-8 h-8 animate-spin text-blue-600" />
        <span className="ml-3 text-gray-600">Loading risk assessment...</span>
      </div>
    );
  }

  if (error && questionnaire.length === 0) {
    return (
      <div className="text-center py-12">
        <AlertCircle className="w-12 h-12 text-red-600 mx-auto mb-4" />
        <h3 className="text-lg font-medium text-gray-900 mb-2">Unable to Load Assessment</h3>
        <p className="text-gray-600 mb-4">{error}</p>
        <button
          onClick={() => window.location.reload()}
          className="bg-blue-600 text-white px-4 py-2 rounded-md hover:bg-blue-700"
        >
          Retry
        </button>
      </div>
    );
  }

  const isComplete = Object.keys(responses).length === questionnaire.length;
  const progress = questionnaire.length > 0 ? (Object.keys(responses).length / questionnaire.length) * 100 : 0;

  return (
    <div className="max-w-4xl mx-auto space-y-6">
      <div className="text-center mb-8">
        <h2 className="text-3xl font-bold text-gray-900 mb-2">Risk Assessment</h2>
        <p className="text-gray-600">Answer these questions to determine your investment risk profile</p>
        
        {/* Progress Bar */}
        <div className="mt-4">
          <div className="bg-gray-200 rounded-full h-2">
            <div 
              className="bg-blue-600 h-2 rounded-full transition-all duration-300"
              style={{ width: `${progress}%` }}
            />
          </div>
          <p className="text-sm text-gray-500 mt-2">
            {Object.keys(responses).length} of {questionnaire.length} questions answered
          </p>
        </div>
      </div>

      {error && (
        <div className="bg-red-50 border border-red-200 rounded-lg p-4 flex items-center mb-6">
          <AlertCircle className="w-5 h-5 text-red-600 mr-2" />
          <span className="text-red-800">{error}</span>
        </div>
      )}

      <div className="space-y-8">
        {questionnaire.map((question, index) => (
          <div key={question.id} className="bg-white rounded-lg border p-6">
            <div className="mb-4">
              <div className="flex items-center mb-2">
                <span className="bg-blue-100 text-blue-800 text-sm font-medium px-3 py-1 rounded-full mr-3">
                  Q{index + 1}
                </span>
                <h3 className="text-lg font-semibold text-gray-900">
                  {question.question}
                </h3>
              </div>
            </div>

            <div className="space-y-3">
              {question.options && question.options.map((option) => (
                <label
                  key={option.score || option.value}
                  className={`block p-4 border rounded-lg cursor-pointer transition-colors ${
                    responses[question.id] === (option.score || option.value)
                      ? 'border-blue-500 bg-blue-50'
                      : 'border-gray-200 hover:border-gray-300'
                  }`}
                >
                  <div className="flex items-center">
                    <input
                      type="radio"
                      name={question.id}
                      value={option.score || option.value}
                      checked={responses[question.id] === (option.score || option.value)}
                      onChange={() => handleResponse(question.id, option.score || option.value)}
                      className="mr-3 text-blue-600"
                    />
                    <div className="flex-1">
                      <div className="font-medium text-gray-900">{option.label || option.text}</div>
                      {option.description && (
                        <div className="text-sm text-gray-600">{option.description}</div>
                      )}
                    </div>
                  </div>
                </label>
              ))}
            </div>
          </div>
        ))}
      </div>

      <div className="flex justify-between items-center pt-6">
        <div className="text-sm text-gray-500">
          Complete all questions to calculate your risk profile
        </div>
        <button
          onClick={handleSubmit}
          disabled={!isComplete || calculating}
          className="bg-blue-600 text-white px-8 py-3 rounded-md font-medium hover:bg-blue-700 disabled:opacity-50 flex items-center"
        >
          {calculating ? (
            <>
              <RefreshCw className="w-4 h-4 mr-2 animate-spin" />
              Calculating Profile...
            </>
          ) : (
            <>
              Calculate Risk Profile
              <Calculator className="w-4 h-4 ml-2" />
            </>
          )}
        </button>
      </div>
    </div>
  );
};

// Investment Plan Tab Component
const InvestmentPlanTab = ({ incomeProfile, riskProfile, onComplete }) => {
  const [goals, setGoals] = useState([]);
  const [liabilities, setLiabilities] = useState([]);
  const [investmentPlan, setInvestmentPlan] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [showGoalForm, setShowGoalForm] = useState(false);
  const [showLiabilityForm, setShowLiabilityForm] = useState(false);

  const [newGoal, setNewGoal] = useState({
    name: '',
    target_amount: '',
    current_amount: '',
    target_date: '',
    priority: 'medium'
  });

  const [newLiability, setNewLiability] = useState({
    type: 'home_loan',
    outstanding_amount: '',
    emi_amount: '',
    interest_rate: '',
    remaining_tenure: ''
  });

  const generatePlan = async () => {
    try {
      setLoading(true);
      setError(null);
      
      // Format income
      let formattedIncome = {
        monthly_income: Number(incomeProfile?.net_monthly_income || 0),
        bonus_income: 0,
        other_income: 0,
        income_stability: 'stable'
      };
      
      if (formattedIncome.monthly_income <= 0) {
        throw new Error('Monthly income must be greater than 0');
      }
      
      // Format goals
      let formattedGoals = goals.map((goal, index) => {
        const formatted = {
          name: goal.name || `Goal ${index + 1}`,
          target_amount: Number(goal.target_amount || 0),
          current_amount: Number(goal.current_amount || 0),
          target_date: goal.target_date,
          priority: goal.priority || 'medium',
          description: goal.description || ''
        };
        
        if (!formatted.name) throw new Error(`Goal ${index + 1}: Name is required`);
        if (formatted.target_amount <= 0) throw new Error(`Goal ${index + 1}: Target amount must be greater than 0`);
        if (!formatted.target_date) throw new Error(`Goal ${index + 1}: Target date is required`);
        if (new Date(formatted.target_date) <= new Date()) throw new Error(`Goal ${index + 1}: Target date must be in the future`);
        
        return formatted;
      });
      
      if (formattedGoals.length === 0) {
        throw new Error('At least one goal is required');
      }
      
      // Format liabilities
      let formattedLiabilities = {
        home_loan: 0,
        personal_loan: 0,
        credit_card_debt: 0,
        other_liabilities: 0,
        monthly_emi: 0
      };
      
      if (Array.isArray(liabilities)) {
        liabilities.forEach(liability => {
          const amount = Number(liability.outstanding_amount || 0);
          const emi = Number(liability.emi_amount || 0);
          
          switch (liability.type) {
            case 'home_loan':
              formattedLiabilities.home_loan += amount;
              break;
            case 'personal_loan':
              formattedLiabilities.personal_loan += amount;
              break;
            case 'credit_card':
              formattedLiabilities.credit_card_debt += amount;
              break;
            default:
              formattedLiabilities.other_liabilities += amount;
          }
          formattedLiabilities.monthly_emi += emi;
        });
      }
      
      if (!riskProfile) {
        throw new Error('Risk profile is required');
      }

      const result = await apiService.generateInvestmentPlan(
        formattedIncome,
        formattedGoals,
        formattedLiabilities,
        riskProfile,
        {
          include_market_analysis: true,
          ai_models_to_use: ["OpenAI", "Claude", "Gemini", "Mistral","Deepseek", "Groq"],
          detailed_analysis: true
        }
      );
      
      // Handle different possible response structures from the API
      let planData;
      if (result.plan) {
        planData = result.plan;
      } else if (result.investment_plan) {
        planData = result.investment_plan;
      } else if (result.data) {
        planData = result.data;
      } else {
        planData = result;
      }
      
      setInvestmentPlan(planData);
      onComplete(planData);
      
    } catch (error) {
      console.error('Error generating investment plan:', error);
      setError(`Failed to generate investment plan: ${error.message}`);
    } finally {
      setLoading(false);
    }
  };

  const addGoal = () => {
    if (!newGoal.name || !newGoal.target_amount || !newGoal.target_date) {
      setError('Please fill in all required fields for the goal.');
      return;
    }
    
    const goal = {
      ...newGoal,
      id: Date.now().toString(),
      target_amount: parseFloat(newGoal.target_amount),
      current_amount: parseFloat(newGoal.current_amount) || 0
    };
    
    setGoals([...goals, goal]);
    setNewGoal({
      name: '',
      target_amount: '',
      current_amount: '',
      target_date: '',
      priority: 'medium'
    });
    setShowGoalForm(false);
    setError(null);
  };

  const addLiability = () => {
    if (!newLiability.outstanding_amount || !newLiability.emi_amount) {
      setError('Please fill in outstanding amount and EMI for the liability.');
      return;
    }
    
    const liability = {
      ...newLiability,
      id: Date.now().toString(),
      outstanding_amount: parseFloat(newLiability.outstanding_amount),
      emi_amount: parseFloat(newLiability.emi_amount),
      interest_rate: parseFloat(newLiability.interest_rate) || 0,
      remaining_tenure: parseInt(newLiability.remaining_tenure) || 0
    };
    
    setLiabilities([...liabilities, liability]);
    setNewLiability({
      type: 'home_loan',
      outstanding_amount: '',
      emi_amount: '',
      interest_rate: '',
      remaining_tenure: ''
    });
    setShowLiabilityForm(false);
    setError(null);
  };

  const removeGoal = (id) => setGoals(goals.filter(g => g.id !== id));
  const removeLiability = (id) => setLiabilities(liabilities.filter(l => l.id !== id));

  return (
    <div className="max-w-6xl mx-auto space-y-6">
      <div className="text-center mb-8">
        <h2 className="text-3xl font-bold text-gray-900 mb-2">Investment Planning</h2>
        <p className="text-gray-600">Define your financial goals and current liabilities for personalized recommendations</p>
      </div>

      {error && (
        <div className="bg-red-50 border border-red-200 rounded-lg p-4 flex items-center mb-6">
          <AlertCircle className="w-5 h-5 text-red-600 mr-2" />
          <span className="text-red-800">{error}</span>
        </div>
      )}

      {/* Goals Section */}
      <div className="bg-white rounded-lg border p-6">
        <div className="flex items-center justify-between mb-4">
          <h3 className="text-xl font-semibold text-gray-900 flex items-center">
            <Target className="w-5 h-5 mr-2 text-blue-600" />
            Financial Goals
          </h3>
          <button
            onClick={() => setShowGoalForm(true)}
            className="bg-blue-600 text-white px-4 py-2 rounded-md text-sm hover:bg-blue-700 flex items-center"
          >
            <Plus className="w-4 h-4 mr-1" />
            Add Goal
          </button>
        </div>

        {/* Goal Templates */}
        {goals.length === 0 && (
          <div className="mb-6">
            <p className="text-sm text-gray-600 mb-3">Quick start with common goals:</p>
            <div className="grid grid-cols-2 md:grid-cols-3 gap-3">
              {goalTemplates.map((template) => (
                <button
                  key={template.name}
                  onClick={() => {
                    const futureDate = new Date();
                    futureDate.setFullYear(futureDate.getFullYear() + parseInt(template.timeline));
                    setNewGoal({
                      name: template.name,
                      target_amount: template.typical_amount.toString(),
                      current_amount: '0',
                      target_date: futureDate.toISOString().split('T')[0],
                      priority: 'medium'
                    });
                    setShowGoalForm(true);
                  }}
                  className="p-3 border rounded-lg text-left hover:border-blue-300 hover:bg-blue-50"
                >
                  <div className="font-medium text-gray-900">{template.name}</div>
                  <div className="text-sm text-gray-600">{formatCurrency(template.typical_amount)}</div>
                  <div className="text-xs text-gray-500">{template.timeline} years</div>
                </button>
              ))}
            </div>
          </div>
        )}

        {/* Goals List */}
        {goals.length > 0 && (
          <div className="space-y-3 mb-4">
            {goals.map((goal) => (
              <div key={goal.id} className="flex items-center justify-between p-4 border rounded-lg">
                <div className="flex-1">
                  <div className="flex items-center space-x-3">
                    <h4 className="font-medium text-gray-900">{goal.name}</h4>
                    <span className={`px-2 py-1 rounded-full text-xs ${
                      priorityOptions.find(p => p.value === goal.priority)?.color
                    }`}>
                      {priorityOptions.find(p => p.value === goal.priority)?.label}
                    </span>
                  </div>
                  <div className="text-sm text-gray-600 mt-1">
                    Target: {formatCurrency(goal.target_amount)} | Current: {formatCurrency(goal.current_amount)} | 
                    By: {new Date(goal.target_date).toLocaleDateString()}
                  </div>
                  <div className="text-xs text-gray-500 mt-1">
                    Need: {formatCurrency(goal.target_amount - goal.current_amount)} | 
                    Time: {calculateMonthsToGoal(goal.target_date)} months
                  </div>
                </div>
                <button
                  onClick={() => removeGoal(goal.id)}
                  className="text-red-600 hover:text-red-800 p-2"
                >
                  <Trash2 className="w-4 h-4" />
                </button>
              </div>
            ))}
          </div>
        )}

        {/* Add Goal Form */}
        {showGoalForm && (
          <div className="border rounded-lg p-4 bg-gray-50">
            <h4 className="font-medium text-gray-900 mb-3">Add New Goal</h4>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Goal Name *</label>
                <input
                  type="text"
                  value={newGoal.name}
                  onChange={(e) => setNewGoal({...newGoal, name: e.target.value})}
                  className="w-full border rounded-md px-3 py-2 text-sm"
                  placeholder="e.g., Home Purchase"
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Target Amount (₹) *</label>
                <input
                  type="number"
                  value={newGoal.target_amount}
                  onChange={(e) => setNewGoal({...newGoal, target_amount: e.target.value})}
                  className="w-full border rounded-md px-3 py-2 text-sm"
                  placeholder="5000000"
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Current Amount (₹)</label>
                <input
                  type="number"
                  value={newGoal.current_amount}
                  onChange={(e) => setNewGoal({...newGoal, current_amount: e.target.value})}
                  className="w-full border rounded-md px-3 py-2 text-sm"
                  placeholder="500000"
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Target Date *</label>
                <input
                  type="date"
                  value={newGoal.target_date}
                  onChange={(e) => setNewGoal({...newGoal, target_date: e.target.value})}
                  className="w-full border rounded-md px-3 py-2 text-sm"
                  min={new Date().toISOString().split('T')[0]}
                />
              </div>
              <div className="md:col-span-2">
                <label className="block text-sm font-medium text-gray-700 mb-1">Priority</label>
                <select
                  value={newGoal.priority}
                  onChange={(e) => setNewGoal({...newGoal, priority: e.target.value})}
                  className="w-full border rounded-md px-3 py-2 text-sm"
                >
                  {priorityOptions.map(option => (
                    <option key={option.value} value={option.value}>{option.label}</option>
                  ))}
                </select>
              </div>
            </div>
            <div className="flex justify-end space-x-3 mt-4">
              <button
                onClick={() => {
                  setShowGoalForm(false);
                  setError(null);
                }}
                className="px-4 py-2 text-gray-600 border border-gray-300 rounded-md text-sm hover:bg-gray-50"
              >
                Cancel
              </button>
              <button
                onClick={addGoal}
                className="px-4 py-2 bg-blue-600 text-white rounded-md text-sm hover:bg-blue-700"
              >
                Add Goal
              </button>
            </div>
          </div>
        )}
      </div>

      {/* Liabilities Section */}
      <div className="bg-white rounded-lg border p-6">
        <div className="flex items-center justify-between mb-4">
          <h3 className="text-xl font-semibold text-gray-900 flex items-center">
            <CreditCard className="w-5 h-5 mr-2 text-red-600" />
            Current Liabilities
          </h3>
          <button
            onClick={() => setShowLiabilityForm(true)}
            className="bg-red-600 text-white px-4 py-2 rounded-md text-sm hover:bg-red-700 flex items-center"
          >
            <Plus className="w-4 h-4 mr-1" />
            Add Liability
          </button>
        </div>

        {/* Liabilities List */}
        {liabilities.length > 0 ? (
          <div className="space-y-3 mb-4">
            {liabilities.map((liability) => (
              <div key={liability.id} className="flex items-center justify-between p-4 border rounded-lg">
                <div className="flex-1">
                  <div className="flex items-center space-x-3">
                    <h4 className="font-medium text-gray-900">
                      {liabilityTypes.find(t => t.value === liability.type)?.label}
                    </h4>
                  </div>
                  <div className="text-sm text-gray-600 mt-1">
                    Outstanding: {formatCurrency(liability.outstanding_amount)} | 
                    EMI: {formatCurrency(liability.emi_amount)} | 
                    Rate: {liability.interest_rate}%
                  </div>
                  {liability.remaining_tenure > 0 && (
                    <div className="text-xs text-gray-500 mt-1">
                      Remaining: {liability.remaining_tenure} months
                    </div>
                  )}
                </div>
                <button
                  onClick={() => removeLiability(liability.id)}
                  className="text-red-600 hover:text-red-800 p-2"
                >
                  <Trash2 className="w-4 h-4" />
                </button>
              </div>
            ))}
          </div>
        ) : (
          <div className="text-center py-8 text-gray-500">
            <CreditCard className="w-12 h-12 mx-auto mb-3 opacity-50" />
            <p>No liabilities added. This is great for your financial health!</p>
          </div>
        )}

        {/* Add Liability Form */}
        {showLiabilityForm && (
          <div className="border rounded-lg p-4 bg-gray-50">
            <h4 className="font-medium text-gray-900 mb-3">Add Liability</h4>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Type</label>
                <select
                  value={newLiability.type}
                  onChange={(e) => setNewLiability({...newLiability, type: e.target.value})}
                  className="w-full border rounded-md px-3 py-2 text-sm"
                >
                  {liabilityTypes.map(type => (
                    <option key={type.value} value={type.value}>{type.label}</option>
                  ))}
                </select>
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Outstanding Amount (₹) *</label>
                <input
                  type="number"
                  value={newLiability.outstanding_amount}
                  onChange={(e) => setNewLiability({...newLiability, outstanding_amount: e.target.value})}
                  className="w-full border rounded-md px-3 py-2 text-sm"
                  placeholder="2500000"
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Monthly EMI (₹) *</label>
                <input
                  type="number"
                  value={newLiability.emi_amount}
                  onChange={(e) => setNewLiability({...newLiability, emi_amount: e.target.value})}
                  className="w-full border rounded-md px-3 py-2 text-sm"
                  placeholder="25000"
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Interest Rate (%)</label>
                <input
                  type="number"
                  step="0.1"
                  value={newLiability.interest_rate}
                  onChange={(e) => setNewLiability({...newLiability, interest_rate: e.target.value})}
                  className="w-full border rounded-md px-3 py-2 text-sm"
                  placeholder="8.5"
                />
              </div>
              <div className="md:col-span-2">
                <label className="block text-sm font-medium text-gray-700 mb-1">Remaining Tenure (months)</label>
                <input
                  type="number"
                  value={newLiability.remaining_tenure}
                  onChange={(e) => setNewLiability({...newLiability, remaining_tenure: e.target.value})}
                  className="w-full border rounded-md px-3 py-2 text-sm"
                  placeholder="180"
                />
              </div>
            </div>
            <div className="flex justify-end space-x-3 mt-4">
              <button
                onClick={() => {
                  setShowLiabilityForm(false);
                  setError(null);
                }}
                className="px-4 py-2 text-gray-600 border border-gray-300 rounded-md text-sm hover:bg-gray-50"
              >
                Cancel
              </button>
              <button
                onClick={addLiability}
                className="px-4 py-2 bg-red-600 text-white rounded-md text-sm hover:bg-red-700"
              >
                Add Liability
              </button>
            </div>
          </div>
        )}
      </div>

      {/* Generate Plan Button */}
      <div className="text-center">
        <button
          onClick={generatePlan}
          disabled={loading || goals.length === 0}
          className="bg-green-600 text-white px-8 py-4 rounded-lg text-lg font-medium hover:bg-green-700 disabled:opacity-50 flex items-center mx-auto"
        >
          {loading ? (
            <>
              <RefreshCw className="w-5 h-5 mr-3 animate-spin" />
              Generating Your Investment Plan...
            </>
          ) : (
            <>
              <Zap className="w-5 h-5 mr-3" />
              Generate AI Investment Plan
            </>
          )}
        </button>
        {goals.length === 0 && (
          <p className="text-sm text-gray-500 mt-2">Add at least one financial goal to generate plan</p>
        )}
      </div>

      {/* Investment Plan Results - COMPLETE DISPLAY SECTION */}
      {investmentPlan && (
        <div className="space-y-6 mt-8">
          {/* Plan Success Header */}
          <div className="bg-gradient-to-r from-green-50 to-blue-50 border border-green-200 rounded-lg p-6">
            <h3 className="text-2xl font-bold text-gray-900 mb-3 flex items-center">
              <CheckCircle className="w-6 h-6 mr-3 text-green-600" />
              Your Personalized Investment Plan Generated Successfully!
            </h3>
            <p className="text-gray-700 text-lg">
              {investmentPlan?.plan_summary || investmentPlan?.summary || investmentPlan?.description || 
               'Your personalized investment plan has been generated based on your risk profile and financial goals.'}
            </p>
          </div>

          {/* Quick Financial Overview */}
          <div className="bg-white rounded-lg border p-6">
            <h4 className="text-xl font-semibold text-gray-900 mb-4 flex items-center">
              <BarChart3 className="w-5 h-5 mr-2 text-blue-600" />
              Financial Overview
            </h4>
            <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
              <div className="text-center p-4 bg-blue-50 rounded-lg">
                <div className="text-2xl font-bold text-blue-700">
                  {formatCurrency(incomeProfile?.net_monthly_income || 0)}
                </div>
                <div className="text-sm text-blue-600">Monthly Income</div>
              </div>
              <div className="text-center p-4 bg-green-50 rounded-lg">
                <div className="text-2xl font-bold text-green-700">
                  {formatCurrency(Math.max(0, (incomeProfile?.net_monthly_income || 0) - (incomeProfile?.monthly_expenses || 0)))}
                </div>
                <div className="text-sm text-green-600">Available for Investment</div>
              </div>
              <div className="text-center p-4 bg-purple-50 rounded-lg">
                <div className="text-2xl font-bold text-purple-700">
                  {goals.length}
                </div>
                <div className="text-sm text-purple-600">Financial Goals</div>
              </div>
              <div className="text-center p-4 bg-orange-50 rounded-lg">
                <div className="text-2xl font-bold text-orange-700">
                  {formatCurrency(goals.reduce((sum, goal) => sum + (goal.target_amount - goal.current_amount), 0))}
                </div>
                <div className="text-sm text-orange-600">Total Goal Amount</div>
              </div>
            </div>
          </div>

          {/* Risk Profile Display */}
          {riskProfile && (
            <div className="bg-white rounded-lg border p-6">
              <h4 className="text-xl font-semibold text-gray-900 mb-4 flex items-center">
                <Shield className="w-5 h-5 mr-2 text-red-600" />
                Your Risk Profile
              </h4>
              <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                <div className="text-center p-4 bg-red-50 rounded-lg">
                  <div className="text-2xl font-bold text-red-700">
                    {(() => {
                      console.log('Risk Profile Object:', riskProfile); // Debug log
                      
                      // Try all possible field names for risk score
                      const possibleScoreFields = [
                        'risk_score', 'score', 'total_score', 'risk_rating', 'rating',
                        'riskScore', 'totalScore', 'riskRating', 'risk_assessment_score',
                        'assessment_score', 'final_score', 'calculated_score'
                      ];
                      
                      let score = null;
                      for (const field of possibleScoreFields) {
                        if (riskProfile[field] !== undefined && riskProfile[field] !== null) {
                          score = riskProfile[field];
                          console.log(`Found score in field: ${field}, value: ${score}`); // Debug log
                          break;
                        }
                      }
                      
                      // If we have a numeric score, display it
                      if (score !== null && !isNaN(score)) {
                        const numScore = Number(score);
                        if (numScore >= 1 && numScore <= 5) {
                          return `${numScore}/5`;
                        }
                        // If score is out of range, normalize it
                        if (numScore > 5) {
                          return `${Math.min(5, Math.round(numScore / 2))}/5`;
                        }
                        return `${Math.max(1, numScore)}/5`;
                      }
                      
                      // Try to derive score from risk level text
                      const possibleLevelFields = [
                        'profile_classification', 'risk_level', 'classification', 
                        'risk_category', 'riskLevel', 'profileClassification', 
                        'riskCategory', 'level', 'category', 'type'
                      ];
                      
                      let level = '';
                      for (const field of possibleLevelFields) {
                        if (riskProfile[field] && typeof riskProfile[field] === 'string') {
                          level = riskProfile[field].toLowerCase();
                          console.log(`Found level in field: ${field}, value: ${level}`); // Debug log
                          break;
                        }
                      }
                      
                      // Map risk levels to scores
                      if (level.includes('conservative') || level.includes('low') || level.includes('1')) return '2/5';
                      if (level.includes('moderate') || level.includes('medium') || level.includes('2') || level.includes('3')) return '3/5';
                      if (level.includes('aggressive') || level.includes('high') || level.includes('4')) return '4/5';
                      if (level.includes('very aggressive') || level.includes('very high') || level.includes('5')) return '5/5';
                      
                      // Last resort: calculate from available data
                      const allValues = Object.values(riskProfile);
                      const numericValues = allValues.filter(val => !isNaN(val) && val !== null && val !== '');
                      if (numericValues.length > 0) {
                        const avgScore = numericValues.reduce((a, b) => Number(a) + Number(b), 0) / numericValues.length;
                        const normalizedScore = Math.min(5, Math.max(1, Math.round(avgScore)));
                        console.log(`Calculated score from average: ${normalizedScore}`); // Debug log
                        return `${normalizedScore}/5`;
                      }
                      
                      console.log('No score found, using default 3/5'); // Debug log
                      return '3/5'; // Default to moderate
                    })()}
                  </div>
                  <div className="text-sm text-red-600">Risk Score</div>
                </div>
                <div className="text-center p-4 bg-blue-50 rounded-lg">
                  <div className="text-lg font-bold text-blue-700">
                    {(() => {
                      const possibleClassificationFields = [
                        'profile_classification', 'risk_level', 'classification', 
                        'risk_category', 'riskLevel', 'profileClassification', 
                        'riskCategory', 'level', 'category', 'type', 'risk_profile_type'
                      ];
                      
                      for (const field of possibleClassificationFields) {
                        if (riskProfile[field] && typeof riskProfile[field] === 'string') {
                          return riskProfile[field];
                        }
                      }
                      
                      return 'Moderate Investor';
                    })()}
                  </div>
                  <div className="text-sm text-blue-600">Risk Classification</div>
                </div>
                <div className="text-center p-4 bg-green-50 rounded-lg">
                  <div className="text-lg font-bold text-green-700">
                    {(() => {
                      const possibleHorizonFields = [
                        'investment_horizon', 'time_horizon', 'horizon', 
                        'investmentHorizon', 'timeHorizon', 'investment_timeframe',
                        'timeframe', 'duration', 'investment_duration'
                      ];
                      
                      for (const field of possibleHorizonFields) {
                        if (riskProfile[field] && typeof riskProfile[field] === 'string') {
                          return riskProfile[field];
                        }
                      }
                      
                      return 'Long Term';
                    })()}
                  </div>
                  <div className="text-sm text-green-600">Investment Horizon</div>
                </div>
              </div>
              
              {/* Always show debug info to help identify the issue
              <div className="mt-4 p-3 bg-gray-100 rounded text-xs">
                <strong>Debug - Risk Profile Data Structure:</strong>
                <pre className="mt-2 overflow-auto max-h-40">{JSON.stringify(riskProfile, null, 2)}</pre>
                <div className="mt-2">
                  <strong>Available fields:</strong> {Object.keys(riskProfile || {}).join(', ')}
                </div>
              </div> */}
            </div>
          )}

          {/* Asset Allocation - Enhanced Display */}
          {(investmentPlan?.asset_allocation || riskProfile?.recommended_allocation) && (
            <div className="bg-white rounded-lg border p-6">
              <h4 className="text-xl font-semibold text-gray-900 mb-4 flex items-center">
                <PieChart className="w-5 h-5 mr-2 text-green-600" />
                Recommended Asset Allocation
              </h4>
              <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                {(() => {
                  const allocation = investmentPlan?.asset_allocation || riskProfile?.recommended_allocation;
                  return (
                    <>
                      <div className="text-center p-6 bg-green-50 rounded-lg border-2 border-green-200">
                        <div className="text-4xl font-bold text-green-700 mb-2">
                          {allocation?.equity || 60}%
                        </div>
                        <div className="text-sm text-green-600 font-medium mb-1">Equity Funds</div>
                        <div className="text-xs text-gray-500">Growth-oriented investments for long-term wealth creation</div>
                      </div>
                      <div className="text-center p-6 bg-blue-50 rounded-lg border-2 border-blue-200">
                        <div className="text-4xl font-bold text-blue-700 mb-2">
                          {allocation?.debt || 30}%
                        </div>
                        <div className="text-sm text-blue-600 font-medium mb-1">Debt Funds</div>
                        <div className="text-xs text-gray-500">Stable income with lower volatility</div>
                      </div>
                      <div className="text-center p-6 bg-yellow-50 rounded-lg border-2 border-yellow-200">
                        <div className="text-4xl font-bold text-yellow-700 mb-2">
                          {allocation?.gold || allocation?.other || 10}%
                        </div>
                        <div className="text-sm text-yellow-600 font-medium mb-1">Gold/Others</div>
                        <div className="text-xs text-gray-500">Hedge against inflation and portfolio diversification</div>
                      </div>
                    </>
                  );
                })()}
              </div>
            </div>
          )}

          {/* Goal-Based Investment Strategy */}
          <div className="bg-white rounded-lg border p-6">
            <h4 className="text-xl font-semibold text-gray-900 mb-4 flex items-center">
              <Target className="w-5 h-5 mr-2 text-green-600" />
              Goal-Based Investment Recommendations
            </h4>
            
            {goals.map((goal, goalIndex) => {
              const monthsToGoal = calculateMonthsToGoal(goal.target_date);
              const monthlyRequired = monthsToGoal > 0 ? Math.round((goal.target_amount - goal.current_amount) / monthsToGoal) : 0;
              
              // Determine investment strategy based on time horizon
              const isShortTerm = monthsToGoal <= 36; // 3 years or less
              const isMediumTerm = monthsToGoal > 36 && monthsToGoal <= 84; // 3-7 years
              const isLongTerm = monthsToGoal > 84; // More than 7 years
              
              return (
                <div key={goal.id} className="mb-6 border rounded-lg p-4 bg-gray-50">
                  <div className="flex items-center justify-between mb-4">
                    <div>
                      <h5 className="text-lg font-semibold text-gray-900">{goal.name}</h5>
                      <p className="text-sm text-gray-600">
                        Target: {formatCurrency(goal.target_amount)} | Time: {monthsToGoal} months | 
                        Monthly SIP Required: {formatCurrency(monthlyRequired)}
                      </p>
                    </div>
                    <span className={`px-3 py-1 rounded-full text-sm font-medium ${
                      priorityOptions.find(p => p.value === goal.priority)?.color
                    }`}>
                      {priorityOptions.find(p => p.value === goal.priority)?.label}
                    </span>
                  </div>
                  
                  <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                    {/* Primary Fund Recommendation */}
                    <div className="bg-white border rounded-lg p-4">
                      <div className="flex items-center justify-between mb-2">
                        <h6 className="font-medium text-gray-900">Primary Fund</h6>
                        <span className="bg-green-100 text-green-800 px-2 py-1 rounded text-xs">
                          {isShortTerm ? '60%' : isMediumTerm ? '70%' : '80%'}
                        </span>
                      </div>
                      <div className="text-sm text-blue-600 font-medium mb-1">
                        {isShortTerm ? 'Hybrid Conservative Fund' : 
                         isMediumTerm ? 'Large Cap Equity Fund' : 'Flexi Cap Equity Fund'}
                      </div>
                      <div className="text-xs text-gray-500 mb-3">
                        Expected Return: {isShortTerm ? '8-10%' : isMediumTerm ? '10-12%' : '12-15%'}
                      </div>
                      <div className="bg-blue-50 p-2 rounded text-xs">
                        <div className="font-medium text-blue-800">Monthly SIP</div>
                        <div className="text-blue-700">
                          {formatCurrency(Math.round(monthlyRequired * (isShortTerm ? 0.6 : isMediumTerm ? 0.7 : 0.8)))}
                        </div>
                      </div>
                    </div>
                    
                    {/* Secondary Fund Recommendation */}
                    <div className="bg-white border rounded-lg p-4">
                      <div className="flex items-center justify-between mb-2">
                        <h6 className="font-medium text-gray-900">Stability Fund</h6>
                        <span className="bg-blue-100 text-blue-800 px-2 py-1 rounded text-xs">
                          {isShortTerm ? '40%' : isMediumTerm ? '30%' : '20%'}
                        </span>
                      </div>
                      <div className="text-sm text-blue-600 font-medium mb-1">
                        {isShortTerm ? 'Ultra Short Duration Fund' : 
                         isMediumTerm ? 'Medium Duration Fund' : 'Corporate Bond Fund'}
                      </div>
                      <div className="text-xs text-gray-500 mb-3">
                        Expected Return: {isShortTerm ? '6-7%' : isMediumTerm ? '7-8%' : '8-9%'}
                      </div>
                      <div className="bg-green-50 p-2 rounded text-xs">
                        <div className="font-medium text-green-800">Monthly SIP</div>
                        <div className="text-green-700">
                          {formatCurrency(Math.round(monthlyRequired * (isShortTerm ? 0.4 : isMediumTerm ? 0.3 : 0.2)))}
                        </div>
                      </div>
                    </div>
                    
                    {/* SWP Strategy for Goal Achievement */}
                    <div className="bg-white border rounded-lg p-4">
                      <div className="flex items-center justify-between mb-2">
                        <h6 className="font-medium text-gray-900">Exit Strategy</h6>
                        <span className="bg-purple-100 text-purple-800 px-2 py-1 rounded text-xs">SWP</span>
                      </div>
                      <div className="text-sm text-purple-600 font-medium mb-1">
                        Systematic Withdrawal Plan
                      </div>
                      <div className="text-xs text-gray-500 mb-3">
                        Start 6 months before target date
                      </div>
                      <div className="bg-purple-50 p-2 rounded text-xs">
                        <div className="font-medium text-purple-800">Monthly Withdrawal</div>
                        <div className="text-purple-700">
                          {formatCurrency(Math.round(goal.target_amount / 6))}
                        </div>
                      </div>
                    </div>
                  </div>
                  
                  <div className="mt-4 p-3 bg-blue-50 rounded-lg">
                    <h6 className="font-medium text-blue-900 mb-2">Strategy Summary for {goal.name}</h6>
                    <div className="text-sm text-blue-800 grid grid-cols-1 md:grid-cols-2 gap-2">
                      <div>
                        • <strong>Investment Approach:</strong> {isShortTerm ? 'Conservative' : isMediumTerm ? 'Balanced' : 'Growth-oriented'}
                      </div>
                      <div>
                        • <strong>Risk Level:</strong> {isShortTerm ? 'Low' : isMediumTerm ? 'Moderate' : 'Moderate-High'}
                      </div>
                      <div>
                        • <strong>SIP Duration:</strong> {monthsToGoal} months
                      </div>
                      <div>
                        • <strong>Expected Corpus:</strong> {formatCurrency(Math.round(goal.target_amount * 1.1))}
                      </div>
                    </div>
                  </div>
                </div>
              );
            })}
          </div>

          {/* Liability Management Strategy */}
          {liabilities.length > 0 && (
            <div className="bg-white rounded-lg border p-6">
              <h4 className="text-xl font-semibold text-gray-900 mb-4 flex items-center">
                <CreditCard className="w-5 h-5 mr-2 text-red-600" />
                Liability Management & Optimization
              </h4>
              
              {liabilities.map((liability, liabilityIndex) => {
                const totalEMIPaid = liability.emi_amount * (liability.remaining_tenure || 120);
                const possibleSavings = totalEMIPaid - liability.outstanding_amount;
                
                return (
                  <div key={liability.id} className="mb-6 border rounded-lg p-4 bg-red-50">
                    <div className="flex items-center justify-between mb-4">
                      <div>
                        <h5 className="text-lg font-semibold text-gray-900">
                          {liabilityTypes.find(t => t.value === liability.type)?.label}
                        </h5>
                        <p className="text-sm text-gray-600">
                          Outstanding: {formatCurrency(liability.outstanding_amount)} | 
                          EMI: {formatCurrency(liability.emi_amount)} | 
                          Interest: {liability.interest_rate}%
                        </p>
                      </div>
                      <span className="bg-red-100 text-red-800 px-3 py-1 rounded-full text-sm font-medium">
                        High Priority
                      </span>
                    </div>
                    
                    <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                      {/* Current EMI Analysis */}
                      <div className="bg-white border rounded-lg p-4">
                        <h6 className="font-medium text-gray-900 mb-2">Current Structure</h6>
                        <div className="space-y-2 text-sm">
                          <div className="flex justify-between">
                            <span className="text-gray-600">Monthly EMI:</span>
                            <span className="font-medium">{formatCurrency(liability.emi_amount)}</span>
                          </div>
                          <div className="flex justify-between">
                            <span className="text-gray-600">Remaining Tenure:</span>
                            <span className="font-medium">{liability.remaining_tenure || 'N/A'} months</span>
                          </div>
                          <div className="flex justify-between">
                            <span className="text-gray-600">Total Interest:</span>
                            <span className="font-medium text-red-600">{formatCurrency(possibleSavings)}</span>
                          </div>
                        </div>
                      </div>
                      
                      {/* Prepayment Strategy */}
                      <div className="bg-white border rounded-lg p-4">
                        <h6 className="font-medium text-gray-900 mb-2">Prepayment Strategy</h6>
                        <div className="text-sm text-blue-600 font-medium mb-1">
                          Annual Prepayment Plan
                        </div>
                        <div className="text-xs text-gray-500 mb-3">
                          Use bonus/surplus for prepayment
                        </div>
                        <div className="bg-green-50 p-2 rounded text-xs">
                          <div className="font-medium text-green-800">Recommended Amount</div>
                          <div className="text-green-700">
                            {formatCurrency(Math.min(liability.outstanding_amount * 0.1, liability.emi_amount * 6))}
                          </div>
                          <div className="text-green-600 mt-1">Save ≈{formatCurrency(Math.round(possibleSavings * 0.3))}</div>
                        </div>
                      </div>
                      
                      {/* STP Strategy for EMI Management */}
                      <div className="bg-white border rounded-lg p-4">
                        <h6 className="font-medium text-gray-900 mb-2">EMI Management</h6>
                        <div className="text-sm text-purple-600 font-medium mb-1">
                          Systematic Transfer Plan
                        </div>
                        <div className="text-xs text-gray-500 mb-3">
                          Automate EMI from liquid fund
                        </div>
                        <div className="bg-purple-50 p-2 rounded text-xs">
                          <div className="font-medium text-purple-800">Buffer Amount</div>
                          <div className="text-purple-700">
                            {formatCurrency(liability.emi_amount * 3)}
                          </div>
                          <div className="text-purple-600 mt-1">3 months EMI buffer</div>
                        </div>
                      </div>
                    </div>
                    
                    <div className="mt-4 p-3 bg-orange-50 rounded-lg">
                      <h6 className="font-medium text-orange-900 mb-2">Optimization Strategy</h6>
                      <div className="text-sm text-orange-800 grid grid-cols-1 md:grid-cols-2 gap-2">
                        <div>
                          • <strong>Priority:</strong> Pay off high-interest debt first ({liability.interest_rate}%)
                        </div>
                        <div>
                          • <strong>Tax Benefit:</strong> {liability.type === 'home_loan' ? 'Available under 80C & 24(b)' : 'Not applicable'}
                        </div>
                        <div>
                          • <strong>Refinancing:</strong> Consider if rates dropped by 1%+
                        </div>
                        <div>
                          • <strong>Investment vs Prepayment:</strong> {liability.interest_rate > 12 ? 'Focus on prepayment' : 'Balance both strategies'}
                        </div>
                      </div>
                    </div>
                  </div>
                );
              })}
              
              {/* Overall Liability Strategy */}
              <div className="bg-gradient-to-r from-red-50 to-orange-50 border border-red-200 rounded-lg p-6">
                <h5 className="text-lg font-semibold text-red-900 mb-3">Comprehensive Debt Management Plan</h5>
                <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                  <div className="text-center p-4 bg-white rounded-lg">
                    <div className="text-2xl font-bold text-red-700">
                      {formatCurrency(liabilities.reduce((sum, l) => sum + l.outstanding_amount, 0))}
                    </div>
                    <div className="text-sm text-red-600">Total Outstanding</div>
                  </div>
                  <div className="text-center p-4 bg-white rounded-lg">
                    <div className="text-2xl font-bold text-orange-700">
                      {formatCurrency(liabilities.reduce((sum, l) => sum + l.emi_amount, 0))}
                    </div>
                    <div className="text-sm text-orange-600">Monthly EMI Burden</div>
                  </div>
                  <div className="text-center p-4 bg-white rounded-lg">
                    <div className="text-2xl font-bold text-green-700">
                      {Math.round((liabilities.reduce((sum, l) => sum + l.emi_amount, 0) / (incomeProfile?.net_monthly_income || 1)) * 100)}%
                    </div>
                    <div className="text-sm text-green-600">EMI to Income Ratio</div>
                  </div>
                </div>
              </div>
            </div>
          )}

          {/* Traditional Investment Recommendations */}
          {(investmentPlan?.recommended_funds || investmentPlan?.fund_recommendations || investmentPlan?.recommendations) && (
            <div className="bg-white rounded-lg border p-6">
              <h4 className="text-xl font-semibold text-gray-900 mb-4 flex items-center">
                <TrendingUp className="w-5 h-5 mr-2 text-purple-600" />
                Core Portfolio Recommendations
              </h4>
              <div className="space-y-4">
                {(investmentPlan.recommended_funds || investmentPlan.fund_recommendations || investmentPlan.recommendations || []).map((fund, index) => (
                  <div key={index} className="border rounded-lg p-4 hover:bg-gray-50">
                    <div className="flex items-center justify-between mb-3">
                      <h5 className="font-semibold text-gray-900">
                        {fund.fund_name || fund.name || fund.scheme_name || `Investment Option ${index + 1}`}
                      </h5>
                      <div className="flex space-x-2">
                        <span className="bg-blue-100 text-blue-800 px-3 py-1 rounded-full text-sm font-medium">
                          {fund.allocation || fund.weight || Math.round(100/((investmentPlan.recommended_funds || investmentPlan.fund_recommendations || []).length))}% allocation
                        </span>
                        {fund.category && (
                          <span className="bg-gray-100 text-gray-800 px-3 py-1 rounded-full text-sm">
                            {fund.category || fund.fund_category}
                          </span>
                        )}
                      </div>
                    </div>
                    
                    <div className="grid grid-cols-1 md:grid-cols-3 gap-4 text-sm">
                      <div className="text-center p-3 bg-green-50 rounded">
                        <div className="font-semibold text-green-700">
                          {fund.expected_return || fund.returns || '12-15%'}
                        </div>
                        <div className="text-green-600">Expected Returns</div>
                      </div>
                      <div className="text-center p-3 bg-blue-50 rounded">
                        <div className="font-semibold text-blue-700">
                          {fund.risk_level || fund.risk || 'Moderate'}
                        </div>
                        <div className="text-blue-600">Risk Level</div>
                      </div>
                      <div className="text-center p-3 bg-purple-50 rounded">
                        <div className="font-semibold text-purple-700">
                          {fund.min_investment || '₹500'}
                        </div>
                        <div className="text-purple-600">Minimum SIP</div>
                      </div>
                    </div>
                    
                    {fund.reason && (
                      <div className="mt-3 p-3 bg-gray-50 rounded-lg">
                        <p className="text-sm text-gray-700">
                          <strong>Why this fund:</strong> {fund.reason || fund.rationale || fund.description}
                        </p>
                      </div>
                    )}
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Monthly Investment Breakdown */}
          {(incomeProfile?.net_monthly_income && incomeProfile?.monthly_expenses) && (
            <div className="bg-white rounded-lg border p-6">
              <h4 className="text-xl font-semibold text-gray-900 mb-4 flex items-center">
                <Calculator className="w-5 h-5 mr-2 text-indigo-600" />
                Monthly Investment Breakdown
              </h4>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                <div>
                  <h5 className="font-medium text-gray-900 mb-3">Recommended Monthly Allocation</h5>
                  {(() => {
                    const availableAmount = Math.max(0, incomeProfile.net_monthly_income - incomeProfile.monthly_expenses);
                    const conservativeAmount = Math.floor(availableAmount * 0.8); // 80% of surplus for safety
                    const allocation = investmentPlan?.asset_allocation || riskProfile?.recommended_allocation;
                    
                    return (
                      <div className="space-y-3">
                        <div className="flex justify-between items-center p-3 bg-green-50 rounded">
                          <span className="text-green-800">Equity Funds (SIP)</span>
                          <span className="font-semibold text-green-700">
                            {formatCurrency(Math.floor(conservativeAmount * (allocation?.equity || 60) / 100))}
                          </span>
                        </div>
                        <div className="flex justify-between items-center p-3 bg-blue-50 rounded">
                          <span className="text-blue-800">Debt Funds</span>
                          <span className="font-semibold text-blue-700">
                            {formatCurrency(Math.floor(conservativeAmount * (allocation?.debt || 30) / 100))}
                          </span>
                        </div>
                        <div className="flex justify-between items-center p-3 bg-yellow-50 rounded">
                          <span className="text-yellow-800">Gold/Others</span>
                          <span className="font-semibold text-yellow-700">
                            {formatCurrency(Math.floor(conservativeAmount * (allocation?.gold || allocation?.other || 10) / 100))}
                          </span>
                        </div>
                        <div className="flex justify-between items-center p-3 bg-gray-100 rounded border-t-2">
                          <span className="text-gray-800 font-medium">Total Monthly Investment</span>
                          <span className="font-bold text-gray-900">
                            {formatCurrency(conservativeAmount)}
                          </span>
                        </div>
                        <div className="flex justify-between items-center p-3 bg-green-100 rounded">
                          <span className="text-green-800">Emergency Buffer</span>
                          <span className="font-semibold text-green-700">
                            {formatCurrency(availableAmount - conservativeAmount)}
                          </span>
                        </div>
                      </div>
                    );
                  })()}
                </div>
                
                <div>
                  <h5 className="font-medium text-gray-900 mb-3">Investment Timeline</h5>
                  <div className="space-y-3">
                    {goals.slice(0, 3).map((goal, index) => (
                      <div key={goal.id} className="p-3 border rounded-lg">
                        <div className="flex justify-between items-center">
                          <div>
                            <div className="font-medium text-gray-900">{goal.name}</div>
                            <div className="text-sm text-gray-600">
                              {calculateMonthsToGoal(goal.target_date)} months
                            </div>
                          </div>
                          <div className="text-right">
                            <div className="font-semibold text-gray-900">
                              {formatCurrency(Math.round((goal.target_amount - goal.current_amount) / calculateMonthsToGoal(goal.target_date)))}
                            </div>
                            <div className="text-sm text-gray-600">per month</div>
                          </div>
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            </div>
          )}

          {/* Key Insights and Recommendations */}
          <div className="bg-white rounded-lg border p-6">
            <h4 className="text-xl font-semibold text-gray-900 mb-4 flex items-center">
              <Info className="w-5 h-5 mr-2 text-yellow-600" />
              Key Insights & Recommendations
            </h4>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
              <div>
                <h5 className="font-medium text-gray-900 mb-3">✓ Strengths</h5>
                <ul className="space-y-2 text-sm text-gray-700">
                  <li className="flex items-start">
                    <CheckCircle className="w-4 h-4 text-green-500 mr-2 mt-0.5 flex-shrink-0" />
                    <span>
                      {incomeProfile && incomeProfile.net_monthly_income > incomeProfile.monthly_expenses 
                        ? `Good savings rate of ${Math.round(((incomeProfile.net_monthly_income - incomeProfile.monthly_expenses) / incomeProfile.net_monthly_income) * 100)}%`
                        : 'Income profile captured successfully'
                      }
                    </span>
                  </li>
                  <li className="flex items-start">
                    <CheckCircle className="w-4 h-4 text-green-500 mr-2 mt-0.5 flex-shrink-0" />
                    <span>Clear financial goals defined ({goals.length} goals)</span>
                  </li>
                  <li className="flex items-start">
                    <CheckCircle className="w-4 h-4 text-green-500 mr-2 mt-0.5 flex-shrink-0" />
                    <span>Risk profile assessed for optimal allocation</span>
                  </li>
                  {liabilities.length === 0 && (
                    <li className="flex items-start">
                      <CheckCircle className="w-4 h-4 text-green-500 mr-2 mt-0.5 flex-shrink-0" />
                      <span>No major liabilities - excellent for wealth building</span>
                    </li>
                  )}
                </ul>
              </div>
              
              <div>
                <h5 className="font-medium text-gray-900 mb-3">⚠️ Important Notes</h5>
                <ul className="space-y-2 text-sm text-gray-700">
                  <li className="flex items-start">
                    <AlertTriangle className="w-4 h-4 text-yellow-500 mr-2 mt-0.5 flex-shrink-0" />
                    <span>Review and rebalance portfolio annually</span>
                  </li>
                  <li className="flex items-start">
                    <AlertTriangle className="w-4 h-4 text-yellow-500 mr-2 mt-0.5 flex-shrink-0" />
                    <span>Maintain 6-12 months emergency fund separately</span>
                  </li>
                  <li className="flex items-start">
                    <AlertTriangle className="w-4 h-4 text-yellow-500 mr-2 mt-0.5 flex-shrink-0" />
                    <span>Consider tax-saving investments (80C, ELSS)</span>
                  </li>
                  <li className="flex items-start">
                    <AlertTriangle className="w-4 h-4 text-yellow-500 mr-2 mt-0.5 flex-shrink-0" />
                    <span>Monitor goal progress quarterly</span>
                  </li>
                </ul>
              </div>
            </div>
          </div>

          {/* Action Steps */}
          <div className="bg-gradient-to-r from-blue-50 to-purple-50 border border-blue-200 rounded-lg p-6">
            <h4 className="text-xl font-semibold text-gray-900 mb-4 flex items-center">
              <Zap className="w-5 h-5 mr-2 text-blue-600" />
              Next Steps to Get Started
            </h4>
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
              <div className="p-4 bg-white rounded-lg">
                <div className="font-medium text-gray-900 mb-2">1. Open Investment Accounts</div>
                <p className="text-sm text-gray-600">
                  Open mutual fund accounts with top AMCs or use online platforms for easy investing.
                </p>
              </div>
              <div className="p-4 bg-white rounded-lg">
                <div className="font-medium text-gray-900 mb-2">2. Set Up SIP Mandates</div>
                <p className="text-sm text-gray-600">
                  Automate your investments with systematic investment plans for discipline.
                </p>
              </div>
              <div className="p-4 bg-white rounded-lg">
                <div className="font-medium text-gray-900 mb-2">3. Monitor & Review</div>
                <p className="text-sm text-gray-600">
                  Track progress monthly and review strategy annually or on life changes.
                </p>
              </div>
            </div>
          </div>

          {/* Download Plan Button */}
          <div className="text-center">
            <button 
              onClick={() => {
                const reportData = {
                  plan_generated_at: new Date().toISOString(),
                  user_profile: { 
                    income: incomeProfile, 
                    risk_profile: riskProfile,
                    financial_goals: goals,
                    liabilities: liabilities
                  },
                  investment_plan: investmentPlan,
                  recommendations: {
                    asset_allocation: investmentPlan?.asset_allocation || riskProfile?.recommended_allocation,
                    monthly_investment: incomeProfile?.net_monthly_income && incomeProfile?.monthly_expenses ? 
                      Math.floor((incomeProfile.net_monthly_income - incomeProfile.monthly_expenses) * 0.8) : 0
                  }
                };
                
                const dataStr = "data:text/json;charset=utf-8," + encodeURIComponent(JSON.stringify(reportData, null, 2));
                const downloadAnchorNode = document.createElement('a');
                downloadAnchorNode.setAttribute("href", dataStr);
                downloadAnchorNode.setAttribute("download", `investment_plan_${new Date().toISOString().split('T')[0]}.json`);
                document.body.appendChild(downloadAnchorNode);
                downloadAnchorNode.click();
                downloadAnchorNode.remove();
              }}
              className="bg-gray-800 text-white px-8 py-3 rounded-lg font-medium hover:bg-gray-900 flex items-center mx-auto"
            >
              <Download className="w-5 h-5 mr-2" />
              Download Complete Investment Plan
            </button>
            <p className="text-sm text-gray-500 mt-2">
              Get your personalized investment strategy in JSON format for your records
            </p>
          </div>

          {/* Disclaimer */}
          <div className="bg-yellow-50 border border-yellow-200 rounded-lg p-6">
            <h5 className="font-medium text-yellow-800 mb-2 flex items-center">
              <AlertTriangle className="w-5 h-5 mr-2" />
              Important Disclaimer
            </h5>
            <p className="text-sm text-yellow-700">
              This investment plan is generated using AI algorithms and real market data for educational purposes. 
              Past performance does not guarantee future results. Please consult with qualified financial advisors 
              before making investment decisions. Consider your financial situation, risk tolerance, and investment 
              objectives carefully. Mutual fund investments are subject to market risks.
            </p>
          </div>
        </div>
      )}
    </div>
  );
};

// Main App Component
const FinancialPlanningApp = () => {
  const [activeTab, setActiveTab] = useState('income-profile');
  const [riskProfile, setRiskProfile] = useState(null);
  const [incomeProfile, setIncomeProfile] = useState(null);
  const [apiHealth, setApiHealth] = useState(null);
  const [completedSteps, setCompletedSteps] = useState({
    incomeProfile: false,
    riskProfile: false,
    investmentPlan: false
  });

  useEffect(() => {
    const checkApiHealth = async () => {
      try {
        const health = await apiService.checkHealth();
        setApiHealth(health);
      } catch (error) {
        setApiHealth({ status: 'error', message: error.message });
      }
    };
    checkApiHealth();
  }, []);

  const handleIncomeProfileComplete = (income) => {
    setIncomeProfile(income);
    setCompletedSteps(prev => ({ ...prev, incomeProfile: true }));
    setTimeout(() => setActiveTab('risk-profile'), 1000);
  };

  const handleRiskProfileComplete = (profile) => {
    setRiskProfile(profile);
    setCompletedSteps(prev => ({ ...prev, riskProfile: true }));
    setTimeout(() => setActiveTab('investment-plan'), 1000);
  };

  const tabs = [
    {
      id: 'income-profile',
      label: 'Income & Expenses',
      icon: DollarSign,
      description: 'Capture your income and expense details',
      completed: completedSteps.incomeProfile
    },
    {
      id: 'risk-profile',
      label: 'Risk Assessment',
      icon: Calculator,
      description: 'Evaluate your investment risk tolerance',
      completed: completedSteps.riskProfile,
      disabled: !completedSteps.incomeProfile
    },
    {
      id: 'investment-plan',
      label: 'Investment Planning',
      icon: Target,
      description: 'Create personalized investment strategy',
      completed: completedSteps.investmentPlan,
      disabled: !completedSteps.riskProfile
    }
  ];

  return (
    <div className="min-h-screen bg-gray-50">
      {/* API Status */}
      <div className={`w-full py-3 text-center text-sm border-b ${
        apiHealth?.status === 'healthy' || apiHealth?.status === 'ok' 
          ? 'bg-green-100 text-green-800' : 'bg-red-100 text-red-800'
      }`}>
        <div className="flex items-center justify-center space-x-2">
          {apiHealth?.status === 'healthy' || apiHealth?.status === 'ok' ? 
            <Wifi className="w-4 h-4" /> : <WifiOff className="w-4 h-4" />}
          <span>API Status: {apiHealth?.status === 'healthy' || apiHealth?.status === 'ok' ? 'Connected' : 'Disconnected'}</span>
        </div>
      </div>

      {/* Header */}
      <div className="bg-white shadow-sm border-b">
        <div className="max-w-7xl mx-auto px-4 py-6">
          <h1 className="text-3xl font-bold text-gray-900">AI-Powered Financial Planning</h1>
          <p className="mt-2 text-gray-600">Complete financial assessment and generate personalized investment strategies</p>
        </div>
      </div>

      {/* Progress Indicator */}
      <div className="max-w-7xl mx-auto px-4 py-6">
        <div className="bg-white rounded-lg shadow-sm border p-6 mb-6">
          <h2 className="text-lg font-semibold text-gray-900 mb-4">Planning Progress</h2>
          <div className="flex items-center justify-between">
            {tabs.map((tab, index) => (
              <React.Fragment key={tab.id}>
                <div className="flex flex-col items-center">
                  <div className={`w-10 h-10 rounded-full flex items-center justify-center border-2 mb-2 ${
                    tab.completed ? 'bg-green-100 border-green-500 text-green-700' 
                      : activeTab === tab.id ? 'bg-blue-100 border-blue-500 text-blue-700'
                      : tab.disabled ? 'bg-gray-100 border-gray-300 text-gray-400'
                      : 'bg-white border-gray-300 text-gray-500'
                  }`}>
                    {tab.completed ? <CheckCircle className="w-5 h-5" /> : <tab.icon className="w-5 h-5" />}
                  </div>
                  <span className={`text-sm font-medium text-center ${
                    tab.completed ? 'text-green-700' : activeTab === tab.id ? 'text-blue-700'
                      : tab.disabled ? 'text-gray-400' : 'text-gray-600'
                  }`}>
                    {tab.label}
                  </span>
                </div>
                {index < tabs.length - 1 && (
                  <div className={`flex-1 h-0.5 mx-4 ${
                    tabs[index + 1].completed ? 'bg-green-500' : 'bg-gray-300'
                  }`} />
                )}
              </React.Fragment>
            ))}
          </div>
        </div>

        {/* Summary Cards */}
        {(incomeProfile || riskProfile) && (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6 mb-6">
            {/* Income Summary */}
            {incomeProfile && (
              <div className="bg-white rounded-lg shadow-sm border p-6">
                <div className="flex items-center justify-between">
                  <div className="flex items-center">
                    <DollarSign className="w-5 h-5 text-green-600 mr-3" />
                    <div>
                      <h3 className="text-lg font-semibold text-gray-900">
                        Monthly Income: {formatCurrency(incomeProfile.net_monthly_income)}
                      </h3>
                      <p className="text-sm text-gray-600">
                        Available for Investment: {formatCurrency(Math.max(0, incomeProfile.net_monthly_income - incomeProfile.monthly_expenses))}
                      </p>
                    </div>
                  </div>
                  <div className="text-right">
                    <div className="text-lg font-bold text-green-700">
                      {Math.round(((incomeProfile.net_monthly_income - incomeProfile.monthly_expenses) / incomeProfile.net_monthly_income) * 100)}%
                    </div>
                    <div className="text-xs text-gray-500">Savings Rate</div>
                  </div>
                </div>
              </div>
            )}

            {/* Risk Profile Summary */}
            {riskProfile && (
              <div className="bg-white rounded-lg shadow-sm border p-6">
                <div className="flex items-center justify-between">
                  <div className="flex items-center">
                    <Shield className="w-5 h-5 text-blue-600 mr-3" />
                    <div>
                      <h3 className="text-lg font-semibold text-gray-900">
                        Risk Score: {riskProfile.risk_assessment.risk_score || 'N/A'}/5
                      </h3>
                      <p className="text-sm text-gray-600">
                        {riskProfile.profile_classification || riskProfile.risk_level}
                      </p>
                    </div>
                  </div>
                  {riskProfile.recommended_allocation && (
                    <div className="flex space-x-4">
                      <div className="text-center">
                        <div className="text-lg font-bold text-green-700">{riskProfile.recommended_allocation.equity}%</div>
                        <div className="text-xs text-gray-500">Equity</div>
                      </div>
                      <div className="text-center">
                        <div className="text-lg font-bold text-blue-700">{riskProfile.recommended_allocation.debt}%</div>
                        <div className="text-xs text-gray-500">Debt</div>
                      </div>
                    </div>
                  )}
                </div>
              </div>
            )}
          </div>
        )}
      </div>

      {/* Tab Navigation */}
      <div className="max-w-7xl mx-auto px-4">
        <div className="bg-white rounded-lg shadow-sm border mb-6">
          <div className="border-b border-gray-200">
            <nav className="-mb-px flex">
              {tabs.map((tab) => (
                <button
                  key={tab.id}
                  onClick={() => !tab.disabled && setActiveTab(tab.id)}
                  disabled={tab.disabled}
                  className={`flex-1 py-4 px-6 text-sm font-medium border-b-2 transition-colors ${
                    activeTab === tab.id ? 'border-blue-500 text-blue-600 bg-blue-50'
                      : tab.disabled ? 'border-transparent text-gray-400 cursor-not-allowed'
                      : 'border-transparent text-gray-500 hover:text-gray-700'
                  }`}
                >
                  <div className="flex items-center justify-center">
                    <tab.icon className="w-5 h-5 mr-2" />
                    {tab.label}
                    {tab.completed && <CheckCircle className="w-4 h-4 ml-2 text-green-500" />}
                  </div>
                </button>
              ))}
            </nav>
          </div>
          <div className="p-6">
            {activeTab === 'income-profile' && <IncomeProfileTab onComplete={handleIncomeProfileComplete} />}
            {activeTab === 'risk-profile' && <RiskProfileTab onComplete={handleRiskProfileComplete} />}
            {activeTab === 'investment-plan' && (
              <InvestmentPlanTab 
                incomeProfile={incomeProfile}
                riskProfile={riskProfile} 
                onComplete={(plan) => setCompletedSteps(prev => ({...prev, investmentPlan: true}))}
              />
            )}
          </div>
        </div>
      </div>

      {/* Footer */}
      <footer className="bg-white border-t mt-12">
        <div className="max-w-7xl mx-auto px-4 py-8 text-center">
          <h3 className="text-lg font-semibold text-gray-900 mb-2">AI-Powered Financial Planning for India</h3>
          <p className="text-gray-600 mb-4">Personalized investment strategies using real market data</p>
          <div className="flex justify-center space-x-8 text-sm text-gray-500 mb-6">
            <div className="flex items-center">
              <Shield className="w-4 h-4 mr-1" />
              SEBI Compliant
            </div>
            <div className="flex items-center">
              <TrendingUp className="w-4 h-4 mr-1" />
              Real Market Data
            </div>
            <div className="flex items-center">
              <Calculator className="w-4 h-4 mr-1" />
              AI-Powered Analysis
            </div>
            <div className="flex items-center">
              <Wifi className="w-4 h-4 mr-1" />
              Live API Integration
            </div>
          </div>
          <div className="p-4 bg-blue-50 rounded-lg">
            <p className="text-sm text-blue-800">
              <strong>Disclaimer:</strong> This tool provides educational information and general guidance using real market data. 
              Consult qualified financial advisors for investment decisions. Past performance does not guarantee future results.
            </p>
          </div>
          
          {/* API Status Footer */}
          <div className="mt-6 p-4 bg-gray-50 rounded-lg">
            <h4 className="text-sm font-semibold text-gray-900 mb-2">Connected Services</h4>
            <div className="grid grid-cols-2 md:grid-cols-4 gap-4 text-xs">
              <div className="flex items-center justify-center p-2 bg-green-50 rounded">
                <span className="w-2 h-2 bg-green-500 rounded-full mr-2"></span>
                Risk Assessment API
              </div>
              <div className="flex items-center justify-center p-2 bg-green-50 rounded">
                <span className="w-2 h-2 bg-green-500 rounded-full mr-2"></span>
                Investment Planning API
              </div>
              <div className="flex items-center justify-center p-2 bg-green-50 rounded">
                <span className="w-2 h-2 bg-green-500 rounded-full mr-2"></span>
                Mutual Funds API
              </div>
              <div className="flex items-center justify-center p-2 bg-green-50 rounded">
                <span className="w-2 h-2 bg-green-500 rounded-full mr-2"></span>
                SIP Calculator API
              </div>
            </div>
          </div>
        </div>
      </footer>
    </div>
  );
};

export default FinancialPlanningApp;