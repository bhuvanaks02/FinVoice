import React, { useState, useEffect } from 'react';
import { getAuthToken } from '../utils/auth';
import {
  Box,
  Container,
  Grid,
  Card,
  CardContent,
  Typography,
  Tabs,
  Tab,
  IconButton,
  Button,
  Chip,
  LinearProgress,
  Avatar,
  List,
  ListItem,
  ListItemText,
  ListItemAvatar,
  Fab,
  Dialog,
  DialogTitle,
  DialogContent,
  Badge,
  Paper,
  Divider,
  CircularProgress
} from '@mui/material';
import {
  Restaurant as FoodIcon,
  DirectionsCar as RideIcon,
  ShoppingCart as ShopIcon,
  AccountBalance as ExpenseIcon,
  Refresh as RefreshIcon,
  Add as AddIcon,
  Notifications as NotificationIcon,
  AccountBalanceWallet as WalletIcon,
  TrendingUp as TrendingIcon,
  AccessTime as TimeIcon,
  LocationOn as LocationIcon,
  Person as PersonIcon
} from '@mui/icons-material';
import { useAuthStore } from '../store/authStore';

interface DashboardData {
  orders: any[];
  rides: any[];
  shopping: any[];
  expenses: any[];
  balance: {
    total: number;
    setl_tokens: number;
    trust_level: string;
  };
  notifications: any[];
  monthly_spending: {[key: string]: number};
}

interface TabPanelProps {
  children?: React.ReactNode;
  index: number;
  value: number;
}

const TabPanel: React.FC<TabPanelProps> = ({ children, value, index }) => (
  <div hidden={value !== index} style={{ paddingTop: '16px' }}>
    {value === index && children}
  </div>
);

