import apiClient from './apiClient';

class AuthService {
  getToken(): string | null {
    return localStorage.getItem('access_token');
  }
}

export const authService = new AuthService();