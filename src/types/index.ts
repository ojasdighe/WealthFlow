// Core Types
export interface User {
  id: string;
  email: string;
  name: string;
  role: 'advisor' | 'admin' | 'analyst';
  avatar?: string;
  createdAt: string;
}

export interface Client {
  id: string;
  name: string;
  email: string;
  phone: string;
  riskProfile: 'conservative' | 'moderate' | 'aggressive';
  kycStatus: 'pending' | 'approved' | 'rejected';
  totalPortfolioValue: number;
  goals: InvestmentGoal[];
  createdAt: string;
  advisorId: string;
}

export interface Portfolio {
  id: string;
  clientId: string;
  name: string;
  totalValue: number;
  holdings: Holding[];
  performanceMetrics: PerformanceMetrics;
  lastRebalanced: string;
}

export interface Holding {
  id: string;
  fundCode: string;
  fundName: string;
  units: number;
  currentNav: number;
  investedAmount: number;
  currentValue: number;
  returns: number;
  returnsPercentage: number;
  allocationPercentage: number;
}

export interface MutualFund {
  id: string;
  code: string;
  name: string;
  category: string;
  subcategory: string;
  amcName: string;
  nav: number;
  aum: number;
  expenseRatio: number;
  returns1Y: number;
  returns3Y: number;
  returns5Y: number;
  riskRating: number;
  exitLoad: string;
  minimumInvestment: number;
  navHistory: NavPoint[];
  holdings: FundHolding[];
}

export interface NavPoint {
  date: string;
  nav: number;
}

export interface FundHolding {
  companyName: string;
  percentage: number;
  sector: string;
}

export interface PerformanceMetrics {
  totalReturns: number;
  totalReturnsPercentage: number;
  xirr: number;
  alpha: number;
  beta: number;
  sharpeRatio: number;
  maxDrawdown: number;
}

export interface InvestmentGoal {
  id: string;
  name: string;
  targetAmount: number;
  currentAmount: number;
  targetDate: string;
  goalType: 'retirement' | 'education' | 'house' | 'travel' | 'other';
  sipAmount?: number;
  allocatedFunds: string[];
}

export interface Alert {
  id: string;
  type: 'portfolio' | 'fund' | 'market' | 'goal';
  severity: 'low' | 'medium' | 'high' | 'critical';
  title: string;
  message: string;
  clientId?: string;
  fundCode?: string;
  isRead: boolean;
  createdAt: string;
}

export interface AIInsight {
  id: string;
  type: 'prediction' | 'recommendation' | 'analysis' | 'alert';
  title: string;
  content: string;
  confidence: number;
  metadata: Record<string, any>;
  generatedAt: string;
}

export interface DashboardWidget {
  id: string;
  type: 'portfolio-summary' | 'performance-chart' | 'top-funds' | 'alerts' | 'goals' | 'ai-insights';
  title: string;
  size: 'small' | 'medium' | 'large';
  position: { x: number; y: number; w: number; h: number };
  config: Record<string, any>;
}

export interface Report {
  id: string;
  name: string;
  type: 'portfolio' | 'performance' | 'tax' | 'soa';
  clientId: string;
  generatedAt: string;
  url: string;
  parameters: Record<string, any>;
}