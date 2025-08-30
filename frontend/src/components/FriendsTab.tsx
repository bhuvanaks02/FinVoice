import React, { useState, useEffect } from 'react';
import { getAuthToken } from '../utils/auth';

interface Friend {
  id: string;
  username: string;
  email: string;
  full_name?: string;
  status: 'pending' | 'accepted' | 'blocked';
  mutual_groups?: number;
}

interface FriendRequest {
  id: number;
  requester_id: string;
  requester_username: string;
  requester_email: string;
  requester_full_name: string;
  status: string;
  created_at: string;
}

interface FriendsTabProps {
  user: any;
}

const FriendsTab: React.FC<FriendsTabProps> = ({ user }) => {
  const [friends, setFriends] = useState<Friend[]>([]);
  const [searchResults, setSearchResults] = useState<Friend[]>([]);
  const [friendRequests, setFriendRequests] = useState<FriendRequest[]>([]);
  const [searchQuery, setSearchQuery] = useState('');
  const [currentView, setCurrentView] = useState<'friends' | 'search' | 'requests'>('friends');
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    if (currentView === 'friends') {
      fetchFriends();
    } else if (currentView === 'requests') {
      fetchFriendRequests();
    }
  }, [currentView]);

  const fetchFriends = async () => {
    setLoading(true);
    try {
      const response = await fetch('/api/friends', {
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${getAuthToken()}`
        }
      });

      const data = await response.json();

      if (data.success) {
        setFriends(data.friends || []);
      } else {
        console.error('Failed to fetch friends:', data.error);
        setFriends([]);
      }
    } catch (error) {
      console.error('Failed to fetch friends:', error);
    } finally {
      setLoading(false);
    }
  };

  const searchUsers = async (query: string) => {
    if (!query.trim()) {
      setSearchResults([]);
      return;
    }

    setLoading(true);
    try {
      const response = await fetch(`/api/friends/search?q=${encodeURIComponent(query)}`, {
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${getAuthToken()}`
        }
      });

      const data = await response.json();

      if (data.success) {
        setSearchResults(data.users || []);
      } else {
        console.error('Failed to search users:', data.error);
        setSearchResults([]);
      }
    } catch (error) {
      console.error('Failed to search users:', error);
    } finally {
      setLoading(false);
    }
  };

  const fetchFriendRequests = async () => {
    setLoading(true);
    try {
      const response = await fetch('/api/friends/requests', {
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${getAuthToken()}`
        }
      });

      const data = await response.json();

      if (data.success) {
        setFriendRequests(data.requests || []);
      } else {
        console.error('Failed to fetch friend requests:', data.error);
        setFriendRequests([]);
      }
    } catch (error) {
      console.error('Failed to fetch friend requests:', error);
      setFriendRequests([]);
    } finally {
      setLoading(false);
    }
  };

  const acceptFriendRequest = async (requestId: number) => {
    try {
      const response = await fetch(`/api/friends/request/${requestId}/accept`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${getAuthToken()}`
        }
      });

      const data = await response.json();

      if (data.success) {
        // Remove the request from the list and refresh friends
        setFriendRequests(prev => prev.filter(req => req.id !== requestId));
        fetchFriends(); // Refresh friends list
      }
    } catch (error) {
      console.error('Failed to accept friend request:', error);
    }
  };

  const rejectFriendRequest = async (requestId: number) => {
    try {
      const response = await fetch(`/api/friends/request/${requestId}/reject`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${getAuthToken()}`
        }
      });

      const data = await response.json();

      if (data.success) {
        // Remove the request from the list
        setFriendRequests(prev => prev.filter(req => req.id !== requestId));
      }
    } catch (error) {
      console.error('Failed to reject friend request:', error);
    }
  };

  const sendFriendRequest = async (userId: string) => {
    try {
      const response = await fetch('/api/friends/request', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${getAuthToken()}`
        },
        body: JSON.stringify({ user_id: userId })
      });

      const data = await response.json();

      if (data.success) {
        // Update search results to show request sent
        setSearchResults(prev => prev.map(user =>
          user.id === userId ? { ...user, status: 'pending' } : user
        ));
      }
    } catch (error) {
      console.error('Failed to send friend request:', error);
    }
  };

  const handleSearch = (e: React.FormEvent) => {
    e.preventDefault();
    searchUsers(searchQuery);
  };

  const getStatusColor = (status: string) => {
    switch (status) {
      case 'accepted': return '#4caf50';
      case 'pending': return '#ff9800';
      case 'blocked': return '#f44336';
      default: return '#757575';
    }
  };

  const renderFriendsList = () => (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '15px' }}>
      {friends.map((friend) => (
        <div
          key={friend.id}
          style={{
            backgroundColor: '#1a1a1a',
            border: '1px solid #333',
            borderRadius: '8px',
            padding: '20px',
            display: 'flex',
            justifyContent: 'space-between',
            alignItems: 'center'
          }}
        >
          <div style={{ display: 'flex', alignItems: 'center', gap: '15px' }}>
            <div style={{
              width: '50px',
              height: '50px',
              borderRadius: '50%',
              backgroundColor: '#e94560',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              fontSize: '20px'
            }}>
              👤
            </div>
            <div>
              <h3 style={{ color: '#fff', margin: '0 0 5px 0' }}>
                {friend.full_name || friend.username}
              </h3>
              <div style={{ color: '#888', fontSize: '14px' }}>
                @{friend.username} • {friend.email}
              </div>
              {friend.mutual_groups && (
                <div style={{ color: '#00d4aa', fontSize: '12px', marginTop: '5px' }}>
                  {friend.mutual_groups} mutual groups
                </div>
              )}
            </div>
          </div>

          <div style={{ display: 'flex', gap: '10px', alignItems: 'center' }}>
            <div style={{
              backgroundColor: getStatusColor(friend.status),
              color: '#fff',
              padding: '4px 8px',
              borderRadius: '12px',
              fontSize: '12px',
              textTransform: 'capitalize'
            }}>
              {friend.status}
            </div>
            <button
              style={{
                backgroundColor: '#333',
                color: '#fff',
                border: 'none',
                padding: '8px 12px',
                borderRadius: '6px',
                cursor: 'pointer',
                fontSize: '12px'
              }}
            >
              Message
            </button>
          </div>
        </div>
      ))}
    </div>
  );

  const renderSearchResults = () => (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '15px' }}>
      {searchResults.map((user) => (
        <div
          key={user.id}
          style={{
            backgroundColor: '#1a1a1a',
            border: '1px solid #333',
            borderRadius: '8px',
            padding: '20px',
            display: 'flex',
            justifyContent: 'space-between',
            alignItems: 'center'
          }}
        >
          <div style={{ display: 'flex', alignItems: 'center', gap: '15px' }}>
            <div style={{
              width: '50px',
              height: '50px',
              borderRadius: '50%',
              backgroundColor: '#00d4aa',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              fontSize: '20px'
            }}>
              👤
            </div>
            <div>
              <h3 style={{ color: '#fff', margin: '0 0 5px 0' }}>
                {user.full_name || user.username}
              </h3>
              <div style={{ color: '#888', fontSize: '14px' }}>
                @{user.username} • {user.email}
              </div>
            </div>
          </div>

          <div>
            {user.status === 'pending' ? (
              <div style={{
                backgroundColor: '#ff9800',
                color: '#fff',
                padding: '8px 16px',
                borderRadius: '6px',
                fontSize: '12px'
              }}>
                Request Sent
              </div>
            ) : user.status === 'accepted' ? (
              <div style={{
                backgroundColor: '#4caf50',
                color: '#fff',
                padding: '8px 16px',
                borderRadius: '6px',
                fontSize: '12px'
              }}>
                Friends
              </div>
            ) : (
              <button
                onClick={() => sendFriendRequest(user.id)}
                style={{
                  backgroundColor: '#e94560',
                  color: '#fff',
                  border: 'none',
                  padding: '8px 16px',
                  borderRadius: '6px',
                  cursor: 'pointer',
                  fontSize: '12px'
                }}
              >
                Add Friend
              </button>
            )}
          </div>
        </div>
      ))}
    </div>
  );

  const renderFriendRequests = () => (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '15px' }}>
      {friendRequests.map((request) => (
        <div
          key={request.id}
          style={{
            backgroundColor: '#1a1a1a',
            border: '1px solid #333',
            borderRadius: '8px',
            padding: '20px',
            display: 'flex',
            justifyContent: 'space-between',
            alignItems: 'center'
          }}
        >
          <div style={{ display: 'flex', alignItems: 'center', gap: '15px' }}>
            <div style={{
              width: '50px',
              height: '50px',
              borderRadius: '50%',
              backgroundColor: '#ff9800',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              fontSize: '20px'
            }}>
              👤
            </div>
            <div>
              <h3 style={{ color: '#fff', margin: '0 0 5px 0' }}>
                {request.requester_full_name || request.requester_username}
              </h3>
              <div style={{ color: '#888', fontSize: '14px' }}>
                @{request.requester_username} • {request.requester_email}
              </div>
              <div style={{ color: '#ff9800', fontSize: '12px', marginTop: '5px' }}>
                Sent {new Date(request.created_at).toLocaleDateString()}
              </div>
            </div>
          </div>

          <div style={{ display: 'flex', gap: '10px' }}>
            <button
              onClick={() => acceptFriendRequest(request.id)}
              style={{
                backgroundColor: '#4caf50',
                color: '#fff',
                border: 'none',
                padding: '8px 16px',
                borderRadius: '6px',
                cursor: 'pointer',
                fontSize: '12px'
              }}
            >
              Accept
            </button>
            <button
              onClick={() => rejectFriendRequest(request.id)}
              style={{
                backgroundColor: '#f44336',
                color: '#fff',
                border: 'none',
                padding: '8px 16px',
                borderRadius: '6px',
                cursor: 'pointer',
                fontSize: '12px'
              }}
            >
              Reject
            </button>
          </div>
        </div>
      ))}
    </div>
  );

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
        <h2 style={{ color: '#e94560', margin: 0 }}>Friends & People</h2>
        <button
          onClick={() => setCurrentView(currentView === 'search' ? 'friends' : 'search')}
          style={{
            backgroundColor: '#00d4aa',
            color: '#0a0a0a',
            border: 'none',
            padding: '8px 16px',
            borderRadius: '6px',
            cursor: 'pointer'
          }}
        >
          {currentView === 'search' ? '👥 My Friends' : '🔍 Find People'}
        </button>
      </div>

      {/* Search Bar */}
      {currentView === 'search' && (
        <form onSubmit={handleSearch} style={{ marginBottom: '20px' }}>
          <div style={{ display: 'flex', gap: '10px' }}>
            <input
              type="text"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder="Search by username, email, or name..."
              style={{
                flex: 1,
                padding: '12px 16px',
                backgroundColor: '#1a1a1a',
                border: '1px solid #333',
                borderRadius: '8px',
                color: '#fff',
                fontSize: '14px'
              }}
            />
            <button
              type="submit"
              disabled={loading}
              style={{
                padding: '12px 20px',
                backgroundColor: loading ? '#666' : '#e94560',
                color: '#fff',
                border: 'none',
                borderRadius: '8px',
                cursor: loading ? 'not-allowed' : 'pointer',
                fontSize: '14px'
              }}
            >
              {loading ? '...' : 'Search'}
            </button>
          </div>
        </form>
      )}

      {/* View Toggle */}
      <div style={{
        display: 'flex',
        marginBottom: '20px',
        backgroundColor: '#1a1a1a',
        borderRadius: '8px',
        padding: '4px'
      }}>
        <button
          onClick={() => setCurrentView('friends')}
          style={{
            flex: 1,
            padding: '10px',
            backgroundColor: currentView === 'friends' ? '#8B5CF6' : 'transparent',
            color: '#FFFFFF',
            border: 'none',
            borderRadius: '6px',
            cursor: 'pointer',
            fontSize: '16px',
            fontWeight: '500'
          }}
        >
          My Friends ({friends.length})
        </button>
        <button
          onClick={() => setCurrentView('search')}
          style={{
            flex: 1,
            padding: '10px',
            backgroundColor: currentView === 'search' ? '#8B5CF6' : 'transparent',
            color: '#FFFFFF',
            border: 'none',
            borderRadius: '6px',
            cursor: 'pointer',
            fontSize: '16px',
            fontWeight: '500'
          }}
        >
          Find People
        </button>
        <button
          onClick={() => setCurrentView('requests')}
          style={{
            flex: 1,
            padding: '10px',
            backgroundColor: currentView === 'requests' ? '#8B5CF6' : 'transparent',
            color: '#FFFFFF',
            border: 'none',
            borderRadius: '6px',
            cursor: 'pointer',
            fontSize: '16px',
            fontWeight: '500'
          }}
        >
          Requests ({friendRequests.length})
        </button>
      </div>

      {/* Content */}
      <div style={{
        flex: 1,
        overflowY: 'auto',
        paddingRight: '10px'
      }}>
        {loading && currentView !== 'search' ? (
          <div style={{
            textAlign: 'center',
            padding: '40px',
            color: '#888'
          }}>
            Loading...
          </div>
        ) : currentView === 'friends' && friends.length === 0 ? (
          <div style={{
            textAlign: 'center',
            padding: '40px',
            color: '#888'
          }}>
            <div style={{ fontSize: '48px', marginBottom: '10px', color: '#8B5CF6' }}>👥</div>
            <div>No friends yet</div>
            <div style={{ fontSize: '14px', marginTop: '10px' }}>
              Search for people to add as friends and create groups together
            </div>
          </div>
        ) : currentView === 'search' && searchResults.length === 0 && searchQuery ? (
          <div style={{
            textAlign: 'center',
            padding: '40px',
            color: '#888'
          }}>
            <div style={{ fontSize: '48px', marginBottom: '10px', color: '#8B5CF6' }}>🔍</div>
            <div>No users found for "{searchQuery}"</div>
            <div style={{ fontSize: '14px', marginTop: '10px' }}>
              Try searching by username, email, or full name
            </div>
          </div>
        ) : (
          <>
            {currentView === 'friends' && renderFriendsList()}
            {currentView === 'search' && renderSearchResults()}
            {currentView === 'requests' && friendRequests.length === 0 && (
              <div style={{
                textAlign: 'center',
                padding: '40px',
                color: '#888'
              }}>
                <div style={{ fontSize: '48px', marginBottom: '10px', color: '#8B5CF6' }}>📬</div>
                <div>No friend requests</div>
              </div>
            )}
            {currentView === 'requests' && friendRequests.length > 0 && renderFriendRequests()}
          </>
        )}
      </div>
    </div>
  );
};

export default FriendsTab;