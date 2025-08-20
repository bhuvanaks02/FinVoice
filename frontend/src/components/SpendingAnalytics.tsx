import React, { useState, useEffect } from 'react';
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
  LinearProgress,
  Paper,
  Divider,
  Chip,
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
  TextField,
  Select,
  MenuItem,
  FormControl,
  InputLabel,
  Alert,
  CircularProgress
} from '@mui/material';
import {
  TrendingUp as TrendingUpIcon,
  TrendingDown as TrendingDownIcon,
  AccountBalance as AccountBalanceIcon,
  ShoppingCart as ShoppingIcon,
  Restaurant as FoodIcon,
  DirectionsCar as RideIcon,
  Category as CategoryIcon,
  CalendarMonth as CalendarIcon,
  Warning as WarningIcon,
  CheckCircle as CheckCircleIcon,
  Edit as EditIcon,
  Add as AddIcon
} from '@mui/icons-material';
import {
  LineChart,
  Line,
  AreaChart,
  Area,
  BarChart,
  Bar,
  PieChart,
  Pie,
  Cell,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer
} from 'recharts';
import { useAuthStore } from '../store/authStore';

interface SpendingData {
  monthly_spending: {[key: string]: number};
  daily_spending: Array<{date: string, amount: number, category: string}>;
  category_breakdown: Array<{category: string, amount: number, percentage: number}>;
  budget_status: Array<{category: string, spent: number, budget: number, percentage: number}>;
  trends: {
    total_trend: number;
    category_trends: {[key: string]: number};
  };
  goals: Array<{id: string, category: string, target: number, current: number, deadline: string}>;
  insights: Array<{type: string, message: string, severity: string}>;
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

const SpendingAnalytics: React.FC = () => {
  const [tabValue, setTabValue] = useState(0);
  const [spendingData, setSpendingData] = useState<SpendingData | null>(null);
  const [loading, setLoading] = useState(true);
  const [budgetDialogOpen, setBudgetDialogOpen] = useState(false);
  const [selectedPeriod, setSelectedPeriod] = useState('current_month');
  const { user } = useAuthStore();

  // Colors for charts
  const COLORS = ['#0088FE', '#00C49F', '#FFBB28', '#FF8042', '#8884D8', '#82CA9D'];

  useEffect(() => {
    fetchSpendingData();
  }, [selectedPeriod]);

  const fetchSpendingData = async () => {
    try {
      setLoading(true);
      const response = await fetch(`/api/analytics/spending?period=${selectedPeriod}`, {
        headers: {
          'Authorization': `Bearer ${localStorage.getItem('token')}`
        }
      });
      
      if (response.ok) {
        const data = await response.json();
        setSpendingData(data);
      }
    } catch (error) {
      console.error('Failed to fetch spending data:', error);
    } finally {
      setLoading(false);
    }
  };

  const formatCurrency = (amount: number) => `₹${amount.toLocaleString()}`;

  const getBudgetStatus = (percentage: number) => {
    if (percentage > 90) return { color: 'error', icon: <WarningIcon /> };
    if (percentage > 70) return { color: 'warning', icon: <WarningIcon /> };
    return { color: 'success', icon: <CheckCircleIcon /> };
  };

  const handleSetBudget = async (category: string, amount: number) => {
    try {
      const response = await fetch('/api/user/budget', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${localStorage.getItem('token')}`
        },
        body: JSON.stringify({ category, amount })
      });
      
      if (response.ok) {
        fetchSpendingData(); // Refresh data
        setBudgetDialogOpen(false);
      }
    } catch (error) {
      console.error('Failed to set budget:', error);
    }
  };

  if (loading) {
    return (
      <Container maxWidth="lg" sx={{ mt: 4, display: 'flex', justifyContent: 'center' }}>
        <CircularProgress />
      </Container>
    );
  }

  if (!spendingData) {
    return (
      <Container maxWidth="lg" sx={{ mt: 4 }}>
        <Typography variant="h6" color="error">Failed to load spending data</Typography>
      </Container>
    );
  }

  return (
    <Container maxWidth="lg" sx={{ mt: 4, mb: 4 }}>
      {/* Header */}
      <Box display="flex" justifyContent="space-between" alignItems="center" mb={3}>
        <Typography variant="h4" gutterBottom>
          💰 Spending Analytics
        </Typography>
        <Box display="flex" gap={2}>
          <FormControl size="small" sx={{ minWidth: 150 }}>
            <InputLabel>Period</InputLabel>
            <Select
              value={selectedPeriod}
              label="Period"
              onChange={(e) => setSelectedPeriod(e.target.value)}
            >
              <MenuItem value="current_month">This Month</MenuItem>
              <MenuItem value="last_month">Last Month</MenuItem>
              <MenuItem value="last_3_months">Last 3 Months</MenuItem>
              <MenuItem value="last_6_months">Last 6 Months</MenuItem>
              <MenuItem value="current_year">This Year</MenuItem>
            </Select>
          </FormControl>
          <Button
            variant="contained"
            startIcon={<EditIcon />}
            onClick={() => setBudgetDialogOpen(true)}
          >
            Set Budgets
          </Button>
        </Box>
      </Box>

      {/* Insights Alert */}
      {spendingData.insights.length > 0 && (
        <Alert severity={spendingData.insights[0].severity as any} sx={{ mb: 3 }}>
          <strong>💡 Smart Insight:</strong> {spendingData.insights[0].message}
        </Alert>
      )}

      {/* Quick Stats Cards */}
      <Grid container spacing={3} sx={{ mb: 4 }}>
        <Grid item xs={12} md={3}>
          <Card>
            <CardContent>
              <Box display="flex" alignItems="center">
                <AccountBalanceIcon color="primary" sx={{ mr: 2 }} />
                <Box>
                  <Typography color="textSecondary" gutterBottom>
                    Total Spent
                  </Typography>
                  <Typography variant="h5">
                    {formatCurrency(Object.values(spendingData.monthly_spending).reduce((a, b) => a + b, 0))}
                  </Typography>
                  {spendingData.trends.total_trend !== 0 && (
                    <Box display="flex" alignItems="center">
                      {spendingData.trends.total_trend > 0 ? 
                        <TrendingUpIcon color="error" fontSize="small" /> :
                        <TrendingDownIcon color="success" fontSize="small" />
                      }
                      <Typography variant="caption" color={spendingData.trends.total_trend > 0 ? 'error' : 'success'}>
                        {Math.abs(spendingData.trends.total_trend)}% from last period
                      </Typography>
                    </Box>
                  )}
                </Box>
              </Box>
            </CardContent>
          </Card>
        </Grid>

        <Grid item xs={12} md={3}>
          <Card>
            <CardContent>
              <Box display="flex" alignItems="center">
                <FoodIcon color="warning" sx={{ mr: 2 }} />
                <Box>
                  <Typography color="textSecondary" gutterBottom>
                    Food & Dining
                  </Typography>
                  <Typography variant="h5">
                    {formatCurrency(spendingData.monthly_spending.food || 0)}
                  </Typography>
                  <Typography variant="caption" color="textSecondary">
                    {((spendingData.monthly_spending.food || 0) / Object.values(spendingData.monthly_spending).reduce((a, b) => a + b, 1) * 100).toFixed(1)}% of total
                  </Typography>
                </Box>
              </Box>
            </CardContent>
          </Card>
        </Grid>

        <Grid item xs={12} md={3}>
          <Card>
            <CardContent>
              <Box display="flex" alignItems="center">
                <RideIcon color="info" sx={{ mr: 2 }} />
                <Box>
                  <Typography color="textSecondary" gutterBottom>
                    Transportation
                  </Typography>
                  <Typography variant="h5">
                    {formatCurrency(spendingData.monthly_spending.transport || 0)}
                  </Typography>
                  <Typography variant="caption" color="textSecondary">
                    {((spendingData.monthly_spending.transport || 0) / Object.values(spendingData.monthly_spending).reduce((a, b) => a + b, 1) * 100).toFixed(1)}% of total
                  </Typography>
                </Box>
              </Box>
            </CardContent>
          </Card>
        </Grid>

        <Grid item xs={12} md={3}>
          <Card>
            <CardContent>
              <Box display="flex" alignItems="center">
                <ShoppingIcon color="success" sx={{ mr: 2 }} />
                <Box>
                  <Typography color="textSecondary" gutterBottom>
                    Shopping
                  </Typography>
                  <Typography variant="h5">
                    {formatCurrency(spendingData.monthly_spending.shopping || 0)}
                  </Typography>
                  <Typography variant="caption" color="textSecondary">
                    {((spendingData.monthly_spending.shopping || 0) / Object.values(spendingData.monthly_spending).reduce((a, b) => a + b, 1) * 100).toFixed(1)}% of total
                  </Typography>
                </Box>
              </Box>
            </CardContent>
          </Card>
        </Grid>
      </Grid>

      {/* Tabs */}
      <Paper elevation={1}>
        <Tabs 
          value={tabValue} 
          onChange={(_, newValue) => setTabValue(newValue)}
          variant="fullWidth"
          sx={{ borderBottom: 1, borderColor: 'divider' }}
        >
          <Tab icon={<TrendingUpIcon />} label="Trends" />
          <Tab icon={<CategoryIcon />} label="Categories" />
          <Tab icon={<AccountBalanceIcon />} label="Budgets" />
          <Tab icon={<CalendarIcon />} label="Goals" />
        </Tabs>

        {/* Spending Trends Tab */}
        <TabPanel value={tabValue} index={0}>
          <Box p={3}>
            <Typography variant="h6" gutterBottom>Spending Trends</Typography>
            
            {spendingData.daily_spending.length > 0 ? (
              <ResponsiveContainer width="100%" height={400}>
                <AreaChart data={spendingData.daily_spending}>
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis dataKey="date" />
                  <YAxis tickFormatter={formatCurrency} />
                  <Tooltip formatter={(value) => [formatCurrency(value as number), 'Amount']} />
                  <Area type="monotone" dataKey="amount" stroke="#8884d8" fill="#8884d8" fillOpacity={0.3} />
                </AreaChart>
              </ResponsiveContainer>
            ) : (
              <Box textAlign="center" py={4}>
                <Typography color="textSecondary">No spending data available for the selected period</Typography>
              </Box>
            )}
          </Box>
        </TabPanel>

        {/* Category Breakdown Tab */}
        <TabPanel value={tabValue} index={1}>
          <Box p={3}>
            <Grid container spacing={3}>
              <Grid item xs={12} md={6}>
                <Typography variant="h6" gutterBottom>Category Distribution</Typography>
                {spendingData.category_breakdown.length > 0 ? (
                  <ResponsiveContainer width="100%" height={300}>
                    <PieChart>
                      <Pie
                        data={spendingData.category_breakdown}
                        cx="50%"
                        cy="50%"
                        outerRadius={80}
                        dataKey="amount"
                        nameKey="category"
                        label={({ category, percentage }) => `${category} ${percentage}%`}
                      >
                        {spendingData.category_breakdown.map((entry, index) => (
                          <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                        ))}
                      </Pie>
                      <Tooltip formatter={(value) => [formatCurrency(value as number), 'Amount']} />
                    </PieChart>
                  </ResponsiveContainer>
                ) : (
                  <Typography color="textSecondary">No category data available</Typography>
                )}
              </Grid>

              <Grid item xs={12} md={6}>
                <Typography variant="h6" gutterBottom>Category Details</Typography>
                {spendingData.category_breakdown.map((category) => (
                  <Box key={category.category} mb={2}>
                    <Box display="flex" justifyContent="space-between" alignItems="center">
                      <Typography variant="body1" sx={{ textTransform: 'capitalize' }}>
                        {category.category}
                      </Typography>
                      <Typography variant="body2" color="textSecondary">
                        {formatCurrency(category.amount)} ({category.percentage}%)
                      </Typography>
                    </Box>
                    <LinearProgress
                      variant="determinate"
                      value={category.percentage}
                      sx={{ mt: 1, height: 8, borderRadius: 4 }}
                    />
                  </Box>
                ))}
              </Grid>
            </Grid>
          </Box>
        </TabPanel>

        {/* Budget Status Tab */}
        <TabPanel value={tabValue} index={2}>
          <Box p={3}>
            <Typography variant="h6" gutterBottom>Budget Status</Typography>
            
            {spendingData.budget_status.length > 0 ? (
              <Grid container spacing={2}>
                {spendingData.budget_status.map((budget) => {
                  const status = getBudgetStatus(budget.percentage);
                  return (
                    <Grid item xs={12} md={6} key={budget.category}>
                      <Card variant="outlined">
                        <CardContent>
                          <Box display="flex" alignItems="center" justifyContent="space-between">
                            <Box display="flex" alignItems="center">
                              {status.icon}
                              <Box ml={2}>
                                <Typography variant="h6" sx={{ textTransform: 'capitalize' }}>
                                  {budget.category}
                                </Typography>
                                <Typography variant="body2" color="textSecondary">
                                  {formatCurrency(budget.spent)} of {formatCurrency(budget.budget)}
                                </Typography>
                              </Box>
                            </Box>
                            <Chip
                              label={`${budget.percentage.toFixed(1)}%`}
                              color={status.color}
                              variant="outlined"
                            />
                          </Box>
                          <LinearProgress
                            variant="determinate"
                            value={Math.min(budget.percentage, 100)}
                            color={status.color}
                            sx={{ mt: 2, height: 8, borderRadius: 4 }}
                          />
                          <Typography variant="caption" color="textSecondary" sx={{ mt: 1, display: 'block' }}>
                            {budget.budget - budget.spent > 0 
                              ? `${formatCurrency(budget.budget - budget.spent)} remaining`
                              : `${formatCurrency(budget.spent - budget.budget)} over budget`
                            }
                          </Typography>
                        </CardContent>
                      </Card>
                    </Grid>
                  );
                })}
              </Grid>
            ) : (
              <Box textAlign="center" py={4}>
                <Typography color="textSecondary">No budgets set yet</Typography>
                <Button 
                  variant="contained" 
                  startIcon={<AddIcon />} 
                  sx={{ mt: 2 }}
                  onClick={() => setBudgetDialogOpen(true)}
                >
                  Set Your First Budget
                </Button>
              </Box>
            )}
          </Box>
        </TabPanel>

        {/* Financial Goals Tab */}
        <TabPanel value={tabValue} index={3}>
          <Box p={3}>
            <Typography variant="h6" gutterBottom>Financial Goals</Typography>
            
            {spendingData.goals.length > 0 ? (
              <Grid container spacing={2}>
                {spendingData.goals.map((goal) => {
                  const progress = (goal.current / goal.target) * 100;
                  return (
                    <Grid item xs={12} md={6} key={goal.id}>
                      <Card variant="outlined">
                        <CardContent>
                          <Typography variant="h6" gutterBottom sx={{ textTransform: 'capitalize' }}>
                            {goal.category} Savings Goal
                          </Typography>
                          <Box display="flex" justifyContent="space-between" alignItems="center" mb={1}>
                            <Typography variant="body2">
                              {formatCurrency(goal.current)} / {formatCurrency(goal.target)}
                            </Typography>
                            <Typography variant="body2" color="textSecondary">
                              {progress.toFixed(1)}%
                            </Typography>
                          </Box>
                          <LinearProgress
                            variant="determinate"
                            value={Math.min(progress, 100)}
                            sx={{ mb: 1, height: 8, borderRadius: 4 }}
                          />
                          <Typography variant="caption" color="textSecondary">
                            Target Date: {new Date(goal.deadline).toLocaleDateString()}
                          </Typography>
                        </CardContent>
                      </Card>
                    </Grid>
                  );
                })}
              </Grid>
            ) : (
              <Box textAlign="center" py={4}>
                <Typography color="textSecondary">No financial goals set</Typography>
                <Button variant="contained" startIcon={<AddIcon />} sx={{ mt: 2 }}>
                  Create Your First Goal
                </Button>
              </Box>
            )}
          </Box>
        </TabPanel>
      </Paper>

      {/* Budget Setting Dialog */}
      <BudgetDialog
        open={budgetDialogOpen}
        onClose={() => setBudgetDialogOpen(false)}
        onSave={handleSetBudget}
      />
    </Container>
  );
};

// Budget Setting Dialog Component
interface BudgetDialogProps {
  open: boolean;
  onClose: () => void;
  onSave: (category: string, amount: number) => void;
}

const BudgetDialog: React.FC<BudgetDialogProps> = ({ open, onClose, onSave }) => {
  const [category, setCategory] = useState('');
  const [amount, setAmount] = useState('');

  const categories = [
    { value: 'food', label: 'Food & Dining' },
    { value: 'transport', label: 'Transportation' },
    { value: 'shopping', label: 'Shopping' },
    { value: 'entertainment', label: 'Entertainment' },
    { value: 'utilities', label: 'Utilities' },
    { value: 'healthcare', label: 'Healthcare' },
    { value: 'other', label: 'Other' }
  ];

  const handleSave = () => {
    if (category && amount && parseFloat(amount) > 0) {
      onSave(category, parseFloat(amount));
      setCategory('');
      setAmount('');
    }
  };

  return (
    <Dialog open={open} onClose={onClose} maxWidth="sm" fullWidth>
      <DialogTitle>Set Monthly Budget</DialogTitle>
      <DialogContent>
        <Box pt={2}>
          <FormControl fullWidth margin="normal">
            <InputLabel>Category</InputLabel>
            <Select
              value={category}
              label="Category"
              onChange={(e) => setCategory(e.target.value)}
            >
              {categories.map((cat) => (
                <MenuItem key={cat.value} value={cat.value}>
                  {cat.label}
                </MenuItem>
              ))}
            </Select>
          </FormControl>
          
          <TextField
            fullWidth
            label="Monthly Budget Amount"
            type="number"
            value={amount}
            onChange={(e) => setAmount(e.target.value)}
            margin="normal"
            InputProps={{
              startAdornment: '₹'
            }}
          />
        </Box>
      </DialogContent>
      <DialogActions>
        <Button onClick={onClose}>Cancel</Button>
        <Button 
          onClick={handleSave} 
          variant="contained"
          disabled={!category || !amount || parseFloat(amount) <= 0}
        >
          Set Budget
        </Button>
      </DialogActions>
    </Dialog>
  );
};

export default SpendingAnalytics;