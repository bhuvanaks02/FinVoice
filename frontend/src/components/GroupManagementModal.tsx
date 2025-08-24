import React, { useState, useEffect } from 'react';

interface GroupManagementModalProps {
  isOpen: boolean;
  onClose: () => void;
  groupId: string;
  groupName: string;
  onGroupUpdated?: () => void;
}

interface GroupMember {
  user_id: string;
  username: string;
  full_name?: string;
  role: 'admin' | 'member';
  joined_at: string;
}

interface Friend {
  user_id: string;
  username: string;
  full_name?: string;
}

const GroupManagementModal: React.FC<GroupManagementModalProps> = ({ 
  isOpen, 
  onClose, 
  groupId, 
  groupName,
  onGroupUpdated 
}) => {
  const [activeTab, setActiveTab] = useState<'members' | 'add-friends' | 'expenses'>('members');
  const [groupMembers, setGroupMembers] = useState<GroupMember[]>([]);
  const [friends, setFriends] = useState<Friend[]>([]);
  const [expenses, setExpenses] = useState<any[]>([]);
  const [loading, setLoading] = useState(false);
  const [userRole, setUserRole] = useState<'admin' | 'member'>('member');

  useEffect(() => {
    if (isOpen && groupId) {
      fetchGroupData();
    }
  }, [isOpen, groupId]);

  const fetchGroupData = async () => {
    setLoading(true);
    try {
      // Fetch group members
      const membersResponse = await fetch(`/api/groups/${groupId}/members`, {
        headers: {
          'Authorization': `Bearer ${localStorage.getItem('access_token')}`
        }
      });

      if (membersResponse.ok) {
        const membersData = await membersResponse.json();
        if (membersData.success) {
          setGroupMembers(membersData.members || []);
          setUserRole(membersData.your_role || 'member');
        }
      }

      // Fetch friends for adding to group
      const friendsResponse = await fetch('/api/friends', {
        headers: {
          'Authorization': `Bearer ${localStorage.getItem('access_token')}`
        }
      });

      if (friendsResponse.ok) {
        const friendsData = await friendsResponse.json();
        if (friendsData.success) {
          setFriends(friendsData.friends || []);
        }
      }

      // Fetch group expenses
      const expensesResponse = await fetch(`/api/expenses/${groupId}`, {
        headers: {
          'Authorization': `Bearer ${localStorage.getItem('access_token')}`
        }
      });

      if (expensesResponse.ok) {
        const expensesData = await expensesResponse.json();
        if (expensesData.success) {
          setExpenses(expensesData.expenses || []);
        }
      }

    } catch (error) {
      console.error('Failed to fetch group data:', error);
    } finally {
      setLoading(false);
    }
  };

  const addFriendToGroup = async (friendId: string) => {
    try {
      const response = await fetch(`/api/groups/${groupId}/add-member`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${localStorage.getItem('access_token')}`
        },
        body: JSON.stringify({ friend_id: friendId })
      });

      if (response.ok) {
        const data = await response.json();
        if (data.success) {
          alert('Friend added to group successfully!');
          fetchGroupData(); // Refresh data
          onGroupUpdated?.();
        } else {
          alert(data.error || 'Failed to add friend to group');
        }
      } else {
        alert('Failed to add friend to group');
      }
    } catch (error) {
      console.error('Failed to add friend to group:', error);
      alert('Failed to add friend to group');
    }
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
        width: '600px',
        maxWidth: '90vw',
        maxHeight: '80vh',
        overflowY: 'auto',
        border: '1px solid #333'
      }}>
        <div style={{
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          marginBottom: '20px'
        }}>
          <h3 style={{ color: '#e94560', margin: 0 }}>
            Manage {groupName}
          </h3>
          <button
            onClick={onClose}
            style={{
              backgroundColor: 'transparent',
              color: '#888',
              border: 'none',
              fontSize: '20px',
              cursor: 'pointer'
            }}
          >
            ✕
          </button>
        </div>

        {/* Tabs */}
        <div style={{
          display: 'flex',
          borderBottom: '1px solid #333',
          marginBottom: '20px'
        }}>
          {[
            { id: 'members', label: 'Members', icon: '👥' },
            { id: 'add-friends', label: 'Add Friends', icon: '➕' },
            { id: 'expenses', label: 'Recent Expenses', icon: '💰' }
          ].map(tab => (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id as any)}
              style={{
                backgroundColor: activeTab === tab.id ? '#e94560' : 'transparent',
                color: '#fff',
                border: 'none',
                padding: '10px 16px',
                cursor: 'pointer',
                borderBottom: activeTab === tab.id ? '2px solid #e94560' : '2px solid transparent'
              }}
            >
              {tab.icon} {tab.label}
            </button>
          ))}
        </div>

        {loading ? (
          <div style={{
            textAlign: 'center',
            padding: '40px',
            color: '#888'
          }}>
            Loading...
          </div>
        ) : (
          <>
            {/* Members Tab */}
            {activeTab === 'members' && (
              <div>
                <div style={{ marginBottom: '15px', color: '#888', fontSize: '14px' }}>
                  Group Members ({groupMembers.length})
                </div>
                {groupMembers.length === 0 ? (
                  <div style={{ textAlign: 'center', color: '#888', padding: '20px' }}>
                    No members found
                  </div>
                ) : (
                  <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
                    {groupMembers.map(member => (
                      <div
                        key={member.user_id}
                        style={{
                          backgroundColor: '#0a0a0a',
                          padding: '15px',
                          borderRadius: '6px',
                          display: 'flex',
                          justifyContent: 'space-between',
                          alignItems: 'center'
                        }}
                      >
                        <div>
                          <div style={{ color: '#fff', fontWeight: 'bold' }}>
                            {member.full_name || member.username}
                          </div>
                          <div style={{ color: '#888', fontSize: '12px' }}>
                            {member.role === 'admin' ? '👑 Admin' : '👤 Member'} • 
                            Joined {new Date(member.joined_at).toLocaleDateString()}
                          </div>
                        </div>
                        <div style={{
                          backgroundColor: member.role === 'admin' ? '#e94560' : '#333',
                          color: '#fff',
                          padding: '4px 8px',
                          borderRadius: '4px',
                          fontSize: '12px'
                        }}>
                          {member.role}
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            )}

            {/* Add Friends Tab */}
            {activeTab === 'add-friends' && (
              <div>
                {userRole !== 'admin' ? (
                  <div style={{ 
                    textAlign: 'center', 
                    color: '#888', 
                    padding: '40px',
                    backgroundColor: '#0a0a0a',
                    borderRadius: '6px'
                  }}>
                    Only group admins can add members
                  </div>
                ) : (
                  <>
                    <div style={{ marginBottom: '15px', color: '#888', fontSize: '14px' }}>
                      Add Friends to Group
                    </div>
                    {friends.length === 0 ? (
                      <div style={{ textAlign: 'center', color: '#888', padding: '20px' }}>
                        No friends available to add
                      </div>
                    ) : (
                      <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
                        {friends
                          .filter(friend => !groupMembers.some(member => member.user_id === friend.user_id))
                          .map(friend => (
                            <div
                              key={friend.user_id}
                              style={{
                                backgroundColor: '#0a0a0a',
                                padding: '15px',
                                borderRadius: '6px',
                                display: 'flex',
                                justifyContent: 'space-between',
                                alignItems: 'center'
                              }}
                            >
                              <div>
                                <div style={{ color: '#fff', fontWeight: 'bold' }}>
                                  {friend.full_name || friend.username}
                                </div>
                                <div style={{ color: '#888', fontSize: '12px' }}>
                                  @{friend.username}
                                </div>
                              </div>
                              <button
                                onClick={() => addFriendToGroup(friend.user_id)}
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
                                Add to Group
                              </button>
                            </div>
                          ))
                        }
                      </div>
                    )}
                  </>
                )}
              </div>
            )}

            {/* Expenses Tab */}
            {activeTab === 'expenses' && (
              <div>
                <div style={{ marginBottom: '15px', color: '#888', fontSize: '14px' }}>
                  Recent Expenses ({expenses.length})
                </div>
                {expenses.length === 0 ? (
                  <div style={{ textAlign: 'center', color: '#888', padding: '20px' }}>
                    No expenses found
                  </div>
                ) : (
                  <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
                    {expenses.slice(0, 10).map(expense => (
                      <div
                        key={expense.id}
                        style={{
                          backgroundColor: '#0a0a0a',
                          padding: '15px',
                          borderRadius: '6px'
                        }}
                      >
                        <div style={{
                          display: 'flex',
                          justifyContent: 'space-between',
                          alignItems: 'center',
                          marginBottom: '8px'
                        }}>
                          <div style={{ color: '#fff', fontWeight: 'bold' }}>
                            {expense.description}
                          </div>
                          <div style={{ color: '#e94560', fontWeight: 'bold' }}>
                            ₹{expense.amount.toFixed(2)}
                          </div>
                        </div>
                        <div style={{ 
                          display: 'flex', 
                          justifyContent: 'space-between',
                          color: '#888', 
                          fontSize: '12px' 
                        }}>
                          <span>Your share: ₹{(expense.your_share || 0).toFixed(2)}</span>
                          <span>{expense.category} • {new Date(expense.date).toLocaleDateString()}</span>
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            )}
          </>
        )}

        {/* Close Button */}
        <div style={{
          display: 'flex',
          justifyContent: 'flex-end',
          marginTop: '20px',
          paddingTop: '20px',
          borderTop: '1px solid #333'
        }}>
          <button
            onClick={onClose}
            style={{
              backgroundColor: '#333',
              color: '#fff',
              border: 'none',
              padding: '10px 20px',
              borderRadius: '4px',
              cursor: 'pointer'
            }}
          >
            Close
          </button>
        </div>
      </div>
    </div>
  );
};

export default GroupManagementModal;