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
      <div style={{
        display: 'flex',
        justifyContent: 'center',
        alignItems: 'center',
        height: '100vh',
        backgroundColor: '#0F0F0F',
        color: '#FFFFFF',
        fontSize: '18px'
      }}>
        Loading FinVoice Phase 1...
      </div>
    );
  }

  if (!isAuthenticated) {
    return <LandingPage />;
  }

  return (
    <div style={{
      backgroundColor: '#0F0F0F',
      color: '#FFFFFF',
      minHeight: '100vh',
      display: 'flex',
      flexDirection: 'column'
    }}>
      {/* Header */}
      <header style={{
        backgroundColor: '#1A1A1A',
        padding: '12px 20px',
        borderBottom: '1px solid #374151',
        display: 'flex',
        justifyContent: 'space-between',
        alignItems: 'center'
      }}>
        <h2 style={{ color: '#8B5CF6', margin: 0, fontSize: '1.8rem', fontWeight: '600' }}>FinVoice</h2>
        <div style={{ display: 'flex', alignItems: 'center', gap: '20px', fontSize: '16px' }}>
          <span>Welcome, {user.username}</span>
          
          {/* SETC Balance Display */}
          {walletConnection && (
            <div style={{
              backgroundColor: '#374151',
              padding: '6px 12px',
              borderRadius: '8px',
              display: 'flex',
              alignItems: 'center',
              gap: '8px',
              color: '#10B981'
            }}>
              <span style={{ fontSize: '14px', fontWeight: '600' }}>
                {setcBalance.formattedBalance} SETC
              </span>
              <div style={{
                width: '8px',
                height: '8px',
                backgroundColor: '#10B981',
                borderRadius: '50%'
              }} />
            </div>
          )}
          
          {/* Wallet Connection Button */}
          {walletConnection ? (
            <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
              <div style={{
                backgroundColor: '#10B981',
                padding: '6px 12px',
                borderRadius: '6px',
                fontSize: '12px',
                fontWeight: '600'
              }}>
                Connected: {walletConnection.address.slice(0, 6)}...{walletConnection.address.slice(-4)}
              </div>
              <button
                onClick={handleDisconnectWallet}
                style={{
                  backgroundColor: '#EF4444',
                  color: '#FFFFFF',
                  border: 'none',
                  padding: '6px 12px',
                  borderRadius: '6px',
                  cursor: 'pointer',
                  fontSize: '12px',
                  fontWeight: '600'
                }}
              >
                Disconnect
              </button>
            </div>
          ) : (
            <button
              onClick={handleConnectWallet}
              disabled={isWalletLoading}
              style={{
                backgroundColor: '#8B5CF6',
                color: '#FFFFFF',
                border: 'none',
                padding: '8px 16px',
                borderRadius: '6px',
                cursor: isWalletLoading ? 'not-allowed' : 'pointer',
                fontSize: '14px',
                fontWeight: '600',
                opacity: isWalletLoading ? 0.7 : 1
              }}
            >
              {isWalletLoading ? 'Connecting...' : 'Connect Wallet'}
            </button>
          )}
          
          <button
            onClick={handleLogout}
            style={{
              backgroundColor: 'transparent',
              color: '#FFFFFF',
              border: '1px solid #374151',
              padding: '8px 16px',
              borderRadius: '6px',
              cursor: 'pointer',
              fontSize: '14px'
            }}
          >
            Logout
          </button>
        </div>
      </header>

      {/* Navigation Tabs */}
      <nav style={{
        backgroundColor: '#1A1A1A',
        padding: '0 20px',
        borderBottom: '1px solid #374151',
        display: 'flex',
        gap: '0',
        overflowX: 'auto',
        scrollbarWidth: 'none',
        msOverflowStyle: 'none'
      }}>
        {[
          { id: 'chat', label: 'Chat' },
          { id: 'orders', label: 'Orders' },
          { id: 'groups', label: 'Groups' },
          { id: 'friends', label: 'Friends' },
          { id: 'requests', label: 'Requests' },
          { id: 'budget', label: 'Budget' },
          { id: 'analytics', label: 'Analytics' }
        ].map(tab => (
          <button
            key={tab.id}
            onClick={() => setCurrentTab(tab.id)}
            style={{
              backgroundColor: currentTab === tab.id ? '#8B5CF6' : 'transparent',
              color: '#FFFFFF',
              border: 'none',
              padding: '14px 24px',
              cursor: 'pointer',
              borderBottom: currentTab === tab.id ? '2px solid #8B5CF6' : '2px solid transparent',
              whiteSpace: 'nowrap',
              minWidth: 'fit-content',
              fontSize: '16px',
              fontWeight: '500'
            }}
          >
            {tab.label}
          </button>
        ))}
      </nav>

      {/* Main Content */}
      <main style={{
        flex: 1,
        padding: '20px',
        height: 'calc(100vh - 120px)', // Responsive height calculation
        overflow: 'hidden', // Prevent double scrollbars
        display: 'flex',
        flexDirection: 'column'
      }}>
        {currentTab === 'chat' && <ChatInterface user={user} />}
        {currentTab === 'orders' && <OrdersTab user={user} />}
        {currentTab === 'groups' && <GroupsTab user={user} />}
        {currentTab === 'friends' && <FriendsTab user={user} />}
        {currentTab === 'requests' && <RequestsTab />}
        {currentTab === 'budget' && <BudgetTab user={user} />}
        {currentTab === 'analytics' && <AnalyticsTab user={user} />}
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