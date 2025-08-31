import React, { useState, useEffect } from 'react';
import { getAuthToken } from '../utils/auth';
import { walletService } from '../services/walletService';
import type { WalletConnection, SETCBalance } from '../types/wallet';

interface ExpenseModalProps {
  isOpen: boolean;
  onClose: () => void;
  groupId: string;
  groupName: string;
  onExpenseCreated?: () => void;
}

interface Friend {
  user_id: string;
  username: string;
  full_name?: string;
}

const ExpenseModal: React.FC<ExpenseModalProps> = ({ 
  isOpen, 
  onClose, 
  groupId, 
  groupName,
  onExpenseCreated 
}) => {
  const [amount, setAmount] = useState('');
  const [description, setDescription] = useState('');
  const [category, setCategory] = useState('food');
  const [splitType, setSplitType] = useState<'equal' | 'unequal'>('equal');
  const [groupMembers, setGroupMembers] = useState<Friend[]>([]);
  const [customSplits, setCustomSplits] = useState<{[key: string]: number}>({});
  const [loading, setLoading] = useState(false);
  
  // SETC Blockchain Integration
  const [useBlockchain, setUseBlockchain] = useState(false);
  const [stakeAmount, setStakeAmount] = useState('10');
  const [settlementHours, setSettlementHours] = useState('72');
  const [walletConnection, setWalletConnection] = useState<WalletConnection | null>(null);
  const [setcBalance, setSETCBalance] = useState<SETCBalance>({ balance: 0, formattedBalance: '0.00' });
  const [balanceLoading, setBalanceLoading] = useState(false);

  useEffect(() => {
    if (isOpen && groupId) {
      fetchGroupMembers();
      checkWalletConnection();
    }
  }, [isOpen, groupId]);

  // Check wallet connection and load SETC balance
  const checkWalletConnection = async () => {
    try {
      // First try to get existing connection
      let connection = walletService.getConnection();
      
      // If no connection but wallet was previously connected, try to restore
      if (!connection) {
        try {
          await walletService.initializeFromStorage();
          connection = walletService.getConnection();
        } catch (error) {
          console.log('No previous wallet connection found');
        }
      }
      
      setWalletConnection(connection);
      
      if (connection) {
        setBalanceLoading(true);
        const balance = await walletService.getSETCBalance();
        setSETCBalance(balance);
        setBalanceLoading(false);
      }
    } catch (error) {
      console.error('Error checking wallet connection:', error);
      setBalanceLoading(false);
    }
  };

  const fetchGroupMembers = async () => {
    try {
      const response = await fetch(`/api/groups/${groupId}/members`, {
        headers: {
          'Authorization': `Bearer ${getAuthToken()}`
        }
      });

      if (response.ok) {
        const data = await response.json();
        if (data.success) {
          setGroupMembers(data.members || []);
          
          // Initialize custom splits for unequal splitting
          const splits: {[key: string]: number} = {};
          data.members?.forEach((member: any) => {
            splits[member.user_id] = 0;
          });
          setCustomSplits(splits);
        }
      }
    } catch (error) {
      console.error('Failed to fetch group members:', error);
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    
    const expenseAmount = parseFloat(amount);
    if (!expenseAmount || expenseAmount <= 0) {
      alert('Please enter a valid amount');
      return;
    }

    if (!description.trim()) {
      alert('Please enter a description');
      return;
    }

    // Blockchain-specific validations
    if (useBlockchain) {
      if (!walletConnection) {
        alert('Please connect your wallet to create blockchain expenses');
        return;
      }

      const stakeAmountFloat = parseFloat(stakeAmount);
      if (!stakeAmountFloat || stakeAmountFloat <= 0) {
        alert('Please enter a valid stake amount');
        return;
      }

      if (setcBalance.balance < stakeAmountFloat) {
        alert(`Insufficient SETC balance. You have ${setcBalance.formattedBalance} SETC but need ${stakeAmountFloat} SETC for staking.`);
        return;
      }

      const hours = parseInt(settlementHours);
      if (!hours || hours < 1) {
        alert('Please enter valid settlement hours (minimum 1 hour)');
        return;
      }
    }

    // Validate custom splits if unequal
    if (splitType === 'unequal') {
      const totalCustomSplit = Object.values(customSplits).reduce((sum, val) => sum + (val || 0), 0);
      if (Math.abs(totalCustomSplit - expenseAmount) > 0.01) {
        alert(`Custom splits must add up to ₹${expenseAmount}`);
        return;
      }
    }

    setLoading(true);

    try {
      if (useBlockchain) {
        // Create SETC blockchain expense
        // Demo participants - fixed addresses for testing
        const participants = [
          "0x70997970C51812dc3A010C7d01b50e0d17dc79C8", // First participant
          "0x90F79bf6EB2c4f870365E785982E1f101E93b906"  // Second participant
        ];
        
        console.log(`Creating expense with ${participants.length} participants:`, participants);
        
        const blockchainExpenseData = {
          creator_wallet: walletConnection.address,
          participants: participants,
          stake_amount: parseFloat(stakeAmount),
          settlement_hours: parseInt(settlementHours),
          description: description.trim(),
          // Include traditional expense fields for database record
          amount: expenseAmount,
          group_id: groupId,
          category,
          split_type: splitType,
          split_data: splitType === 'unequal' ? { splits: customSplits } : {}
        };

        const response = await fetch('/api/setc/expense/create', {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
            'Authorization': `Bearer ${getAuthToken()}`
          },
          body: JSON.stringify(blockchainExpenseData)
        });

        if (response.ok) {
          const data = await response.json();
          if (data.success && data.tx_data && data.requires_user_signature) {
            // Backend prepared transaction data, now send to user's wallet for signing
            try {
              // Ensure wallet is connected before sending transaction
              const currentConnection = walletService.getConnection();
              if (!currentConnection) {
                console.log('Wallet not connected, attempting to connect...');
                await walletService.connectWallet();
                // Refresh our local connection state
                const newConnection = walletService.getConnection();
                setWalletConnection(newConnection);
              }

              // Send transaction using wallet service
              const txResponse = await walletService.sendTransaction(data.tx_data);

              // Wait for transaction confirmation
              alert('Transaction sent! Waiting for confirmation...');
              const receipt = await txResponse.wait();

              if (receipt.status === 1) {
                alert('Blockchain expense created successfully! SETC tokens have been staked.');
                onExpenseCreated?.();
                onClose();
                resetForm();
              } else {
                alert('Transaction failed. Please try again.');
              }
            } catch (txError: any) {
              console.error('Transaction error:', txError);
              if (txError.code === 4001) {
                alert('Transaction cancelled by user');
              } else if (txError.code === -32603) {
                alert('Transaction failed: ' + (txError.data?.message || txError.message));
              } else {
                alert('Transaction failed: ' + txError.message);
              }
            }
          } else if (data.success) {
            // Fallback for non-transaction responses
            alert('Expense created successfully!');
            onExpenseCreated?.();
            onClose();
            resetForm();
          } else {
            alert(data.error || data.message || 'Failed to create blockchain expense');
          }
        } else {
          alert('Failed to create blockchain expense');
        }
      } else {
        // Create regular expense
        const expenseData = {
          amount: expenseAmount,
          description: description.trim(),
          group_id: groupId,
          category,
          split_type: splitType,
          split_data: splitType === 'unequal' ? { splits: customSplits } : {}
        };

        const response = await fetch('/api/expenses/create', {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
            'Authorization': `Bearer ${getAuthToken()}`
          },
          body: JSON.stringify(expenseData)
        });

        if (response.ok) {
          const data = await response.json();
          if (data.success) {
            alert('Expense created successfully!');
            onExpenseCreated?.();
            onClose();
            resetForm();
          } else {
            alert(data.error || 'Failed to create expense');
          }
        } else {
          alert('Failed to create expense');
        }
      }
    } catch (error) {
      console.error('Failed to create expense:', error);
      alert('Failed to create expense');
    } finally {
      setLoading(false);
    }
  };

  const resetForm = () => {
    setAmount('');
    setDescription('');
    setCategory('food');
    setSplitType('equal');
    setCustomSplits({});
    setUseBlockchain(false);
    setStakeAmount('10');
    setSettlementHours('72');
  };

  const updateCustomSplit = (userId: string, value: string) => {
    const numValue = parseFloat(value) || 0;
    setCustomSplits(prev => ({ ...prev, [userId]: numValue }));
  };

  const distributeSplitEqually = () => {
    const expenseAmount = parseFloat(amount) || 0;
    const splitAmount = expenseAmount / groupMembers.length;
    const newSplits: {[key: string]: number} = {};
    groupMembers.forEach(member => {
      newSplits[member.user_id] = splitAmount;
    });
    setCustomSplits(newSplits);
  };

  if (!isOpen) return null;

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
        width: '500px',
        maxWidth: '90vw',
        maxHeight: '90vh',
        overflowY: 'auto',
        border: '1px solid #333'
      }}>
        <h3 style={{ color: '#e94560', marginTop: 0, marginBottom: '20px' }}>
          Add Expense to {groupName}
        </h3>
        
        <form onSubmit={handleSubmit}>
          {/* Amount */}
          <div style={{ marginBottom: '20px' }}>
            <label style={{ 
              display: 'block', 
              color: '#fff', 
              marginBottom: '8px',
              fontSize: '14px'
            }}>
              Amount (₹) *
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

          {/* Description */}
          <div style={{ marginBottom: '20px' }}>
            <label style={{ 
              display: 'block', 
              color: '#fff', 
              marginBottom: '8px',
              fontSize: '14px'
            }}>
              Description *
            </label>
            <input
              type="text"
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              style={{
                width: '100%',
                padding: '12px',
                backgroundColor: '#0a0a0a',
                border: '1px solid #333',
                borderRadius: '4px',
                color: '#fff',
                fontSize: '14px'
              }}
              placeholder="e.g., Dinner at restaurant"
              required
            />
          </div>

          {/* Category */}
          <div style={{ marginBottom: '20px' }}>
            <label style={{ 
              display: 'block', 
              color: '#fff', 
              marginBottom: '8px',
              fontSize: '14px'
            }}>
              Category
            </label>
            <select
              value={category}
              onChange={(e) => setCategory(e.target.value)}
              style={{
                width: '100%',
                padding: '12px',
                backgroundColor: '#0a0a0a',
                border: '1px solid #333',
                borderRadius: '4px',
                color: '#fff',
                fontSize: '14px'
              }}
            >
              <option value="food">Food & Dining</option>
              <option value="transportation">Transportation</option>
              <option value="entertainment">Entertainment</option>
              <option value="shopping">Shopping</option>
              <option value="utilities">Utilities</option>
              <option value="travel">Travel</option>
              <option value="general">General</option>
            </select>
          </div>

          {/* SETC Blockchain Integration */}
          <div style={{ marginBottom: '20px', padding: '15px', border: '1px solid #444', borderRadius: '8px', backgroundColor: '#0f0f0f' }}>
            <label style={{ display: 'flex', alignItems: 'center', gap: '10px', color: '#fff', marginBottom: '15px' }}>
              <input
                type="checkbox"
                checked={useBlockchain}
                onChange={(e) => setUseBlockchain(e.target.checked)}
                style={{ width: '18px', height: '18px' }}
              />
              <span style={{ fontSize: '16px', fontWeight: '600' }}>🔗 Use SETC Blockchain</span>
              <span style={{ fontSize: '12px', color: '#888', marginLeft: '10px' }}>
                (Secure with staking & automatic settlement)
              </span>
            </label>

            {useBlockchain && (
              <>
                {/* Wallet Status */}
                <div style={{ marginBottom: '15px', padding: '10px', backgroundColor: '#1a1a1a', borderRadius: '4px' }}>
                  {walletConnection ? (
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                      <div style={{ color: '#10B981', fontSize: '14px' }}>
                        ✅ Wallet: {walletConnection.address.slice(0, 6)}...{walletConnection.address.slice(-4)}
                      </div>
                      <div style={{ color: '#10B981', fontSize: '14px', fontWeight: '600' }}>
                        {balanceLoading ? 'Loading...' : `${setcBalance.formattedBalance} SETC`}
                      </div>
                    </div>
                  ) : (
                    <div style={{ color: '#EF4444', fontSize: '14px' }}>
                      ❌ Wallet not connected - Please connect your wallet first
                    </div>
                  )}
                </div>

                {/* Stake Amount */}
                <div style={{ marginBottom: '15px' }}>
                  <label style={{ 
                    display: 'block', 
                    color: '#fff', 
                    marginBottom: '8px',
                    fontSize: '14px'
                  }}>
                    Stake Amount (SETC) *
                    <span style={{ fontSize: '12px', color: '#888', marginLeft: '10px' }}>
                      Required to create blockchain expense
                    </span>
                  </label>
                  <input
                    type="number"
                    value={stakeAmount}
                    onChange={(e) => setStakeAmount(e.target.value)}
                    min="1"
                    step="1"
                    style={{
                      width: '100%',
                      padding: '12px',
                      backgroundColor: '#0a0a0a',
                      border: `1px solid ${setcBalance.balance < parseFloat(stakeAmount || '0') ? '#EF4444' : '#333'}`,
                      borderRadius: '4px',
                      color: '#fff',
                      fontSize: '14px'
                    }}
                    placeholder="10"
                  />
                  {setcBalance.balance < parseFloat(stakeAmount || '0') && (
                    <div style={{ color: '#EF4444', fontSize: '12px', marginTop: '5px' }}>
                      Insufficient balance. You need {stakeAmount} SETC but have {setcBalance.formattedBalance} SETC.
                    </div>
                  )}
                </div>

                {/* Settlement Hours */}
                <div style={{ marginBottom: '15px' }}>
                  <label style={{ 
                    display: 'block', 
                    color: '#fff', 
                    marginBottom: '8px',
                    fontSize: '14px'
                  }}>
                    Settlement Deadline (Hours) *
                    <span style={{ fontSize: '12px', color: '#888', marginLeft: '10px' }}>
                      Time limit for expense settlement
                    </span>
                  </label>
                  <select
                    value={settlementHours}
                    onChange={(e) => setSettlementHours(e.target.value)}
                    style={{
                      width: '100%',
                      padding: '12px',
                      backgroundColor: '#0a0a0a',
                      border: '1px solid #333',
                      borderRadius: '4px',
                      color: '#fff',
                      fontSize: '14px'
                    }}
                  >
                    <option value="24">24 hours (1 day)</option>
                    <option value="48">48 hours (2 days)</option>
                    <option value="72">72 hours (3 days)</option>
                    <option value="168">168 hours (1 week)</option>
                    <option value="336">336 hours (2 weeks)</option>
                  </select>
                </div>

                {/* Blockchain Info */}
                <div style={{ fontSize: '12px', color: '#888', lineHeight: '1.4' }}>
                  ℹ️ <strong>Blockchain Features:</strong><br/>
                  • Your SETC tokens will be staked until settlement<br/>
                  • Early settlement earns bonus rewards<br/>
                  • Late settlement may result in penalty<br/>
                  • After deadline, expense can be liquidated by others
                </div>
              </>
            )}
          </div>

          {/* Split Type */}
          <div style={{ marginBottom: '20px' }}>
            <label style={{ 
              display: 'block', 
              color: '#fff', 
              marginBottom: '8px',
              fontSize: '14px'
            }}>
              Split Type
            </label>
            <div style={{ display: 'flex', gap: '15px' }}>
              <label style={{ display: 'flex', alignItems: 'center', gap: '8px', color: '#fff' }}>
                <input
                  type="radio"
                  value="equal"
                  checked={splitType === 'equal'}
                  onChange={(e) => setSplitType(e.target.value as 'equal')}
                />
                Split equally
              </label>
              <label style={{ display: 'flex', alignItems: 'center', gap: '8px', color: '#fff' }}>
                <input
                  type="radio"
                  value="unequal"
                  checked={splitType === 'unequal'}
                  onChange={(e) => setSplitType(e.target.value as 'unequal')}
                />
                Split unequally
              </label>
            </div>
          </div>

          {/* Custom Splits for Unequal */}
          {splitType === 'unequal' && (
            <div style={{ marginBottom: '20px' }}>
              <div style={{ 
                display: 'flex', 
                justifyContent: 'space-between',
                alignItems: 'center',
                marginBottom: '10px'
              }}>
                <label style={{ color: '#fff', fontSize: '14px' }}>
                  Custom Split Amounts
                </label>
                <button
                  type="button"
                  onClick={distributeSplitEqually}
                  style={{
                    backgroundColor: '#00d4aa',
                    color: '#0a0a0a',
                    border: 'none',
                    padding: '4px 8px',
                    borderRadius: '4px',
                    fontSize: '12px',
                    cursor: 'pointer'
                  }}
                >
                  Distribute Equally
                </button>
              </div>
              <div style={{ backgroundColor: '#0a0a0a', padding: '15px', borderRadius: '4px' }}>
                {groupMembers.map(member => (
                  <div key={member.user_id} style={{ 
                    display: 'flex', 
                    justifyContent: 'space-between', 
                    alignItems: 'center',
                    marginBottom: '10px'
                  }}>
                    <span style={{ color: '#fff', fontSize: '14px' }}>
                      {member.full_name || member.username}
                    </span>
                    <input
                      type="number"
                      step="0.01"
                      min="0"
                      value={customSplits[member.user_id] || ''}
                      onChange={(e) => updateCustomSplit(member.user_id, e.target.value)}
                      style={{
                        width: '100px',
                        padding: '6px',
                        backgroundColor: '#1a1a1a',
                        border: '1px solid #333',
                        borderRadius: '4px',
                        color: '#fff',
                        fontSize: '12px'
                      }}
                      placeholder="₹0"
                    />
                  </div>
                ))}
                <div style={{ 
                  borderTop: '1px solid #333', 
                  paddingTop: '10px',
                  display: 'flex',
                  justifyContent: 'space-between',
                  color: '#888',
                  fontSize: '12px'
                }}>
                  <span>Total: ₹{Object.values(customSplits).reduce((sum, val) => sum + (val || 0), 0).toFixed(2)}</span>
                  <span>Target: ₹{amount || '0'}</span>
                </div>
              </div>
            </div>
          )}

          {/* Member Preview */}
          {splitType === 'equal' && groupMembers.length > 0 && amount && (
            <div style={{ 
              marginBottom: '20px',
              backgroundColor: '#0a0a0a',
              padding: '15px',
              borderRadius: '4px'
            }}>
              <div style={{ color: '#888', fontSize: '12px', marginBottom: '10px' }}>
                Split Preview ({groupMembers.length} members):
              </div>
              {groupMembers.map(member => (
                <div key={member.user_id} style={{ 
                  display: 'flex', 
                  justifyContent: 'space-between',
                  color: '#fff',
                  fontSize: '14px',
                  marginBottom: '5px'
                }}>
                  <span>{member.full_name || member.username}</span>
                  <span>₹{(parseFloat(amount) / groupMembers.length).toFixed(2)}</span>
                </div>
              ))}
            </div>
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
              disabled={loading || !amount || !description}
              style={{
                backgroundColor: loading || !amount || !description ? '#666' : '#e94560',
                color: '#fff',
                border: 'none',
                padding: '10px 20px',
                borderRadius: '4px',
                cursor: loading || !amount || !description ? 'not-allowed' : 'pointer'
              }}
            >
              {loading ? 'Creating...' : 'Create Expense'}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};

export default ExpenseModal;