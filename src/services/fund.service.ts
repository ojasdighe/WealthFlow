import api from '../utils/api';
import { MutualFund, NavPoint } from '../types';

export interface FundSearchParams {
  query?: string;
  category?: string;
  amcName?: string;
  minReturns1Y?: number;
  maxExpenseRatio?: number;
  minAum?: number;
  sortBy?: 'returns1Y' | 'returns3Y' | 'returns5Y' | 'aum' | 'expenseRatio';
  sortOrder?: 'asc' | 'desc';
  page?: number;
  limit?: number;
}

class FundService {
  async searchFunds(params: FundSearchParams): Promise<{ funds: MutualFund[]; total: number }> {
    const response = await api.get('/funds/search', { params });
    return response.data;
  }

  async getFundById(fundId: string): Promise<MutualFund> {
    const response = await api.get(`/funds/${fundId}`);
    return response.data;
  }

  async getFundByCode(code: string): Promise<MutualFund> {
    const response = await api.get(`/funds/code/${code}`);
    return response.data;
  }

  async getFundNavHistory(fundCode: string, days: number = 365): Promise<NavPoint[]> {
    const response = await api.get(`/funds/${fundCode}/nav-history`, {
      params: { days }
    });
    return response.data;
  }

  async getPeerComparison(fundCode: string): Promise<any> {
    const response = await api.get(`/funds/${fundCode}/peer-comparison`);
    return response.data;
  }

  async getFundAnalysis(fundCode: string): Promise<any> {
    const response = await api.get(`/funds/${fundCode}/analysis`);
    return response.data;
  }

  async predictNavs(fundCode: string, days: number = 30): Promise<any> {
    const response = await api.post(`/funds/${fundCode}/predict`, { days });
    return response.data;
  }

  async getSimilarFunds(fundCode: string, limit: number = 10): Promise<MutualFund[]> {
    const response = await api.get(`/funds/${fundCode}/similar`, {
      params: { limit }
    });
    return response.data;
  }

  async getFundCategories(): Promise<string[]> {
    const response = await api.get('/funds/categories');
    return response.data;
  }

  async getAMCs(): Promise<string[]> {
    const response = await api.get('/funds/amcs');
    return response.data;
  }

  async getFundSentiment(fundCode: string): Promise<any> {
    const response = await api.get(`/funds/${fundCode}/sentiment`);
    return response.data;
  }

  async generateFundReport(fundCode: string, reportType: string): Promise<string> {
    const response = await api.post(`/funds/${fundCode}/report`, { reportType });
    return response.data.url;
  }
}

export default new FundService();