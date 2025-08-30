import React, { useState, useEffect } from 'react';
import walletService, { type WalletConnection } from '../services/walletService';
import AuthModal from './AuthModal';

interface LandingPageProps {
  onLogin?: (userData: { user: unknown; access_token: string }) => void;
  onNavigate?: (tab: string) => void;
}

const LandingPage: React.FC<LandingPageProps> = ({ onLogin, onNavigate }) => {
  // Check authentication from localStorage directly
  const [isAuthenticated, setIsAuthenticated] = useState(false);
  const [user, setUser] = useState(null);

  useEffect(() => {
    const token = localStorage.getItem('access_token');
    const userData = localStorage.getItem('user_data');
    if (token && userData) {
      try {
        setUser(JSON.parse(userData));
        setIsAuthenticated(true);
      } catch (e) {
        setIsAuthenticated(false);
        setUser(null);
      }
    }
  }, []);
  const [authModalOpen, setAuthModalOpen] = useState(false);
  const [walletConnection, setWalletConnection] = useState<WalletConnection | null>(null);
  const [isConnectingWallet, setIsConnectingWallet] = useState(false);
  const [walletError, setWalletError] = useState<string | null>(null);
  const [showWalletAlert, setShowWalletAlert] = useState(false);

  useEffect(() => {
    // Initialize wallet connection
    walletService.initializeFromStorage();
    walletService.addListener(setWalletConnection);

    return () => {
      walletService.removeListener(setWalletConnection);
    };
  }, []);

  const handleConnectWallet = async () => {
    setIsConnectingWallet(true);
    setWalletError(null);

    try {
      await walletService.connectWallet();
      setShowWalletAlert(true);
    } catch (error: any) {
      setWalletError(error.message);
      setShowWalletAlert(true);
    } finally {
      setIsConnectingWallet(false);
    }
  };

  const handleDisconnectWallet = () => {
    walletService.disconnectWallet();
  };

  const [targetTab, setTargetTab] = useState<string>('chat');

  const handleLogin = (userData: { user: any; access_token: string }) => {
    setAuthModalOpen(false);
    
    // Call the parent onLogin handler which will update App state
    if (onLogin) {
      onLogin(userData);
      
      // Navigate to the target tab after login
      setTimeout(() => {
        if (onNavigate && targetTab) {
          onNavigate(targetTab);
        }
      }, 50);
    }
  };

  const handleGetStarted = () => {
    if (isAuthenticated) {
      // User is already logged in, navigate to default tab
      if (onNavigate) {
        onNavigate('chat');
      }
    } else {
      setTargetTab('chat');
      setAuthModalOpen(true);
    }
  };

  const handleNavigateToChat = () => {
    if (isAuthenticated) {
      // User is logged in, navigate directly
      if (onNavigate) {
        onNavigate('chat');
      }
    } else {
      // Store target tab and authenticate
      setTargetTab('chat');
      setAuthModalOpen(true);
    }
  };

  const handleNavigateToGroups = () => {
    if (isAuthenticated) {
      // User is logged in, navigate directly  
      if (onNavigate) {
        onNavigate('groups');
      }
    } else {
      // Store target tab and authenticate
      setTargetTab('groups');
      setAuthModalOpen(true);
    }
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
        <h1 style={{ color: '#8B5CF6', margin: 0, fontSize: '2rem', fontWeight: '600' }}>
          FinVoice
        </h1>
        <div style={{ display: 'flex', alignItems: 'center', gap: '15px' }}>
          {walletConnection?.isConnected && (
            <div style={{
              backgroundColor: '#8B5CF6',
              color: '#FFFFFF',
              padding: '8px 12px',
              borderRadius: '20px',
              fontSize: '14px',
              cursor: 'pointer',
              display: 'flex',
              alignItems: 'center',
              gap: '8px'
            }} onClick={handleDisconnectWallet}>
              <span>🔗</span>
              <span>{walletConnection.address.slice(0, 6)}...{walletConnection.address.slice(-4)}</span>
            </div>
          )}
          {user && (
            <span style={{ fontSize: '16px' }}>Welcome, {user.username}</span>
          )}
        </div>
      </header>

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
        <h1 style={{ color: '#8B5CF6', margin: 0, fontSize: '2rem', fontWeight: '600' }}>
          FinVoice
        </h1>
        <div style={{ display: 'flex', alignItems: 'center', gap: '15px' }}>
          {walletConnection?.isConnected && (
            <div style={{
              backgroundColor: '#8B5CF6',
              color: '#FFFFFF',
              padding: '8px 12px',
              borderRadius: '20px',
              fontSize: '14px',
              cursor: 'pointer',
              display: 'flex',
              alignItems: 'center',
              gap: '8px'
            }} onClick={handleDisconnectWallet}>
              <span>🔗</span>
              <span>{walletConnection.address.slice(0, 6)}...{walletConnection.address.slice(-4)}</span>
            </div>
          )}
          {user && (
            <span style={{ fontSize: '16px' }}>Welcome, {user.username}</span>
          )}
        </div>
      </header>

      {/* Hero Section */}
      <div style={{
        padding: '60px 20px',
        textAlign: 'center',
        maxWidth: '1200px',
        margin: '0 auto'
      }}>
        <div style={{
          backgroundColor: '#1A1A1A',
          padding: '20px',
          borderRadius: '8px',
          marginBottom: '20px',
          display: 'inline-block'
        }}>
          <span style={{ color: '#8B5CF6', fontSize: '14px', fontWeight: '600' }}>
            AI-Powered Voice Commerce
          </span>
        </div>

        <h1 style={{
          fontSize: '3.5rem',
          fontWeight: '800',
          marginBottom: '20px',
          background: 'linear-gradient(135deg, #8B5CF6, #A78BFA, #C4B5FD)',
          backgroundClip: 'text',
          WebkitBackgroundClip: 'text',
          color: 'transparent',
          lineHeight: '1.2'
        }}>
          Voice Commerce
          <br />
          <span style={{ color: '#FFFFFF' }}>Reimagined</span>
        </h1>

        <p style={{
          fontSize: '1.2rem',
          color: '#9CA3AF',
          marginBottom: '40px',
          maxWidth: '600px',
          marginLeft: 'auto',
          marginRight: 'auto',
          lineHeight: '1.6'
        }}>
          Order food, book cabs, split expenses, and earn crypto tokens - all through natural voice commands powered by advanced AI.
        </p>
      <div style={{
        padding: '60px 20px',
        textAlign: 'center',
        maxWidth: '1200px',
        margin: '0 auto'
      }}>
        <div style={{
          backgroundColor: '#1A1A1A',
          padding: '20px',
          borderRadius: '8px',
          marginBottom: '20px',
          display: 'inline-block'
        }}>
          <span style={{ color: '#8B5CF6', fontSize: '14px', fontWeight: '600' }}>
            AI-Powered Voice Commerce
          </span>
        </div>

        <h1 style={{
          fontSize: '3.5rem',
          fontWeight: '800',
          marginBottom: '20px',
          background: 'linear-gradient(135deg, #8B5CF6, #A78BFA, #C4B5FD)',
          backgroundClip: 'text',
          WebkitBackgroundClip: 'text',
          color: 'transparent',
          lineHeight: '1.2'
        }}>
          Voice Commerce
          <br />
          <span style={{ color: '#FFFFFF' }}>Reimagined</span>
        </h1>

        <p style={{
          fontSize: '1.2rem',
          color: '#9CA3AF',
          marginBottom: '40px',
          maxWidth: '600px',
          marginLeft: 'auto',
          marginRight: 'auto',
          lineHeight: '1.6'
        }}>
          Order food, book cabs, split expenses, and earn crypto tokens - all through natural voice commands powered by advanced AI.
        </p>

        {/* Action Buttons */}
        <div style={{
          display: 'flex',
          gap: '20px',
          justifyContent: 'center',
          flexWrap: 'wrap',
          marginBottom: '40px'
        }}>
          <button
            onClick={handleGetStarted}
            style={{
              backgroundColor: '#8B5CF6',
              color: '#FFFFFF',
              border: 'none',
              padding: '16px 32px',
              borderRadius: '8px',
              fontSize: '18px',
              fontWeight: '600',
              cursor: 'pointer',
              transition: 'all 0.2s ease',
              boxShadow: '0 4px 20px rgba(139, 92, 246, 0.3)'
            }}
            onMouseEnter={(e) => {
              e.currentTarget.style.transform = 'translateY(-2px)';
              e.currentTarget.style.boxShadow = '0 6px 25px rgba(139, 92, 246, 0.4)';
            }}
            onMouseLeave={(e) => {
              e.currentTarget.style.transform = 'translateY(0)';
              e.currentTarget.style.boxShadow = '0 4px 20px rgba(139, 92, 246, 0.3)';
            }}
          >
            {user ? 'Open FinVoice' : 'Get Started Free'}
          </button>

          {!walletConnection?.isConnected && (
            <button
              onClick={handleConnectWallet}
              disabled={isConnectingWallet}
              style={{
                backgroundColor: 'transparent',
                color: '#8B5CF6',
                border: '2px solid #8B5CF6',
                padding: '16px 32px',
                borderRadius: '8px',
                fontSize: '18px',
                fontWeight: '600',
                cursor: isConnectingWallet ? 'not-allowed' : 'pointer',
                transition: 'all 0.2s ease',
                opacity: isConnectingWallet ? 0.6 : 1
              }}
              onMouseEnter={(e) => {
                if (!isConnectingWallet) {
                  e.currentTarget.style.backgroundColor = '#8B5CF6';
                  e.currentTarget.style.color = '#FFFFFF';
                }
              }}
              onMouseLeave={(e) => {
                if (!isConnectingWallet) {
                  e.currentTarget.style.backgroundColor = 'transparent';
                  e.currentTarget.style.color = '#8B5CF6';
                }
              }}
            >
              {isConnectingWallet ? 'Connecting...' : '🔗 Connect Wallet'}
            </button>
          )}
        </div>
        {/* Action Buttons */}
        <div style={{
          display: 'flex',
          gap: '20px',
          justifyContent: 'center',
          flexWrap: 'wrap',
          marginBottom: '40px'
        }}>
          <button
            onClick={handleGetStarted}
            style={{
              backgroundColor: '#8B5CF6',
              color: '#FFFFFF',
              border: 'none',
              padding: '16px 32px',
              borderRadius: '8px',
              fontSize: '18px',
              fontWeight: '600',
              cursor: 'pointer',
              transition: 'all 0.2s ease',
              boxShadow: '0 4px 20px rgba(139, 92, 246, 0.3)'
            }}
            onMouseEnter={(e) => {
              e.currentTarget.style.transform = 'translateY(-2px)';
              e.currentTarget.style.boxShadow = '0 6px 25px rgba(139, 92, 246, 0.4)';
            }}
            onMouseLeave={(e) => {
              e.currentTarget.style.transform = 'translateY(0)';
              e.currentTarget.style.boxShadow = '0 4px 20px rgba(139, 92, 246, 0.3)';
            }}
          >
            {user ? 'Open FinVoice' : 'Get Started Free'}
          </button>

          {!walletConnection?.isConnected && (
            <button
              onClick={handleConnectWallet}
              disabled={isConnectingWallet}
              style={{
                backgroundColor: 'transparent',
                color: '#8B5CF6',
                border: '2px solid #8B5CF6',
                padding: '16px 32px',
                borderRadius: '8px',
                fontSize: '18px',
                fontWeight: '600',
                cursor: isConnectingWallet ? 'not-allowed' : 'pointer',
                transition: 'all 0.2s ease',
                opacity: isConnectingWallet ? 0.6 : 1
              }}
              onMouseEnter={(e) => {
                if (!isConnectingWallet) {
                  e.currentTarget.style.backgroundColor = '#8B5CF6';
                  e.currentTarget.style.color = '#FFFFFF';
                }
              }}
              onMouseLeave={(e) => {
                if (!isConnectingWallet) {
                  e.currentTarget.style.backgroundColor = 'transparent';
                  e.currentTarget.style.color = '#8B5CF6';
                }
              }}
            >
              {isConnectingWallet ? 'Connecting...' : '🔗 Connect Wallet'}
            </button>
          )}
        </div>

        {/* Status Indicators */}
        <div style={{
          display: 'flex',
          justifyContent: 'center',
          gap: '20px',
          flexWrap: 'wrap'
        }}>
          {isAuthenticated && user && (
            <div style={{
              backgroundColor: '#10B981',
              color: '#FFFFFF',
              padding: '8px 16px',
              borderRadius: '20px',
              fontSize: '14px',
              display: 'flex',
              alignItems: 'center',
              gap: '8px'
            }}>
              <span>✅</span>
              <span>Welcome back, {user.username}!</span>
            </div>
          )}
          {walletConnection?.isConnected && (
            <div style={{
              backgroundColor: '#8B5CF6',
              color: '#FFFFFF',
              padding: '8px 16px',
              borderRadius: '20px',
              fontSize: '14px',
              display: 'flex',
              alignItems: 'center',
              gap: '8px'
            }}>
              <span>🔗</span>
              <span>Wallet Connected</span>
            </div>
          )}
          <div style={{
            backgroundColor: 'transparent',
            color: '#9CA3AF',
            padding: '8px 16px',
            borderRadius: '20px',
            fontSize: '14px',
            border: '1px solid #374151',
            display: 'flex',
            alignItems: 'center',
            gap: '8px'
          }}>
            <span>🔒</span>
            <span>Blockchain Secured</span>
          </div>
        </div>
      </div>

      {/* Features Section */}
      <div style={{
        padding: '60px 20px',
        maxWidth: '1200px',
        margin: '0 auto'
      }}>
        <h2 style={{
          fontSize: '2.5rem',
          fontWeight: '700',
          textAlign: 'center',
          marginBottom: '20px',
          color: '#FFFFFF'
        }}>
          Two Powerful Experiences
        </h2>
        <p style={{
          fontSize: '1.1rem',
          color: '#9CA3AF',
          textAlign: 'center',
          marginBottom: '60px',
          maxWidth: '800px',
          marginLeft: 'auto',
          marginRight: 'auto'
        }}>
          Choose your preferred way to manage expenses and commerce - through intelligent conversations or collaborative group management
        </p>

        <div style={{
          display: 'grid',
          gridTemplateColumns: 'repeat(auto-fit, minmax(400px, 1fr))',
          gap: '30px',
          marginBottom: '60px'
        }}>
          {/* Master Chat Interface */}
          <div style={{
            backgroundColor: '#1A1A1A',
            border: '2px solid #8B5CF6',
            borderRadius: '12px',
            padding: '30px',
            cursor: 'pointer',
            transition: 'all 0.3s ease'
          }}
            onClick={handleNavigateToChat}
            onMouseEnter={(e) => {
              e.currentTarget.style.transform = 'translateY(-8px)';
              e.currentTarget.style.boxShadow = '0 20px 60px rgba(139, 92, 246, 0.4)';
            }}
            onMouseLeave={(e) => {
              e.currentTarget.style.transform = 'translateY(0)';
              e.currentTarget.style.boxShadow = 'none';
            }}
          >
            <div style={{
              display: 'flex',
              alignItems: 'center',
              marginBottom: '20px'
            }}>
              <div style={{
                width: '60px',
                height: '60px',
                borderRadius: '12px',
                background: 'linear-gradient(135deg, #8B5CF6, #A78BFA)',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                marginRight: '20px',
                fontSize: '24px'
              }}>
                💬
              </div>
              <div>
                <h3 style={{
                  color: '#FFFFFF',
                  margin: '0 0 5px 0',
                  fontSize: '1.5rem',
                  fontWeight: '600'
                }}>
                  Master Chat
                </h3>
                <p style={{
                  color: '#9CA3AF',
                  margin: 0,
                  fontSize: '14px'
                }}>
                  Your AI Commerce Assistant
                </p>
              </div>
            </div>

            <p style={{
              color: '#9CA3AF',
              lineHeight: '1.6',
              marginBottom: '20px'
            }}>
              Talk to FinVoice like a friend. Order food, book cabs, shop online, check your balance, and split expenses - all through natural conversation with AI that remembers your preferences and keeps you within budget.
            </p>

            <div style={{
              display: 'flex',
              gap: '10px',
              flexWrap: 'wrap',
              marginBottom: '20px'
            }}>
              <span style={{
                backgroundColor: 'rgba(139, 92, 246, 0.1)',
                color: '#8B5CF6',
                padding: '4px 8px',
                borderRadius: '12px',
                fontSize: '12px',
                border: '1px solid rgba(139, 92, 246, 0.3)'
              }}>
                Voice AI
              </span>
              <span style={{
                backgroundColor: 'rgba(167, 139, 250, 0.1)',
                color: '#A78BFA',
                padding: '4px 8px',
                borderRadius: '12px',
                fontSize: '12px',
                border: '1px solid rgba(167, 139, 250, 0.3)'
              }}>
                GPT-4
              </span>
              <span style={{
                backgroundColor: 'rgba(196, 181, 253, 0.1)',
                color: '#C4B5FD',
                padding: '4px 8px',
                borderRadius: '12px',
                fontSize: '12px',
                border: '1px solid rgba(196, 181, 253, 0.3)'
              }}>
                SETL Tokens
              </span>
            </div>

            <button 
              onClick={(e) => {
                e.stopPropagation(); // Prevent parent div click
                handleNavigateToChat();
              }}
              style={{
                width: '100%',
                backgroundColor: '#8B5CF6',
                color: '#FFFFFF',
                border: 'none',
                padding: '12px',
                borderRadius: '8px',
                fontSize: '16px',
                fontWeight: '600',
                cursor: 'pointer'
              }}>
              Start Chatting →
            </button>
          </div>

          {/* Group Expense Management */}
          <div style={{
            backgroundColor: '#1A1A1A',
            border: '2px solid #10B981',
            borderRadius: '12px',
            padding: '30px',
            cursor: 'pointer',
            transition: 'all 0.3s ease'
          }}
            onClick={handleNavigateToGroups}
            onMouseEnter={(e) => {
              e.currentTarget.style.transform = 'translateY(-8px)';
              e.currentTarget.style.boxShadow = '0 20px 60px rgba(16, 185, 129, 0.4)';
            }}
            onMouseLeave={(e) => {
              e.currentTarget.style.transform = 'translateY(0)';
              e.currentTarget.style.boxShadow = 'none';
            }}
          >
            <div style={{
              display: 'flex',
              alignItems: 'center',
              marginBottom: '20px'
            }}>
              <div style={{
                width: '60px',
                height: '60px',
                borderRadius: '12px',
                background: 'linear-gradient(135deg, #10B981, #34D399)',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                marginRight: '20px',
                fontSize: '24px'
              }}>
                👥
              </div>
              <div>
                <h3 style={{
                  color: '#FFFFFF',
                  margin: '0 0 5px 0',
                  fontSize: '1.5rem',
                  fontWeight: '600'
                }}>
                  Group Split
                </h3>
                <p style={{
                  color: '#9CA3AF',
                  margin: 0,
                  fontSize: '14px'
                }}>
                  Smart Expense Management
                </p>
              </div>
            </div>

            <p style={{
              color: '#9CA3AF',
              lineHeight: '1.6',
              marginBottom: '20px'
            }}>
              Create groups with friends, track shared expenses, and settle bills automatically. Earn SETL tokens for reliable payments and build trust scores that unlock premium group features for larger expenses.
            </p>

            <div style={{
              display: 'flex',
              gap: '10px',
              flexWrap: 'wrap',
              marginBottom: '20px'
            }}>
              <span style={{
                backgroundColor: 'rgba(16, 185, 129, 0.1)',
                color: '#10B981',
                padding: '4px 8px',
                borderRadius: '12px',
                fontSize: '12px',
                border: '1px solid rgba(16, 185, 129, 0.3)'
              }}>
                Smart Split
              </span>
              <span style={{
                backgroundColor: 'rgba(52, 211, 153, 0.1)',
                color: '#34D399',
                padding: '4px 8px',
                borderRadius: '12px',
                fontSize: '12px',
                border: '1px solid rgba(52, 211, 153, 0.3)'
              }}>
                Auto Settle
              </span>
              <span style={{
                backgroundColor: 'rgba(245, 158, 11, 0.1)',
                color: '#F59E0B',
                padding: '4px 8px',
                borderRadius: '12px',
                fontSize: '12px',
                border: '1px solid rgba(245, 158, 11, 0.3)'
              }}>
                Trust Score
              </span>
            </div>

            <button 
              onClick={(e) => {
                e.stopPropagation(); // Prevent parent div click
                handleNavigateToGroups();
              }}
              style={{
                width: '100%',
                backgroundColor: '#10B981',
                color: '#FFFFFF',
                border: 'none',
                padding: '12px',
                borderRadius: '8px',
                fontSize: '16px',
                fontWeight: '600',
                cursor: 'pointer'
              }}>
              Manage Groups →
            </button>
          </div>
        </div>
      </div>

      {/* CTA Section */}
      <div style={{
        padding: '60px 20px',
        textAlign: 'center',
        backgroundColor: 'rgba(139, 92, 246, 0.1)',
        borderTop: '1px solid rgba(139, 92, 246, 0.3)'
      }}>
        <h2 style={{
          fontSize: '2.5rem',
          fontWeight: '700',
          marginBottom: '20px',
          color: '#FFFFFF'
        }}>
          Ready to Experience the Future?
        </h2>
        <p style={{
          fontSize: '1.1rem',
          color: '#9CA3AF',
          marginBottom: '40px',
          maxWidth: '600px',
          marginLeft: 'auto',
          marginRight: 'auto'
        }}>
          Join thousands of users who are already using voice commerce to simplify their daily lives
        </p>

        <button
          onClick={handleGetStarted}
          style={{
            backgroundColor: '#8B5CF6',
            color: '#FFFFFF',
            border: 'none',
            padding: '18px 36px',
            borderRadius: '8px',
            fontSize: '18px',
            fontWeight: '600',
            cursor: 'pointer',
            transition: 'all 0.2s ease',
            boxShadow: '0 4px 20px rgba(139, 92, 246, 0.3)'
          }}
          onMouseEnter={(e) => {
            e.currentTarget.style.transform = 'translateY(-2px)';
            e.currentTarget.style.boxShadow = '0 6px 25px rgba(139, 92, 246, 0.4)';
          }}
          onMouseLeave={(e) => {
            e.currentTarget.style.transform = 'translateY(0)';
            e.currentTarget.style.boxShadow = '0 4px 20px rgba(139, 92, 246, 0.3)';
          }}
        >
          Start Your Journey Now
        </button>
      </div>
      {/* CTA Section */}
      <div style={{
        padding: '60px 20px',
        textAlign: 'center',
        backgroundColor: 'rgba(139, 92, 246, 0.1)',
        borderTop: '1px solid rgba(139, 92, 246, 0.3)'
      }}>
        <h2 style={{
          fontSize: '2.5rem',
          fontWeight: '700',
          marginBottom: '20px',
          color: '#FFFFFF'
        }}>
          Ready to Experience the Future?
        </h2>
        <p style={{
          fontSize: '1.1rem',
          color: '#9CA3AF',
          marginBottom: '40px',
          maxWidth: '600px',
          marginLeft: 'auto',
          marginRight: 'auto'
        }}>
          Join thousands of users who are already using voice commerce to simplify their daily lives
        </p>

        <button
          onClick={handleGetStarted}
          style={{
            backgroundColor: '#8B5CF6',
            color: '#FFFFFF',
            border: 'none',
            padding: '18px 36px',
            borderRadius: '8px',
            fontSize: '18px',
            fontWeight: '600',
            cursor: 'pointer',
            transition: 'all 0.2s ease',
            boxShadow: '0 4px 20px rgba(139, 92, 246, 0.3)'
          }}
          onMouseEnter={(e) => {
            e.currentTarget.style.transform = 'translateY(-2px)';
            e.currentTarget.style.boxShadow = '0 6px 25px rgba(139, 92, 246, 0.4)';
          }}
          onMouseLeave={(e) => {
            e.currentTarget.style.transform = 'translateY(0)';
            e.currentTarget.style.boxShadow = '0 4px 20px rgba(139, 92, 246, 0.3)';
          }}
        >
          Start Your Journey Now
        </button>
      </div>

      {/* Wallet Alert */}
      {showWalletAlert && (
        <div style={{
          position: 'fixed',
          top: '20px',
          right: '20px',
          backgroundColor: walletError ? '#EF4444' : '#10B981',
          color: '#FFFFFF',
          padding: '16px 20px',
          borderRadius: '8px',
          boxShadow: '0 4px 20px rgba(0, 0, 0, 0.3)',
          zIndex: 1000,
          maxWidth: '400px'
        }}>
          <div style={{
            display: 'flex',
            justifyContent: 'space-between',
            alignItems: 'flex-start'
          }}>
            <div>
              <div style={{ fontWeight: '600', marginBottom: '4px' }}>
                {walletError ? 'Wallet Connection Failed' : 'Wallet Connected!'}
              </div>
              <div style={{ fontSize: '14px' }}>
                {walletError || 'Your wallet is now connected and ready to use.'}
              </div>
            </div>
            <button
              onClick={() => setShowWalletAlert(false)}
              style={{
                backgroundColor: 'transparent',
                border: 'none',
                color: '#FFFFFF',
                fontSize: '20px',
                cursor: 'pointer',
                marginLeft: '10px'
              }}
            >
              ×
            </button>
          </div>
        </div>
      )}
      {/* Wallet Alert */}
      {showWalletAlert && (
        <div style={{
          position: 'fixed',
          top: '20px',
          right: '20px',
          backgroundColor: walletError ? '#EF4444' : '#10B981',
          color: '#FFFFFF',
          padding: '16px 20px',
          borderRadius: '8px',
          boxShadow: '0 4px 20px rgba(0, 0, 0, 0.3)',
          zIndex: 1000,
          maxWidth: '400px'
        }}>
          <div style={{
            display: 'flex',
            justifyContent: 'space-between',
            alignItems: 'flex-start'
          }}>
            <div>
              <div style={{ fontWeight: '600', marginBottom: '4px' }}>
                {walletError ? 'Wallet Connection Failed' : 'Wallet Connected!'}
              </div>
              <div style={{ fontSize: '14px' }}>
                {walletError || 'Your wallet is now connected and ready to use.'}
              </div>
            </div>
            <button
              onClick={() => setShowWalletAlert(false)}
              style={{
                backgroundColor: 'transparent',
                border: 'none',
                color: '#FFFFFF',
                fontSize: '20px',
                cursor: 'pointer',
                marginLeft: '10px'
              }}
            >
              ×
            </button>
          </div>
        </div>
      )}

      {/* Authentication Modal */}
      <AuthModal
        isOpen={authModalOpen}
        onClose={() => setAuthModalOpen(false)}
        onLogin={handleLogin}
      <AuthModal
        isOpen={authModalOpen}
        onClose={() => setAuthModalOpen(false)}
        onLogin={handleLogin}
      />
    </div>
  );
};
    </div>
  );
};

export default LandingPage;
export default LandingPage;