import React, { useState, useEffect } from 'react';
import { BrowserRouter as Router, Routes, Route, Navigate } from 'react-router-dom';
import { useAuthStore } from './store/authStore';

// Phase 1 Components - Simple and functional
import LandingPage from './components/LandingPage';
import AuthModal from './components/AuthModal';
import LandingPage from './components/LandingPage';
import ChatInterface from './components/ChatInterface';
import OrdersTab from './components/OrdersTab';
import GroupsTab from './components/GroupsTab';
import BudgetTab from './components/BudgetTab';
import FriendsTab from './components/FriendsTab';
import AnalyticsTab from './components/AnalyticsTab';
import RequestsTab from './components/RequestsTab';

function App() {
  const { user, isAuthenticated, logout } = useAuthStore();
  const [currentTab, setCurrentTab] = useState('chat');
  const [isAuthOpen, setIsAuthOpen] = useState(false);
  const [loading, setLoading] = useState(true);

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
    </div>
  );
}

export default App;