import { create } from 'zustand'
import { persist, createJSONStorage } from 'zustand/middleware'
import axios from 'axios'

export interface User {
  id: string
  email: string
  username: string
  fullName?: string
  walletAddress?: string
  role: 'user' | 'admin'
  trustLevel: number
  isVerified: boolean
  profilePicture?: string
  createdAt: string
}

export interface AuthTokens {
  accessToken: string
  refreshToken: string
  expiresAt: number
}

interface AuthState {
  user: User | null
  tokens: AuthTokens | null
  isAuthenticated: boolean
  isLoading: boolean
  error: string | null
}

interface AuthActions {
  login: (email: string, password: string, twoFactorToken?: string) => Promise<void>
  loginWithWallet: (walletAddress: string, signature: string) => Promise<void>
  register: (userData: {
    email: string
    username: string
    password: string
    fullName?: string
    walletAddress?: string
  }) => Promise<void>
  logout: () => void
  refreshToken: () => Promise<void>
  linkWallet: (walletAddress: string, signature: string) => Promise<void>
  updateProfile: (updates: Partial<User>) => Promise<void>
  clearError: () => void
  checkAuthStatus: () => Promise<void>
}

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:5000'

// Configure axios defaults
axios.defaults.baseURL = API_BASE_URL
axios.defaults.timeout = 10000

// Add request interceptor to add auth token
axios.interceptors.request.use(
  (config) => {
    const tokens = JSON.parse(localStorage.getItem('finvoice-auth-storage') || '{}').state?.tokens
    if (tokens?.accessToken) {
      config.headers.Authorization = `Bearer ${tokens.accessToken}`
    }
    return config
  },
  (error) => Promise.reject(error)
)

// Add response interceptor to handle token refresh
axios.interceptors.response.use(
  (response) => response,
  async (error) => {
    const originalRequest = error.config
    if (error.response?.status === 401 && !originalRequest._retry) {
      originalRequest._retry = true
      // Try to refresh token
      const authStore = useAuthStore.getState()
      try {
        await authStore.refreshToken()
        return axios(originalRequest)
      } catch (refreshError) {
        authStore.logout()
        return Promise.reject(refreshError)
      }
    }
    return Promise.reject(error)
  }
)

// Configure axios interceptors
const setupAxiosInterceptors = (getState: () => AuthState & AuthActions) => {
  axios.interceptors.request.use((config) => {
    const { tokens } = getState()
    if (tokens?.accessToken) {
      config.headers.Authorization = `Bearer ${tokens.accessToken}`
    }
    return config
  })

  axios.interceptors.response.use(
    (response) => response,
    async (error) => {
      const { tokens, refreshToken: refreshAuthToken, logout } = getState()

      if (error.response?.status === 401 && tokens?.refreshToken) {
        try {
          await refreshAuthToken()
          // Retry the original request
          return axios.request(error.config)
        } catch (refreshError) {
          logout()
          return Promise.reject(refreshError)
        }
      }

      return Promise.reject(error)
    }
  )
}

