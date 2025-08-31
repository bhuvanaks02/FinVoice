import React, { useState, useEffect } from 'react';
import { useAuthStore } from '../store/authStore';
import AuthModal from './AuthModal';

interface LandingPageProps {
  onLogin?: (userData: { user: unknown; access_token: string }) => void;
  onNavigate?: (tab: string) => void;
}

const LandingPage: React.FC<LandingPageProps> = ({ onLogin, onNavigate }) => {
  const { isAuthenticated, user } = useAuthStore();
  const [authModalOpen, setAuthModalOpen] = useState(false);

  // If already authenticated, don't show landing page
  if (isAuthenticated && user) {
    return null; // App.tsx will handle showing the main interface
  }

  const handleLogin = (userData: any) => {
    setAuthModalOpen(false);
    if (onLogin) {
      onLogin(userData);
    }
  };

  const handleGetStarted = () => {
    setAuthModalOpen(true);
  };

  return (
    <div style={{
      backgroundColor: '#0F0F0F',
      color: '#FFFFFF',
      minHeight: '100vh',
      fontFamily: 'system-ui, Avenir, Helvetica, Arial, sans-serif'
    }}>
      {/* Header */}
      <header style={{
        backgroundColor: '#1A1A1A',
        padding: '20px',
        borderBottom: '1px solid #374151',
        display: 'flex',
        justifyContent: 'space-between',
        alignItems: 'center'
      }}>
        <h1 style={{ 
          color: '#8B5CF6', 
          margin: 0, 
          fontSize: '2rem', 
          fontWeight: '600' 
        }}>
          FinVoice
        </h1>
        <button
          onClick={handleGetStarted}
          style={{
            backgroundColor: '#8B5CF6',
            color: '#FFFFFF',
            border: 'none',
            padding: '12px 24px',
            borderRadius: '8px',
            fontSize: '16px',
            fontWeight: '500',
            cursor: 'pointer',
            transition: 'all 0.2s'
          }}
          onMouseOver={(e) => {
            e.currentTarget.style.backgroundColor = '#7C3AED';
          }}
          onMouseOut={(e) => {
            e.currentTarget.style.backgroundColor = '#8B5CF6';
          }}
        >
          Get Started
        </button>
      </header>

      {/* Hero Section */}
      <main style={{
        padding: '80px 20px',
        textAlign: 'center',
        maxWidth: '1200px',
        margin: '0 auto'
      }}>
        <h2 style={{
          fontSize: '3.5rem',
          fontWeight: '700',
          marginBottom: '20px',
          background: 'linear-gradient(135deg, #8B5CF6 0%, #06B6D4 100%)',
          WebkitBackgroundClip: 'text',
          WebkitTextFillColor: 'transparent',
          lineHeight: '1.2'
        }}>
          Voice-Powered Financial Management
        </h2>
        
        <p style={{
          fontSize: '1.25rem',
          color: '#9CA3AF',
          marginBottom: '40px',
          maxWidth: '600px',
          margin: '0 auto 40px auto',
          lineHeight: '1.6'
        }}>
          Split expenses, manage budgets, and track spending with natural voice commands. 
          The future of personal finance is here.
        </p>

        <div style={{
          display: 'flex',
          gap: '20px',
          justifyContent: 'center',
          flexWrap: 'wrap',
          marginBottom: '60px'
        }}>
          <button
            onClick={handleGetStarted}
            style={{
              backgroundColor: '#8B5CF6',
              color: '#FFFFFF',
              border: 'none',
              padding: '16px 32px',
              borderRadius: '12px',
              fontSize: '18px',
              fontWeight: '600',
              cursor: 'pointer',
              transition: 'all 0.3s',
              boxShadow: '0 4px 20px rgba(139, 92, 246, 0.3)'
            }}
          >
            Start Free Trial
          </button>
        </div>

        {/* Features Grid */}
        <div style={{
          display: 'grid',
          gridTemplateColumns: 'repeat(auto-fit, minmax(300px, 1fr))',
          gap: '30px',
          marginTop: '80px'
        }}>
          <div style={{
            backgroundColor: '#1A1A1A',
            padding: '30px',
            borderRadius: '12px',
            border: '1px solid #374151'
          }}>
            <h3 style={{ color: '#8B5CF6', marginBottom: '15px' }}>🎤 Voice Commands</h3>
            <p style={{ color: '#9CA3AF', lineHeight: '1.6' }}>
              "Split dinner $120 with Sarah and Mike" - Natural language expense splitting
            </p>
          </div>

          <div style={{
            backgroundColor: '#1A1A1A',
            padding: '30px',
            borderRadius: '12px',
            border: '1px solid #374151'
          }}>
            <h3 style={{ color: '#06B6D4', marginBottom: '15px' }}>💰 Smart Budgets</h3>
            <p style={{ color: '#9CA3AF', lineHeight: '1.6' }}>
              AI-powered budget recommendations based on your spending patterns
            </p>
          </div>

          <div style={{
            backgroundColor: '#1A1A1A',
            padding: '30px',
            borderRadius: '12px',
            border: '1px solid #374151'
          }}>
            <h3 style={{ color: '#10B981', marginBottom: '15px' }}>🔄 Auto-Split</h3>
            <p style={{ color: '#9CA3AF', lineHeight: '1.6' }}>
              Automatically split bills with friends and family
            </p>
          </div>
        </div>
      </main>

      {/* Authentication Modal */}
      <AuthModal
        isOpen={authModalOpen}
        onClose={() => setAuthModalOpen(false)}
        onLogin={handleLogin}
      />
    </div>
  );
};

export default LandingPage;