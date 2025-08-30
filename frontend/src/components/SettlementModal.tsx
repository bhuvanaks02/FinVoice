import React, { useState, useEffect } from 'react';
import { getAuthToken } from '../utils/auth';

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

  useEffect(() => {
    if (isOpen && groupId) {
      fetchGroupBalances();
    }
  }, [isOpen, groupId]);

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
          
          // Reset form
          setSelectedMember('');
          setAmount('');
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
  };

  const suggestSettlementAmount = (member: GroupMember) => {
    // In a real app, this would calculate the actual balance
    // For now, we'll just suggest a round number
    setAmount('100.00');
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
        width: '400px',
        maxWidth: '90vw',
        border: '1px solid #333'
      }}>
        <h3 style={{ color: '#e94560', marginTop: 0, marginBottom: '20px' }}>
          Send Settlement Request in {groupName}
        </h3>
        
        <form onSubmit={handleSubmit}>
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
              disabled={loading || !amount || !selectedMember}
              style={{
                backgroundColor: loading || !amount || !selectedMember ? '#666' : '#00d4aa',
                color: loading || !amount || !selectedMember ? '#fff' : '#0a0a0a',
                border: 'none',
                padding: '10px 20px',
                borderRadius: '4px',
                cursor: loading || !amount || !selectedMember ? 'not-allowed' : 'pointer'
              }}
            >
              {loading ? 'Creating...' : 'Create Settlement'}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};

export default SettlementModal;