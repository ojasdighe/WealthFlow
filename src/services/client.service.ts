import api from '../utils/api';
import { Client, InvestmentGoal } from '../types';

class ClientService {
  async getClients(): Promise<Client[]> {
    const response = await api.get('/clients');
    return response.data;
  }

  async getClientById(clientId: string): Promise<Client> {
    const response = await api.get(`/clients/${clientId}`);
    return response.data;
  }

  async createClient(clientData: Omit<Client, 'id' | 'createdAt' | 'advisorId'>): Promise<Client> {
    const response = await api.post('/clients', clientData);
    return response.data;
  }

  async updateClient(clientId: string, clientData: Partial<Client>): Promise<Client> {
    const response = await api.put(`/clients/${clientId}`, clientData);
    return response.data;
  }

  async deleteClient(clientId: string): Promise<void> {
    await api.delete(`/clients/${clientId}`);
  }

  async updateRiskProfile(clientId: string, riskProfile: string, assessment: any): Promise<Client> {
    const response = await api.put(`/clients/${clientId}/risk-profile`, {
      riskProfile,
      assessment
    });
    return response.data;
  }

  async updateKycStatus(clientId: string, status: string, documents?: any[]): Promise<Client> {
    const response = await api.put(`/clients/${clientId}/kyc`, {
      status,
      documents
    });
    return response.data;
  }

  async addGoal(clientId: string, goal: Omit<InvestmentGoal, 'id'>): Promise<InvestmentGoal> {
    const response = await api.post(`/clients/${clientId}/goals`, goal);
    return response.data;
  }

  async updateGoal(clientId: string, goalId: string, goal: Partial<InvestmentGoal>): Promise<InvestmentGoal> {
    const response = await api.put(`/clients/${clientId}/goals/${goalId}`, goal);
    return response.data;
  }

  async deleteGoal(clientId: string, goalId: string): Promise<void> {
    await api.delete(`/clients/${clientId}/goals/${goalId}`);
  }

  async getGoalProjections(clientId: string, goalId: string): Promise<any> {
    const response = await api.get(`/clients/${clientId}/goals/${goalId}/projections`);
    return response.data;
  }

  async generateClientReport(clientId: string, reportType: string, parameters: any): Promise<string> {
    const response = await api.post(`/clients/${clientId}/report`, {
      reportType,
      parameters
    });
    return response.data.url;
  }
}

export default new ClientService();