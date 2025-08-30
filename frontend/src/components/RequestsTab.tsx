import React, { useState, useEffect } from 'react';
import { getAuthToken } from '../utils/auth';

interface ExpenseRequest {
  id: string;
  type: 'expense_approval';
  expense_id: string;
  from_user_id: string;
  from_username: string;
  from_full_name: string;
  group_name: string;
  expense_title: string;
  expense_description: string;
  total_amount: number;
  your_share: number;
  created_at: string;
}

interface SettlementRequest {
  id: string;
  type: 'settlement';
  from_user_id: string;
  from_username: string;
  from_full_name: string;
  group_name: string;
  amount: number;
  created_at: string;
}

interface SentExpenseRequest {
  id: string;
  type: 'expense_approval';
  expense_id: string;
  to_user_id: string;
  to_username: string;
  to_full_name: string;
  group_name: string;
  expense_title: string;
  expense_description: string;
  total_amount: number;
  their_share: number;
  status: string;
  created_at: string;
  responded_at?: string;
}

interface SentSettlementRequest {
  id: string;
  type: 'settlement';
  to_user_id: string;
  to_username: string;
  to_full_name: string;
  group_name: string;
  amount: number;
  status: string;
  created_at: string;
  responded_at?: string;
}

const RequestsTab: React.FC = () => {
  const [activeTab, setActiveTab] = useState<'pending' | 'sent'>('pending');
  const [expenseRequests, setExpenseRequests] = useState<ExpenseRequest[]>([]);
  const [settlementRequests, setSettlementRequests] = useState<SettlementRequest[]>([]);
  const [sentExpenseRequests, setSentExpenseRequests] = useState<SentExpenseRequest[]>([]);
  const [sentSettlementRequests, setSentSettlementRequests] = useState<SentSettlementRequest[]>([]);
  const [loading, setLoading] = useState(false);
  const [processingRequest, setProcessingRequest] = useState<string | null>(null);

  useEffect(() => {
    fetchRequests();
  }, [activeTab]);

  const fetchRequests = async () => {
    setLoading(true);
    try {
      const token = getAuthToken();
      if (!token) return;

      if (activeTab === 'pending') {
        const response = await fetch('/api/requests/pending', {
          headers: {
            'Authorization': `Bearer ${token}`
          }
        });

        if (response.ok) {
          const data = await response.json();
          if (data.success) {
            setExpenseRequests(data.expense_requests || []);
            setSettlementRequests(data.settlement_requests || []);
          }
        }
      } else {
        const response = await fetch('/api/requests/sent', {
          headers: {
            'Authorization': `Bearer ${token}`
          }
        });

        if (response.ok) {
          const data = await response.json();
          if (data.success) {
            setSentExpenseRequests(data.sent_expense_requests || []);
            setSentSettlementRequests(data.sent_settlement_requests || []);
          }
        }
      }
    } catch (error) {
      console.error('Failed to fetch requests:', error);
    } finally {
      setLoading(false);
    }
  };

  const approveExpenseRequest = async (requestId: string) => {
    setProcessingRequest(requestId);
    try {
      const token = getAuthToken();
      const response = await fetch(`/api/requests/expense/${requestId}/approve`, {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${token}`,
          'Content-Type': 'application/json'
        }
      });

      if (response.ok) {
        const data = await response.json();
        if (data.success) {
          alert('Expense approved successfully!');
          fetchRequests(); // Refresh the list
        } else {
          alert(data.error || 'Failed to approve expense');
        }
      } else {
        alert('Failed to approve expense');
      }
    } catch (error) {
      console.error('Failed to approve expense:', error);
      alert('Failed to approve expense');
    } finally {
      setProcessingRequest(null);
    }
  };

  const approveSettlementRequest = async (requestId: string) => {
    setProcessingRequest(requestId);
    try {
      const token = getAuthToken();
      const response = await fetch(`/api/requests/settlement/${requestId}/approve`, {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${token}`,
          'Content-Type': 'application/json'
        }
      });

      if (response.ok) {
        const data = await response.json();
        if (data.success) {
          alert('Settlement approved successfully!');
          fetchRequests(); // Refresh the list
        } else {
          alert(data.error || 'Failed to approve settlement');
        }
      } else {
        alert('Failed to approve settlement');
      }
    } catch (error) {
      console.error('Failed to approve settlement:', error);
      alert('Failed to approve settlement');
    } finally {
      setProcessingRequest(null);
    }
  };

  const cancelExpenseRequest = async (expenseId: string) => {
    if (!confirm('Are you sure you want to cancel this expense and all its pending requests?')) {
      return;
    }

    try {
      const token = getAuthToken();
      const response = await fetch(`/api/requests/expense/${expenseId}/cancel`, {
        method: 'DELETE',
        headers: {
          'Authorization': `Bearer ${token}`
        }
      });

      if (response.ok) {
        const data = await response.json();
        if (data.success) {
          alert(data.message);
          fetchRequests(); // Refresh the list
        } else {
          alert(data.error || 'Failed to cancel expense');
        }
      } else {
        alert('Failed to cancel expense');
      }
    } catch (error) {
      console.error('Failed to cancel expense:', error);
      alert('Failed to cancel expense');
    }
  };

  return (
    <div style={{
      height: '100%',
      display: 'flex',
      flexDirection: 'column',
      overflow: 'hidden',
      color: '#fff'
    }}>
      <h2 style={{ color: '#8B5CF6', marginBottom: '20px', fontSize: '1.8rem' }}>Requests & Approvals</h2>

      {/* Tabs */}
      <div style={{
        display: 'flex',
        borderBottom: '1px solid #374151',
        marginBottom: '20px'
      }}>
        <button
          onClick={() => setActiveTab('pending')}
          style={{
            backgroundColor: activeTab === 'pending' ? '#8B5CF6' : 'transparent',
            color: '#FFFFFF',
            border: 'none',
            padding: '12px 24px',
            cursor: 'pointer',
            borderBottom: activeTab === 'pending' ? '2px solid #8B5CF6' : '2px solid transparent',
            fontSize: '16px',
            fontWeight: '500'
          }}
        >
          Pending Approvals
        </button>
        <button
          onClick={() => setActiveTab('sent')}
          style={{
            backgroundColor: activeTab === 'sent' ? '#8B5CF6' : 'transparent',
            color: '#FFFFFF',
            border: 'none',
            padding: '12px 24px',
            cursor: 'pointer',
            borderBottom: activeTab === 'sent' ? '2px solid #8B5CF6' : '2px solid transparent',
            fontSize: '16px',
            fontWeight: '500'
          }}
        >
          Sent Requests
        </button>
      </div>

      {/* Content */}
      <div style={{
        flex: 1,
        overflowY: 'auto',
        paddingRight: '10px'
      }}>
        {loading ? (
          <div style={{ textAlign: 'center', padding: '40px', color: '#888' }}>
            Loading requests...
          </div>
        ) : (
          <>
            {activeTab === 'pending' && (
              <div>
                {/* Pending Expense Requests */}
                {expenseRequests.length > 0 && (
                  <div style={{ marginBottom: '30px' }}>
                    <h3 style={{ color: '#8B5CF6', marginBottom: '15px', fontSize: '1.4rem' }}>
                      Expense Approvals ({expenseRequests.length})
                    </h3>
                    <div style={{ display: 'flex', flexDirection: 'column', gap: '15px' }}>
                      {expenseRequests.map(request => (
                        <div
                          key={request.id}
                          style={{
                            backgroundColor: '#0F0F0F',
                            padding: '20px',
                            borderRadius: '8px',
                            border: '1px solid #374151'
                          }}
                        >
                          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
                            <div style={{ flex: 1 }}>
                              <div style={{ color: '#8B5CF6', fontWeight: 'bold', fontSize: '16px' }}>
                                {request.expense_title}
                              </div>
                              <div style={{ color: '#9CA3AF', marginBottom: '8px' }}>
                                {request.expense_description}
                              </div>
                              <div style={{ color: '#A78BFA', fontSize: '14px', marginBottom: '8px' }}>
                                From: {request.from_full_name || request.from_username} in {request.group_name}
                              </div>
                              <div style={{ display: 'flex', gap: '20px', marginBottom: '10px' }}>
                                <div style={{ color: '#fff' }}>
                                  Total: ₹{request.total_amount.toFixed(2)}
                                </div>
                                <div style={{ color: '#e94560' }}>
                                  Your Share: ₹{request.your_share.toFixed(2)}
                                </div>
                              </div>
                              <div style={{ color: '#666', fontSize: '12px' }}>
                                {new Date(request.created_at).toLocaleDateString()}
                              </div>
                            </div>
                            <button
                              onClick={() => approveExpenseRequest(request.id)}
                              disabled={processingRequest === request.id}
                              style={{
                                backgroundColor: '#00d4aa',
                                color: '#0a0a0a',
                                border: 'none',
                                padding: '10px 20px',
                                borderRadius: '6px',
                                cursor: processingRequest === request.id ? 'not-allowed' : 'pointer',
                                fontWeight: 'bold'
                              }}
                            >
                              {processingRequest === request.id ? 'Processing...' : 'Accept'}
                            </button>
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>
                )}

                {/* Pending Settlement Requests */}
                {settlementRequests.length > 0 && (
                  <div>
                    <h3 style={{ color: '#00d4aa', marginBottom: '15px' }}>
                      🤝 Settlement Requests ({settlementRequests.length})
                    </h3>
                    <div style={{ display: 'flex', flexDirection: 'column', gap: '15px' }}>
                      {settlementRequests.map(request => (
                        <div
                          key={request.id}
                          style={{
                            backgroundColor: '#0a0a0a',
                            padding: '20px',
                            borderRadius: '8px',
                            border: '1px solid #333'
                          }}
                        >
                          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
                            <div style={{ flex: 1 }}>
                              <div style={{ color: '#e94560', fontWeight: 'bold', fontSize: '16px' }}>
                                Settlement Request
                              </div>
                              <div style={{ color: '#00d4aa', fontSize: '14px', marginBottom: '8px' }}>
                                From: {request.from_full_name || request.from_username} in {request.group_name}
                              </div>
                              <div style={{ color: '#fff', marginBottom: '10px' }}>
                                Amount: ₹{request.amount.toFixed(2)}
                              </div>
                              <div style={{ color: '#666', fontSize: '12px' }}>
                                {new Date(request.created_at).toLocaleDateString()}
                              </div>
                            </div>
                            <button
                              onClick={() => approveSettlementRequest(request.id)}
                              disabled={processingRequest === request.id}
                              style={{
                                backgroundColor: '#00d4aa',
                                color: '#0a0a0a',
                                border: 'none',
                                padding: '10px 20px',
                                borderRadius: '6px',
                                cursor: processingRequest === request.id ? 'not-allowed' : 'pointer',
                                fontWeight: 'bold'
                              }}
                            >
                              {processingRequest === request.id ? 'Processing...' : 'Accept'}
                            </button>
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>
                )}

                {expenseRequests.length === 0 && settlementRequests.length === 0 && (
                  <div style={{ textAlign: 'center', color: '#888', padding: '40px' }}>
                    No pending requests! 🎉
                  </div>
                )}
              </div>
            )}

            {activeTab === 'sent' && (
              <div>
                {/* Sent Expense Requests */}
                {sentExpenseRequests.length > 0 && (
                  <div style={{ marginBottom: '30px' }}>
                    <h3 style={{ color: '#00d4aa', marginBottom: '15px' }}>
                      📤 Sent Expense Requests ({sentExpenseRequests.length})
                    </h3>
                    <div style={{ display: 'flex', flexDirection: 'column', gap: '15px' }}>
                      {sentExpenseRequests.map(request => (
                        <div
                          key={request.id}
                          style={{
                            backgroundColor: '#0a0a0a',
                            padding: '20px',
                            borderRadius: '8px',
                            border: '1px solid #333'
                          }}
                        >
                          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
                            <div style={{ flex: 1 }}>
                              <div style={{ color: '#e94560', fontWeight: 'bold', fontSize: '16px' }}>
                                {request.expense_title}
                              </div>
                              <div style={{ color: '#888', marginBottom: '8px' }}>
                                {request.expense_description}
                              </div>
                              <div style={{ color: '#00d4aa', fontSize: '14px', marginBottom: '8px' }}>
                                To: {request.to_full_name || request.to_username} in {request.group_name}
                              </div>
                              <div style={{ display: 'flex', gap: '20px', marginBottom: '10px' }}>
                                <div style={{ color: '#fff' }}>
                                  Total: ₹{request.total_amount.toFixed(2)}
                                </div>
                                <div style={{ color: '#e94560' }}>
                                  Their Share: ₹{request.their_share.toFixed(2)}
                                </div>
                              </div>
                              <div style={{
                                display: 'flex',
                                alignItems: 'center',
                                gap: '10px',
                                marginBottom: '8px'
                              }}>
                                <div style={{
                                  backgroundColor: request.status === 'accepted' ? '#00d4aa' : '#f39c12',
                                  color: '#0a0a0a',
                                  padding: '4px 8px',
                                  borderRadius: '4px',
                                  fontSize: '12px',
                                  fontWeight: 'bold'
                                }}>
                                  {request.status.toUpperCase()}
                                </div>
                              </div>
                              <div style={{ color: '#666', fontSize: '12px' }}>
                                Created: {new Date(request.created_at).toLocaleDateString()}
                                {request.responded_at && (
                                  <> • Responded: {new Date(request.responded_at).toLocaleDateString()}</>
                                )}
                              </div>
                            </div>
                            {request.status === 'pending' && (
                              <button
                                onClick={() => cancelExpenseRequest(request.expense_id)}
                                style={{
                                  backgroundColor: '#e74c3c',
                                  color: '#fff',
                                  border: 'none',
                                  padding: '8px 16px',
                                  borderRadius: '6px',
                                  cursor: 'pointer',
                                  fontSize: '12px'
                                }}
                              >
                                Cancel
                              </button>
                            )}
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>
                )}

                {/* Sent Settlement Requests */}
                {sentSettlementRequests.length > 0 && (
                  <div>
                    <h3 style={{ color: '#00d4aa', marginBottom: '15px' }}>
                      📤 Sent Settlement Requests ({sentSettlementRequests.length})
                    </h3>
                    <div style={{ display: 'flex', flexDirection: 'column', gap: '15px' }}>
                      {sentSettlementRequests.map(request => (
                        <div
                          key={request.id}
                          style={{
                            backgroundColor: '#0a0a0a',
                            padding: '20px',
                            borderRadius: '8px',
                            border: '1px solid #333'
                          }}
                        >
                          <div>
                            <div style={{ color: '#e94560', fontWeight: 'bold', fontSize: '16px' }}>
                              Settlement Request
                            </div>
                            <div style={{ color: '#00d4aa', fontSize: '14px', marginBottom: '8px' }}>
                              To: {request.to_full_name || request.to_username} in {request.group_name}
                            </div>
                            <div style={{ color: '#fff', marginBottom: '10px' }}>
                              Amount: ₹{request.amount.toFixed(2)}
                            </div>
                            <div style={{
                              display: 'flex',
                              alignItems: 'center',
                              gap: '10px',
                              marginBottom: '8px'
                            }}>
                              <div style={{
                                backgroundColor: request.status === 'accepted' ? '#00d4aa' : '#f39c12',
                                color: '#0a0a0a',
                                padding: '4px 8px',
                                borderRadius: '4px',
                                fontSize: '12px',
                                fontWeight: 'bold'
                              }}>
                                {request.status.toUpperCase()}
                              </div>
                            </div>
                            <div style={{ color: '#666', fontSize: '12px' }}>
                              Created: {new Date(request.created_at).toLocaleDateString()}
                              {request.responded_at && (
                                <> • Responded: {new Date(request.responded_at).toLocaleDateString()}</>
                              )}
                            </div>
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>
                )}

                {sentExpenseRequests.length === 0 && sentSettlementRequests.length === 0 && (
                  <div style={{ textAlign: 'center', color: '#888', padding: '40px' }}>
                    No sent requests yet.
                  </div>
                )}
              </div>
            )}
          </>
        )}
      </div>
    </div>
  );
};

export default RequestsTab;