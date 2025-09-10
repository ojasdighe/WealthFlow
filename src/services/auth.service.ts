import api from '../utils/api';
import { User } from '../types';

export interface LoginCredentials {
  email: string;
  password: string;
}

export interface RegisterData {
  name: string;
  email: string;
  password: string;
  role: 'advisor' | 'admin' | 'analyst';
}

class AuthService {
  async login(credentials: LoginCredentials): Promise<{ user: User; token: string }> {
    const response = await api.post('/auth/login', credentials);
    const { user, token } = response.data;
    localStorage.setItem('auth_token', token);
    return { user, token };
  }

  async register(data: RegisterData): Promise<{ user: User; token: string }> {
    const response = await api.post('/auth/register', data);
    const { user, token } = response.data;
    localStorage.setItem('auth_token', token);
    return { user, token };
  }

  async logout(): Promise<void> {
    localStorage.removeItem('auth_token');
    await api.post('/auth/logout');
  }

  async getCurrentUser(): Promise<User> {
    const response = await api.get('/auth/me');
    return response.data;
  }

  async refreshToken(): Promise<string> {
    const response = await api.post('/auth/refresh');
    const { token } = response.data;
    localStorage.setItem('auth_token', token);
    return token;
  }

  isAuthenticated(): boolean {
    return !!localStorage.getItem('auth_token');
  }
}

export default new AuthService();