const UnifiedDashboard: React.FC = () => {
  const [tabValue, setTabValue] = useState(0);
  const [dashboardData, setDashboardData] = useState<DashboardData | null>(null);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const { user } = useAuthStore();

  useEffect(() => {
    fetchDashboardData();
    
    // Set up auto-refresh for active orders
    const interval = setInterval(() => {
      if (dashboardData?.orders.some(order => !['delivered', 'cancelled', 'completed'].includes(order.status))) {
        refreshDashboardData();
      }
    }, 60000); // Refresh every minute for active orders

    return () => clearInterval(interval);
  }, []);

  const fetchDashboardData = async () => {
    try {
      setLoading(true);
      
      // Fetch dashboard summary
      const summaryResponse = await fetch('/api/dashboard/summary', {
        headers: {
          'Authorization': `Bearer ${getAuthToken()}`
        }
      });
      
      // Fetch orders
      const ordersResponse = await fetch('/api/orders/live', {
        headers: {
          'Authorization': `Bearer ${getAuthToken()}`
        }
      });
      
      if (summaryResponse.ok && ordersResponse.ok) {
        const summaryData = await summaryResponse.json();
        const ordersData = await ordersResponse.json();
        
        // Transform data to match component interface
        const transformedData = {
          orders: ordersData.orders || [],
          rides: [], // Will be populated later
          shopping: [], // Will be populated later
          expenses: summaryData.summary?.balances?.by_group ? 
            Object.entries(summaryData.summary.balances.by_group).map(([groupId, groupData]: [string, any]) => ({
              id: groupId,
              description: groupData.name,
              total_amount: groupData.recent_expenses?.reduce((sum: number, exp: any) => sum + exp.amount, 0) || 0,
              your_share: groupData.recent_expenses?.reduce((sum: number, exp: any) => sum + (exp.my_share || 0), 0) || 0,
              settlement_status: groupData.balance === 0 ? 'completed' : 'pending',
              balance_owed: Math.max(0, -groupData.balance),
              balance_credit: Math.max(0, groupData.balance),
              member_count: 1, // Default, should be updated with real data
              created_at: 'Recently'
            })) : [],
          balance: {
            total: summaryData.summary?.balances?.net_balance || 0,
            setl_tokens: 0, // Will be updated when SETL integration is complete
            trust_level: 'Standard'
          },
          notifications: [],
          monthly_spending: summaryData.summary?.budget?.categories?.reduce((acc: any, cat: any) => {
            acc[cat.name] = cat.spent;
            return acc;
          }, {}) || {}
        };
        
        setDashboardData(transformedData);
      }
    } catch (error) {
      console.error('Failed to fetch dashboard data:', error);
    } finally {
      setLoading(false);
    }
  };

  const refreshDashboardData = async () => {
    try {
      setRefreshing(true);
      await fetchDashboardData();
    } finally {
      setRefreshing(false);
    }
  };

  const getStatusColor = (status: string): "default" | "primary" | "secondary" | "error" | "info" | "success" | "warning" => {
    switch (status.toLowerCase()) {
      case 'confirmed': case 'placed': return 'info';
      case 'preparing': case 'processing': return 'warning';
      case 'out_for_delivery': case 'on_the_way': return 'secondary';
      case 'delivered': case 'completed': return 'success';
      case 'cancelled': case 'failed': return 'error';
      default: return 'default';
    }
  };

  const getProgressValue = (status: string, progress?: number): number => {
    if (progress !== undefined) return progress;
    
    switch (status.toLowerCase()) {
      case 'confirmed': case 'placed': return 10;
      case 'preparing': case 'processing': return 35;
      case 'ready': case 'picked': return 60;
      case 'out_for_delivery': case 'on_the_way': return 85;
      case 'delivered': case 'completed': return 100;
      default: return 25;
    }
  };

  const formatCurrency = (amount: number) => `₹${amount.toLocaleString()}`;

  const handleTrackOrder = async (orderId: string, platform: string) => {
    try {
      const response = await fetch(`/api/orders/${orderId}/track`, {
        headers: {
          'Authorization': `Bearer ${localStorage.getItem('token')}`
        }
      });
      
      if (response.ok) {
        const trackingData = await response.json();
        console.log('Tracking data:', trackingData);
        // Would open tracking modal or navigate to tracking page
      }
    } catch (error) {
      console.error('Failed to track order:', error);
    }
  };

  if (loading) {
    return (
      <Container maxWidth="lg" sx={{ mt: 4, display: 'flex', justifyContent: 'center' }}>
        <CircularProgress />
      </Container>
    );
  }

  if (!dashboardData) {
    return (
      <Container maxWidth="lg" sx={{ mt: 4 }}>
        <Typography variant="h6" color="error">Failed to load dashboard data</Typography>
      </Container>
    );
  }

  return (
    <Container maxWidth="lg" sx={{ mt: 4, mb: 4 }}>
      {/* Header with Balance and Quick Stats */}
      <Paper elevation={2} sx={{ p: 3, mb: 3, background: 'linear-gradient(135deg, #667eea 0%, #764ba2 100%)', color: 'white' }}>
        <Grid container spacing={3} alignItems="center">
          <Grid item xs={12} md={8}>
            <Typography variant="h4" gutterBottom>
              Welcome back, {user?.name || 'User'}! 👋
            </Typography>
            <Grid container spacing={2}>
              <Grid item xs={6} md={3}>
                <Box textAlign="center">
                  <WalletIcon sx={{ fontSize: 32, mb: 1 }} />
                  <Typography variant="h6">{formatCurrency(dashboardData.balance.total)}</Typography>
                  <Typography variant="caption">Balance</Typography>
                </Box>
              </Grid>
              <Grid item xs={6} md={3}>
                <Box textAlign="center">
                  <TrendingIcon sx={{ fontSize: 32, mb: 1 }} />
                  <Typography variant="h6">{dashboardData.balance.setl_tokens.toFixed(2)}</Typography>
                  <Typography variant="caption">SETL Tokens</Typography>
                </Box>
              </Grid>
              <Grid item xs={6} md={3}>
                <Box textAlign="center">
                  <PersonIcon sx={{ fontSize: 32, mb: 1 }} />
                  <Typography variant="h6">{dashboardData.balance.trust_level}</Typography>
                  <Typography variant="caption">Trust Level</Typography>
                </Box>
              </Grid>
              <Grid item xs={6} md={3}>
                <Box textAlign="center">
                  <Badge badgeContent={dashboardData.notifications.length} color="error">
                    <NotificationIcon sx={{ fontSize: 32, mb: 1 }} />
                  </Badge>
                  <Typography variant="caption" display="block">Notifications</Typography>
                </Box>
              </Grid>
            </Grid>
          </Grid>
          <Grid item xs={12} md={4}>
            <Box display="flex" justifyContent="flex-end" alignItems="center" gap={2}>
              <IconButton 
                onClick={refreshDashboardData} 
                disabled={refreshing}
                sx={{ color: 'white' }}
              >
                <RefreshIcon className={refreshing ? 'rotating' : ''} />
              </IconButton>
              <Button variant="contained" color="secondary" startIcon={<AddIcon />}>
                New Order
              </Button>
            </Box>
          </Grid>
        </Grid>
      </Paper>

      {/* Tabs for different sections */}
      <Paper elevation={1}>
        <Tabs 
          value={tabValue} 
          onChange={(_, newValue) => setTabValue(newValue)}
          variant="fullWidth"
          sx={{ borderBottom: 1, borderColor: 'divider' }}
        >
          <Tab 
            icon={<Badge badgeContent={dashboardData.orders.length} color="primary"><FoodIcon /></Badge>} 
            label="Food Orders" 
          />
          <Tab 
            icon={<Badge badgeContent={dashboardData.rides.length} color="primary"><RideIcon /></Badge>} 
            label="Rides" 
          />
          <Tab 
            icon={<Badge badgeContent={dashboardData.shopping.length} color="primary"><ShopIcon /></Badge>} 
            label="Shopping" 
          />
          <Tab 
            icon={<Badge badgeContent={dashboardData.expenses.length} color="primary"><ExpenseIcon /></Badge>} 
            label="Group Expenses" 
          />
        </Tabs>

        {/* Food Orders Tab */}
        <TabPanel value={tabValue} index={0}>
          {dashboardData.orders.length === 0 ? (
            <Box textAlign="center" py={4}>
              <FoodIcon sx={{ fontSize: 64, color: 'grey.400', mb: 2 }} />
              <Typography variant="h6" color="textSecondary">No food orders yet</Typography>
              <Button variant="contained" sx={{ mt: 2 }}>Order Food Now</Button>
            </Box>
          ) : (
            <List>
              {dashboardData.orders.map((order, index) => (
                <React.Fragment key={order.id}>
                  <ListItem>
                    <ListItemAvatar>
                      <Avatar src={order.restaurant_image} sx={{ bgcolor: 'primary.main' }}>
                        <FoodIcon />
                      </Avatar>
                    </ListItemAvatar>
                    <ListItemText
                      primary={
                        <Box display="flex" alignItems="center" gap={1}>
                          <Typography variant="subtitle1">{order.restaurant_name || order.title}</Typography>
                          <Chip 
                            label={order.status_display} 
                            color={getStatusColor(order.status)}
                            size="small"
                          />
                        </Box>
                      }
                      secondary={
                        <Box>
                          <Typography variant="body2" color="textSecondary">
                            {formatCurrency(order.amount)} • {order.platform_display} • {order.created_at}
                          </Typography>
                          {!['delivered', 'cancelled', 'completed'].includes(order.status) && (
                            <Box sx={{ mt: 1, mb: 1 }}>
                              <LinearProgress 
                                variant="determinate" 
                                value={getProgressValue(order.status, order.progress)} 
                                sx={{ height: 6, borderRadius: 3 }}
                              />
                              <Typography variant="caption" color="textSecondary">
                                {order.estimated_delivery || 'Calculating delivery time...'}
                              </Typography>
                            </Box>
                          )}
                        </Box>
                      }
                    />
                    <Box display="flex" flexDirection="column" gap={1}>
                      {!['delivered', 'cancelled', 'completed'].includes(order.status) && (
                        <Button 
                          variant="outlined" 
                          size="small"
                          onClick={() => handleTrackOrder(order.id, order.service_provider)}
                        >
                          Track
                        </Button>
                      )}
                      {order.group_expense_id && (
                        <Chip label="Group Split" color="secondary" size="small" />
                      )}
                    </Box>
                  </ListItem>
                  {index < dashboardData.orders.length - 1 && <Divider variant="inset" component="li" />}
                </React.Fragment>
              ))}
            </List>
          )}
        </TabPanel>

        {/* Rides Tab */}
        <TabPanel value={tabValue} index={1}>
          {dashboardData.rides.length === 0 ? (
            <Box textAlign="center" py={4}>
              <RideIcon sx={{ fontSize: 64, color: 'grey.400', mb: 2 }} />
              <Typography variant="h6" color="textSecondary">No rides booked</Typography>
              <Button variant="contained" sx={{ mt: 2 }}>Book a Ride</Button>
            </Box>
          ) : (
            <List>
              {dashboardData.rides.map((ride, index) => (
                <React.Fragment key={ride.id}>
                  <ListItem>
                    <ListItemAvatar>
                      <Avatar sx={{ bgcolor: 'success.main' }}>
                        <RideIcon />
                      </Avatar>
                    </ListItemAvatar>
                    <ListItemText
                      primary={
                        <Box display="flex" alignItems="center" gap={1}>
                          <Typography variant="subtitle1">{ride.pickup} → {ride.destination}</Typography>
                          <Chip label={ride.status} color={getStatusColor(ride.status)} size="small" />
                        </Box>
                      }
                      secondary={
                        <Typography variant="body2" color="textSecondary">
                          {formatCurrency(ride.amount)} • {ride.platform_display} • {ride.ride_type}
                        </Typography>
                      }
                    />
                    {ride.driver_info && (
                      <Box textAlign="right">
                        <Typography variant="caption">Driver: {ride.driver_info.name}</Typography>
                        <Typography variant="caption" display="block">{ride.driver_info.vehicle}</Typography>
                      </Box>
                    )}
                  </ListItem>
                  {index < dashboardData.rides.length - 1 && <Divider variant="inset" component="li" />}
                </React.Fragment>
              ))}
            </List>
          )}
        </TabPanel>

        {/* Shopping Tab */}
        <TabPanel value={tabValue} index={2}>
          {dashboardData.shopping.length === 0 ? (
            <Box textAlign="center" py={4}>
              <ShopIcon sx={{ fontSize: 64, color: 'grey.400', mb: 2 }} />
              <Typography variant="h6" color="textSecondary">No shopping orders</Typography>
              <Button variant="contained" sx={{ mt: 2 }}>Shop Now</Button>
            </Box>
          ) : (
            <List>
              {dashboardData.shopping.map((item, index) => (
                <React.Fragment key={item.id}>
                  <ListItem>
                    <ListItemAvatar>
                      <Avatar src={item.image_url} sx={{ bgcolor: 'info.main' }}>
                        <ShopIcon />
                      </Avatar>
                    </ListItemAvatar>
                    <ListItemText
                      primary={
                        <Box display="flex" alignItems="center" gap={1}>
                          <Typography variant="subtitle1">{item.title}</Typography>
                          <Chip label={item.status} color={getStatusColor(item.status)} size="small" />
                        </Box>
                      }
                      secondary={
                        <Typography variant="body2" color="textSecondary">
                          {formatCurrency(item.amount)} • {item.platform_display} • {item.created_at}
                        </Typography>
                      }
                    />
                  </ListItem>
                  {index < dashboardData.shopping.length - 1 && <Divider variant="inset" component="li" />}
                </React.Fragment>
              ))}
            </List>
          )}
        </TabPanel>

        {/* Group Expenses Tab */}
        <TabPanel value={tabValue} index={3}>
          {dashboardData.expenses.length === 0 ? (
            <Box textAlign="center" py={4}>
              <ExpenseIcon sx={{ fontSize: 64, color: 'grey.400', mb: 2 }} />
              <Typography variant="h6" color="textSecondary">No group expenses</Typography>
              <Button variant="contained" sx={{ mt: 2 }}>Create Group Expense</Button>
            </Box>
          ) : (
            <List>
              {dashboardData.expenses.map((expense, index) => (
                <React.Fragment key={expense.id}>
                  <ListItem>
                    <ListItemAvatar>
                      <Avatar sx={{ bgcolor: 'warning.main' }}>
                        <ExpenseIcon />
                      </Avatar>
                    </ListItemAvatar>
                    <ListItemText
                      primary={
                        <Box display="flex" alignItems="center" gap={1}>
                          <Typography variant="subtitle1">{expense.description}</Typography>
                          <Chip 
                            label={expense.settlement_status} 
                            color={expense.settlement_status === 'completed' ? 'success' : 'warning'} 
                            size="small" 
                          />
                        </Box>
                      }
                      secondary={
                        <Box>
                          <Typography variant="body2" color="textSecondary">
                            Total: {formatCurrency(expense.total_amount)} • Your share: {formatCurrency(expense.your_share)}
                          </Typography>
                          <Typography variant="body2" color="textSecondary">
                            {expense.member_count} members • Created {expense.created_at}
                          </Typography>
                        </Box>
                      }
                    />
                    <Box textAlign="right">
                      <Typography variant="h6" color={expense.balance_owed > 0 ? 'error.main' : 'success.main'}>
                        {expense.balance_owed > 0 ? `-${formatCurrency(expense.balance_owed)}` : formatCurrency(expense.balance_credit || 0)}
                      </Typography>
                      <Typography variant="caption">
                        {expense.balance_owed > 0 ? 'You owe' : 'You are owed'}
                      </Typography>
                    </Box>
                  </ListItem>
                  {index < dashboardData.expenses.length - 1 && <Divider variant="inset" component="li" />}
                </React.Fragment>
              ))}
            </List>
          )}
        </TabPanel>
      </Paper>

      {/* Monthly Spending Summary */}
      {Object.keys(dashboardData.monthly_spending).length > 0 && (
        <Paper elevation={1} sx={{ mt: 3, p: 3 }}>
          <Typography variant="h6" gutterBottom>This Month's Spending</Typography>
          <Grid container spacing={2}>
            {Object.entries(dashboardData.monthly_spending).map(([category, amount]) => (
              <Grid item xs={6} sm={3} key={category}>
                <Card variant="outlined">
                  <CardContent sx={{ textAlign: 'center', py: 2 }}>
                    <Typography variant="h6" color="primary">
                      {formatCurrency(amount)}
                    </Typography>
                    <Typography variant="caption" color="textSecondary">
                      {category.charAt(0).toUpperCase() + category.slice(1)}
                    </Typography>
                  </CardContent>
                </Card>
              </Grid>
            ))}
          </Grid>
        </Paper>
      )}

      {/* Floating Action Button for Voice Commands */}
      <Fab 
        color="primary" 
        aria-label="voice command"
        sx={{ 
          position: 'fixed', 
          bottom: 24, 
          right: 24,
          background: 'linear-gradient(45deg, #FE6B8B 30%, #FF8E53 90%)'
        }}
      >
        🎤
      </Fab>

      <style jsx>{`
        @keyframes rotate {
          from {
            transform: rotate(0deg);
          }
          to {
            transform: rotate(360deg);
          }
        }
        
        .rotating {
          animation: rotate 1s linear infinite;
        }
      `}</style>
    </Container>
  );
};

export default UnifiedDashboard;