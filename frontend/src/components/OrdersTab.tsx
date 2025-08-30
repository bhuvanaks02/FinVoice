import React, { useState, useEffect } from 'react';
import { getAuthToken } from '../utils/auth';

interface Order {
  id: string;
  platform: string;
  status: string;
  eta?: string;
  amount?: number;
  items?: string[];
}

interface OrdersTabProps {
  user: any;
}

const OrdersTab: React.FC<OrdersTabProps> = ({ user }) => {
  const [activeOrders, setActiveOrders] = useState<Order[]>([]);
  const [completedOrders, setCompletedOrders] = useState<Order[]>([]);
  const [currentView, setCurrentView] = useState<'live' | 'completed'>('live');
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    fetchOrders();
  }, [currentView]);

  const fetchOrders = async () => {
    setLoading(true);
    try {
      const accessToken = getAuthToken();
      if (!accessToken) {
        console.error('No access token found');
        setLoading(false);
        return;
      }

      const endpoint = currentView === 'live' ? '/api/orders/live' : '/api/orders/completed';
      const response = await fetch(endpoint, {
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${accessToken}`
        }
      });

      const data = await response.json();

      if (data.success) {
        if (currentView === 'live') {
          setActiveOrders(data.orders || []);
        } else {
          setCompletedOrders(data.orders || []);
        }
      } else {
        console.error('Failed to fetch orders:', data.error);
        // Keep arrays empty to show "no orders" message
        if (currentView === 'live') {
          setActiveOrders([]);
        } else {
          setCompletedOrders([]);
        }
      }
    } catch (error) {
      console.error('Failed to fetch orders:', error);
    } finally {
      setLoading(false);
    }
  };

  const getStatusColor = (status: string) => {
    switch (status.toLowerCase()) {
      case 'preparing':
        return '#ff9800';
      case 'on_the_way':
      case 'out_for_delivery':
        return '#2196f3';
      case 'delivered':
        return '#4caf50';
      case 'cancelled':
        return '#f44336';
      default:
        return '#757575';
    }
  };

  const formatStatus = (status: string) => {
    return status.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase());
  };

  const ordersToShow = currentView === 'live' ? activeOrders : completedOrders;

  return (
    <div style={{
      height: '100%',
      display: 'flex',
      flexDirection: 'column',
      overflow: 'hidden'
    }}>
      {/* Header */}
      <div style={{
        display: 'flex',
        justifyContent: 'space-between',
        alignItems: 'center',
        marginBottom: '20px'
      }}>
        <h2 style={{ color: '#e94560', margin: 0 }}>My Orders</h2>
        <button
          onClick={fetchOrders}
          disabled={loading}
          style={{
            backgroundColor: '#00d4aa',
            color: '#0a0a0a',
            border: 'none',
            padding: '8px 16px',
            borderRadius: '6px',
            cursor: loading ? 'not-allowed' : 'pointer'
          }}
        >
          {loading ? '...' : '🔄 Refresh'}
        </button>
      </div>

      {/* View Toggle */}
      <div style={{
        display: 'flex',
        marginBottom: '20px',
        backgroundColor: '#1a1a1a',
        borderRadius: '8px',
        padding: '4px'
      }}>
        <button
          onClick={() => setCurrentView('live')}
          style={{
            flex: 1,
            padding: '10px',
            backgroundColor: currentView === 'live' ? '#e94560' : 'transparent',
            color: '#fff',
            border: 'none',
            borderRadius: '6px',
            cursor: 'pointer'
          }}
        >
          📍 Live Orders ({activeOrders.length})
        </button>
        <button
          onClick={() => setCurrentView('completed')}
          style={{
            flex: 1,
            padding: '10px',
            backgroundColor: currentView === 'completed' ? '#e94560' : 'transparent',
            color: '#fff',
            border: 'none',
            borderRadius: '6px',
            cursor: 'pointer'
          }}
        >
          ✅ Completed ({completedOrders.length})
        </button>
      </div>

      {/* Orders List */}
      <div style={{
        flex: 1,
        overflowY: 'auto',
        paddingRight: '10px',
        marginTop: '20px'
      }}>
        {loading ? (
          <div style={{
            textAlign: 'center',
            padding: '40px',
            color: '#888'
          }}>
            Loading orders...
          </div>
        ) : ordersToShow.length === 0 ? (
          <div style={{
            textAlign: 'center',
            padding: '40px',
            color: '#888'
          }}>
            <div style={{ fontSize: '48px', marginBottom: '10px', color: '#8B5CF6' }}>📦</div>
            <div>No {currentView} orders found</div>
            <div style={{ fontSize: '14px', marginTop: '10px' }}>
              {currentView === 'live'
                ? 'Place an order through the chat to see it here'
                : 'Your completed orders will appear here'
              }
            </div>
          </div>
        ) : (
          <div style={{ display: 'flex', flexDirection: 'column', gap: '15px' }}>
            {ordersToShow.map((order) => (
              <div
                key={order.id}
                style={{
                  backgroundColor: '#1A1A1A',
                  border: '1px solid #374151',
                  borderRadius: '8px',
                  padding: '20px'
                }}
              >
                <div style={{
                  display: 'flex',
                  justifyContent: 'space-between',
                  alignItems: 'flex-start',
                  marginBottom: '15px'
                }}>
                  <div>
                    <h3 style={{
                      color: '#FFFFFF',
                      margin: '0 0 5px 0',
                      fontSize: '18px'
                    }}>
                      {order.platform} Order
                    </h3>
                    <div style={{
                      color: '#9CA3AF',
                      fontSize: '14px'
                    }}>
                      Order ID: {order.id}
                    </div>
                  </div>
                  <div style={{
                    backgroundColor: getStatusColor(order.status),
                    color: '#FFFFFF',
                    padding: '6px 14px',
                    borderRadius: '16px',
                    fontSize: '13px',
                    fontWeight: 'bold'
                  }}>
                    {formatStatus(order.status)}
                  </div>
                </div>

                {/* Order Details */}
                <div style={{ marginBottom: '15px' }}>
                  {order.items && (
                    <div style={{
                      color: '#FFFFFF',
                      marginBottom: '5px'
                    }}>
                      Items: {order.items.join(', ')}
                    </div>
                  )}
                  {order.amount && (
                    <div style={{
                      color: '#8B5CF6',
                      fontWeight: 'bold',
                      fontSize: '16px'
                    }}>
                      ₹{order.amount}
                    </div>
                  )}
                  {order.eta && currentView === 'live' && (
                    <div style={{
                      color: '#F59E0B',
                      fontSize: '14px',
                      marginTop: '5px'
                    }}>
                      ETA: {order.eta}
                    </div>
                  )}
                </div>

                {/* Actions */}
                <div style={{
                  display: 'flex',
                  gap: '10px'
                }}>
                  <button
                    style={{
                      backgroundColor: '#2A2A2A',
                      color: '#FFFFFF',
                      border: 'none',
                      padding: '10px 18px',
                      borderRadius: '6px',
                      cursor: 'pointer',
                      fontSize: '14px',
                      fontWeight: '500'
                    }}
                  >
                    📱 Track Details
                  </button>
                  {currentView === 'completed' && (
                    <button
                      style={{
                        backgroundColor: '#333',
                        color: '#fff',
                        border: 'none',
                        padding: '8px 16px',
                        borderRadius: '6px',
                        cursor: 'pointer',
                        fontSize: '12px'
                      }}
                    >
                      🔄 Reorder
                    </button>
                  )}
                </div>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Quick Order Button */}
      <div style={{
        position: 'fixed',
        bottom: '20px',
        right: '20px'
      }}>
        <button
          style={{
            backgroundColor: '#e94560',
            color: '#fff',
            border: 'none',
            borderRadius: '50%',
            width: '60px',
            height: '60px',
            fontSize: '24px',
            cursor: 'pointer',
            boxShadow: '0 4px 12px rgba(233, 69, 96, 0.3)'
          }}
          title="Quick Order"
        >
          +
        </button>
      </div>
    </div>
  );
};

export default OrdersTab;