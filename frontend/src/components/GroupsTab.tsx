import React, { useState, useEffect } from 'react';
import ExpenseModal from './ExpenseModal';
import SettlementModal from './SettlementModal';
import GroupManagementModal from './GroupManagementModal';
import { getAuthToken } from '../utils/auth';

interface Group {
  id: string;
  name: string;
  members: Array<{ username: string; full_name: string; role: string }>;
  balance: number;
  totalExpenses: number;
  pendingExpenses?: number;
  pendingExpenseRequests?: number;
  pendingSettlementRequests?: number;
}

interface GroupsTabProps {
  user: any;
}

const GroupsTab: React.FC<GroupsTabProps> = ({ user }) => {
  const [groups, setGroups] = useState<Group[]>([]);
  const [loading, setLoading] = useState(false);
  const [showCreateModal, setShowCreateModal] = useState(false);
  const [newGroupName, setNewGroupName] = useState('');

  // Modal states
  const [showExpenseModal, setShowExpenseModal] = useState(false);
  const [showSettlementModal, setShowSettlementModal] = useState(false);
  const [showManagementModal, setShowManagementModal] = useState(false);
  const [selectedGroup, setSelectedGroup] = useState<Group | null>(null);


  useEffect(() => {
    fetchGroups();
  }, []);

  const fetchGroups = async () => {
    setLoading(true);
    try {
      const accessToken = getAuthToken();
      if (!accessToken) {
        console.error('No access token found');
        setGroups([]);
        setLoading(false);
        return;
      }

      const response = await fetch('/api/groups', {
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${accessToken}`
        }
      });

      const data = await response.json();

      if (data.success) {
        setGroups(data.groups || []);
      } else {
        console.error('Failed to fetch groups:', data.error);
        setGroups([]);
      }
    } catch (error) {
      console.error('Failed to fetch groups:', error);
    } finally {
      setLoading(false);
    }
  };

  const createGroup = async () => {
    if (!newGroupName.trim()) {
      alert('Please enter a group name');
      return;
    }

    setLoading(true);

    try {
      const accessToken = getAuthToken();
      if (!accessToken) {
        alert('Authentication required');
        setLoading(false);
        return;
      }

      const response = await fetch('/api/groups/create', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${accessToken}`
        },
        body: JSON.stringify({
          name: newGroupName.trim()
        })
      });

      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }

      const data = await response.json();

      if (data.success) {
        alert('Group created successfully!');
        setNewGroupName('');
        setShowCreateModal(false);
        fetchGroups();
      } else {
        alert(data.error || 'Failed to create group');
      }
    } catch (error) {
      console.error('Failed to create group:', error);
      alert('Failed to create group. Please check your connection and try again.');
    } finally {
      setLoading(false);
    }
  };

  const getBalanceColor = (balance: number) => {
    if (balance > 0) return '#4caf50'; // Green for positive
    if (balance < 0) return '#f44336'; // Red for negative
    return '#757575'; // Gray for zero
  };

  const handleAddExpense = (groupId: string) => {
    const group = groups.find(g => g.id === groupId);
    if (group) {
      setSelectedGroup(group);
      setShowExpenseModal(true);
    }
  };

  const handleSettleUp = (groupId: string) => {
    const group = groups.find(g => g.id === groupId);
    if (group) {
      setSelectedGroup(group);
      setShowSettlementModal(true);
    }
  };

  const handleManageGroup = (groupId: string) => {
    const group = groups.find(g => g.id === groupId);
    if (group) {
      setSelectedGroup(group);
      setShowManagementModal(true);
    }
  };

  const handleModalClose = () => {
    setShowExpenseModal(false);
    setShowSettlementModal(false);
    setShowManagementModal(false);
    setSelectedGroup(null);
    fetchGroups(); // Refresh groups data
  };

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
        <h2 style={{ color: '#e94560', margin: 0 }}>My Groups</h2>
        <button
          onClick={() => setShowCreateModal(true)}
          style={{
            backgroundColor: '#00d4aa',
            color: '#0a0a0a',
            border: 'none',
            padding: '8px 16px',
            borderRadius: '6px',
            cursor: 'pointer'
          }}
        >
          + Create Group
        </button>
      </div>

      {/* Groups List */}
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
            Loading groups...
          </div>
        ) : groups.length === 0 ? (
          <div style={{
            textAlign: 'center',
            padding: '40px',
            color: '#888'
          }}>
            <div style={{ fontSize: '48px', marginBottom: '10px', color: '#8B5CF6' }}>👥</div>
            <div>No groups yet</div>
            <div style={{ fontSize: '14px', marginTop: '10px' }}>
              Create your first group to start sharing expenses
            </div>
          </div>
        ) : (
          <div style={{ display: 'flex', flexDirection: 'column', gap: '15px' }}>
            {groups.map((group) => (
              <div
                key={group.id}
                style={{
                  backgroundColor: '#1A1A1A',
                  border: '1px solid #374151',
                  borderRadius: '8px',
                  padding: '20px',
                  cursor: 'pointer',
                  transition: 'background-color 0.2s',
                }}
                onMouseEnter={(e) => {
                  (e.target as HTMLElement).style.backgroundColor = '#2A2A2A';
                }}
                onMouseLeave={(e) => {
                  (e.target as HTMLElement).style.backgroundColor = '#1A1A1A';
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
                      {group.name}
                    </h3>
                    <div style={{
                      color: '#9CA3AF',
                      fontSize: '14px'
                    }}>
                      {group.members.length} members: {group.members.map(m => m.full_name || m.username).join(', ')}
                    </div>
                  </div>
                  <div style={{
                    textAlign: 'right'
                  }}>
                    <div style={{
                      color: getBalanceColor(group.balance),
                      fontSize: '18px',
                      fontWeight: 'bold'
                    }}>
                      {group.balance > 0 ? '+' : ''}₹{Math.abs(group.balance).toFixed(2)}
                    </div>
                    <div style={{
                      color: '#9CA3AF',
                      fontSize: '12px'
                    }}>
                      {group.balance > 0 ? 'You are owed' : group.balance < 0 ? 'You owe' : 'Settled up'}
                    </div>
                  </div>
                </div>

                {/* Group Stats */}
                <div style={{
                  display: 'flex',
                  justifyContent: 'space-between',
                  marginBottom: '15px',
                  padding: '12px',
                  backgroundColor: '#0F0F0F',
                  borderRadius: '8px'
                }}>
                  <div style={{ textAlign: 'center' }}>
                    <div style={{ color: '#FFFFFF', fontWeight: 'bold', fontSize: '16px' }}>
                      ₹{group.totalExpenses.toFixed(2)}
                    </div>
                    <div style={{ color: '#9CA3AF', fontSize: '12px' }}>
                      Total Expenses
                    </div>
                  </div>
                  <div style={{ textAlign: 'center' }}>
                    <div style={{ color: '#8B5CF6', fontWeight: 'bold', fontSize: '16px' }}>
                      {(group.pendingExpenseRequests || 0)}
                    </div>
                    <div style={{ color: '#9CA3AF', fontSize: '12px' }}>
                      Exp Requests
                    </div>
                  </div>
                  <div style={{ textAlign: 'center' }}>
                    <div style={{ color: '#F59E0B', fontWeight: 'bold', fontSize: '16px' }}>
                      {(group.pendingSettlementRequests || 0)}
                    </div>
                    <div style={{ color: '#9CA3AF', fontSize: '12px' }}>
                      Settle Requests
                    </div>
                  </div>
                  <div style={{ textAlign: 'center' }}>
                    <div style={{ color: '#00d4aa', fontWeight: 'bold' }}>
                      {group.members.length}
                    </div>
                    <div style={{ color: '#888', fontSize: '12px' }}>
                      Members
                    </div>
                  </div>
                </div>

                {/* Actions */}
                <div style={{
                  display: 'flex',
                  gap: '10px'
                }}>
                  <button
                    onClick={() => handleAddExpense(group.id)}
                    style={{
                      backgroundColor: '#e94560',
                      color: '#fff',
                      border: 'none',
                      padding: '6px 12px',
                      borderRadius: '4px',
                      cursor: 'pointer',
                      fontSize: '12px'
                    }}
                  >
                    💰 Add Expense
                  </button>
                  <button
                    onClick={() => handleSettleUp(group.id)}
                    style={{
                      backgroundColor: '#00d4aa',
                      color: '#0a0a0a',
                      border: 'none',
                      padding: '6px 12px',
                      borderRadius: '4px',
                      cursor: 'pointer',
                      fontSize: '12px'
                    }}
                  >
                    ✅ Settle Up
                  </button>
                  <button
                    onClick={() => handleManageGroup(group.id)}
                    style={{
                      backgroundColor: '#333',
                      color: '#fff',
                      border: 'none',
                      padding: '6px 12px',
                      borderRadius: '4px',
                      cursor: 'pointer',
                      fontSize: '12px'
                    }}
                  >
                    👥 Manage
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Create Group Modal */}
      {showCreateModal && (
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
            <h3 style={{ color: '#e94560', marginTop: 0 }}>Create New Group</h3>

            <input
              type="text"
              placeholder="Group name (e.g., College Friends)"
              value={newGroupName}
              onChange={(e) => setNewGroupName(e.target.value)}
              style={{
                width: '100%',
                padding: '12px',
                marginBottom: '20px',
                backgroundColor: '#0a0a0a',
                border: '1px solid #333',
                borderRadius: '4px',
                color: '#fff',
                fontSize: '14px'
              }}
            />

            <div style={{
              display: 'flex',
              gap: '10px',
              justifyContent: 'flex-end'
            }}>
              <button
                onClick={() => setShowCreateModal(false)}
                style={{
                  backgroundColor: '#333',
                  color: '#fff',
                  border: 'none',
                  padding: '10px 20px',
                  borderRadius: '4px',
                  cursor: 'pointer'
                }}
              >
                Cancel
              </button>
              <button
                onClick={createGroup}
                disabled={!newGroupName.trim() || loading}
                style={{
                  backgroundColor: (!newGroupName.trim() || loading) ? '#666' : '#e94560',
                  color: '#fff',
                  border: 'none',
                  padding: '10px 20px',
                  borderRadius: '4px',
                  cursor: (!newGroupName.trim() || loading) ? 'not-allowed' : 'pointer'
                }}
              >
                {loading ? 'Creating...' : 'Create'}
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Quick Add Expense Button */}
      {groups.length > 0 && (
        <div style={{
          position: 'fixed',
          bottom: '20px',
          right: '20px'
        }}>
          <button
            onClick={() => {
              // If only one group, use it directly
              if (groups.length === 1) {
                handleAddExpense(groups[0].id);
              } else {
                // Otherwise, show a simple selector or use the first group for demo
                handleAddExpense(groups[0].id);
              }
            }}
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
            title="Add Expense"
          >
            💰
          </button>
        </div>
      )}

      {/* Modals */}
      {selectedGroup && (
        <>
          <ExpenseModal
            isOpen={showExpenseModal}
            onClose={handleModalClose}
            groupId={selectedGroup.id}
            groupName={selectedGroup.name}
            onExpenseCreated={handleModalClose}
          />

          <SettlementModal
            isOpen={showSettlementModal}
            onClose={handleModalClose}
            groupId={selectedGroup.id}
            groupName={selectedGroup.name}
            onSettlementCreated={handleModalClose}
          />

          <GroupManagementModal
            isOpen={showManagementModal}
            onClose={handleModalClose}
            groupId={selectedGroup.id}
            groupName={selectedGroup.name}
            onGroupUpdated={handleModalClose}
          />
        </>
      )}
    </div>
  );
};

export default GroupsTab;