export const useAuthStore = create<AuthState & AuthActions>()(
  persist(
    (set, get) => {
      // Setup axios interceptors after store creation
      setTimeout(() => setupAxiosInterceptors(get), 0)

      return {
        // State
        user: null,
        tokens: null,
        isAuthenticated: false,
        isLoading: false,
        error: null,

        // Actions
        login: async (email: string, password: string, twoFactorToken?: string) => {
          set({ isLoading: true, error: null })

          try {
            const response = await axios.post(`${API_BASE_URL}/api/auth/login`, {
              email: email,
              password,
              two_factor_token: twoFactorToken,
            })

            // Handle both direct tokens and nested tokens structure
            let access_token, refresh_token, user;

            if (response.data.tokens) {
              // Backend returns tokens nested
              access_token = response.data.tokens.access_token;
              refresh_token = response.data.tokens.refresh_token;
              user = response.data.user;
            } else {
              // Backend returns tokens directly
              access_token = response.data.access_token;
              refresh_token = response.data.refresh_token;
              user = response.data.user;
            }

            // Map backend user structure to our User interface
            const mappedUser: User = {
              id: user.id,
              email: user.email,
              username: user.username,
              fullName: user.firstName && user.lastName ? `${user.firstName} ${user.lastName}` : user.fullName,
              walletAddress: user.walletAddress,
              role: user.role || 'user',
              trustLevel: user.trustLevel || 100,
              isVerified: user.isVerified || true,
              profilePicture: user.profilePicture,
              createdAt: user.createdAt || new Date().toISOString()
            };

            const tokens: AuthTokens = {
              accessToken: access_token,
              refreshToken: refresh_token,
              expiresAt: Date.now() + (3600 * 1000), // Default 1 hour expiry
            }

            // Store token in localStorage for component compatibility
            localStorage.setItem('access_token', access_token);
            
            set({
              user: mappedUser,
              tokens,
              isAuthenticated: true,
              isLoading: false,
              error: null,
            })
          } catch (error: any) {
            const errorMessage = error.response?.data?.error || 'Login failed'
            set({
              isLoading: false,
              error: errorMessage,
              isAuthenticated: false,
            })
            throw new Error(errorMessage)
          }
        },

        loginWithWallet: async (walletAddress: string, signature: string) => {
          set({ isLoading: true, error: null })

          try {
            const response = await axios.post(`${API_BASE_URL}/api/auth/wallet-login`, {
              wallet_address: walletAddress,
              signature,
            })

            const { user, access_token, refresh_token, expires_in } = response.data

            const tokens: AuthTokens = {
              accessToken: access_token,
              refreshToken: refresh_token,
              expiresAt: Date.now() + (expires_in * 1000),
            }

            // Store token in localStorage for component compatibility
            localStorage.setItem('access_token', access_token);

            set({
              user,
              tokens,
              isAuthenticated: true,
              isLoading: false,
              error: null,
            })
          } catch (error: any) {
            const errorMessage = error.response?.data?.error || 'Wallet login failed'
            set({
              isLoading: false,
              error: errorMessage,
              isAuthenticated: false,
            })
            throw new Error(errorMessage)
          }
        },

        register: async (userData) => {
          set({ isLoading: true, error: null })

          try {
            const response = await axios.post(`${API_BASE_URL}/api/auth/register`, userData)

            // For registration, we might need to login after successful registration
            // For now, just return success and let the user login
            set({
              isLoading: false,
              error: null,
            })

            // Return success message
            return { success: true, message: 'Registration successful. Please login.' }
          } catch (error: any) {
            const errorMessage = error.response?.data?.error || 'Registration failed'
            set({
              isLoading: false,
              error: errorMessage,
              isAuthenticated: false,
            })
            throw new Error(errorMessage)
          }
        },

        logout: () => {
          // Clear localStorage token for component compatibility
          localStorage.removeItem('access_token');
          
          set({
            user: null,
            tokens: null,
            isAuthenticated: false,
            isLoading: false,
            error: null,
          })
        },

        refreshToken: async () => {
          const { tokens } = get()

          if (!tokens?.refreshToken) {
            throw new Error('No refresh token available')
          }

          try {
            const response = await axios.post(`${API_BASE_URL}/api/auth/refresh`, {
              refresh_token: tokens.refreshToken,
            })

            const { access_token, refresh_token, expires_in } = response.data

            const newTokens: AuthTokens = {
              accessToken: access_token,
              refreshToken: refresh_token,
              expiresAt: Date.now() + (expires_in * 1000),
            }

            set({ tokens: newTokens })
          } catch (error) {
            set({
              user: null,
              tokens: null,
              isAuthenticated: false,
              error: 'Session expired. Please login again.',
            })
            throw error
          }
        },

        linkWallet: async (walletAddress: string, signature: string) => {
          set({ isLoading: true, error: null })

          try {
            const response = await axios.post(`${API_BASE_URL}/api/auth/link-wallet`, {
              wallet_address: walletAddress,
              signature,
            })

            const { user } = response.data
            set({
              user,
              isLoading: false,
              error: null,
            })
          } catch (error: any) {
            const errorMessage = error.response?.data?.error || 'Failed to link wallet'
            set({
              isLoading: false,
              error: errorMessage,
            })
            throw new Error(errorMessage)
          }
        },

        updateProfile: async (updates: Partial<User>) => {
          set({ isLoading: true, error: null })

          try {
            const response = await axios.put(`${API_BASE_URL}/api/auth/profile`, updates)
            const { user } = response.data

            set({
              user,
              isLoading: false,
              error: null,
            })
          } catch (error: any) {
            const errorMessage = error.response?.data?.error || 'Failed to update profile'
            set({
              isLoading: false,
              error: errorMessage,
            })
            throw new Error(errorMessage)
          }
        },

        clearError: () => {
          set({ error: null })
        },

        checkAuthStatus: async () => {
          const { tokens } = get()

          if (!tokens?.accessToken) {
            return
          }

          // Check if token is expired
          if (Date.now() >= tokens.expiresAt) {
            try {
              await get().refreshToken()
            } catch {
              get().logout()
              return
            }
          }

          // Verify token with backend
          try {
            const response = await axios.get(`${API_BASE_URL}/api/auth/me`)
            const { user } = response.data

            set({
              user,
              isAuthenticated: true,
            })
          } catch {
            get().logout()
          }
        },
      }
    },
    {
      name: 'finvoice-auth',
      storage: createJSONStorage(() => localStorage),
      partialize: (state) => ({
        user: state.user,
        tokens: state.tokens,
        isAuthenticated: state.isAuthenticated,
      }),
    }
  )
)