import React, { useState, useEffect } from 'react';
import { getAuthToken } from '../utils/auth';
import { walletService } from '../services/walletService';
import type { WalletConnection } from '../types/wallet';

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
  // Blockchain fields
  use_blockchain?: boolean;
  stake_amount?: number;
  blockchain_expense_id?: string;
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
  const [walletConnection, setWalletConnection] = useState<WalletConnection | null>(null);

  useEffect(() => {
    fetchRequests();
    checkWalletConnection();
  }, [activeTab]);

  // Check wallet connection for blockchain approvals
  const checkWalletConnection = async () => {
    try {
      let connection = walletService.getConnection();
      if (!connection) {
        await walletService.initializeFromStorage();
        connection = walletService.getConnection();
      }
      setWalletConnection(connection);
    } catch (error) {
      console.error('Error checking wallet connection:', error);
    }
  };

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
          console.log('Pending requests API response:', data);
          console.log('First expense request:', data.expense_requests?.[0]);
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
      // Find the request to check if it's blockchain
      const request = expenseRequests.find(req => req.id === requestId);
      const isBlockchainExpense = request?.use_blockchain;

      if (isBlockchainExpense) {
        // Handle blockchain expense approval
        if (!walletConnection) {
          alert('Please connect your wallet to approve blockchain expenses');
          return;
        }

        // First approve in the backend to get transaction data
        const token = getAuthToken();
        const response = await fetch(`/api/setc/expense/stake`, {
          method: 'POST',
          headers: {
            'Authorization': `Bearer ${token}`,
            'Content-Type': 'application/json'
          },
          body: JSON.stringify({
            expense_id: request.blockchain_expense_id || request.expense_id,
            participant_wallet: walletConnection.address,
            stake_amount: request.stake_amount || 10.0
          })
        });

        if (response.ok) {
          const data = await response.json();
          if (data.success && data.tx_data && data.requires_user_signature) {
            // Send blockchain transaction
            try {
              const txResponse = await walletService.sendTransaction(data.tx_data);
              alert('Staking transaction sent! Waiting for confirmation...');
              
              const receipt = await txResponse.wait();
              if (receipt.status === 1) {
                // For blockchain expenses, update database after successful blockchain transaction
                try {
                  await approveExpenseInDatabase(requestId, true); // Bypass blockchain check
                } catch (dbError) {
                  console.warn('Database update failed after successful blockchain transaction:', dbError);
                  // Don't fail the whole process if database update fails
                }
                alert('Blockchain expense approved successfully! You have staked SETC tokens.');
                fetchRequests();
              } else {
                alert('Blockchain transaction failed. Please try again.');
              }
            } catch (txError: any) {
              console.error('Blockchain transaction error:', txError);
              if (txError.code === 4001) {
                alert('Transaction cancelled by user');
              } else {
                alert('Blockchain transaction failed: ' + txError.message);
              }
            }
          } else {
            alert(data.error || data.message || 'Failed to prepare staking transaction');
          }
        } else {
          alert('Failed to prepare blockchain staking');
        }
      } else {
        // Handle traditional expense approval
        await approveExpenseInDatabase(requestId);
        alert('Expense approved successfully!');
        fetchRequests();
      }
    } catch (error) {
      console.error('Failed to approve expense:', error);
      alert('Failed to approve expense');
    } finally {
      setProcessingRequest(null);
    }
  };

  const approveExpenseInDatabase = async (requestId: string, bypassBlockchainCheck = false) => {
    const token = getAuthToken();
    const response = await fetch(`/api/requests/expense/${requestId}/approve`, {
      method: 'POST',
      headers: {
        'Authorization': `Bearer ${token}`,
        'Content-Type': 'application/json'
      },
      body: JSON.stringify({
        bypass_blockchain_check: bypassBlockchainCheck
      })
    });

    if (!response.ok) {
      const errorData = await response.json().catch(() => ({}));
      
      // If this is a blockchain expense that should use staking
      if (errorData.blockchain_expense || errorData.requires_staking) {
        throw new Error('This is a blockchain expense that requires staking through MetaMask');
      }
      
      throw new Error('Failed to approve expense in database');
    }

    const data = await response.json();
    if (!data.success) {
      throw new Error(data.error || 'Failed to approve expense');
    }
  };

  const approveSettlementRequest = async (requestId: string) => {
    setProcessingRequest(requestId);
    try {
      // For settlements, we need blockchain transactions too
      if (!walletConnection) {
        alert('Please connect your wallet to approve settlement');
        return;
      }

      // Call settlement endpoint to get transaction data
      const token = getAuthToken();
      const response = await fetch(`/api/setc/expense/settle`, {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${token}`,
          'Content-Type': 'application/json'
        },
        body: JSON.stringify({
          expense_id: requestId, // Use request ID as expense ID for demo
          settler_wallet: walletConnection.address
        })
      });

      if (response.ok) {
        const data = await response.json();
        if (data.success && data.tx_data && data.requires_user_signature) {
          // Send blockchain transaction
          try {
            const txResponse = await walletService.sendTransaction(data.tx_data);
            alert('Settlement transaction sent! Waiting for confirmation...');
            
            const receipt = await txResponse.wait();
            if (receipt.status === 1) {
              // After successful blockchain transaction, approve in database
              try {
                await approveSettlementInDatabase(requestId, true); // Bypass blockchain check
              } catch (dbError) {
                console.warn('Database update failed after successful settlement transaction:', dbError);
              }
              alert('Settlement approved successfully! You earned SETC rewards.');
              fetchRequests();
            } else {
              alert('Settlement transaction failed. Please try again.');
            }
          } catch (txError: any) {
            console.error('Settlement transaction error:', txError);
            if (txError.code === 4001) {
              alert('Settlement transaction cancelled by user');
            } else {
              alert('Settlement transaction failed: ' + txError.message);
            }
          }
        } else {
          alert(data.error || data.message || 'Failed to prepare settlement transaction');
        }
      } else {
        alert('Failed to prepare settlement transaction');
      }
    } catch (error) {
      console.error('Failed to approve settlement:', error);
      alert('Failed to approve settlement');
    } finally {
      setProcessingRequest(null);
    }
  };

  const approveSettlementInDatabase = async (requestId: string, bypassBlockchainCheck = false) => {
    const token = getAuthToken();
    const response = await fetch(`/api/requests/settlement/${requestId}/approve`, {
      method: 'POST',
      headers: {
        'Authorization': `Bearer ${token}`,
        'Content-Type': 'application/json'
      },
      body: JSON.stringify({
        bypass_blockchain_check: bypassBlockchainCheck
      })
    });

    if (!response.ok) {
      throw new Error('Failed to approve settlement in database');
    }

    const data = await response.json();
    if (!data.success) {
      throw new Error(data.error || 'Failed to approve settlement');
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
                              <div style={{ display: 'flex', alignItems: 'center', gap: '10px', marginBottom: '8px' }}>
                                <div style={{ color: '#8B5CF6', fontWeight: 'bold', fontSize: '16px' }}>
                                  {request.expense_title}
                                </div>
                                {request.use_blockchain && (
                                  <div style={{ 
                                    backgroundColor: '#00d4aa', 
                                    color: '#0a0a0a', 
                                    padding: '4px 8px', 
                                    borderRadius: '4px', 
                                    fontSize: '12px',
                                    fontWeight: '600'
                                  }}>
                                    🔗 BLOCKCHAIN
                                  </div>
                                )}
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
                                {request.use_blockchain && request.stake_amount && (
                                  <div style={{ color: '#00d4aa' }}>
                                    Stake: {request.stake_amount} SETC
                                  </div>
                                )}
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
                              {processingRequest === request.id ? 'Processing...' : (request.use_blockchain ? 'Stake & Accept' : 'Accept')}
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