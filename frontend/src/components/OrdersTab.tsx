import React, { useState, useEffect } from 'react';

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
      const endpoint = currentView === 'live' ? '/api/orders/live' : '/api/orders/completed';
      const response = await fetch(endpoint, {
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${localStorage.getItem('access_token')}`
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
    <div style={{ padding: '20px' }}>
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
          <div style={{ fontSize: '48px', marginBottom: '10px' }}>📦</div>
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
                backgroundColor: '#1a1a1a',
                border: '1px solid #333',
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
                    color: '#fff',
                    margin: '0 0 5px 0',
                    fontSize: '18px'
                  }}>
                    {order.platform} Order
                  </h3>
                  <div style={{
                    color: '#888',
                    fontSize: '14px'
                  }}>
                    Order ID: {order.id}
                  </div>
                </div>
                <div style={{
                  backgroundColor: getStatusColor(order.status),
                  color: '#fff',
                  padding: '4px 12px',
                  borderRadius: '16px',
                  fontSize: '12px',
                  fontWeight: 'bold'
                }}>
                  {formatStatus(order.status)}
                </div>
              </div>

              {/* Order Details */}
              <div style={{ marginBottom: '15px' }}>
                {order.items && (
                  <div style={{
                    color: '#fff',
                    marginBottom: '5px'
                  }}>
                    Items: {order.items.join(', ')}
                  </div>
                )}
                {order.amount && (
                  <div style={{
                    color: '#00d4aa',
                    fontWeight: 'bold'
                  }}>
                    ₹{order.amount}
                  </div>
                )}
                {order.eta && currentView === 'live' && (
                  <div style={{
                    color: '#ff9800',
                    fontSize: '14px',
                    marginTop: '5px'
                  }}>
                    ⏰ ETA: {order.eta}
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
                    backgroundColor: '#333',
                    color: '#fff',
                    border: 'none',
                    padding: '8px 16px',
                    borderRadius: '6px',
                    cursor: 'pointer',
                    fontSize: '12px'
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