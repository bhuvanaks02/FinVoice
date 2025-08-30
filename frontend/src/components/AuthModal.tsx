import React, { useState } from 'react';
import { useAuthStore } from '../store/authStore';

interface AuthModalProps {
  isOpen: boolean;
  onClose: () => void;
  onLogin: (userData: any) => void;
}

const AuthModal: React.FC<AuthModalProps> = ({ isOpen, onClose, onLogin }) => {
  const { login, register, isLoading, error: authError, clearError } = useAuthStore();
  const [isLoginMode, setIsLoginMode] = useState(true);
  const [formData, setFormData] = useState({
    username: '',
    email: '',
    password: '',
    full_name: ''
  });
  const [localError, setLocalError] = useState('');

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLocalError('');
    clearError();

    try {
      if (isLoginMode) {
        await login(formData.email, formData.password);
        // If successful, call the onLogin callback
        onLogin({ success: true });
      } else {
        await register(formData);
        // Registration successful, switch to login mode
        setIsLoginMode(true);
        setLocalError('Registration successful! Please login with your credentials.');
      }
    } catch (err: any) {
      setLocalError(err.message || 'Authentication failed');
    }
  };

  const handleInputChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    setFormData({
      ...formData,
      [e.target.name]: e.target.value
    });
  };

  if (!isOpen) return null;

  return (
    <div style={{
      position: 'fixed',
      top: 0,
      left: 0,
      right: 0,
      bottom: 0,
      backgroundColor: 'rgba(0, 0, 0, 0.8)',
      display: 'flex',
      justifyContent: 'center',
      alignItems: 'center',
      zIndex: 1000
    }}>
      <div style={{
        backgroundColor: '#1A1A1A',
        padding: '30px',
        borderRadius: '12px',
        width: '400px',
        maxWidth: '90vw',
        border: '1px solid #374151'
      }}>
        {/* Header */}
        <div style={{
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          marginBottom: '20px'
        }}>
          <h2 style={{ color: '#8B5CF6', margin: 0, fontSize: '1.8rem' }}>
            {isLoginMode ? 'Login' : 'Register'}
          </h2>
          <button
            onClick={onClose}
            style={{
              backgroundColor: 'transparent',
              border: 'none',
              color: '#FFFFFF',
              fontSize: '24px',
              cursor: 'pointer',
              fontWeight: 'bold'
            }}
          >
            ×
          </button>
        </div>

        {/* Toggle Mode */}
        <div style={{
          display: 'flex',
          marginBottom: '20px',
          backgroundColor: '#0F0F0F',
          borderRadius: '6px',
          padding: '4px'
        }}>
          <button
            onClick={() => setIsLoginMode(true)}
            style={{
              flex: 1,
              padding: '10px',
              backgroundColor: isLoginMode ? '#8B5CF6' : 'transparent',
              color: '#FFFFFF',
              border: 'none',
              borderRadius: '4px',
              cursor: 'pointer',
              fontSize: '16px',
              fontWeight: '500'
            }}
          >
            Login
          </button>
          <button
            onClick={() => setIsLoginMode(false)}
            style={{
              flex: 1,
              padding: '10px',
              backgroundColor: !isLoginMode ? '#8B5CF6' : 'transparent',
              color: '#FFFFFF',
              border: 'none',
              borderRadius: '4px',
              cursor: 'pointer',
              fontSize: '16px',
              fontWeight: '500'
            }}
          >
            Register
          </button>
        </div>

        {/* Form */}
        <form onSubmit={handleSubmit}>
          {!isLoginMode && (
            <>
              <input
                type="text"
                name="username"
                placeholder="Username"
                value={formData.username}
                onChange={handleInputChange}
                required
                style={{
                  width: '100%',
                  padding: '14px',
                  marginBottom: '15px',
                  backgroundColor: '#0F0F0F',
                  border: '1px solid #374151',
                  borderRadius: '6px',
                  color: '#FFFFFF',
                  fontSize: '16px'
                }}
              />
              <input
                type="text"
                name="full_name"
                placeholder="Full Name (optional)"
                value={formData.full_name}
                onChange={handleInputChange}
                style={{
                  width: '100%',
                  padding: '14px',
                  marginBottom: '15px',
                  backgroundColor: '#0F0F0F',
                  border: '1px solid #374151',
                  borderRadius: '6px',
                  color: '#FFFFFF',
                  fontSize: '16px'
                }}
              />
            </>
          )}

          <input
            type="email"
            name="email"
            placeholder="Email"
            value={formData.email}
            onChange={handleInputChange}
            required
            style={{
              width: '100%',
              padding: '14px',
              marginBottom: '15px',
              backgroundColor: '#0F0F0F',
              border: '1px solid #374151',
              borderRadius: '6px',
              color: '#FFFFFF',
              fontSize: '16px'
            }}
          />

          <input
            type="password"
            name="password"
            placeholder="Password"
            value={formData.password}
            onChange={handleInputChange}
            required
            style={{
              width: '100%',
              padding: '14px',
              marginBottom: '20px',
              backgroundColor: '#0F0F0F',
              border: '1px solid #374151',
              borderRadius: '6px',
              color: '#FFFFFF',
              fontSize: '16px'
            }}
          />

          {(localError || authError) && (
            <div style={{
              backgroundColor: '#EF4444',
              color: '#FFFFFF',
              padding: '12px',
              borderRadius: '6px',
              marginBottom: '15px',
              fontSize: '16px'
            }}>
              {localError || authError}
            </div>
          )}

          <button
            type="submit"
            disabled={isLoading}
            style={{
              width: '100%',
              padding: '14px',
              backgroundColor: isLoading ? '#6B7280' : '#8B5CF6',
              color: '#FFFFFF',
              border: 'none',
              borderRadius: '6px',
              fontSize: '16px',
              cursor: isLoading ? 'not-allowed' : 'pointer'
            }}
          >
            {isLoading ? 'Please wait...' : (isLoginMode ? 'Login' : 'Register')}
          </button>
        </form>

        <p style={{
          textAlign: 'center',
          marginTop: '20px',
          color: '#aaa',
          fontSize: '12px'
        }}>
          {isLoginMode ? "Don't have an account? " : "Already have an account? "}
          <button
            onClick={() => setIsLoginMode(!isLoginMode)}
            style={{
              backgroundColor: 'transparent',
              border: 'none',
              color: '#00d4aa',
              cursor: 'pointer',
              textDecoration: 'underline'
            }}
          >
            {isLoginMode ? 'Register here' : 'Login here'}
          </button>
        </p>
      </div>
    </div>
  );
};

export default AuthModal;