import React, { useState, useEffect } from 'react';
import { BrowserRouter as Router, Routes, Route, useNavigate } from 'react-router-dom';
import { ThemeProvider, createTheme } from '@mui/material/styles';
import { 
  CssBaseline, Box, Alert, Typography, Button, Container, 
  Card, CardContent, Grid, AppBar, Toolbar, Chip, Avatar, Dialog, 
  DialogTitle, DialogContent, DialogActions, TextField 
} from '@mui/material';
import { 
  MonetizationOn, TrendingUp, Token, QueryStats, Add, Receipt, 
  SyncAlt, Groups, CheckCircle, Schedule, PieChart, BarChart,
  AccountBalance, TrendingDown, Savings, CreditCard, Category,
  Timeline, Assessment, AttachMoney, LocalAtm, ShoppingCart
} from '@mui/icons-material';

// Components  
import LandingPage from './components/LandingPage';

// Dark theme for the group expense app
const darkTheme = createTheme({
  palette: {
    mode: 'dark',
    primary: {
      main: '#e94560',
    },
    secondary: {
      main: '#00d4aa',
    },
    background: {
      default: '#0a0a0a',
      paper: '#1a1a1a',
    },
  },
});

// Enhanced FinVoice Chat Interface with full functionality
function FinVoiceApp() {
  const navigate = useNavigate()
  const [messages, setMessages] = useState([
    {
      id: '1',
      sender: 'assistant',
      message: '👋 Hi! I\'m your AI assistant with full access to your financial data. I can help with food ordering, group expenses, budget analytics, and more. What would you like to do today?',
      timestamp: new Date().toISOString(),
      suggestions: [
        'Order food for my group',
        'Check my spending this month', 
        'Settle pending group expenses',
        'Invite friends to my groups'
      ]
    }
  ])
  const [newMessage, setNewMessage] = useState('')
  const [isLoading, setIsLoading] = useState(false)
  const [conversationId, setConversationId] = useState('')

  const sendMessage = async () => {
    if (!newMessage.trim()) return

    const userMessage = {
      id: Date.now().toString(),
      sender: 'user',
      message: newMessage,
      timestamp: new Date().toISOString()
    }

    setMessages(prev => [...prev, userMessage])
    setIsLoading(true)
    
    try {
      // Call the new chat API
      const response = await fetch('/api/chat/send', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${localStorage.getItem('token')}`
        },
        body: JSON.stringify({
          message: newMessage,
          conversation_id: conversationId,
          type: 'text'
        })
      })
      
      const data = await response.json()
      
      if (data.success) {
        setConversationId(data.conversation_id)
        
        const assistantMessage = {
          id: (Date.now() + 1).toString(),
          sender: 'assistant',
          message: data.response.message,
          timestamp: new Date().toISOString(),
          intent: data.response.intent,
          commerce_results: data.response.commerce_results || [],
          suggestions: data.response.suggestions || [],
          actions: data.response.actions || [],
          expense_data: data.response.expense_data || {}
        }
        
        setMessages(prev => [...prev, assistantMessage])
      } else {
        throw new Error(data.error || 'Failed to send message')
      }
    } catch (error) {
      console.error('Chat error:', error)
      const errorMessage = {
        id: (Date.now() + 1).toString(),
        sender: 'assistant',
        message: 'Sorry, I encountered an error. Please try again or contact support.',
        timestamp: new Date().toISOString()
      }
      setMessages(prev => [...prev, errorMessage])
    } finally {
      setIsLoading(false)
      setNewMessage('')
    }
  }

  const handleSuggestionClick = (suggestion: string) => {
    setNewMessage(suggestion)
    setTimeout(() => sendMessage(), 100)
  }

  return (
    <ThemeProvider theme={darkTheme}>
      <CssBaseline />
      <Box sx={{ height: '100vh', display: 'flex', flexDirection: 'column', bgcolor: 'background.default' }}>
        {/* Header */}
        <AppBar position="static" sx={{ bgcolor: 'background.paper', borderBottom: '1px solid rgba(255,255,255,0.12)' }}>
          <Toolbar>
            <Typography variant="h6" sx={{ flexGrow: 1, fontWeight: 700, background: 'linear-gradient(45deg, #e94560, #00d4aa)', backgroundClip: 'text', WebkitBackgroundClip: 'text', color: 'transparent' }}>
              💬 FinVoice AI Chat
            </Typography>
            <Button 
              color="inherit" 
              onClick={() => navigate('/friends')}
              sx={{ mr: 2 }}
            >
              👥 Friends
            </Button>
            <Button 
              color="inherit" 
              onClick={() => navigate('/groups')}
              sx={{ mr: 2 }}
            >
              💰 Groups
            </Button>
            <Button 
              color="inherit" 
              onClick={() => navigate('/budgeting')}
              sx={{ mr: 2 }}
            >
              📊 Budget & Analysis
            </Button>
            <Button 
              color="inherit" 
              onClick={() => navigate('/')}
            >
              🏠 Home
            </Button>
          </Toolbar>
        </AppBar>

        {/* Chat Messages */}
        <Box sx={{ flex: 1, overflow: 'auto', p: 2, bgcolor: 'background.default' }}>
          <Container maxWidth="md">
            {messages.map((msg) => (
              <Box key={msg.id} sx={{ mb: 3 }}>
                {msg.sender === 'user' ? (
                  <Box sx={{ display: 'flex', justifyContent: 'flex-end' }}>
                    <Card sx={{ 
                      maxWidth: '70%', 
                      bgcolor: 'primary.main', 
                      color: 'white',
                      borderRadius: '20px 20px 5px 20px'
                    }}>
                      <CardContent sx={{ p: 2, '&:last-child': { pb: 2 } }}>
                        <Typography variant="body1">{msg.message}</Typography>
                        <Typography variant="caption" sx={{ opacity: 0.7, mt: 1, display: 'block' }}>
                          {new Date(msg.timestamp).toLocaleTimeString()}
                        </Typography>
                      </CardContent>
                    </Card>
                  </Box>
                ) : (
                  <Box sx={{ display: 'flex', justifyContent: 'flex-start' }}>
                    <Card sx={{ 
                      maxWidth: '85%', 
                      bgcolor: 'background.paper',
                      border: '1px solid rgba(255,255,255,0.12)',
                      borderRadius: '20px 20px 20px 5px'
                    }}>
                      <CardContent sx={{ p: 2, '&:last-child': { pb: 2 } }}>
                        <Typography variant="body1" sx={{ mb: 1 }}>{msg.message}</Typography>
                        
                        {/* Commerce Results */}
                        {msg.commerce_results && msg.commerce_results.length > 0 && (
                          <Box sx={{ mt: 2 }}>
                            <Typography variant="subtitle2" sx={{ mb: 1, color: 'secondary.main' }}>
                              🍽️ Restaurant Recommendations:
                            </Typography>
                            {msg.commerce_results.map((result, idx) => (
                              <Card key={idx} sx={{ mb: 1, bgcolor: 'background.default', border: '1px solid rgba(0, 212, 170, 0.3)' }}>
                                <CardContent sx={{ p: 1.5 }}>
                                  <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                                    <Box>
                                      <Typography variant="subtitle2" sx={{ fontWeight: 600 }}>{result.name}</Typography>
                                      <Typography variant="caption" color="text.secondary">{result.cuisine} • {result.delivery_time}</Typography>
                                    </Box>
                                    <Box sx={{ textAlign: 'right' }}>
                                      <Typography variant="h6" color="secondary.main">{result.price}</Typography>
                                      <Typography variant="caption">⭐ {result.rating}</Typography>
                                    </Box>
                                  </Box>
                                </CardContent>
                              </Card>
                            ))}
                          </Box>
                        )}

                        {/* Expense Data */}
                        {msg.expense_data && Object.keys(msg.expense_data).length > 0 && (
                          <Box sx={{ mt: 2 }}>
                            <Typography variant="subtitle2" sx={{ mb: 1, color: 'warning.main' }}>
                              💰 Expense Summary:
                            </Typography>
                            <Card sx={{ bgcolor: 'background.default', border: '1px solid rgba(255, 179, 71, 0.3)' }}>
                              <CardContent sx={{ p: 1.5 }}>
                                {msg.expense_data.total_pending && (
                                  <Typography variant="body2">Pending: ₹{msg.expense_data.total_pending}</Typography>
                                )}
                                {msg.expense_data.monthly_total && (
                                  <Typography variant="body2">This Month: ₹{msg.expense_data.monthly_total}</Typography>
                                )}
                                {msg.expense_data.trend && (
                                  <Typography variant="body2" color="text.secondary">Trend: {msg.expense_data.trend}</Typography>
                                )}
                              </CardContent>
                            </Card>
                          </Box>
                        )}

                        {/* Suggestions */}
                        {msg.suggestions && msg.suggestions.length > 0 && (
                          <Box sx={{ mt: 2 }}>
                            <Typography variant="caption" color="text.secondary" sx={{ mb: 1, display: 'block' }}>
                              💡 Quick Actions:
                            </Typography>
                            <Box sx={{ display: 'flex', flexWrap: 'wrap', gap: 1 }}>
                              {msg.suggestions.map((suggestion, idx) => (
                                <Chip
                                  key={idx}
                                  label={suggestion}
                                  size="small"
                                  clickable
                                  onClick={() => handleSuggestionClick(suggestion)}
                                  sx={{ bgcolor: 'rgba(0, 212, 170, 0.1)', color: 'secondary.main', border: '1px solid rgba(0, 212, 170, 0.3)' }}
                                />
                              ))}
                            </Box>
                          </Box>
                        )}
                        
                        <Typography variant="caption" sx={{ opacity: 0.7, mt: 1, display: 'block' }}>
                          {new Date(msg.timestamp).toLocaleTimeString()}
                        </Typography>
                      </CardContent>
                    </Card>
                  </Box>
                )}
              </Box>
            ))}
            
            {isLoading && (
              <Box sx={{ display: 'flex', justifyContent: 'flex-start', mb: 2 }}>
                <Card sx={{ bgcolor: 'background.paper', border: '1px solid rgba(255,255,255,0.12)' }}>
                  <CardContent sx={{ p: 2 }}>
                    <Typography variant="body2" color="text.secondary">
                      AI is thinking... 🤔
                    </Typography>
                  </CardContent>
                </Card>
              </Box>
            )}
          </Container>
        </Box>

        {/* Message Input */}
        <Box sx={{ p: 2, bgcolor: 'background.paper', borderTop: '1px solid rgba(255,255,255,0.12)' }}>
          <Container maxWidth="md">
            <Box sx={{ display: 'flex', gap: 2 }}>
              <TextField
                fullWidth
                placeholder="Ask me anything about your finances, groups, or expenses..."
                value={newMessage}
                onChange={(e) => setNewMessage(e.target.value)}
                onKeyPress={(e) => e.key === 'Enter' && !e.shiftKey && sendMessage()}
                disabled={isLoading}
                sx={{
                  '& .MuiOutlinedInput-root': {
                    borderRadius: '25px',
                    bgcolor: 'background.default'
                  }
                }}
                multiline
                maxRows={3}
              />
              <Button
                variant="contained"
                onClick={sendMessage}
                disabled={!newMessage.trim() || isLoading}
                sx={{ 
                  borderRadius: '25px',
                  px: 3,
                  background: 'linear-gradient(45deg, #e94560, #00d4aa)',
                  '&:hover': { background: 'linear-gradient(45deg, #d63547, #00c49a)' }
                }}
              >
                Send
              </Button>
            </Box>
          </Container>
        </Box>
      </Box>
    </ThemeProvider>
  )
}

// Friends Management App - Social Finance Platform
function FriendsApp() {
  const navigate = useNavigate()
  const [friends, setFriends] = useState([])
  const [friendRequests, setFriendRequests] = useState([])
  const [loading, setLoading] = useState(true)
  
  // Search and add friends
  const [showAddFriend, setShowAddFriend] = useState(false)
  const [searchQuery, setSearchQuery] = useState('')
  const [searchResults, setSearchResults] = useState<any[]>([])
  const [isSearching, setIsSearching] = useState(false)
  const [isAddingFriend, setIsAddingFriend] = useState(false)

  // Fetch friends and requests
  useEffect(() => {
    fetchFriends()
    fetchFriendRequests()
  }, [])

  const fetchFriends = async () => {
    try {
      const response = await fetch('/api/friends', {
        headers: {
          'Authorization': `Bearer ${localStorage.getItem('token')}`
        }
      })
      
      const data = await response.json()
      if (data.success) {
        setFriends(data.friends || [])
      }
    } catch (error) {
      console.error('Failed to fetch friends:', error)
    } finally {
      setLoading(false)
    }
  }

  const fetchFriendRequests = async () => {
    try {
      const response = await fetch('/api/friends/requests', {
        headers: {
          'Authorization': `Bearer ${localStorage.getItem('token')}`
        }
      })
      
      const data = await response.json()
      if (data.success) {
        setFriendRequests(data.requests || [])
      }
    } catch (error) {
      console.error('Failed to fetch friend requests:', error)
    }
  }

  // Search for users
  const searchUsers = async (query: string) => {
    if (!query.trim() || query.length < 2) {
      setSearchResults([])
      return
    }
    
    setIsSearching(true)
    
    try {
      const response = await fetch(`/api/users/search?q=${encodeURIComponent(query)}`, {
        headers: {
          'Authorization': `Bearer ${localStorage.getItem('token')}`
        }
      })
      
      const data = await response.json()
      
      if (data.success) {
        // Filter out existing friends
        const friendIds = friends.map(f => f.user_id)
        const filtered = (data.users || []).filter(user => !friendIds.includes(user.id))
        setSearchResults(filtered)
      } else {
        setSearchResults([])
      }
    } catch (error) {
      console.error('Error searching users:', error)
      setSearchResults([])
    } finally {
      setIsSearching(false)
    }
  }

  // Debounced search
  useEffect(() => {
    const timeoutId = setTimeout(() => {
      searchUsers(searchQuery)
    }, 300)
    
    return () => clearTimeout(timeoutId)
  }, [searchQuery])

  const sendFriendRequest = async (userId: string) => {
    setIsAddingFriend(true)
    
    try {
      const response = await fetch('/api/friends/request', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${localStorage.getItem('token')}`
        },
        body: JSON.stringify({
          user_id: userId
        })
      })
      
      const data = await response.json()
      
      if (data.success) {
        // Remove from search results
        setSearchResults(prev => prev.filter(user => user.id !== userId))
        setSearchQuery('')
        console.log('Friend request sent successfully')
      } else {
        console.error('Failed to send friend request:', data.error)
      }
    } catch (error) {
      console.error('Error sending friend request:', error)
    } finally {
      setIsAddingFriend(false)
    }
  }

  const handleFriendRequest = async (requestId: string, action: 'accept' | 'decline') => {
    try {
      const response = await fetch('/api/friends/handle-request', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${localStorage.getItem('token')}`
        },
        body: JSON.stringify({
          request_id: requestId,
          action: action
        })
      })
      
      const data = await response.json()
      
      if (data.success) {
        // Refresh friends and requests
        await fetchFriends()
        await fetchFriendRequests()
      } else {
        console.error('Failed to handle friend request:', data.error)
      }
    } catch (error) {
      console.error('Error handling friend request:', error)
    }
  }

  const removeFriend = async (friendId: string) => {
    try {
      const response = await fetch('/api/friends/remove', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${localStorage.getItem('token')}`
        },
        body: JSON.stringify({
          friend_id: friendId
        })
      })
      
      const data = await response.json()
      
      if (data.success) {
        await fetchFriends()
      } else {
        console.error('Failed to remove friend:', data.error)
      }
    } catch (error) {
      console.error('Error removing friend:', error)
    }
  }

  return (
    <ThemeProvider theme={darkTheme}>
      <CssBaseline />
      <Box sx={{ minHeight: '100vh', bgcolor: 'background.default', color: 'text.primary' }}>
        {/* Header */}
        <AppBar position="static" sx={{ bgcolor: 'background.paper', borderBottom: '1px solid rgba(255,255,255,0.12)' }}>
          <Toolbar>
            <Typography variant="h6" sx={{ flexGrow: 1, fontWeight: 700, background: 'linear-gradient(45deg, #e94560, #00d4aa)', backgroundClip: 'text', WebkitBackgroundClip: 'text', color: 'transparent' }}>
              👥 FinVoice Friends
            </Typography>
            <Button 
              color="inherit" 
              onClick={() => navigate('/groups')}
              sx={{ mr: 2 }}
            >
              💰 Groups
            </Button>
            <Button 
              color="inherit" 
              onClick={() => navigate('/chat')}
              sx={{ mr: 2 }}
            >
              💬 Chat
            </Button>
            <Button 
              color="inherit" 
              onClick={() => navigate('/budgeting')}
              sx={{ mr: 2 }}
            >
              📊 Budget
            </Button>
            <Button 
              color="inherit" 
              onClick={() => navigate('/')}
            >
              🏠 Home
            </Button>
          </Toolbar>
        </AppBar>

        <Container maxWidth="lg" sx={{ py: 3 }}>
          {/* Header Stats */}
          <Grid container spacing={3} sx={{ mb: 4 }}>
            <Grid size={{ xs: 12, sm: 6, md: 4 }}>
              <Card sx={{ background: 'linear-gradient(135deg, rgba(0, 212, 170, 0.1), rgba(0, 212, 170, 0.05))', border: '1px solid rgba(0, 212, 170, 0.3)' }}>
                <CardContent sx={{ textAlign: 'center' }}>
                  <Typography variant="h4" sx={{ fontWeight: 'bold', color: 'secondary.main' }}>
                    {loading ? '...' : friends.length}
                  </Typography>
                  <Typography variant="body2" color="text.secondary">Friends</Typography>
                </CardContent>
              </Card>
            </Grid>
            <Grid size={{ xs: 12, sm: 6, md: 4 }}>
              <Card sx={{ background: 'linear-gradient(135deg, rgba(233, 69, 96, 0.1), rgba(233, 69, 96, 0.05))', border: '1px solid rgba(233, 69, 96, 0.3)' }}>
                <CardContent sx={{ textAlign: 'center' }}>
                  <Typography variant="h4" sx={{ fontWeight: 'bold', color: 'primary.main' }}>
                    {loading ? '...' : friendRequests.length}
                  </Typography>
                  <Typography variant="body2" color="text.secondary">Pending Requests</Typography>
                </CardContent>
              </Card>
            </Grid>
            <Grid size={{ xs: 12, sm: 6, md: 4 }}>
              <Card sx={{ background: 'linear-gradient(135deg, rgba(255, 179, 71, 0.1), rgba(255, 179, 71, 0.05))', border: '1px solid rgba(255, 179, 71, 0.3)' }}>
                <CardContent sx={{ textAlign: 'center' }}>
                  <Typography variant="h4" sx={{ fontWeight: 'bold', color: 'warning.main' }}>
                    {loading ? '...' : friends.filter(f => f.status === 'active').length}
                  </Typography>
                  <Typography variant="body2" color="text.secondary">Active Friends</Typography>
                </CardContent>
              </Card>
            </Grid>
          </Grid>

          {/* Action Button */}
          <Box sx={{ display: 'flex', gap: 2, mb: 4 }}>
            <Button
              variant="contained"
              startIcon={<Add />}
              onClick={() => setShowAddFriend(true)}
              sx={{ background: 'linear-gradient(45deg, #e94560, #ff6b6b)', '&:hover': { background: 'linear-gradient(45deg, #d63547, #e94560)' } }}
            >
              Add Friend
            </Button>
          </Box>

          <Grid container spacing={3}>
            {/* Friends List */}
            <Grid size={{ xs: 12, md: 8 }}>
              <Card sx={{ height: '100%' }}>
                <CardContent>
                  <Typography variant="h6" sx={{ mb: 2, display: 'flex', alignItems: 'center', gap: 1 }}>
                    👥 Your Friends ({friends.length})
                  </Typography>
                  {loading ? (
                    <Typography color="text.secondary">Loading friends...</Typography>
                  ) : friends.length === 0 ? (
                    <Card sx={{ bgcolor: 'background.default', border: '1px solid rgba(255,255,255,0.1)' }}>
                      <CardContent sx={{ textAlign: 'center', py: 4 }}>
                        <Typography variant="h6" color="text.secondary" sx={{ mb: 2 }}>
                          No friends yet!
                        </Typography>
                        <Typography variant="body2" color="text.secondary" sx={{ mb: 3 }}>
                          Start by adding friends to split expenses and manage finances together.
                        </Typography>
                        <Button
                          variant="contained"
                          startIcon={<Add />}
                          onClick={() => setShowAddFriend(true)}
                          sx={{ background: 'linear-gradient(45deg, #e94560, #ff6b6b)' }}
                        >
                          Add Your First Friend
                        </Button>
                      </CardContent>
                    </Card>
                  ) : (
                    friends.map((friend) => (
                      <Card key={friend.user_id} sx={{ mb: 2, bgcolor: 'background.default', border: '1px solid rgba(255,255,255,0.1)' }}>
                        <CardContent>
                          <Box sx={{ display: 'flex', alignItems: 'center', mb: 1 }}>
                            <Avatar sx={{ mr: 2, bgcolor: 'secondary.main' }}>
                              {friend.display_name[0]}
                            </Avatar>
                            <Box sx={{ flexGrow: 1 }}>
                              <Typography variant="subtitle1" sx={{ fontWeight: 600 }}>
                                {friend.display_name}
                              </Typography>
                              <Typography variant="body2" color="text.secondary">
                                @{friend.username} • Friends since {new Date(friend.created_at).toLocaleDateString()}
                              </Typography>
                            </Box>
                            <Box sx={{ display: 'flex', gap: 1 }}>
                              <Button size="small" variant="outlined" color="primary">
                                Message
                              </Button>
                              <Button 
                                size="small" 
                                variant="outlined" 
                                color="error"
                                onClick={() => removeFriend(friend.user_id)}
                              >
                                Remove
                              </Button>
                            </Box>
                          </Box>
                          <Box sx={{ display: 'flex', gap: 1, mt: 1 }}>
                            <Chip label={friend.status || 'Active'} size="small" color="success" />
                            {friend.mutual_friends > 0 && (
                              <Chip label={`${friend.mutual_friends} mutual friends`} size="small" variant="outlined" />
                            )}
                          </Box>
                        </CardContent>
                      </Card>
                    ))
                  )}
                </CardContent>
              </Card>
            </Grid>

            {/* Friend Requests */}
            <Grid size={{ xs: 12, md: 4 }}>
              <Card sx={{ height: '100%' }}>
                <CardContent>
                  <Typography variant="h6" sx={{ mb: 2, display: 'flex', alignItems: 'center', gap: 1 }}>
                    📨 Friend Requests ({friendRequests.length})
                  </Typography>
                  {friendRequests.length === 0 ? (
                    <Typography variant="body2" color="text.secondary">
                      No pending friend requests
                    </Typography>
                  ) : (
                    friendRequests.map((request) => (
                      <Card key={request.id} sx={{ mb: 2, bgcolor: 'background.default', border: '1px solid rgba(255,255,255,0.1)' }}>
                        <CardContent sx={{ p: 2, '&:last-child': { pb: 2 } }}>
                          <Box sx={{ display: 'flex', alignItems: 'center', mb: 2 }}>
                            <Avatar sx={{ mr: 1, bgcolor: 'primary.main', width: 32, height: 32 }}>
                              {request.display_name[0]}
                            </Avatar>
                            <Box sx={{ flexGrow: 1 }}>
                              <Typography variant="subtitle2">
                                {request.display_name}
                              </Typography>
                              <Typography variant="caption" color="text.secondary">
                                @{request.username}
                              </Typography>
                            </Box>
                          </Box>
                          <Box sx={{ display: 'flex', gap: 1 }}>
                            <Button 
                              size="small" 
                              variant="contained" 
                              color="success"
                              onClick={() => handleFriendRequest(request.id, 'accept')}
                              sx={{ flex: 1 }}
                            >
                              Accept
                            </Button>
                            <Button 
                              size="small" 
                              variant="outlined"
                              onClick={() => handleFriendRequest(request.id, 'decline')}
                              sx={{ flex: 1 }}
                            >
                              Decline
                            </Button>
                          </Box>
                        </CardContent>
                      </Card>
                    ))
                  )}
                </CardContent>
              </Card>
            </Grid>
          </Grid>
        </Container>

        {/* Add Friend Dialog */}
        <Dialog open={showAddFriend} onClose={() => setShowAddFriend(false)} maxWidth="md" fullWidth>
          <DialogTitle>Add New Friend</DialogTitle>
          <DialogContent>
            <TextField
              fullWidth
              label="Search by username or email"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              sx={{ mb: 2, mt: 1 }}
              helperText="Type at least 2 characters to search for users"
            />
            
            {/* Search Results */}
            {isSearching && (
              <Typography variant="body2" color="text.secondary" sx={{ mb: 1 }}>
                Searching...
              </Typography>
            )}
            
            {searchResults.length > 0 && (
              <Box sx={{ mb: 2 }}>
                <Typography variant="caption" color="text.secondary" sx={{ mb: 1, display: 'block' }}>
                  Search Results:
                </Typography>
                <Box sx={{ maxHeight: 300, overflow: 'auto', border: '1px solid rgba(255,255,255,0.12)', borderRadius: 1, p: 1 }}>
                  {searchResults.map((user) => (
                    <Card key={user.id} sx={{ mb: 1, bgcolor: 'background.default' }}>
                      <CardContent sx={{ p: 1.5, '&:last-child': { pb: 1.5 } }}>
                        <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                          <Box sx={{ display: 'flex', alignItems: 'center' }}>
                            <Avatar sx={{ mr: 2, width: 32, height: 32 }}>
                              {user.display_name[0]}
                            </Avatar>
                            <Box>
                              <Typography variant="subtitle2" sx={{ fontWeight: 600 }}>
                                {user.display_name}
                              </Typography>
                              <Typography variant="caption" color="text.secondary">
                                @{user.username} • {user.email}
                              </Typography>
                            </Box>
                          </Box>
                          <Button
                            size="small"
                            variant="contained"
                            onClick={() => sendFriendRequest(user.id)}
                            disabled={isAddingFriend}
                            sx={{ background: 'linear-gradient(45deg, #00d4aa, #4ecdc4)' }}
                          >
                            {isAddingFriend ? 'Sending...' : 'Add Friend'}
                          </Button>
                        </Box>
                      </CardContent>
                    </Card>
                  ))}
                </Box>
              </Box>
            )}
            
            {searchQuery.length >= 2 && searchResults.length === 0 && !isSearching && (
              <Alert severity="info" sx={{ mb: 2 }}>
                No users found matching "{searchQuery}"
              </Alert>
            )}
            
            <Alert severity="info" sx={{ mt: 2 }}>
              💡 Add friends to easily split expenses and manage group finances together!
            </Alert>
          </DialogContent>
          <DialogActions>
            <Button 
              onClick={() => {
                setShowAddFriend(false)
                setSearchQuery('')
                setSearchResults([])
              }}
            >
              Close
            </Button>
          </DialogActions>
        </Dialog>
      </Box>
    </ThemeProvider>
  )
}

