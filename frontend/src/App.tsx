import React, { useState, useEffect } from 'react';
import { BrowserRouter as Router, Routes, Route, Navigate } from 'react-router-dom';
import { useAuthStore } from './store/authStore';
import { walletService } from './services/walletService';
import { airdropService } from './services/airdropService';
import type { WalletConnection, SETCBalance } from './types/wallet';
import type { AirdropResult } from './types/airdrop';

// Phase 1 Components - Simple and functional
import LandingPage from './components/LandingPage';
import AuthModal from './components/AuthModal';
import ChatInterface from './components/ChatInterface';
import OrdersTab from './components/OrdersTab';
import GroupsTab from './components/GroupsTab';
import BudgetTab from './components/BudgetTab';
import FriendsTab from './components/FriendsTab';
import AnalyticsTab from './components/AnalyticsTab';
import RequestsTab from './components/RequestsTab';
import NotificationBanner from './components/common/NotificationBanner';

function App() {
  const { user, isAuthenticated, logout } = useAuthStore();
  const [currentTab, setCurrentTab] = useState('chat');
  const [isAuthOpen, setIsAuthOpen] = useState(false);
  const [loading, setLoading] = useState(true);
  
  // Wallet and SETC state
  const [walletConnection, setWalletConnection] = useState<WalletConnection | null>(null);
  const [setcBalance, setSETCBalance] = useState<SETCBalance>({ balance: 0, formattedBalance: '0.00' });
  const [isWalletLoading, setIsWalletLoading] = useState(false);
  
  // Notification state
  const [notification, setNotification] = useState<{
    message: string;
    type: 'success' | 'error' | 'info' | 'warning';
    isVisible: boolean;
  }>({ message: '', type: 'info', isVisible: false });

  useEffect(() => {
    // Check auth status on mount
    const checkAuth = async () => {
      try {
        await useAuthStore.getState().checkAuthStatus();
      } catch (error) {
        console.error('Auth check failed:', error);
      } finally {
        setLoading(false);
      }
    };

    checkAuth();
  }, []);

  // Initialize wallet and handle airdrop on authentication
  useEffect(() => {
    const initializeWalletAndAirdrop = async () => {
      try {
        await walletService.initializeFromStorage();
        const connection = walletService.getConnection();
        if (connection) {
          setWalletConnection(connection);
          await updateSETCBalance();
          
          // Check if user is eligible for airdrop and request if eligible
          const isEligible = await airdropService.checkAirdropEligibility(connection.address);
          if (isEligible) {
            console.log('User eligible for airdrop, requesting...');
            await requestAirdrop(connection.address);
          }
        }
      } catch (error) {
        console.error('Wallet initialization failed:', error);
      }
    };

    if (isAuthenticated) {
      initializeWalletAndAirdrop();
    }
  }, [isAuthenticated]);

  // Update SETC balance
  const updateSETCBalance = async () => {
    try {
      const balance = await walletService.getSETCBalance();
      setSETCBalance(balance);
    } catch (error) {
      console.error('Failed to get SETC balance:', error);
    }
  };

  // Connect wallet
  const handleConnectWallet = async () => {
    setIsWalletLoading(true);
    try {
      const connection = await walletService.connectWallet();
      setWalletConnection(connection);
      
      // Request airdrop for new users
      if (connection.address) {
        await requestAirdrop(connection.address);
      }
      
      await updateSETCBalance();
    } catch (error) {
      console.error('Wallet connection failed:', error);
      showNotification(`Wallet connection failed: ${error.message}`, 'error');
    } finally {
      setIsWalletLoading(false);
    }
  };

  // Disconnect wallet
  const handleDisconnectWallet = () => {
    walletService.disconnectWallet();
    setWalletConnection(null);
    setSETCBalance({ balance: 0, formattedBalance: '0.00' });
  };

  // Show notification
  const showNotification = (message: string, type: 'success' | 'error' | 'info' | 'warning') => {
    setNotification({ message, type, isVisible: true });
  };

  // Request SETC airdrop for new users
  const requestAirdrop = async (walletAddress: string): Promise<AirdropResult> => {
    try {
      const result = await airdropService.requestAirdrop(walletAddress);
      console.log('Airdrop result:', result);
      
      if (result.success) {
        showNotification(
          `Welcome bonus: ${result.amount || 100} SETC tokens received!`, 
          'success'
        );
        // Refresh SETC balance after successful airdrop
        setTimeout(() => updateSETCBalance(), 2000);
      } else {
        // Only show warning for first-time failures, not for "already received" cases
        if (!result.message.includes('already received')) {
          showNotification(`Airdrop failed: ${result.message}`, 'warning');
        }
        console.warn(`Airdrop failed: ${result.message}`);
      }
      
      return result;
    } catch (error) {
      console.error('Airdrop request failed:', error);
      showNotification('Failed to process welcome bonus', 'error');
      return {
        success: false,
        message: error instanceof Error ? error.message : 'Unknown airdrop error'
      };
    }
  };

  const handleLogin = (userData: any) => {
    // The auth store will handle the login
    setIsAuthOpen(false);
  };

  const handleLogout = () => {
    logout();
    setCurrentTab('chat');
  };

  if (loading) {
    return (
      <div className="loading-screen">
        <div className="loading-content">
          <div className="loading-logo">
            <div className="logo-gradient">FinVoice</div>
            <div className="logo-subtitle">Premium Financial Intelligence</div>
          </div>
          <div className="loading-spinner">
            <div className="spinner-ring"></div>
            <div className="spinner-ring"></div>
            <div className="spinner-ring"></div>
          </div>
          <div className="loading-text">Initializing workspace...</div>
        </div>
        <div className="loading-particles">
          {Array.from({ length: 50 }).map((_, i) => (
            <div key={i} className={`particle particle-${i % 3}`}></div>
          ))}
        </div>
      </div>
    );
  }

  if (!isAuthenticated) {
    return <LandingPage />;
  }

  return (
    <div className="app-container">
      <div className="app-background">
        <div className="gradient-orb orb-1"></div>
        <div className="gradient-orb orb-2"></div>
        <div className="gradient-orb orb-3"></div>
        <div className="neural-grid"></div>
      </div>
      
      {/* Header */}
      <header className="app-header">
        <div className="header-content">
          <div className="brand-section">
            <h2 className="app-logo">
              <span className="logo-icon">⬢</span>
              <span className="logo-text">FinVoice</span>
              <span className="logo-badge">AI</span>
            </h2>
            <div className="status-indicator">
              <div className="status-dot"></div>
              <span>Live</span>
            </div>
          </div>
          
          <div className="header-controls">
            <div className="user-welcome">
              <div className="user-avatar">
                {user.username.charAt(0).toUpperCase()}
              </div>
              <div className="user-info">
                <span className="user-name">{user.username}</span>
                <span className="user-status">Premium User</span>
              </div>
            </div>
            
            {/* SETC Balance Display */}
            {walletConnection && (
              <div className="balance-widget">
                <div className="balance-icon">💎</div>
                <div className="balance-info">
                  <span className="balance-label">SETC</span>
                  <span className="balance-amount">{setcBalance.formattedBalance}</span>
                </div>
                <div className="balance-pulse"></div>
              </div>
            )}
            
            {/* Wallet Connection Button */}
            {walletConnection ? (
              <div className="wallet-section">
                <div className="wallet-status connected">
                  <div className="wallet-icon">🔗</div>
                  <span>{walletConnection.address.slice(0, 6)}...{walletConnection.address.slice(-4)}</span>
                </div>
                <button className="btn btn-danger btn-sm" onClick={handleDisconnectWallet}>
                  Disconnect
                </button>
              </div>
            ) : (
              <button 
                className="btn btn-primary" 
                onClick={handleConnectWallet}
                disabled={isWalletLoading}
              >
                <span className="btn-icon">🔗</span>
                <span>{isWalletLoading ? 'Connecting...' : 'Connect Wallet'}</span>
                {isWalletLoading && <div className="btn-spinner"></div>}
              </button>
            )}
            
            <button className="btn btn-ghost" onClick={handleLogout}>
              <span className="btn-icon">🚪</span>
              <span>Logout</span>
            </button>
          </div>
        </div>
      </header>

      {/* Navigation Tabs */}
      <nav className="app-navigation">
        <div className="nav-container">
          {[
            { id: 'chat', label: '💬 Chat', icon: '💬' },
            { id: 'orders', label: '📦 Orders', icon: '📦' },
            { id: 'groups', label: '👥 Groups', icon: '👥' },
            { id: 'friends', label: '👨‍👩‍👧‍👦 Friends', icon: '👨‍👩‍👧‍👦' },
            { id: 'requests', label: '📋 Requests', icon: '📋' },
            { id: 'budget', label: '💰 Budget', icon: '💰' },
            { id: 'analytics', label: '📊 Analytics', icon: '📊' }
          ].map(tab => (
            <button
              key={tab.id}
              onClick={() => setCurrentTab(tab.id)}
              className={`nav-tab ${currentTab === tab.id ? 'active' : ''}`}
            >
              <span className="nav-icon">{tab.icon}</span>
              <span className="nav-label">{tab.label.split(' ')[1]}</span>
              {currentTab === tab.id && <div className="nav-active-indicator"></div>}
            </button>
          ))}
        </div>
      </nav>

      {/* Main Content */}
      <main className="app-main">
        <div className="content-wrapper">
          {currentTab === 'chat' && <ChatInterface user={user} />}
          {currentTab === 'orders' && <OrdersTab user={user} />}
          {currentTab === 'groups' && <GroupsTab user={user} />}
          {currentTab === 'friends' && <FriendsTab user={user} />}
          {currentTab === 'requests' && <RequestsTab />}
          {currentTab === 'budget' && <BudgetTab user={user} />}
          {currentTab === 'analytics' && <AnalyticsTab user={user} />}
        </div>
      </main>
      
      {/* Notification Banner */}
      <NotificationBanner
        message={notification.message}
        type={notification.type}
        isVisible={notification.isVisible}
        onClose={() => setNotification(prev => ({ ...prev, isVisible: false }))}
      />
    </div>
  );
}

export default App;