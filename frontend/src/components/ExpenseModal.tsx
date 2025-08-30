import React, { useState, useEffect } from 'react';
import { getAuthToken } from '../utils/auth';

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

  useEffect(() => {
    if (isOpen && groupId) {
      fetchGroupMembers();
    }
  }, [isOpen, groupId]);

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
          
          // Reset form
          setAmount('');
          setDescription('');
          setCategory('food');
          setSplitType('equal');
          setCustomSplits({});
        } else {
          alert(data.error || 'Failed to create expense');
        }
      } else {
        alert('Failed to create expense');
      }
    } catch (error) {
      console.error('Failed to create expense:', error);
      alert('Failed to create expense');
    } finally {
      setLoading(false);
    }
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