// Group Expense Management App with Dynamic API Integration  
function GroupExpenseApp() {
  const navigate = useNavigate()
  const [groups, setGroups] = useState([])
  const [expenses, setExpenses] = useState([])
  const [loading, setLoading] = useState(true)
  const [summary, setSummary] = useState({
    youOwe: 0,
    owedToYou: 0,
    settlTokens: 0,
    trustScore: 95
  })

  const [showCreateGroup, setShowCreateGroup] = useState(false)
  const [newGroupName, setNewGroupName] = useState('')
  const [newGroupDescription, setNewGroupDescription] = useState('')
  const [selectedUsers, setSelectedUsers] = useState<any[]>([])
  const [isCreatingGroup, setIsCreatingGroup] = useState(false)
  
  // Friends search functionality for groups
  const [userSearchQuery, setUserSearchQuery] = useState('')
  const [searchResults, setSearchResults] = useState<any[]>([])
  const [isSearching, setIsSearching] = useState(false)
  const [userFriends, setUserFriends] = useState<any[]>([])
  
  
  // Add Expense functionality
  const [showAddExpense, setShowAddExpense] = useState(false)
  const [expenseDescription, setExpenseDescription] = useState('')
  const [expenseAmount, setExpenseAmount] = useState('')
  const [expenseCategory, setExpenseCategory] = useState('food')
  const [expenseMerchant, setExpenseMerchant] = useState('')
  const [expenseNotes, setExpenseNotes] = useState('')
  const [selectedGroup, setSelectedGroup] = useState<any>(null)
  const [expenseParticipants, setExpenseParticipants] = useState<any[]>([])
  const [isAddingExpense, setIsAddingExpense] = useState(false)
  
  // Participant management
  const [groupMembers, setGroupMembers] = useState<any[]>([])
  const [participantSearchQuery, setParticipantSearchQuery] = useState('')
  const [participantSearchResults, setParticipantSearchResults] = useState<any[]>([])
  const [isSearchingParticipants, setIsSearchingParticipants] = useState(false)
  const [showAllUsers, setShowAllUsers] = useState(false)

  // Fetch groups and summary
  useEffect(() => {
    fetchGroups()
    fetchUserSummary()
    fetchRecentExpenses()
    fetchUserFriends()
  }, [])

  // Fetch user financial summary
  const fetchUserSummary = async () => {
    try {
      const response = await fetch('/api/users/summary', {
        headers: {
          'Authorization': `Bearer ${localStorage.getItem('token')}`
        }
      })
      
      const data = await response.json()
      
      if (data.success) {
        setSummary(prev => ({
          ...prev,
          youOwe: data.summary.you_owe,
          owedToYou: data.summary.owed_to_you,
          settlTokens: data.summary.settl_tokens,
          trustScore: data.summary.trust_score || 95
        }))
        console.log('User summary loaded:', data.summary)
      }
    } catch (error) {
      console.error('Failed to fetch user summary:', error)
    }
  }

  const fetchGroups = async () => {
    try {
      const response = await fetch('/api/groups', {
        headers: {
          'Authorization': `Bearer ${localStorage.getItem('token')}`
        }
      })
      
      const data = await response.json()
      
      if (data.success) {
        setGroups(data.groups || [])
        
        // Calculate summary from groups data
        let youOwe = 0
        let owedToYou = 0
        let totalSettlTokens = 0
        
        // Debug: log the actual group data structure
        console.log('Groups data received:', data.groups)
        
        data.groups.forEach(group => {
          // Handle different possible field names from API
          const pendingSettlements = group.pending_settlements || 0
          const totalExpenses = group.total_expenses || 0
          
          if (pendingSettlements > 0) {
            youOwe += pendingSettlements
          } else if (pendingSettlements < 0) {
            owedToYou += Math.abs(pendingSettlements)
          }
          
          // Calculate SETL tokens from total expenses (1% of total)
          totalSettlTokens += Math.floor(totalExpenses * 0.01)
          
          console.log(`Group ${group.name}: pending=${pendingSettlements}, total=${totalExpenses}, settl=${Math.floor(totalExpenses * 0.01)}`)
        })
        
        console.log(`Final summary: youOwe=${youOwe}, owedToYou=${owedToYou}, settlTokens=${totalSettlTokens}`)
        
        setSummary(prev => ({
          ...prev,
          youOwe,
          owedToYou,
          settlTokens: totalSettlTokens
        }))
      }
    } catch (error) {
      console.error('Failed to fetch groups:', error)
    } finally {
      setLoading(false)
    }
  }

  const fetchRecentExpenses = async () => {
    try {
      // Fetch expenses from the first group if available
      if (groups.length > 0) {
        const response = await fetch(`/api/groups/${groups[0].group_id}/expenses?limit=5`, {
          headers: {
            'Authorization': `Bearer ${localStorage.getItem('token')}`
          }
        })
        
        const data = await response.json()
        
        if (data.success) {
          setExpenses(data.expenses || [])
        }
      }
    } catch (error) {
      console.error('Failed to fetch expenses:', error)
    }
  }

  // Fetch user's friends for group selection
  const fetchUserFriends = async () => {
    try {
      const response = await fetch('/api/friends', {
        headers: {
          'Authorization': `Bearer ${localStorage.getItem('token')}`
        }
      })
      
      const data = await response.json()
      if (data.success) {
        setUserFriends(data.friends || [])
      }
    } catch (error) {
      console.error('Error fetching friends:', error)
    }
  }

  // Search friends for group creation
  const searchUsers = async (query: string) => {
    if (!query.trim() || query.length < 2) {
      setSearchResults([])
      return
    }
    
    setIsSearching(true)
    
    try {
      // Search within user's friends instead of all users
      const filteredFriends = userFriends.filter(friend => 
        friend.display_name.toLowerCase().includes(query.toLowerCase()) ||
        friend.username.toLowerCase().includes(query.toLowerCase())
      )
      
      setSearchResults(filteredFriends.map(friend => ({
        id: friend.user_id,
        username: friend.username,
        display_name: friend.display_name,
        email: friend.email || `${friend.username}@finvoice.com`
      })))
    } catch (error) {
      console.error('Error searching friends:', error)
      setSearchResults([])
    } finally {
      setIsSearching(false)
    }
  }

  // Handle user search input
  useEffect(() => {
    const timeoutId = setTimeout(() => {
      searchUsers(userSearchQuery)
    }, 300) // Debounce search
    
    return () => clearTimeout(timeoutId)
  }, [userSearchQuery])

  // Add user to selected list
  const addUser = (user: any) => {
    if (!selectedUsers.find(u => u.id === user.id)) {
      setSelectedUsers(prev => [...prev, user])
    }
    setUserSearchQuery('')
    setSearchResults([])
  }

  // Remove user from selected list
  const removeUser = (userId: string) => {
    setSelectedUsers(prev => prev.filter(u => u.id !== userId))
  }


  const createGroup = async () => {
    if (!newGroupName.trim() || selectedUsers.length === 0) return
    
    setIsCreatingGroup(true)
    
    try {
      // Create the group with selected members directly
      const response = await fetch('/api/groups/create', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${localStorage.getItem('token')}`
        },
        body: JSON.stringify({
          name: newGroupName,
          description: newGroupDescription,
          members: selectedUsers.map(user => ({
            user_id: user.id,
            username: user.username,
            email: user.email,
            display_name: user.display_name
          }))
        })
      })
      
      const data = await response.json()
      
      if (data.success) {
        // Refresh groups list
        await fetchGroups()
        
        // Reset form
        setShowCreateGroup(false)
        setNewGroupName('')
        setNewGroupDescription('')
        setSelectedUsers([])
        setUserSearchQuery('')
        setSearchResults([])
        
        console.log('Group created successfully:', data)
      } else {
        console.error('Failed to create group:', data.error)
      }
    } catch (error) {
      console.error('Error creating group:', error)
    } finally {
      setIsCreatingGroup(false)
    }
  }


  // Fetch group members
  const fetchGroupMembers = async (groupId: string) => {
    try {
      const response = await fetch(`/api/groups/${groupId}/members`, {
        headers: {
          'Authorization': `Bearer ${localStorage.getItem('token')}`
        }
      })
      
      const data = await response.json()
      
      if (data.success) {
        setGroupMembers(data.members || [])
        // Auto-select current user and set as default participants
        const currentUser = data.members.find((m: any) => m.is_current_user)
        if (currentUser) {
          setExpenseParticipants([currentUser])
        }
      }
    } catch (error) {
      console.error('Failed to fetch group members:', error)
    }
  }

  // Search friends for expense participants
  const searchParticipants = async (query: string) => {
    if (!query.trim() || query.length < 2) {
      setParticipantSearchResults([])
      return
    }
    
    setIsSearchingParticipants(true)
    
    try {
      // Search within user's friends instead of all users
      const filteredFriends = userFriends.filter(friend => 
        friend.display_name.toLowerCase().includes(query.toLowerCase()) ||
        friend.username.toLowerCase().includes(query.toLowerCase())
      )
      
      setParticipantSearchResults(filteredFriends.map(friend => ({
        id: friend.user_id,
        username: friend.username,
        display_name: friend.display_name,
        email: friend.email || `${friend.username}@finvoice.com`
      })))
    } catch (error) {
      console.error('Error searching participants:', error)
      setParticipantSearchResults([])
    } finally {
      setIsSearchingParticipants(false)
    }
  }

  // Handle participant search input
  useEffect(() => {
    const timeoutId = setTimeout(() => {
      if (showAllUsers) {
        searchParticipants(participantSearchQuery)
      }
    }, 300) // Debounce search
    
    return () => clearTimeout(timeoutId)
  }, [participantSearchQuery, showAllUsers])

  // Add participant to expense
  const addParticipant = (participant: any) => {
    const userId = participant.user_id || participant.id
    if (!expenseParticipants.find(p => (p.user_id || p.id) === userId)) {
      const normalizedParticipant = {
        user_id: userId,
        name: participant.name || participant.display_name,
        display_name: participant.display_name || participant.name,
        username: participant.username
      }
      setExpenseParticipants(prev => [...prev, normalizedParticipant])
    }
    setParticipantSearchQuery('')
    setParticipantSearchResults([])
  }

  // Remove participant from expense
  const removeParticipant = (userId: string) => {
    setExpenseParticipants(prev => prev.filter(p => (p.user_id || p.id) !== userId))
  }

  // Add Expense functionality
  const openAddExpenseDialog = (group?: any) => {
    if (group) {
      setSelectedGroup(group)
      fetchGroupMembers(group.group_id)
    } else if (groups.length > 0) {
      setSelectedGroup(groups[0])
      fetchGroupMembers(groups[0].group_id)
    }
    setShowAddExpense(true)
  }

  // Handle group change in expense dialog
  const handleGroupChange = (group: any) => {
    setSelectedGroup(group)
    setExpenseParticipants([])
    setGroupMembers([])
    fetchGroupMembers(group.group_id)
  }

  const addExpense = async () => {
    if (!expenseDescription.trim() || !expenseAmount || !selectedGroup || expenseParticipants.length === 0) {
      return
    }
    
    setIsAddingExpense(true)
    
    try {
      const response = await fetch(`/api/groups/${selectedGroup.group_id}/expenses`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${localStorage.getItem('token')}`
        },
        body: JSON.stringify({
          description: expenseDescription,
          amount: parseFloat(expenseAmount),
          category: expenseCategory,
          merchant: expenseMerchant,
          payment_method: 'cash',
          split_method: 'equal',
          participants: expenseParticipants,
          notes: expenseNotes
        })
      })
      
      const data = await response.json()
      
      if (data.success) {
        // Reset form
        setShowAddExpense(false)
        setExpenseDescription('')
        setExpenseAmount('')
        setExpenseCategory('food')
        setExpenseMerchant('')
        setExpenseNotes('')
        setSelectedGroup(null)
        setExpenseParticipants([])
        
        // Refresh data
        await fetchGroups()
        await fetchUserSummary()
        await fetchRecentExpenses()
        
        console.log('Expense added successfully:', data)
      } else {
        console.error('Failed to add expense:', data.error)
      }
    } catch (error) {
      console.error('Error adding expense:', error)
    } finally {
      setIsAddingExpense(false)
    }
  }

  return (
    <ThemeProvider theme={darkTheme}>
      <CssBaseline />
      <Box sx={{ minHeight: '100vh', bgcolor: 'background.default', color: 'text.primary' }}>
        {/* Header */}
        <AppBar position="static" sx={{ bgcolor: 'background.paper', borderBottom: '1px solid rgba(255,255,255,0.12)' }}>
          <Toolbar>
            <Typography variant="h6" sx={{ flexGrow: 1, fontWeight: 700, background: 'linear-gradient(45deg, #e94560, #00d4aa)', backgroundClip: 'text', WebkitBackgroundClip: 'text', color: 'transparent' }}>
              FinVoice Groups
            </Typography>
            <Button 
              color="inherit" 
              onClick={() => navigate('/friends')}
              sx={{ mr: 2 }}
            >
              👥 Friends
            </Button>
            <Button 
              color="inherit" 
              onClick={() => navigate('/chat')}
              sx={{ mr: 2 }}
            >
              💬 Chat
            </Button>
            <Button 
              color="inherit" 
              onClick={() => navigate('/budgeting')}
              sx={{ mr: 2 }}
            >
              📊 Budget
            </Button>
            <Button 
              color="inherit" 
              onClick={() => navigate('/')}
            >
              🏠 Home
            </Button>
          </Toolbar>
        </AppBar>

        <Container maxWidth="lg" sx={{ py: 3 }}>
          {/* Quick Stats - Dynamic Data */}
          <Grid container spacing={3} sx={{ mb: 4 }}>
            <Grid size={{ xs: 12, sm: 6, md: 3 }}>
              <Card sx={{ background: 'linear-gradient(135deg, rgba(233, 69, 96, 0.1), rgba(233, 69, 96, 0.05))', border: '1px solid rgba(233, 69, 96, 0.3)' }}>
                <CardContent sx={{ textAlign: 'center' }}>
                  <MonetizationOn sx={{ fontSize: 40, color: 'primary.main', mb: 1 }} />
                  <Typography variant="h4" sx={{ fontWeight: 'bold', color: 'primary.main' }}>
                    {loading ? '...' : `₹${summary.youOwe.toLocaleString()}`}
                  </Typography>
                  <Typography variant="body2" color="text.secondary">You owe</Typography>
                </CardContent>
              </Card>
            </Grid>
            <Grid size={{ xs: 12, sm: 6, md: 3 }}>
              <Card sx={{ background: 'linear-gradient(135deg, rgba(0, 212, 170, 0.1), rgba(0, 212, 170, 0.05))', border: '1px solid rgba(0, 212, 170, 0.3)' }}>
                <CardContent sx={{ textAlign: 'center' }}>
                  <TrendingUp sx={{ fontSize: 40, color: 'secondary.main', mb: 1 }} />
                  <Typography variant="h4" sx={{ fontWeight: 'bold', color: 'secondary.main' }}>
                    {loading ? '...' : `₹${summary.owedToYou.toLocaleString()}`}
                  </Typography>
                  <Typography variant="body2" color="text.secondary">Owed to you</Typography>
                </CardContent>
              </Card>
            </Grid>
            <Grid size={{ xs: 12, sm: 6, md: 3 }}>
              <Card sx={{ background: 'linear-gradient(135deg, rgba(255, 179, 71, 0.1), rgba(255, 179, 71, 0.05))', border: '1px solid rgba(255, 179, 71, 0.3)' }}>
                <CardContent sx={{ textAlign: 'center' }}>
                  <Token sx={{ fontSize: 40, color: 'warning.main', mb: 1 }} />
                  <Typography variant="h4" sx={{ fontWeight: 'bold', color: 'warning.main' }}>
                    {loading ? '...' : summary.settlTokens.toLocaleString()}
                  </Typography>
                  <Typography variant="body2" color="text.secondary">SETL Tokens</Typography>
                </CardContent>
              </Card>
            </Grid>
            <Grid size={{ xs: 12, sm: 6, md: 3 }}>
              <Card sx={{ background: 'linear-gradient(135deg, rgba(0, 212, 170, 0.1), rgba(0, 212, 170, 0.05))', border: '1px solid rgba(0, 212, 170, 0.3)' }}>
                <CardContent sx={{ textAlign: 'center' }}>
                  <QueryStats sx={{ fontSize: 40, color: 'info.main', mb: 1 }} />
                  <Typography variant="h4" sx={{ fontWeight: 'bold', color: 'info.main' }}>{summary.trustScore}</Typography>
                  <Typography variant="body2" color="text.secondary">Trust Score</Typography>
                </CardContent>
              </Card>
            </Grid>
          </Grid>

          {/* Action Buttons */}
          <Box sx={{ display: 'flex', gap: 2, mb: 4, flexWrap: 'wrap' }}>
            <Button
              variant="contained"
              startIcon={<Add />}
              onClick={() => setShowCreateGroup(true)}
              sx={{ background: 'linear-gradient(45deg, #e94560, #ff6b6b)', '&:hover': { background: 'linear-gradient(45deg, #d63547, #e94560)' } }}
            >
              Create Group
            </Button>
            <Button
              variant="contained"
              startIcon={<Receipt />}
              onClick={() => openAddExpenseDialog()}
              sx={{ background: 'linear-gradient(45deg, #00d4aa, #4ecdc4)', '&:hover': { background: 'linear-gradient(45deg, #00c49a, #00d4aa)' } }}
            >
              Add Expense
            </Button>
            <Button
              variant="outlined"
              startIcon={<SyncAlt />}
              sx={{ borderColor: 'secondary.main', color: 'secondary.main' }}
            >
              Settle All
            </Button>
          </Box>

          {/* Groups and Expenses */}
          <Grid container spacing={3}>
            {/* Groups List */}
            <Grid size={{ xs: 12, md: 6 }}>
              <Card sx={{ height: '100%' }}>
                <CardContent>
                  <Typography variant="h6" sx={{ mb: 2, display: 'flex', alignItems: 'center', gap: 1 }}>
                    <Groups color="primary" /> Your Groups ({groups.length})
                  </Typography>
                  {loading ? (
                    <Typography color="text.secondary">Loading groups...</Typography>
                  ) : groups.length === 0 ? (
                    <Card sx={{ bgcolor: 'background.default', border: '1px solid rgba(255,255,255,0.1)' }}>
                      <CardContent sx={{ textAlign: 'center', py: 4 }}>
                        <Typography variant="h6" color="text.secondary" sx={{ mb: 2 }}>
                          No groups yet!
                        </Typography>
                        <Typography variant="body2" color="text.secondary" sx={{ mb: 3 }}>
                          Create your first group to start splitting expenses with friends.
                        </Typography>
                        <Button
                          variant="contained"
                          startIcon={<Add />}
                          onClick={() => setShowCreateGroup(true)}
                          sx={{ background: 'linear-gradient(45deg, #e94560, #ff6b6b)' }}
                        >
                          Create Your First Group
                        </Button>
                      </CardContent>
                    </Card>
                  ) : (
                    groups.map((group) => (
                      <Card key={group.group_id} sx={{ mb: 2, bgcolor: 'background.default', border: '1px solid rgba(255,255,255,0.1)' }}>
                        <CardContent>
                          <Box sx={{ display: 'flex', alignItems: 'center', mb: 2 }}>
                            <Avatar sx={{ mr: 2, bgcolor: 'primary.main' }}>
                              {group.name[0]}
                            </Avatar>
                            <Box sx={{ flexGrow: 1 }}>
                              <Typography variant="subtitle1" sx={{ fontWeight: 600 }}>
                                {group.name}
                              </Typography>
                              <Typography variant="body2" color="text.secondary">
                                {group.member_count} members • ₹{group.total_expenses.toLocaleString()} total
                              </Typography>
                            </Box>
                            <Box sx={{ textAlign: 'right' }}>
                              <Typography variant="h6" sx={{ 
                                color: group.pending_settlements > 0 ? 'error.main' : group.pending_settlements < 0 ? 'success.main' : 'text.secondary',
                                fontWeight: 'bold'
                              }}>
                                {group.pending_settlements === 0 ? 'Settled' : 
                                 group.pending_settlements > 0 ? `₹${group.pending_settlements.toLocaleString()}` :
                                 `+₹${Math.abs(group.pending_settlements).toLocaleString()}`}
                              </Typography>
                              <Typography variant="caption" color="text.secondary">
                                {group.pending_settlements === 0 ? 'all settled' :
                                 group.pending_settlements > 0 ? 'you owe' : 'owed to you'}
                              </Typography>
                            </Box>
                          </Box>
                          <Typography variant="body2" color="text.secondary" sx={{ mb: 1 }}>
                            {group.description || `Created ${new Date(group.created_at).toLocaleDateString()}`}
                          </Typography>
                          <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                            <Chip 
                              label={group.data_source === 'database' ? 'Active' : 'Demo'}
                              size="small"
                              color={group.data_source === 'database' ? 'success' : 'default'}
                            />
                            {group.last_activity && (
                              <Typography variant="caption" color="text.secondary">
                                Last activity: {new Date(group.last_activity).toLocaleDateString()}
                              </Typography>
                            )}
                          </Box>
                        </CardContent>
                      </Card>
                    ))
                  )}
                </CardContent>
              </Card>
            </Grid>

            {/* Recent Expenses */}
            <Grid size={{ xs: 12, md: 6 }}>
              <Card sx={{ height: '100%' }}>
                <CardContent>
                  <Typography variant="h6" sx={{ mb: 2, display: 'flex', alignItems: 'center', gap: 1 }}>
                    <Receipt color="secondary" /> Recent Expenses ({expenses.length})
                  </Typography>
                  {loading ? (
                    <Typography color="text.secondary">Loading expenses...</Typography>
                  ) : expenses.length === 0 ? (
                    <Card sx={{ bgcolor: 'background.default', border: '1px solid rgba(255,255,255,0.1)' }}>
                      <CardContent sx={{ textAlign: 'center', py: 4 }}>
                        <Typography variant="h6" color="text.secondary" sx={{ mb: 2 }}>
                          No expenses yet!
                        </Typography>
                        <Typography variant="body2" color="text.secondary">
                          Start adding expenses to track group spending.
                        </Typography>
                      </CardContent>
                    </Card>
                  ) : (
                    expenses.map((expense) => (
                      <Card key={expense.expense_id} sx={{ mb: 2, bgcolor: 'background.default', border: '1px solid rgba(255,255,255,0.1)' }}>
                        <CardContent>
                          <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'start', mb: 1 }}>
                            <Box>
                              <Typography variant="subtitle1" sx={{ fontWeight: 600 }}>
                                {expense.description}
                              </Typography>
                              <Typography variant="body2" color="text.secondary">
                                Paid by {expense.creator_name} • {new Date(expense.created_at).toLocaleDateString()}
                              </Typography>
                            </Box>
                            <Box sx={{ textAlign: 'right' }}>
                              <Typography variant="h6" sx={{ fontWeight: 'bold' }}>
                                ₹{expense.amount.toLocaleString()}
                              </Typography>
                              {expense.settlement_status === 'settled' ? (
                                <Chip 
                                  icon={<CheckCircle />} 
                                  label="Settled" 
                                  size="small" 
                                  color="success" 
                                />
                              ) : (
                                <Chip 
                                  icon={<Schedule />} 
                                  label={expense.settlement_status || 'Pending'} 
                                  size="small" 
                                  color="warning" 
                                />
                              )}
                            </Box>
                          </Box>
                          <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mt: 2 }}>
                            <Box sx={{ display: 'flex', gap: 1 }}>
                              <Chip label={expense.category || 'General'} size="small" variant="outlined" />
                              <Chip 
                                icon={<Token />} 
                                label={`${Math.floor(expense.amount * 0.01)} SETL`} 
                                size="small" 
                                color="primary" 
                              />
                            </Box>
                            <Typography variant="caption" color="text.secondary">
                              Split between {expense.participants?.length || 1} people
                            </Typography>
                          </Box>
                          {expense.merchant && (
                            <Typography variant="caption" color="text.secondary" sx={{ mt: 1, display: 'block' }}>
                              From: {expense.merchant}
                            </Typography>
                          )}
                        </CardContent>
                      </Card>
                    ))
                  )}
                </CardContent>
              </Card>
            </Grid>
          </Grid>
        </Container>

        {/* Create Group Dialog - Enhanced with User Search and OTP Workflow */}
        <Dialog open={showCreateGroup} onClose={() => setShowCreateGroup(false)} maxWidth="md" fullWidth>
          <DialogTitle>Create New Group</DialogTitle>
          <DialogContent>
            <TextField
              fullWidth
              label="Group Name"
              value={newGroupName}
              onChange={(e) => setNewGroupName(e.target.value)}
              sx={{ mb: 2, mt: 1 }}
              helperText="Choose a memorable name for your group"
            />
            <TextField
              fullWidth
              label="Description (Optional)"
              value={newGroupDescription}
              onChange={(e) => setNewGroupDescription(e.target.value)}
              sx={{ mb: 3 }}
              multiline
              rows={2}
              helperText="What's this group for? (e.g., Weekend dinners, Trip to Goa)"
            />
            
            {/* Friends Search */}
            <Typography variant="subtitle2" sx={{ mb: 2 }}>Add Friends to Group:</Typography>
            <TextField
              fullWidth
              label="Search your friends"
              value={userSearchQuery}
              onChange={(e) => setUserSearchQuery(e.target.value)}
              sx={{ mb: 2 }}
              helperText="Search your friends to add them to this group"
            />
            
            {/* Search Results */}
            {isSearching && (
              <Typography variant="body2" color="text.secondary" sx={{ mb: 1 }}>
                Searching...
              </Typography>
            )}
            
            {searchResults.length > 0 && (
              <Box sx={{ mb: 2 }}>
                <Typography variant="caption" color="text.secondary" sx={{ mb: 1, display: 'block' }}>
                  Search Results:
                </Typography>
                <Box sx={{ maxHeight: 200, overflow: 'auto', border: '1px solid rgba(255,255,255,0.12)', borderRadius: 1, p: 1 }}>
                  {searchResults.map((user) => (
                    <Card key={user.id} sx={{ mb: 1, bgcolor: 'background.default' }}>
                      <CardContent sx={{ p: 1.5, '&:last-child': { pb: 1.5 } }}>
                        <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                          <Box>
                            <Typography variant="subtitle2" sx={{ fontWeight: 600 }}>
                              {user.display_name}
                            </Typography>
                            <Typography variant="caption" color="text.secondary">
                              @{user.username} • {user.email}
                            </Typography>
                          </Box>
                          <Button
                            size="small"
                            onClick={() => addUser(user)}
                            disabled={selectedUsers.find(u => u.id === user.id)}
                            sx={{ minWidth: 'auto' }}
                          >
                            {selectedUsers.find(u => u.id === user.id) ? '✓ Added' : 'Add'}
                          </Button>
                        </Box>
                      </CardContent>
                    </Card>
                  ))}
                </Box>
              </Box>
            )}
            
            {userSearchQuery.length >= 2 && searchResults.length === 0 && !isSearching && (
              <Alert severity="warning" sx={{ mb: 2 }}>
                No friends found matching "{userSearchQuery}". Add them as friends first to include in groups.
              </Alert>
            )}
            
            {/* Selected Users */}
            {selectedUsers.length > 0 && (
              <Box sx={{ mb: 2 }}>
                <Typography variant="subtitle2" sx={{ mb: 1 }}>
                  Selected Users ({selectedUsers.length}):
                </Typography>
                <Box sx={{ display: 'flex', flexWrap: 'wrap', gap: 1 }}>
                  {selectedUsers.map((user) => (
                    <Chip
                      key={user.id}
                      label={user.display_name}
                      onDelete={() => removeUser(user.id)}
                      color="primary"
                      avatar={<Avatar sx={{ width: 20, height: 20 }}>{user.display_name[0]}</Avatar>}
                    />
                  ))}
                </Box>
                <Alert severity="success" sx={{ mt: 2 }}>
                  ✅ {selectedUsers.length} users will be added to your group
                </Alert>
              </Box>
            )}
            
            <Alert severity="info" sx={{ mt: 2 }}>
              💡 Groups earn SETL tokens for settlements and activities!
            </Alert>
          </DialogContent>
          <DialogActions>
            <Button 
              onClick={() => {
                setShowCreateGroup(false)
                setNewGroupName('')
                setNewGroupDescription('')
                setSelectedUsers([])
                setUserSearchQuery('')
                setSearchResults([])
              }}
              disabled={isCreatingGroup}
            >
              Cancel
            </Button>
            <Button 
              variant="contained" 
              onClick={createGroup}
              disabled={!newGroupName.trim() || selectedUsers.length === 0 || isCreatingGroup}
              sx={{ background: 'linear-gradient(45deg, #e94560, #ff6b6b)' }}
            >
              {isCreatingGroup ? 'Creating...' : 'Create Group'}
            </Button>
          </DialogActions>
        </Dialog>
        
        
        {/* Add Expense Dialog */}
        <Dialog open={showAddExpense} onClose={() => setShowAddExpense(false)} maxWidth="sm" fullWidth>
          <DialogTitle>Add New Expense</DialogTitle>
          <DialogContent>
            {/* Group Selection */}
            {groups.length > 1 && (
              <Box sx={{ mb: 3 }}>
                <Typography variant="subtitle2" sx={{ mb: 1 }}>Select Group:</Typography>
                <Box sx={{ display: 'flex', flexWrap: 'wrap', gap: 1 }}>
                  {groups.map((group) => (
                    <Chip
                      key={group.group_id}
                      label={group.name}
                      clickable
                      color={selectedGroup?.group_id === group.group_id ? 'primary' : 'default'}
                      onClick={() => handleGroupChange(group)}
                    />
                  ))}
                </Box>
              </Box>
            )}
            
            <TextField
              fullWidth
              label="Description"
              value={expenseDescription}
              onChange={(e) => setExpenseDescription(e.target.value)}
              sx={{ mb: 2, mt: 1 }}
              helperText="What did you spend on? (e.g., Lunch at Pizza Hut)"
            />
            
            <TextField
              fullWidth
              label="Amount (₹)"
              value={expenseAmount}
              onChange={(e) => setExpenseAmount(e.target.value)}
              sx={{ mb: 2 }}
              type="number"
              inputProps={{ min: 0, step: 0.01 }}
              helperText="Enter the total amount spent"
            />
            
            <Box sx={{ display: 'flex', gap: 2, mb: 2 }}>
              <TextField
                select
                label="Category"
                value={expenseCategory}
                onChange={(e) => setExpenseCategory(e.target.value)}
                sx={{ flex: 1 }}
                SelectProps={{
                  native: true,
                }}
              >
                <option value="food">Food & Dining</option>
                <option value="transport">Transportation</option>
                <option value="entertainment">Entertainment</option>
                <option value="shopping">Shopping</option>
                <option value="travel">Travel</option>
                <option value="utilities">Utilities</option>
                <option value="other">Other</option>
              </TextField>
              
              <TextField
                label="Merchant (Optional)"
                value={expenseMerchant}
                onChange={(e) => setExpenseMerchant(e.target.value)}
                sx={{ flex: 1 }}
                helperText="Where did you spend?"
              />
            </Box>
            
            <TextField
              fullWidth
              label="Notes (Optional)"
              value={expenseNotes}
              onChange={(e) => setExpenseNotes(e.target.value)}
              sx={{ mb: 2 }}
              multiline
              rows={2}
              helperText="Any additional details about this expense"
            />
            
            {/* Participants */}
            <Typography variant="subtitle2" sx={{ mb: 1 }}>
              Split Between ({expenseParticipants.length} people):
            </Typography>
            
            {/* Current participants */}
            <Box sx={{ display: 'flex', flexWrap: 'wrap', gap: 1, mb: 2 }}>
              {expenseParticipants.map((participant, idx) => (
                <Chip
                  key={idx}
                  label={participant.name || participant.display_name}
                  color="primary"
                  avatar={<Avatar sx={{ width: 20, height: 20 }}>{(participant.name || participant.display_name)[0]}</Avatar>}
                  onDelete={() => removeParticipant(participant.user_id || participant.id)}
                />
              ))}
            </Box>
            
            {/* Add participants */}
            <Box sx={{ mb: 2 }}>
              <Box sx={{ display: 'flex', gap: 1, mb: 2 }}>
                <Button
                  variant={showAllUsers ? "contained" : "outlined"}
                  size="small"
                  onClick={() => setShowAllUsers(!showAllUsers)}
                  sx={{ minWidth: 'auto' }}
                >
                  {showAllUsers ? 'Hide Search' : 'Add People'}
                </Button>
                {selectedGroup && groupMembers.length > 0 && (
                  <Typography variant="caption" color="text.secondary" sx={{ alignSelf: 'center' }}>
                    or select from group members below
                  </Typography>
                )}
              </Box>
              
              {/* User search for all platform users */}
              {showAllUsers && (
                <Box sx={{ mb: 2 }}>
                  <TextField
                    fullWidth
                    size="small"
                    label="Search your friends"
                    value={participantSearchQuery}
                    onChange={(e) => setParticipantSearchQuery(e.target.value)}
                    sx={{ mb: 2 }}
                    helperText="Search your friends to split this expense with"
                  />
                  
                  {isSearchingParticipants && (
                    <Typography variant="body2" color="text.secondary" sx={{ mb: 1 }}>
                      Searching...
                    </Typography>
                  )}
                  
                  {participantSearchResults.length > 0 && (
                    <Box sx={{ maxHeight: 150, overflow: 'auto', border: '1px solid rgba(255,255,255,0.12)', borderRadius: 1, p: 1 }}>
                      {participantSearchResults.map((user) => (
                        <Box key={user.id} sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', p: 1, '&:hover': { bgcolor: 'rgba(255,255,255,0.05)' } }}>
                          <Box>
                            <Typography variant="body2" sx={{ fontWeight: 600 }}>
                              {user.display_name}
                            </Typography>
                            <Typography variant="caption" color="text.secondary">
                              @{user.username}
                            </Typography>
                          </Box>
                          <Button
                            size="small"
                            onClick={() => addParticipant(user)}
                            disabled={expenseParticipants.find(p => (p.user_id || p.id) === user.id)}
                          >
                            {expenseParticipants.find(p => (p.user_id || p.id) === user.id) ? '✓ Added' : 'Add'}
                          </Button>
                        </Box>
                      ))}
                    </Box>
                  )}
                  
                  {participantSearchQuery.length >= 2 && participantSearchResults.length === 0 && !isSearchingParticipants && (
                    <Alert severity="info" sx={{ mb: 1 }}>
                      No friends found matching "{participantSearchQuery}". Add them as friends first.
                    </Alert>
                  )}
                </Box>
              )}
              
              {/* Group members quick add */}
              {selectedGroup && groupMembers.length > 0 && (
                <Box>
                  <Typography variant="caption" color="text.secondary" sx={{ mb: 1, display: 'block' }}>
                    Quick add from {selectedGroup.name}:
                  </Typography>
                  <Box sx={{ display: 'flex', flexWrap: 'wrap', gap: 1 }}>
                    {groupMembers.map((member) => (
                      <Chip
                        key={member.user_id}
                        label={member.name}
                        size="small"
                        clickable
                        color={expenseParticipants.find(p => (p.user_id || p.id) === member.user_id) ? "primary" : "default"}
                        onClick={() => expenseParticipants.find(p => (p.user_id || p.id) === member.user_id) 
                          ? removeParticipant(member.user_id) 
                          : addParticipant(member)
                        }
                      />
                    ))}
                  </Box>
                </Box>
              )}
            </Box>
            
            {expenseAmount && expenseParticipants.length > 0 && (
              <Alert severity="info" sx={{ mt: 2 }}>
                💰 Each person pays: ₹{(parseFloat(expenseAmount) / expenseParticipants.length).toFixed(2)}
                <br />
                🪙 SETL Tokens earned: {Math.floor(parseFloat(expenseAmount) * 0.01)}
              </Alert>
            )}
          </DialogContent>
          <DialogActions>
            <Button 
              onClick={() => {
                setShowAddExpense(false)
                setExpenseDescription('')
                setExpenseAmount('')
                setExpenseCategory('food')
                setExpenseMerchant('')
                setExpenseNotes('')
                setSelectedGroup(null)
                setExpenseParticipants([])
              }}
              disabled={isAddingExpense}
            >
              Cancel
            </Button>
            <Button 
              variant="contained" 
              onClick={addExpense}
              disabled={!expenseDescription.trim() || !expenseAmount || !selectedGroup || isAddingExpense}
              sx={{ background: 'linear-gradient(45deg, #00d4aa, #4ecdc4)' }}
            >
              {isAddingExpense ? 'Adding...' : 'Add Expense'}
            </Button>
          </DialogActions>
        </Dialog>
      </Box>
    </ThemeProvider>
  )
}

