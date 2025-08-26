import React, { useState, useEffect } from 'react';
import { BrowserRouter as Router, Routes, Route, Navigate } from 'react-router-dom';

// Phase 1 Components - Simple and functional
import AuthModal from './components/AuthModal';
import ChatInterface from './components/ChatInterface';
import OrdersTab from './components/OrdersTab';
import GroupsTab from './components/GroupsTab';
import BudgetTab from './components/BudgetTab';
import FriendsTab from './components/FriendsTab';
import AnalyticsTab from './components/AnalyticsTab';
import RequestsTab from './components/RequestsTab';

interface User {
  user_id: string;
  username: string;
  email: string;
  full_name?: string;
}

function App() {
  const [user, setUser] = useState<User | null>(null);
  const [currentTab, setCurrentTab] = useState('chat');
  const [isAuthOpen, setIsAuthOpen] = useState(false);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    // Check if user is logged in
    const token = localStorage.getItem('access_token');
    const userData = localStorage.getItem('user_data') || localStorage.getItem('user');
    
    if (token && userData) {
      try {
        setUser(JSON.parse(userData));
      } catch (e) {
        localStorage.removeItem('access_token');
        localStorage.removeItem('user_data');
        localStorage.removeItem('user');
      }
    }
    setLoading(false);
  }, []);

  const handleLogin = (userData: any) => {
    setUser(userData.user);
    localStorage.setItem('access_token', userData.access_token);
    localStorage.setItem('user_data', JSON.stringify(userData.user));
    setIsAuthOpen(false);
  };

  const handleLogout = () => {
    setUser(null);
    localStorage.removeItem('access_token');
    localStorage.removeItem('user_data');
    localStorage.removeItem('user');
    setCurrentTab('chat');
  };

  if (loading) {
    return (
      <div style={{ 
        display: 'flex', 
        justifyContent: 'center', 
        alignItems: 'center', 
        height: '100vh',
        backgroundColor: '#0a0a0a',
        color: '#fff'
      }}>
        Loading FinVoice Phase 1...
      </div>
    );
  }

  if (!user) {
    return (
      <div style={{ 
        backgroundColor: '#0a0a0a', 
        color: '#fff', 
        minHeight: '100vh',
        padding: '20px',
        display: 'flex',
        flexDirection: 'column',
        alignItems: 'center',
        justifyContent: 'center'
      }}>
        <h1 style={{ color: '#e94560', marginBottom: '10px' }}>FinVoice Phase 1</h1>
        <p style={{ marginBottom: '30px', textAlign: 'center', maxWidth: '500px' }}>
          AI-First Voice Commerce Platform<br/>
          Order food, manage groups, track expenses - all through natural conversation
        </p>
        <button
          onClick={() => setIsAuthOpen(true)}
          style={{
            backgroundColor: '#e94560',
            color: '#fff',
            border: 'none',
            padding: '12px 24px',
            borderRadius: '8px',
            fontSize: '16px',
            cursor: 'pointer'
          }}
        >
          Get Started
        </button>
        
        <AuthModal 
          isOpen={isAuthOpen}
          onClose={() => setIsAuthOpen(false)}
          onLogin={handleLogin}
        />
      </div>
    );
  }

  return (
    <div style={{ 
      backgroundColor: '#0a0a0a', 
      color: '#fff', 
      minHeight: '100vh',
      display: 'flex',
      flexDirection: 'column'
    }}>
      {/* Header */}
      <header style={{
        backgroundColor: '#1a1a1a',
        padding: '10px 20px',
        borderBottom: '1px solid #333',
        display: 'flex',
        justifyContent: 'space-between',
        alignItems: 'center'
      }}>
        <h2 style={{ color: '#e94560', margin: 0 }}>FinVoice</h2>
        <div style={{ display: 'flex', alignItems: 'center', gap: '20px' }}>
          <span>Welcome, {user.username}</span>
          <button
            onClick={handleLogout}
            style={{
              backgroundColor: 'transparent',
              color: '#fff',
              border: '1px solid #444',
              padding: '6px 12px',
              borderRadius: '4px',
              cursor: 'pointer'
            }}
          >
            Logout
          </button>
        </div>
      </header>

      {/* Navigation Tabs */}
      <nav style={{
        backgroundColor: '#1a1a1a',
        padding: '0 20px',
        borderBottom: '1px solid #333',
        display: 'flex',
        gap: '0'
      }}>
        {[
          { id: 'chat', label: 'Chat', icon: '💬' },
          { id: 'orders', label: 'Orders', icon: '📦' },
          { id: 'groups', label: 'Groups', icon: '👥' },
          { id: 'friends', label: 'Friends', icon: '👤' },
          { id: 'requests', label: 'Requests', icon: '✋' },
          { id: 'budget', label: 'Budget', icon: '💰' },
          { id: 'analytics', label: 'Analytics', icon: '📊' }
        ].map(tab => (
          <button
            key={tab.id}
            onClick={() => setCurrentTab(tab.id)}
            style={{
              backgroundColor: currentTab === tab.id ? '#e94560' : 'transparent',
              color: '#fff',
              border: 'none',
              padding: '12px 20px',
              cursor: 'pointer',
              borderBottom: currentTab === tab.id ? '2px solid #e94560' : '2px solid transparent'
            }}
          >
            {tab.icon} {tab.label}
          </button>
        ))}
      </nav>

      {/* Main Content */}
      <main style={{ flex: 1, padding: '20px' }}>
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