import api from '../utils/api';
import { Portfolio, Holding, PerformanceMetrics } from '../types';

class PortfolioService {
  async getPortfolios(clientId?: string): Promise<Portfolio[]> {
    const response = await api.get('/portfolios', {
      params: { clientId }
    });
    return response.data;
  }

  async getPortfolioById(portfolioId: string): Promise<Portfolio> {
    const response = await api.get(`/portfolios/${portfolioId}`);
    return response.data;
  }

  async createPortfolio(portfolioData: Partial<Portfolio>): Promise<Portfolio> {
    const response = await api.post('/portfolios', portfolioData);
    return response.data;
  }

  async updatePortfolio(portfolioId: string, portfolioData: Partial<Portfolio>): Promise<Portfolio> {
    const response = await api.put(`/portfolios/${portfolioId}`, portfolioData);
    return response.data;
  }

  async deletePortfolio(portfolioId: string): Promise<void> {
    await api.delete(`/portfolios/${portfolioId}`);
  }

  async addHolding(portfolioId: string, holding: Omit<Holding, 'id'>): Promise<Holding> {
    const response = await api.post(`/portfolios/${portfolioId}/holdings`, holding);
    return response.data;
  }

  async updateHolding(portfolioId: string, holdingId: string, holding: Partial<Holding>): Promise<Holding> {
    const response = await api.put(`/portfolios/${portfolioId}/holdings/${holdingId}`, holding);
    return response.data;
  }

  async removeHolding(portfolioId: string, holdingId: string): Promise<void> {
    await api.delete(`/portfolios/${portfolioId}/holdings/${holdingId}`);
  }

  async getPerformanceMetrics(portfolioId: string): Promise<PerformanceMetrics> {
    const response = await api.get(`/portfolios/${portfolioId}/performance`);
    return response.data;
  }

  async getPortfolioRecommendations(portfolioId: string): Promise<any[]> {
    const response = await api.get(`/portfolios/${portfolioId}/recommendations`);
    return response.data;
  }

  async rebalancePortfolio(portfolioId: string, rebalanceStrategy: any): Promise<any> {
    const response = await api.post(`/portfolios/${portfolioId}/rebalance`, rebalanceStrategy);
    return response.data;
  }
}

export default new PortfolioService();