// Advanced Budgeting & Financial Analysis App
function BudgetingApp() {
  const navigate = useNavigate()
  const [budgetData, setBudgetData] = useState({
    totalBudget: 0,
    totalSpent: 0,
    categorizedBudgets: [],
    monthlySpending: [],
    savingsGoals: []
  })
  const [loading, setLoading] = useState(true)
  const [selectedPeriod, setSelectedPeriod] = useState('current_month')
  
  // Budget creation/editing
  const [showCreateBudget, setShowCreateBudget] = useState(false)
  const [budgetCategory, setBudgetCategory] = useState('')
  const [budgetAmount, setBudgetAmount] = useState('')
  const [budgetPeriod, setBudgetPeriod] = useState('monthly')
  
  // Savings goals
  const [showCreateGoal, setShowCreateGoal] = useState(false)
  const [goalTitle, setGoalTitle] = useState('')
  const [goalAmount, setGoalAmount] = useState('')
  const [goalDeadline, setGoalDeadline] = useState('')

  useEffect(() => {
    fetchBudgetData()
    fetchAdvancedAnalytics()
  }, [selectedPeriod])

  const fetchBudgetData = async () => {
    try {
      const response = await fetch(`/api/budget/overview?period=${selectedPeriod}`, {
        headers: {
          'Authorization': `Bearer ${localStorage.getItem('token')}`
        }
      })
      
      const data = await response.json()
      if (data.success) {
        setBudgetData(data.budget_data || {
          totalBudget: 25000,
          totalSpent: 18500,
          categorizedBudgets: [
            { category: 'Food & Dining', budgeted: 8000, spent: 6500, color: '#e94560' },
            { category: 'Transportation', budgeted: 5000, spent: 3200, color: '#00d4aa' },
            { category: 'Entertainment', budgeted: 3000, spent: 2800, color: '#ffb347' },
            { category: 'Shopping', budgeted: 4000, spent: 4200, color: '#9b59b6' },
            { category: 'Utilities', budgeted: 3000, spent: 1500, color: '#3498db' },
            { category: 'Others', budgeted: 2000, spent: 300, color: '#95a5a6' }
          ],
          monthlySpending: [
            { month: 'Jan', spent: 15000, budget: 20000 },
            { month: 'Feb', spent: 18000, budget: 20000 },
            { month: 'Mar', spent: 16500, budget: 22000 },
            { month: 'Apr', spent: 19200, budget: 24000 },
            { month: 'May', spent: 18500, budget: 25000 }
          ],
          savingsGoals: [
            { title: 'Emergency Fund', target: 100000, current: 45000, deadline: '2024-12-31', color: '#27ae60' },
            { title: 'Vacation Trip', target: 50000, current: 32000, deadline: '2024-08-15', color: '#f39c12' },
            { title: 'New Laptop', target: 80000, current: 65000, deadline: '2024-09-30', color: '#8e44ad' }
          ]
        })
      }
    } catch (error) {
      console.error('Failed to fetch budget data:', error)
    } finally {
      setLoading(false)
    }
  }

  const fetchAdvancedAnalytics = async () => {
    // Fetch advanced analytics data
    try {
      const response = await fetch(`/api/analytics/advanced?period=${selectedPeriod}`, {
        headers: {
          'Authorization': `Bearer ${localStorage.getItem('token')}`
        }
      })
    } catch (error) {
      console.error('Failed to fetch analytics:', error)
    }
  }

  const createBudget = async () => {
    if (!budgetCategory.trim() || !budgetAmount) return
    
    try {
      const response = await fetch('/api/budget/create', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${localStorage.getItem('token')}`
        },
        body: JSON.stringify({
          category: budgetCategory,
          amount: parseFloat(budgetAmount),
          period: budgetPeriod
        })
      })
      
      const data = await response.json()
      if (data.success) {
        await fetchBudgetData()
        setShowCreateBudget(false)
        setBudgetCategory('')
        setBudgetAmount('')
        setBudgetPeriod('monthly')
      }
    } catch (error) {
      console.error('Failed to create budget:', error)
    }
  }

  const createSavingsGoal = async () => {
    if (!goalTitle.trim() || !goalAmount || !goalDeadline) return
    
    try {
      const response = await fetch('/api/savings/create-goal', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${localStorage.getItem('token')}`
        },
        body: JSON.stringify({
          title: goalTitle,
          target_amount: parseFloat(goalAmount),
          deadline: goalDeadline
        })
      })
      
      const data = await response.json()
      if (data.success) {
        await fetchBudgetData()
        setShowCreateGoal(false)
        setGoalTitle('')
        setGoalAmount('')
        setGoalDeadline('')
      }
    } catch (error) {
      console.error('Failed to create savings goal:', error)
    }
  }

  return (
    <ThemeProvider theme={darkTheme}>
      <CssBaseline />
      <Box sx={{ minHeight: '100vh', bgcolor: 'background.default', color: 'text.primary' }}>
        {/* Header */}
        <AppBar position="static" sx={{ bgcolor: 'background.paper', borderBottom: '1px solid rgba(255,255,255,0.12)' }}>
          <Toolbar>
            <Typography variant="h6" sx={{ flexGrow: 1, fontWeight: 700, background: 'linear-gradient(45deg, #e94560, #00d4aa)', backgroundClip: 'text', WebkitBackgroundClip: 'text', color: 'transparent' }}>
              📊 Budget & Analysis
            </Typography>
            <Button 
              color="inherit" 
              onClick={() => navigate('/friends')}
              sx={{ mr: 2 }}
            >
              👥 Friends
            </Button>
            <Button 
              color="inherit" 
              onClick={() => navigate('/groups')}
              sx={{ mr: 2 }}
            >
              💰 Groups
            </Button>
            <Button 
              color="inherit" 
              onClick={() => navigate('/chat')}
              sx={{ mr: 2 }}
            >
              💬 Chat
            </Button>
            <Button 
              color="inherit" 
              onClick={() => navigate('/')}
            >
              🏠 Home
            </Button>
          </Toolbar>
        </AppBar>

        <Container maxWidth="lg" sx={{ py: 3 }}>
          {/* Period Selector */}
          <Box sx={{ display: 'flex', gap: 2, mb: 4, alignItems: 'center' }}>
            <Typography variant="h6">Viewing:</Typography>
            <Box sx={{ display: 'flex', gap: 1 }}>
              {[
                { value: 'current_month', label: 'This Month' },
                { value: 'last_month', label: 'Last Month' },
                { value: 'quarter', label: 'This Quarter' },
                { value: 'year', label: 'This Year' }
              ].map((period) => (
                <Chip
                  key={period.value}
                  label={period.label}
                  clickable
                  color={selectedPeriod === period.value ? 'primary' : 'default'}
                  onClick={() => setSelectedPeriod(period.value)}
                />
              ))}
            </Box>
          </Box>

          {/* Main Stats Dashboard */}
          <Grid container spacing={3} sx={{ mb: 4 }}>
            <Grid size={{ xs: 12, sm: 6, md: 3 }}>
              <Card sx={{ background: 'linear-gradient(135deg, rgba(0, 212, 170, 0.1), rgba(0, 212, 170, 0.05))', border: '1px solid rgba(0, 212, 170, 0.3)' }}>
                <CardContent sx={{ textAlign: 'center' }}>
                  <AccountBalance sx={{ fontSize: 40, color: 'secondary.main', mb: 1 }} />
                  <Typography variant="h4" sx={{ fontWeight: 'bold', color: 'secondary.main' }}>
                    ₹{loading ? '...' : budgetData.totalBudget?.toLocaleString() || '0'}
                  </Typography>
                  <Typography variant="body2" color="text.secondary">Total Budget</Typography>
                </CardContent>
              </Card>
            </Grid>
            
            <Grid size={{ xs: 12, sm: 6, md: 3 }}>
              <Card sx={{ background: 'linear-gradient(135deg, rgba(233, 69, 96, 0.1), rgba(233, 69, 96, 0.05))', border: '1px solid rgba(233, 69, 96, 0.3)' }}>
                <CardContent sx={{ textAlign: 'center' }}>
                  <ShoppingCart sx={{ fontSize: 40, color: 'primary.main', mb: 1 }} />
                  <Typography variant="h4" sx={{ fontWeight: 'bold', color: 'primary.main' }}>
                    ₹{loading ? '...' : budgetData.totalSpent?.toLocaleString() || '0'}
                  </Typography>
                  <Typography variant="body2" color="text.secondary">Total Spent</Typography>
                </CardContent>
              </Card>
            </Grid>

            <Grid size={{ xs: 12, sm: 6, md: 3 }}>
              <Card sx={{ background: 'linear-gradient(135deg, rgba(255, 179, 71, 0.1), rgba(255, 179, 71, 0.05))', border: '1px solid rgba(255, 179, 71, 0.3)' }}>
                <CardContent sx={{ textAlign: 'center' }}>
                  <Savings sx={{ fontSize: 40, color: 'warning.main', mb: 1 }} />
                  <Typography variant="h4" sx={{ fontWeight: 'bold', color: 'warning.main' }}>
                    ₹{loading ? '...' : ((budgetData.totalBudget || 0) - (budgetData.totalSpent || 0)).toLocaleString()}
                  </Typography>
                  <Typography variant="body2" color="text.secondary">Remaining</Typography>
                </CardContent>
              </Card>
            </Grid>

            <Grid size={{ xs: 12, sm: 6, md: 3 }}>
              <Card sx={{ background: 'linear-gradient(135deg, rgba(156, 39, 176, 0.1), rgba(156, 39, 176, 0.05))', border: '1px solid rgba(156, 39, 176, 0.3)' }}>
                <CardContent sx={{ textAlign: 'center' }}>
                  <Assessment sx={{ fontSize: 40, color: '#9c27b0', mb: 1 }} />
                  <Typography variant="h4" sx={{ fontWeight: 'bold', color: '#9c27b0' }}>
                    {loading ? '...' : Math.round(((budgetData.totalSpent || 0) / (budgetData.totalBudget || 1)) * 100)}%
                  </Typography>
                  <Typography variant="body2" color="text.secondary">Budget Used</Typography>
                </CardContent>
              </Card>
            </Grid>
          </Grid>

          {/* Action Buttons */}
          <Box sx={{ display: 'flex', gap: 2, mb: 4, flexWrap: 'wrap' }}>
            <Button
              variant="contained"
              startIcon={<Add />}
              onClick={() => setShowCreateBudget(true)}
              sx={{ background: 'linear-gradient(45deg, #e94560, #ff6b6b)', '&:hover': { background: 'linear-gradient(45deg, #d63547, #e94560)' } }}
            >
              Create Budget
            </Button>
            <Button
              variant="contained"
              startIcon={<Savings />}
              onClick={() => setShowCreateGoal(true)}
              sx={{ background: 'linear-gradient(45deg, #00d4aa, #4ecdc4)', '&:hover': { background: 'linear-gradient(45deg, #00c49a, #00d4aa)' } }}
            >
              Add Savings Goal
            </Button>
            <Button
              variant="outlined"
              startIcon={<Timeline />}
              sx={{ borderColor: 'secondary.main', color: 'secondary.main' }}
            >
              View Reports
            </Button>
          </Box>

          <Grid container spacing={3}>
            {/* Category Budgets */}
            <Grid size={{ xs: 12, md: 8 }}>
              <Card sx={{ height: '100%' }}>
                <CardContent>
                  <Typography variant="h6" sx={{ mb: 3, display: 'flex', alignItems: 'center', gap: 1 }}>
                    <Category color="primary" /> Category Budgets
                  </Typography>
                  {loading ? (
                    <Typography color="text.secondary">Loading budget data...</Typography>
                  ) : (
                    budgetData.categorizedBudgets?.map((category, index) => {
                      const percentage = (category.spent / category.budgeted) * 100
                      const isOverBudget = category.spent > category.budgeted
                      
                      return (
                        <Card key={index} sx={{ mb: 2, bgcolor: 'background.default', border: '1px solid rgba(255,255,255,0.1)' }}>
                          <CardContent sx={{ p: 3 }}>
                            <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mb: 2 }}>
                              <Box>
                                <Typography variant="subtitle1" sx={{ fontWeight: 600 }}>
                                  {category.category}
                                </Typography>
                                <Typography variant="body2" color="text.secondary">
                                  ₹{category.spent.toLocaleString()} of ₹{category.budgeted.toLocaleString()}
                                </Typography>
                              </Box>
                              <Box sx={{ textAlign: 'right' }}>
                                <Typography variant="h6" sx={{ 
                                  color: isOverBudget ? 'error.main' : 'success.main',
                                  fontWeight: 'bold'
                                }}>
                                  {Math.round(percentage)}%
                                </Typography>
                                <Chip 
                                  label={isOverBudget ? 'Over Budget' : 'On Track'} 
                                  size="small" 
                                  color={isOverBudget ? 'error' : 'success'} 
                                />
                              </Box>
                            </Box>
                            <Box sx={{ width: '100%', bgcolor: 'background.paper', borderRadius: 1, overflow: 'hidden' }}>
                              <Box 
                                sx={{ 
                                  width: `${Math.min(percentage, 100)}%`, 
                                  height: 8, 
                                  bgcolor: isOverBudget ? 'error.main' : category.color,
                                  transition: 'width 0.3s ease'
                                }} 
                              />
                            </Box>
                            <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mt: 1 }}>
                              <Typography variant="caption" color="text.secondary">
                                Remaining: ₹{Math.max(0, category.budgeted - category.spent).toLocaleString()}
                              </Typography>
                              {isOverBudget && (
                                <Typography variant="caption" color="error.main">
                                  Overspent by ₹{(category.spent - category.budgeted).toLocaleString()}
                                </Typography>
                              )}
                            </Box>
                          </CardContent>
                        </Card>
                      )
                    })
                  )}
                </CardContent>
              </Card>
            </Grid>

            {/* Savings Goals */}
            <Grid size={{ xs: 12, md: 4 }}>
              <Card sx={{ height: '100%' }}>
                <CardContent>
                  <Typography variant="h6" sx={{ mb: 3, display: 'flex', alignItems: 'center', gap: 1 }}>
                    <Savings color="secondary" /> Savings Goals
                  </Typography>
                  {loading ? (
                    <Typography color="text.secondary">Loading savings goals...</Typography>
                  ) : budgetData.savingsGoals?.length === 0 ? (
                    <Card sx={{ bgcolor: 'background.default', border: '1px solid rgba(255,255,255,0.1)' }}>
                      <CardContent sx={{ textAlign: 'center', py: 3 }}>
                        <Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>
                          No savings goals set
                        </Typography>
                        <Button
                          variant="contained"
                          size="small"
                          onClick={() => setShowCreateGoal(true)}
                          sx={{ background: 'linear-gradient(45deg, #00d4aa, #4ecdc4)' }}
                        >
                          Create Goal
                        </Button>
                      </CardContent>
                    </Card>
                  ) : (
                    budgetData.savingsGoals?.map((goal, index) => {
                      const percentage = (goal.current / goal.target) * 100
                      const daysLeft = Math.ceil((new Date(goal.deadline).getTime() - new Date().getTime()) / (1000 * 60 * 60 * 24))
                      
                      return (
                        <Card key={index} sx={{ mb: 2, bgcolor: 'background.default', border: '1px solid rgba(255,255,255,0.1)' }}>
                          <CardContent sx={{ p: 2 }}>
                            <Typography variant="subtitle2" sx={{ fontWeight: 600, mb: 1 }}>
                              {goal.title}
                            </Typography>
                            <Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>
                              ₹{goal.current.toLocaleString()} / ₹{goal.target.toLocaleString()}
                            </Typography>
                            <Box sx={{ width: '100%', bgcolor: 'background.paper', borderRadius: 1, overflow: 'hidden', mb: 1 }}>
                              <Box 
                                sx={{ 
                                  width: `${Math.min(percentage, 100)}%`, 
                                  height: 6, 
                                  bgcolor: goal.color,
                                  transition: 'width 0.3s ease'
                                }} 
                              />
                            </Box>
                            <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                              <Typography variant="caption" sx={{ color: goal.color, fontWeight: 600 }}>
                                {Math.round(percentage)}%
                              </Typography>
                              <Typography variant="caption" color="text.secondary">
                                {daysLeft > 0 ? `${daysLeft} days left` : 'Overdue'}
                              </Typography>
                            </Box>
                          </CardContent>
                        </Card>
                      )
                    })
                  )}
                </CardContent>
              </Card>
            </Grid>
          </Grid>
        </Container>

        {/* Create Budget Dialog */}
        <Dialog open={showCreateBudget} onClose={() => setShowCreateBudget(false)} maxWidth="sm" fullWidth>
          <DialogTitle>Create New Budget</DialogTitle>
          <DialogContent>
            <TextField
              fullWidth
              select
              label="Category"
              value={budgetCategory}
              onChange={(e) => setBudgetCategory(e.target.value)}
              sx={{ mb: 2, mt: 1 }}
              SelectProps={{ native: true }}
            >
              <option value="">Select Category</option>
              <option value="food">Food & Dining</option>
              <option value="transport">Transportation</option>
              <option value="entertainment">Entertainment</option>
              <option value="shopping">Shopping</option>
              <option value="utilities">Utilities</option>
              <option value="health">Healthcare</option>
              <option value="education">Education</option>
              <option value="travel">Travel</option>
              <option value="other">Other</option>
            </TextField>
            
            <TextField
              fullWidth
              label="Budget Amount (₹)"
              value={budgetAmount}
              onChange={(e) => setBudgetAmount(e.target.value)}
              sx={{ mb: 2 }}
              type="number"
              inputProps={{ min: 0 }}
            />
            
            <TextField
              fullWidth
              select
              label="Budget Period"
              value={budgetPeriod}
              onChange={(e) => setBudgetPeriod(e.target.value)}
              SelectProps={{ native: true }}
            >
              <option value="weekly">Weekly</option>
              <option value="monthly">Monthly</option>
              <option value="quarterly">Quarterly</option>
              <option value="yearly">Yearly</option>
            </TextField>
          </DialogContent>
          <DialogActions>
            <Button onClick={() => setShowCreateBudget(false)}>Cancel</Button>
            <Button 
              variant="contained" 
              onClick={createBudget}
              disabled={!budgetCategory || !budgetAmount}
              sx={{ background: 'linear-gradient(45deg, #e94560, #ff6b6b)' }}
            >
              Create Budget
            </Button>
          </DialogActions>
        </Dialog>

        {/* Create Savings Goal Dialog */}
        <Dialog open={showCreateGoal} onClose={() => setShowCreateGoal(false)} maxWidth="sm" fullWidth>
          <DialogTitle>Create Savings Goal</DialogTitle>
          <DialogContent>
            <TextField
              fullWidth
              label="Goal Title"
              value={goalTitle}
              onChange={(e) => setGoalTitle(e.target.value)}
              sx={{ mb: 2, mt: 1 }}
              placeholder="e.g., Emergency Fund, Vacation, New Car"
            />
            
            <TextField
              fullWidth
              label="Target Amount (₹)"
              value={goalAmount}
              onChange={(e) => setGoalAmount(e.target.value)}
              sx={{ mb: 2 }}
              type="number"
              inputProps={{ min: 0 }}
            />
            
            <TextField
              fullWidth
              label="Target Date"
              value={goalDeadline}
              onChange={(e) => setGoalDeadline(e.target.value)}
              sx={{ mb: 2 }}
              type="date"
              InputLabelProps={{ shrink: true }}
            />
          </DialogContent>
          <DialogActions>
            <Button onClick={() => setShowCreateGoal(false)}>Cancel</Button>
            <Button 
              variant="contained" 
              onClick={createSavingsGoal}
              disabled={!goalTitle || !goalAmount || !goalDeadline}
              sx={{ background: 'linear-gradient(45deg, #00d4aa, #4ecdc4)' }}
            >
              Create Goal
            </Button>
          </DialogActions>
        </Dialog>
      </Box>
    </ThemeProvider>
  )
}

// Main App component - QueryClient handled in main.tsx
function App() {
  return (
    <Router>
      <Routes>
        <Route path="/" element={<LandingPage />} />
        <Route path="/chat" element={<FinVoiceApp />} />
        <Route path="/groups" element={<GroupExpenseApp />} />
        <Route path="/*" element={<LandingPage />} />
      </Routes>
    </Router>
  )
}

export default App