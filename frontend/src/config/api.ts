// API Configuration
export const API_BASE_URL = 'http://localhost:5000';

export const API_ENDPOINTS = {
  // Auth
  LOGIN: `${API_BASE_URL}/api/auth/login`,
  REGISTER: `${API_BASE_URL}/api/auth/register`,
  
  // Conversation
  CONVERSATION_TEXT: `${API_BASE_URL}/api/conversation/text`,
  CONVERSATION_VOICE: `${API_BASE_URL}/api/conversation/voice`,
  
  // Friends
  FRIENDS: `${API_BASE_URL}/api/friends`,
  FRIENDS_SEARCH: `${API_BASE_URL}/api/friends/search`,
  FRIENDS_REQUEST: `${API_BASE_URL}/api/friends/request`,
  
  // Groups
  GROUPS: `${API_BASE_URL}/api/groups`,
  GROUPS_CREATE: `${API_BASE_URL}/api/groups/create`,
  
  // Budget & Analytics
  BUDGET_OVERVIEW: `${API_BASE_URL}/api/budget/overview`,
  ANALYTICS_SPENDING: `${API_BASE_URL}/api/analytics/spending`,
  USER_BUDGET: `${API_BASE_URL}/api/user/budget`,
  
  // Dashboard
  DASHBOARD_UNIFIED: `${API_BASE_URL}/api/dashboard/unified`,
  
  // Orders
  ORDERS_TRACK: `${API_BASE_URL}/api/orders`,
  
  // Health
  HEALTH: `${API_BASE_URL}/api/health`
};

// Helper function for API calls with auth
export const apiCall = async (endpoint: string, options: RequestInit = {}) => {
  const token = localStorage.getItem('access_token');
  
  const defaultOptions: RequestInit = {
    headers: {
      'Content-Type': 'application/json',
      ...(token ? { 'Authorization': `Bearer ${token}` } : {}),
      ...options.headers,
    },
    ...options,
  };

  const response = await fetch(endpoint, defaultOptions);
  
  if (!response.ok) {
    const errorData = await response.json().catch(() => ({ error: 'Unknown error' }));
    throw new Error(errorData.error || `HTTP ${response.status}`);
  }
  
  return response.json();
};