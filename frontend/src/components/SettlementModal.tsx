import React, { useState, useEffect } from 'react';
import { getAuthToken } from '../utils/auth';
import { walletService } from '../services/walletService';
import type { WalletConnection } from '../types/wallet';

interface SettlementModalProps {
  isOpen: boolean;
  onClose: () => void;
  groupId: string;
  groupName: string;
  onSettlementCreated?: () => void;
}

interface GroupMember {
  user_id: string;
  username: string;
  full_name?: string;
  balance: number; // How much they owe or are owed
}

const SettlementModal: React.FC<SettlementModalProps> = ({ 
  isOpen, 
  onClose, 
  groupId, 
  groupName,
  onSettlementCreated 
}) => {
  const [selectedMember, setSelectedMember] = useState('');
  const [amount, setAmount] = useState('');
  const [groupMembers, setGroupMembers] = useState<GroupMember[]>([]);
  const [loading, setLoading] = useState(false);
  
  // Blockchain Integration
  const [settlementType, setSettlementType] = useState<'traditional' | 'blockchain' | 'liquidation'>('traditional');
  const [walletConnection, setWalletConnection] = useState<WalletConnection | null>(null);
  const [blockchainExpenses, setBlockchainExpenses] = useState<any[]>([]);
  const [selectedBlockchainExpense, setSelectedBlockchainExpense] = useState('');
  const [defaultedExpenses, setDefaultedExpenses] = useState<any[]>([]);
  const [selectedDefaultedExpense, setSelectedDefaultedExpense] = useState('');

  useEffect(() => {
    if (isOpen && groupId) {
      fetchGroupBalances();
      checkWalletConnection();
      if (settlementType === 'blockchain') {
        fetchBlockchainExpenses();
      } else if (settlementType === 'liquidation') {
        fetchDefaultedExpenses();
      }
    }
  }, [isOpen, groupId, settlementType]);

  // Check wallet connection for blockchain settlements
  const checkWalletConnection = async () => {
    try {
      const connection = walletService.getConnection();
      setWalletConnection(connection);
    } catch (error) {
      console.error('Error checking wallet connection:', error);
    }
  };

  // Fetch blockchain expenses for settlement
  const fetchBlockchainExpenses = async () => {
    try {
      // TODO: Create endpoint to fetch user's blockchain expenses
      // For now, we'll simulate some blockchain expenses
      const mockExpenses = [
        {
          id: '1',
          description: 'Dinner at restaurant',
          amount: 250,
          stakeAmount: 10,
          deadline: Date.now() + 24 * 60 * 60 * 1000, // 24 hours from now
          status: 'active'
        }
      ];
      setBlockchainExpenses(mockExpenses);
    } catch (error) {
      console.error('Error fetching blockchain expenses:', error);
    }
  };

  // Fetch defaulted expenses for liquidation
  const fetchDefaultedExpenses = async () => {
    try {
      const response = await fetch('/api/setc/expenses/defaulted', {
        headers: {
          'Authorization': `Bearer ${getAuthToken()}`
        }
      });

      if (response.ok) {
        const data = await response.json();
        if (data.success) {
          setDefaultedExpenses(data.expenses || []);
        }
      } else {
        // Fallback to mock data for demonstration
        const mockDefaultedExpenses = [
          {
            id: '2',
            description: 'Overdue lunch expense',
            amount: 150,
            stakeAmount: 15,
            deadline: Date.now() - 12 * 60 * 60 * 1000, // 12 hours ago
            creator: '0x1234...5678',
            status: 'defaulted',
            liquidationReward: 3 // 20% of stake amount
          }
        ];
        setDefaultedExpenses(mockDefaultedExpenses);
      }
    } catch (error) {
      console.error('Error fetching defaulted expenses:', error);
      // Fallback to mock data
      const mockDefaultedExpenses = [
        {
          id: '2',
          description: 'Overdue lunch expense',
          amount: 150,
          stakeAmount: 15,
          deadline: Date.now() - 12 * 60 * 60 * 1000,
          creator: '0x1234...5678',
          status: 'defaulted',
          liquidationReward: 3
        }
      ];
      setDefaultedExpenses(mockDefaultedExpenses);
    }
  };

  const fetchGroupBalances = async () => {
    try {
      // Get current user ID from token
      const token = getAuthToken();
      const userData = localStorage.getItem('user_data');
      let currentUserId = null;
      
      if (userData) {
        try {
          const user = JSON.parse(userData);
          currentUserId = user.user_id;
        } catch (e) {
          console.error('Failed to parse user data');
        }
      }

      // Get group members
      const membersResponse = await fetch(`/api/groups/${groupId}/members`, {
        headers: {
          'Authorization': `Bearer ${token}`
        }
      });

      if (membersResponse.ok) {
        const membersData = await membersResponse.json();
        if (membersData.success) {
          // Filter out current user and set balance to 0 for remaining members
          const membersWithBalance = membersData.members
            .filter((member: any) => member.user_id !== currentUserId)
            .map((member: any) => ({
              ...member,
              balance: 0 // This would be calculated from actual expenses
            }));
          setGroupMembers(membersWithBalance);
        }
      }
    } catch (error) {
      console.error('Failed to fetch group balances:', error);
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    
    if (settlementType === 'liquidation') {
      // Handle liquidation of defaulted expenses
      if (!walletConnection) {
        alert('Please connect your wallet for liquidation');
        return;
      }

      if (!selectedDefaultedExpense) {
        alert('Please select a defaulted expense to liquidate');
        return;
      }

      setLoading(true);

      try {
        const liquidationData = {
          expense_id: parseInt(selectedDefaultedExpense),
          liquidator_wallet: walletConnection.address
        };

        const response = await fetch('/api/setc/expense/liquidate', {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
            'Authorization': `Bearer ${getAuthToken()}`
          },
          body: JSON.stringify(liquidationData)
        });

        if (response.ok) {
          const data = await response.json();
          if (data.success && data.tx_data && data.requires_user_signature) {
            // Backend prepared liquidation transaction data, now send to user's wallet for signing
            try {
              // Send transaction using wallet service
              const txResponse = await walletService.sendTransaction(data.tx_data);

              // Wait for transaction confirmation
              alert('Liquidation transaction sent! Waiting for confirmation...');
              const receipt = await txResponse.wait();

              if (receipt.status === 1) {
                const expense = defaultedExpenses.find(e => e.id === selectedDefaultedExpense);
                alert(`Liquidation successful! You earned ${expense?.liquidationReward || 0} SETC as liquidation reward.`);
                onSettlementCreated?.();
                onClose();
                resetForm();
              } else {
                alert('Liquidation transaction failed. Please try again.');
              }
            } catch (txError: any) {
              console.error('Liquidation transaction error:', txError);
              if (txError.code === 4001) {
                alert('Liquidation transaction cancelled by user');
              } else if (txError.code === -32603) {
                alert('Liquidation transaction failed: ' + (txError.data?.message || txError.message));
              } else {
                alert('Liquidation transaction failed: ' + txError.message);
              }
            }
          } else if (data.success) {
            // Fallback for non-transaction responses
            const expense = defaultedExpenses.find(e => e.id === selectedDefaultedExpense);
            alert(`Liquidation successful! You earned ${expense?.liquidationReward || 0} SETC as liquidation reward.`);
            onSettlementCreated?.();
            onClose();
            resetForm();
          } else {
            alert(data.error || data.message || 'Failed to liquidate defaulted expense');
          }
        } else {
          alert('Failed to liquidate defaulted expense');
        }
      } catch (error) {
        console.error('Failed to liquidate expense:', error);
        alert('Failed to liquidate expense');
      } finally {
        setLoading(false);
      }
    } else if (settlementType === 'blockchain') {
      // Handle blockchain settlement
      if (!walletConnection) {
        alert('Please connect your wallet for blockchain settlements');
        return;
      }

      if (!selectedBlockchainExpense) {
        alert('Please select a blockchain expense to settle');
        return;
      }

      setLoading(true);

      try {
        const blockchainSettlementData = {
          expense_id: parseInt(selectedBlockchainExpense),
          settler_wallet: walletConnection.address
        };

        const response = await fetch('/api/setc/expense/settle', {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
            'Authorization': `Bearer ${getAuthToken()}`
          },
          body: JSON.stringify(blockchainSettlementData)
        });

        if (response.ok) {
          const data = await response.json();
          if (data.success && data.tx_data && data.requires_user_signature) {
            // Backend prepared settlement transaction data, now send to user's wallet for signing
            try {
              // Send transaction using wallet service
              const txResponse = await walletService.sendTransaction(data.tx_data);

              // Wait for transaction confirmation
              alert('Settlement transaction sent! Waiting for confirmation...');
              const receipt = await txResponse.wait();

              if (receipt.status === 1) {
                alert('Blockchain expense settled successfully! You earned SETC rewards.');
                onSettlementCreated?.();
                onClose();
                resetForm();
              } else {
                alert('Settlement transaction failed. Please try again.');
              }
            } catch (txError: any) {
              console.error('Settlement transaction error:', txError);
              if (txError.code === 4001) {
                alert('Settlement transaction cancelled by user');
              } else if (txError.code === -32603) {
                alert('Settlement transaction failed: ' + (txError.data?.message || txError.message));
              } else {
                alert('Settlement transaction failed: ' + txError.message);
              }
            }
          } else if (data.success) {
            // Fallback for non-transaction responses
            alert('Expense settled successfully!');
            onSettlementCreated?.();
            onClose();
            resetForm();
          } else {
            alert(data.error || data.message || 'Failed to settle blockchain expense');
          }
        } else {
          alert('Failed to settle blockchain expense');
        }
      } catch (error) {
        console.error('Failed to settle blockchain expense:', error);
        alert('Failed to settle blockchain expense');
      } finally {
        setLoading(false);
      }
    } else {
      // Handle traditional settlement
      const settlementAmount = parseFloat(amount);
      if (!settlementAmount || settlementAmount <= 0) {
        alert('Please enter a valid amount');
        return;
      }

      if (!selectedMember) {
        alert('Please select a member to settle with');
        return;
      }

      setLoading(true);

      try {
        const settlementRequestData = {
          to_user_id: selectedMember,
          amount: settlementAmount,
          group_id: groupId
        };

        const response = await fetch('/api/settlements/request', {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
            'Authorization': `Bearer ${getAuthToken()}`
          },
          body: JSON.stringify(settlementRequestData)
        });

        if (response.ok) {
          const data = await response.json();
          if (data.success) {
            alert('Settlement request sent successfully! The other party needs to approve it.');
            onSettlementCreated?.();
            onClose();
            resetForm();
          } else {
            alert(data.error || 'Failed to send settlement request');
          }
        } else {
          alert('Failed to send settlement request');
        }
      } catch (error) {
        console.error('Failed to create settlement:', error);
        alert('Failed to create settlement');
      } finally {
        setLoading(false);
      }
    }
  };

  const resetForm = () => {
    setSelectedMember('');
    setAmount('');
    setSelectedBlockchainExpense('');
    setSelectedDefaultedExpense('');
    setSettlementType('traditional');
  };

  const suggestSettlementAmount = (member: GroupMember) => {
    // In a real app, this would calculate the actual balance
    // For now, we'll just suggest a round number
    setAmount('100.00');
  };

  if (!isOpen) return null;

  // Determine if form is valid based on settlement type
  const isFormValid = () => {
    if (settlementType === 'traditional') {
      return selectedMember && amount && parseFloat(amount) > 0;
    } else if (settlementType === 'blockchain') {
      return walletConnection && selectedBlockchainExpense;
    } else if (settlementType === 'liquidation') {
      return walletConnection && selectedDefaultedExpense;
    }
    return false;
  };

  return (
    <div style={{
      position: 'fixed',
      top: 0,
      left: 0,
      right: 0,
      bottom: 0,
      backgroundColor: 'rgba(0, 0, 0, 0.8)',
      display: 'flex',
      justifyContent: 'center',
      alignItems: 'center',
      zIndex: 1000
    }}>
      <div style={{
        backgroundColor: '#1a1a1a',
        padding: '30px',
        borderRadius: '8px',
        width: '400px',
        maxWidth: '90vw',
        border: '1px solid #333'
      }}>
        <h3 style={{ color: '#e94560', marginTop: 0, marginBottom: '20px' }}>
          Send Settlement Request in {groupName}
        </h3>
        
        <form onSubmit={handleSubmit}>
          {/* Settlement Type Selection */}
          <div style={{ marginBottom: '25px', padding: '15px', border: '1px solid #444', borderRadius: '8px', backgroundColor: '#0f0f0f' }}>
            <label style={{ 
              display: 'block', 
              color: '#fff', 
              marginBottom: '12px',
              fontSize: '16px',
              fontWeight: '600'
            }}>
              Settlement Type
            </label>
            <div style={{ display: 'flex', gap: '15px', flexWrap: 'wrap' }}>
              <label style={{ display: 'flex', alignItems: 'center', gap: '8px', color: '#fff', cursor: 'pointer' }}>
                <input
                  type="radio"
                  value="traditional"
                  checked={settlementType === 'traditional'}
                  onChange={(e) => setSettlementType(e.target.value as 'traditional')}
                  style={{ width: '16px', height: '16px' }}
                />
                <span>💰 Traditional Settlement</span>
                <span style={{ fontSize: '12px', color: '#888' }}>(Group members)</span>
              </label>
              <label style={{ display: 'flex', alignItems: 'center', gap: '8px', color: '#fff', cursor: 'pointer' }}>
                <input
                  type="radio"
                  value="blockchain"
                  checked={settlementType === 'blockchain'}
                  onChange={(e) => setSettlementType(e.target.value as 'blockchain')}
                  style={{ width: '16px', height: '16px' }}
                />
                <span>🔗 Blockchain Settlement</span>
                <span style={{ fontSize: '12px', color: '#888' }}>(SETC expenses)</span>
              </label>
              <label style={{ display: 'flex', alignItems: 'center', gap: '8px', color: '#fff', cursor: 'pointer' }}>
                <input
                  type="radio"
                  value="liquidation"
                  checked={settlementType === 'liquidation'}
                  onChange={(e) => setSettlementType(e.target.value as 'liquidation')}
                  style={{ width: '16px', height: '16px' }}
                />
                <span>⚡ Liquidate Defaulted</span>
                <span style={{ fontSize: '12px', color: '#888' }}>(Earn rewards)</span>
              </label>
            </div>

            {(settlementType === 'blockchain' || settlementType === 'liquidation') && (
              <div style={{ marginTop: '15px', padding: '10px', backgroundColor: '#1a1a1a', borderRadius: '4px' }}>
                {walletConnection ? (
                  <div style={{ color: '#10B981', fontSize: '14px' }}>
                    ✅ Wallet connected: {walletConnection.address.slice(0, 6)}...{walletConnection.address.slice(-4)}
                  </div>
                ) : (
                  <div style={{ color: '#EF4444', fontSize: '14px' }}>
                    ❌ Please connect your wallet for {settlementType === 'blockchain' ? 'blockchain settlements' : 'liquidation'}
                  </div>
                )}
              </div>
            )}
          </div>

          {settlementType === 'traditional' && (
            <>
              {/* Member Selection */}
              <div style={{ marginBottom: '20px' }}>
                <label style={{ 
                  display: 'block', 
                  color: '#fff', 
                  marginBottom: '8px',
                  fontSize: '14px'
                }}>
                  Settle with *
                </label>
                <select
                  value={selectedMember}
                  onChange={(e) => setSelectedMember(e.target.value)}
                  style={{
                    width: '100%',
                    padding: '12px',
                    backgroundColor: '#0a0a0a',
                    border: '1px solid #333',
                    borderRadius: '4px',
                    color: '#fff',
                    fontSize: '14px'
                  }}
                  required
                >
                  <option value="">Select a member...</option>
                  {groupMembers.map(member => (
                    <option key={member.user_id} value={member.user_id}>
                      {member.full_name || member.username}
                      {member.balance !== 0 && ` (Balance: ₹${Math.abs(member.balance)})`}
                    </option>
                  ))}
                </select>
              </div>

              {/* Amount */}
              <div style={{ marginBottom: '20px' }}>
                <label style={{ 
                  display: 'block', 
                  color: '#fff', 
                  marginBottom: '8px',
                  fontSize: '14px'
                }}>
                  Settlement Amount (₹) *
                </label>
                <input
                  type="number"
                  step="0.01"
                  min="0"
                  value={amount}
                  onChange={(e) => setAmount(e.target.value)}
                  style={{
                    width: '100%',
                    padding: '12px',
                    backgroundColor: '#0a0a0a',
                    border: '1px solid #333',
                    borderRadius: '4px',
                    color: '#fff',
                    fontSize: '14px'
                  }}
                  placeholder="Enter amount..."
                  required
                />
              </div>

              {/* Quick Amount Suggestions */}
              <div style={{ marginBottom: '20px' }}>
                <label style={{ 
                  display: 'block', 
                  color: '#888', 
                  marginBottom: '8px',
                  fontSize: '12px'
                }}>
                  Quick amounts:
                </label>
                <div style={{ display: 'flex', gap: '8px', flexWrap: 'wrap' }}>
                  {[50, 100, 200, 500, 1000].map(amt => (
                    <button
                      key={amt}
                      type="button"
                      onClick={() => setAmount(amt.toString())}
                      style={{
                        backgroundColor: '#333',
                        color: '#fff',
                        border: 'none',
                        padding: '6px 12px',
                        borderRadius: '4px',
                        fontSize: '12px',
                        cursor: 'pointer'
                      }}
                    >
                      ₹{amt}
                    </button>
                  ))}
                </div>
              </div>

              {/* Settlement Info */}
              <div style={{
                backgroundColor: '#0a0a0a',
                padding: '15px',
                borderRadius: '4px',
                marginBottom: '20px',
                border: '1px solid #333'
              }}>
                <div style={{ color: '#888', fontSize: '12px', marginBottom: '8px' }}>
                  How settlements work:
                </div>
                <ul style={{ 
                  color: '#fff', 
                  fontSize: '12px',
                  margin: 0,
                  paddingLeft: '16px'
                }}>
                  <li>You create a settlement request</li>
                  <li>The other person gets notified</li>
                  <li>Both parties must confirm the settlement</li>
                  <li>Once confirmed, balances are updated</li>
                </ul>
              </div>

              {/* Preview */}
              {selectedMember && amount && (
                <div style={{
                  backgroundColor: '#0a0a0a',
                  padding: '15px',
                  borderRadius: '4px',
                  marginBottom: '20px'
                }}>
                  <div style={{ color: '#00d4aa', fontSize: '14px', marginBottom: '5px' }}>
                    Settlement Preview:
                  </div>
                  <div style={{ color: '#fff', fontSize: '14px' }}>
                    You are settling ₹{amount} with{' '}
                    {groupMembers.find(m => m.user_id === selectedMember)?.full_name ||
                     groupMembers.find(m => m.user_id === selectedMember)?.username}
                  </div>
                </div>
              )}
            </>
          )}

          {settlementType === 'blockchain' && (
            <>
              {/* Blockchain Settlement Section */}
              <div style={{ marginBottom: '20px' }}>
                <label style={{ 
                  display: 'block', 
                  color: '#fff', 
                  marginBottom: '8px',
                  fontSize: '14px'
                }}>
                  Select Blockchain Expense to Settle *
                </label>
                <select
                  value={selectedBlockchainExpense}
                  onChange={(e) => setSelectedBlockchainExpense(e.target.value)}
                  style={{
                    width: '100%',
                    padding: '12px',
                    backgroundColor: '#0a0a0a',
                    border: '1px solid #333',
                    borderRadius: '4px',
                    color: '#fff',
                    fontSize: '14px'
                  }}
                  disabled={!walletConnection}
                >
                  <option value="">Choose blockchain expense...</option>
                  {blockchainExpenses.map(expense => (
                    <option key={expense.id} value={expense.id}>
                      {expense.description} - ₹{expense.amount} (Stake: {expense.stakeAmount} SETC)
                    </option>
                  ))}
                </select>
                {!walletConnection && (
                  <div style={{ color: '#EF4444', fontSize: '12px', marginTop: '5px' }}>
                    Connect your wallet to see available blockchain expenses
                  </div>
                )}
              </div>

              {/* Blockchain Settlement Info */}
              <div style={{
                backgroundColor: '#0a0a0a',
                padding: '15px',
                borderRadius: '4px',
                marginBottom: '20px',
                border: '1px solid #333'
              }}>
                <div style={{ color: '#888', fontSize: '12px', marginBottom: '8px' }}>
                  How blockchain settlements work:
                </div>
                <ul style={{ 
                  color: '#fff', 
                  fontSize: '12px',
                  margin: 0,
                  paddingLeft: '16px',
                  lineHeight: '1.4'
                }}>
                  <li>🏆 Settle before deadline to earn bonus rewards</li>
                  <li>💰 Get your staked SETC tokens back + rewards</li>
                  <li>⏰ Settling early earns higher rewards</li>
                  <li>⚡ Settlement is instant on blockchain</li>
                </ul>
              </div>

              {/* Selected Expense Preview */}
              {selectedBlockchainExpense && (
                <div style={{
                  backgroundColor: '#0a0a0a',
                  padding: '15px',
                  borderRadius: '4px',
                  marginBottom: '20px',
                  border: '1px solid #10B981'
                }}>
                  {(() => {
                    const expense = blockchainExpenses.find(e => e.id === selectedBlockchainExpense);
                    if (!expense) return null;
                    
                    const timeLeft = Math.max(0, expense.deadline - Date.now());
                    const hoursLeft = Math.floor(timeLeft / (1000 * 60 * 60));
                    
                    return (
                      <div>
                        <div style={{ color: '#10B981', fontSize: '14px', marginBottom: '5px', fontWeight: '600' }}>
                          🎯 Settlement Preview:
                        </div>
                        <div style={{ color: '#fff', fontSize: '13px', marginBottom: '8px' }}>
                          <strong>{expense.description}</strong> - ₹{expense.amount}
                        </div>
                        <div style={{ fontSize: '12px', color: '#888' }}>
                          • Staked Amount: {expense.stakeAmount} SETC<br/>
                          • Time Remaining: {hoursLeft}h<br/>
                          • Status: {expense.status === 'active' ? '🟢 Active' : '🔴 Expired'}<br/>
                          • Reward: ~{expense.stakeAmount * 0.1} SETC bonus (estimated)
                        </div>
                      </div>
                    );
                  })()}
                </div>
              )}
            </>
          )}

          {settlementType === 'liquidation' && (
            <>
              {/* Liquidation Section */}
              <div style={{ marginBottom: '20px' }}>
                <label style={{ 
                  display: 'block', 
                  color: '#fff', 
                  marginBottom: '8px',
                  fontSize: '14px'
                }}>
                  Select Defaulted Expense to Liquidate *
                </label>
                <select
                  value={selectedDefaultedExpense}
                  onChange={(e) => setSelectedDefaultedExpense(e.target.value)}
                  style={{
                    width: '100%',
                    padding: '12px',
                    backgroundColor: '#0a0a0a',
                    border: '1px solid #333',
                    borderRadius: '4px',
                    color: '#fff',
                    fontSize: '14px'
                  }}
                  disabled={!walletConnection}
                >
                  <option value="">Choose defaulted expense...</option>
                  {defaultedExpenses.map(expense => (
                    <option key={expense.id} value={expense.id}>
                      {expense.description} - ₹{expense.amount} (Reward: {expense.liquidationReward} SETC)
                    </option>
                  ))}
                </select>
                {!walletConnection && (
                  <div style={{ color: '#EF4444', fontSize: '12px', marginTop: '5px' }}>
                    Connect your wallet to see defaulted expenses
                  </div>
                )}
                {defaultedExpenses.length === 0 && walletConnection && (
                  <div style={{ color: '#888', fontSize: '12px', marginTop: '5px' }}>
                    No defaulted expenses available for liquidation
                  </div>
                )}
              </div>

              {/* Liquidation Info */}
              <div style={{
                backgroundColor: '#0a0a0a',
                padding: '15px',
                borderRadius: '4px',
                marginBottom: '20px',
                border: '1px solid #EF4444'
              }}>
                <div style={{ color: '#888', fontSize: '12px', marginBottom: '8px' }}>
                  How liquidation works:
                </div>
                <ul style={{ 
                  color: '#fff', 
                  fontSize: '12px',
                  margin: 0,
                  paddingLeft: '16px',
                  lineHeight: '1.4'
                }}>
                  <li>⏰ Liquidate expenses that missed settlement deadline</li>
                  <li>💰 Earn 20% of the defaulted stake as reward</li>
                  <li>⚡ Help maintain system integrity</li>
                  <li>🔥 Defaulted stakes are burned and redistributed</li>
                </ul>
              </div>

              {/* Selected Defaulted Expense Preview */}
              {selectedDefaultedExpense && (
                <div style={{
                  backgroundColor: '#0a0a0a',
                  padding: '15px',
                  borderRadius: '4px',
                  marginBottom: '20px',
                  border: '1px solid #EF4444'
                }}>
                  {(() => {
                    const expense = defaultedExpenses.find(e => e.id === selectedDefaultedExpense);
                    if (!expense) return null;
                    
                    const timeOverdue = Math.max(0, Date.now() - expense.deadline);
                    const hoursOverdue = Math.floor(timeOverdue / (1000 * 60 * 60));
                    
                    return (
                      <div>
                        <div style={{ color: '#EF4444', fontSize: '14px', marginBottom: '5px', fontWeight: '600' }}>
                          ⚡ Liquidation Preview:
                        </div>
                        <div style={{ color: '#fff', fontSize: '13px', marginBottom: '8px' }}>
                          <strong>{expense.description}</strong> - ₹{expense.amount}
                        </div>
                        <div style={{ fontSize: '12px', color: '#888' }}>
                          • Creator: {expense.creator.slice(0, 6)}...{expense.creator.slice(-4)}<br/>
                          • Staked Amount: {expense.stakeAmount} SETC<br/>
                          • Overdue: {hoursOverdue}h past deadline<br/>
                          • Status: 🔴 DEFAULTED<br/>
                          • Your Reward: <span style={{ color: '#10B981', fontWeight: '600' }}>{expense.liquidationReward} SETC</span>
                        </div>
                      </div>
                    );
                  })()}
                </div>
              )}
            </>
          )}

          {/* Action Buttons */}
          <div style={{
            display: 'flex',
            gap: '10px',
            justifyContent: 'flex-end',
            marginTop: '20px'
          }}>
            <button
              type="button"
              onClick={onClose}
              disabled={loading}
              style={{
                backgroundColor: '#333',
                color: '#fff',
                border: 'none',
                padding: '10px 20px',
                borderRadius: '4px',
                cursor: loading ? 'not-allowed' : 'pointer'
              }}
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={loading || !isFormValid()}
              style={{
                backgroundColor: loading || !isFormValid() ? '#666' : '#00d4aa',
                color: loading || !isFormValid() ? '#fff' : '#0a0a0a',
                border: 'none',
                padding: '10px 20px',
                borderRadius: '4px',
                cursor: loading || !isFormValid() ? 'not-allowed' : 'pointer'
              }}
            >
              {loading ? 'Processing...' : 
               settlementType === 'liquidation' ? 'Liquidate Expense' :
               settlementType === 'blockchain' ? 'Settle Blockchain Expense' : 'Create Settlement'}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};

export default SettlementModal;