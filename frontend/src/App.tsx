import React, { useState, useEffect } from 'react';
import { BrowserRouter as Router, Routes, Route, Navigate, useNavigate } from 'react-router-dom';
import { ThemeProvider, createTheme } from '@mui/material/styles';
import { 
  CssBaseline, Box, Snackbar, Alert, Typography, Button, Container, 
  Card, CardContent, Grid, AppBar, Toolbar, Chip, Avatar, Dialog, 
  DialogTitle, DialogContent, DialogActions, TextField 
} from '@mui/material';
import { 
  MonetizationOn, TrendingUp, Token, QueryStats, Add, Receipt, 
  SyncAlt, Groups, CheckCircle, Schedule 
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

// Simple FinVoice chat app placeholder  
function FinVoiceApp() {
  return (
    <Box sx={{ p: 3 }}>
      <Typography variant="h4" gutterBottom>
        FinVoice Chat Interface
      </Typography>
      <Typography variant="body1">
        Voice-powered financial chat interface coming soon...
      </Typography>
    </Box>
  )
}

// Group Expense Management App (Splitwise-like)
function GroupExpenseApp() {
  const navigate = useNavigate()
  // const { user, isAuthenticated } = useAuthStore()
  // const { address, isConnected } = useWallet()
  // const [activeTab, setActiveTab] = useState(0)
  const [groups] = useState([
    {
      id: '1',
      name: 'College Friends',
      members: ['You', 'Raj', 'Priya', 'Sarah'],
      totalExpenses: 2340,
      yourBalance: -234,
      recentActivity: 'Sarah added "Movie Night" - ₹480',
      avatar: '/api/placeholder/80/80'
    },
    {
      id: '2', 
      name: 'Goa Trip 2024',
      members: ['You', 'Arjun', 'Sneha', 'Kiran', 'Priya'],
      totalExpenses: 12400,
      yourBalance: 890,
      recentActivity: 'You paid "Hotel Booking" - ₹2400',
      avatar: '/api/placeholder/80/80'
    }
  ])
  
  const [expenses] = useState([
    {
      id: '1',
      title: 'Dinner at Paradise',
      amount: 850,
      paidBy: 'You',
      splitBetween: ['You', 'Raj', 'Priya', 'Sarah'],
      date: '2024-01-15',
      settled: false,
      category: 'Food',
      settlTokens: 85
    },
    {
      id: '2',
      title: 'Uber to Airport', 
      amount: 340,
      paidBy: 'Arjun',
      splitBetween: ['You', 'Arjun', 'Sneha'],
      date: '2024-01-14',
      settled: true,
      category: 'Travel',
      settlTokens: 34
    }
  ])

  const [showCreateGroup, setShowCreateGroup] = useState(false)
  // const [showAddExpense, setShowAddExpense] = useState(false)
  const [newGroupName, setNewGroupName] = useState('')
  const [selectedFriends, setSelectedFriends] = useState<string[]>([])
  
  const friends = ['Raj', 'Priya', 'Sarah', 'Arjun', 'Sneha', 'Kiran', 'Amit', 'Kavya']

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
              onClick={() => navigate('/chat')}
              sx={{ mr: 2 }}
            >
              💬 Master Chat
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
          {/* Quick Stats */}
          <Grid container spacing={3} sx={{ mb: 4 }}>
            <Grid size={{ xs: 12, sm: 6, md: 3 }}>
              <Card sx={{ background: 'linear-gradient(135deg, rgba(233, 69, 96, 0.1), rgba(233, 69, 96, 0.05))', border: '1px solid rgba(233, 69, 96, 0.3)' }}>
                <CardContent sx={{ textAlign: 'center' }}>
                  <MonetizationOn sx={{ fontSize: 40, color: 'primary.main', mb: 1 }} />
                  <Typography variant="h4" sx={{ fontWeight: 'bold', color: 'primary.main' }}>₹1,240</Typography>
                  <Typography variant="body2" color="text.secondary">You owe</Typography>
                </CardContent>
              </Card>
            </Grid>
            <Grid size={{ xs: 12, sm: 6, md: 3 }}>
              <Card sx={{ background: 'linear-gradient(135deg, rgba(0, 212, 170, 0.1), rgba(0, 212, 170, 0.05))', border: '1px solid rgba(0, 212, 170, 0.3)' }}>
                <CardContent sx={{ textAlign: 'center' }}>
                  <TrendingUp sx={{ fontSize: 40, color: 'secondary.main', mb: 1 }} />
                  <Typography variant="h4" sx={{ fontWeight: 'bold', color: 'secondary.main' }}>₹2,890</Typography>
                  <Typography variant="body2" color="text.secondary">Owed to you</Typography>
                </CardContent>
              </Card>
            </Grid>
            <Grid size={{ xs: 12, sm: 6, md: 3 }}>
              <Card sx={{ background: 'linear-gradient(135deg, rgba(255, 179, 71, 0.1), rgba(255, 179, 71, 0.05))', border: '1px solid rgba(255, 179, 71, 0.3)' }}>
                <CardContent sx={{ textAlign: 'center' }}>
                  <Token sx={{ fontSize: 40, color: 'warning.main', mb: 1 }} />
                  <Typography variant="h4" sx={{ fontWeight: 'bold', color: 'warning.main' }}>2,450</Typography>
                  <Typography variant="body2" color="text.secondary">SETL Tokens</Typography>
                </CardContent>
              </Card>
            </Grid>
            <Grid size={{ xs: 12, sm: 6, md: 3 }}>
              <Card sx={{ background: 'linear-gradient(135deg, rgba(0, 212, 170, 0.1), rgba(0, 212, 170, 0.05))', border: '1px solid rgba(0, 212, 170, 0.3)' }}>
                <CardContent sx={{ textAlign: 'center' }}>
                  <QueryStats sx={{ fontSize: 40, color: 'info.main', mb: 1 }} />
                  <Typography variant="h4" sx={{ fontWeight: 'bold', color: 'info.main' }}>95</Typography>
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
              onClick={() => {/* setShowAddExpense(true) */}}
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
                    <Groups color="primary" /> Your Groups
                  </Typography>
                  {groups.map((group) => (
                    <Card key={group.id} sx={{ mb: 2, bgcolor: 'background.default', border: '1px solid rgba(255,255,255,0.1)' }}>
                      <CardContent>
                        <Box sx={{ display: 'flex', alignItems: 'center', mb: 2 }}>
                          <Avatar src={group.avatar} sx={{ mr: 2, bgcolor: 'primary.main' }}>
                            {group.name[0]}
                          </Avatar>
                          <Box sx={{ flexGrow: 1 }}>
                            <Typography variant="subtitle1" sx={{ fontWeight: 600 }}>
                              {group.name}
                            </Typography>
                            <Typography variant="body2" color="text.secondary">
                              {group.members.length} members
                            </Typography>
                          </Box>
                          <Box sx={{ textAlign: 'right' }}>
                            <Typography variant="h6" sx={{ 
                              color: group.yourBalance > 0 ? 'success.main' : 'error.main',
                              fontWeight: 'bold'
                            }}>
                              {group.yourBalance > 0 ? '+' : ''}₹{Math.abs(group.yourBalance)}
                            </Typography>
                            <Typography variant="caption" color="text.secondary">
                              {group.yourBalance > 0 ? 'you are owed' : 'you owe'}
                            </Typography>
                          </Box>
                        </Box>
                        <Typography variant="body2" color="text.secondary" sx={{ mb: 1 }}>
                          {group.recentActivity}
                        </Typography>
                        <Box sx={{ display: 'flex', gap: 1, flexWrap: 'wrap' }}>
                          {group.members.slice(0, 4).map((member, idx) => (
                            <Chip 
                              key={idx}
                              label={member}
                              size="small"
                              avatar={<Avatar sx={{ width: 20, height: 20 }}>{member[0]}</Avatar>}
                            />
                          ))}
                          {group.members.length > 4 && (
                            <Chip label={`+${group.members.length - 4}`} size="small" />
                          )}
                        </Box>
                      </CardContent>
                    </Card>
                  ))}
                </CardContent>
              </Card>
            </Grid>

            {/* Recent Expenses */}
            <Grid size={{ xs: 12, md: 6 }}>
              <Card sx={{ height: '100%' }}>
                <CardContent>
                  <Typography variant="h6" sx={{ mb: 2, display: 'flex', alignItems: 'center', gap: 1 }}>
                    <Receipt color="secondary" /> Recent Expenses
                  </Typography>
                  {expenses.map((expense) => (
                    <Card key={expense.id} sx={{ mb: 2, bgcolor: 'background.default', border: '1px solid rgba(255,255,255,0.1)' }}>
                      <CardContent>
                        <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'start', mb: 1 }}>
                          <Box>
                            <Typography variant="subtitle1" sx={{ fontWeight: 600 }}>
                              {expense.title}
                            </Typography>
                            <Typography variant="body2" color="text.secondary">
                              Paid by {expense.paidBy} • {expense.date}
                            </Typography>
                          </Box>
                          <Box sx={{ textAlign: 'right' }}>
                            <Typography variant="h6" sx={{ fontWeight: 'bold' }}>
                              ₹{expense.amount}
                            </Typography>
                            {expense.settled ? (
                              <Chip 
                                icon={<CheckCircle />} 
                                label="Settled" 
                                size="small" 
                                color="success" 
                              />
                            ) : (
                              <Chip 
                                icon={<Schedule />} 
                                label="Pending" 
                                size="small" 
                                color="warning" 
                              />
                            )}
                          </Box>
                        </Box>
                        <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mt: 2 }}>
                          <Box sx={{ display: 'flex', gap: 1 }}>
                            <Chip label={expense.category} size="small" variant="outlined" />
                            <Chip 
                              icon={<Token />} 
                              label={`${expense.settlTokens} SETL`} 
                              size="small" 
                              color="primary" 
                            />
                          </Box>
                          <Typography variant="caption" color="text.secondary">
                            Split between {expense.splitBetween.length} people
                          </Typography>
                        </Box>
                      </CardContent>
                    </Card>
                  ))}
                </CardContent>
              </Card>
            </Grid>
          </Grid>
        </Container>

        {/* Create Group Dialog */}
        <Dialog open={showCreateGroup} onClose={() => setShowCreateGroup(false)} maxWidth="sm" fullWidth>
          <DialogTitle>Create New Group</DialogTitle>
          <DialogContent>
            <TextField
              fullWidth
              label="Group Name"
              value={newGroupName}
              onChange={(e) => setNewGroupName(e.target.value)}
              sx={{ mb: 3, mt: 1 }}
            />
            <Typography variant="subtitle2" sx={{ mb: 2 }}>Add Friends:</Typography>
            <Box sx={{ display: 'flex', flexWrap: 'wrap', gap: 1, mb: 2 }}>
              {friends.map((friend) => (
                <Chip
                  key={friend}
                  label={friend}
                  clickable
                  color={selectedFriends.includes(friend) ? 'primary' : 'default'}
                  onClick={() => {
                    setSelectedFriends(prev => 
                      prev.includes(friend) 
                        ? prev.filter(f => f !== friend)
                        : [...prev, friend]
                    )
                  }}
                  avatar={<Avatar sx={{ width: 20, height: 20 }}>{friend[0]}</Avatar>}
                />
              ))}
            </Box>
            <Alert severity="info" sx={{ mt: 2 }}>
              💡 Groups with higher trust members can handle larger expenses and earn bonus SETL tokens!
            </Alert>
          </DialogContent>
          <DialogActions>
            <Button onClick={() => setShowCreateGroup(false)}>Cancel</Button>
            <Button 
              variant="contained" 
              onClick={() => {
                // Add group creation logic here
                setShowCreateGroup(false)
                setNewGroupName('')
                setSelectedFriends([])
              }}
              disabled={!newGroupName || selectedFriends.length === 0}
            >
              Create Group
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