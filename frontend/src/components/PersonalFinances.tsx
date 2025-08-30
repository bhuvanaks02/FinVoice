import React, { useState, useEffect } from 'react';
import { getAuthToken } from '../utils/auth';
import {
  AccountBalanceWallet as Wallet,
  TrendingUp,
  TrendingDown,
  Add as Plus,
  FilterList as Filter,
  CalendarToday as Calendar,
  PieChart,
  BarChart,
  Warning as AlertTriangle,
  CheckCircle,
  Schedule as Clock,
  OpenInNew as ExternalLink,
  Download,
  Refresh as RefreshCw,
  CreditCard,
  Smartphone,
  Business as Building2
} from '@mui/icons-material';
import { useAppData } from '../contexts/AppDataContext';

interface Expense {
  id: string;
  amount: number;
  category: string;
  display_category: string;
  description: string;
  expense_date: string;
  source: string;
  payment_method: string;
  tags: string[];
  merchant_name?: string;
  created_at: string;
}

interface CategoryBreakdown {
  category: string;
  display_category: string;
  transaction_count: number;
  total_amount: number;
  avg_amount: number;
  max_amount: number;
}

interface BudgetStatus {
  category: string;
  budgeted: number;
  spent: number;
  remaining: number;
  usage_percentage: number;
  transaction_count: number;
  status: 'ON_TRACK' | 'NEAR_LIMIT' | 'OVER_BUDGET';
  alert_threshold: number;
}

interface ExpenseSummary {
  summary: {
    total_expenses: number;
    total_transactions: number;
    avg_transaction: number;
    categories_count: number;
  };
  category_breakdown: CategoryBreakdown[];
  recent_transactions: Expense[];
  monthly_trends: Array<{
    month: string;
    total_amount: number;
    transaction_count: number;
  }>;
}

interface BudgetOverview {
  overview: {
    total_budgeted: number;
    total_spent: number;
    total_remaining: number;
    overall_usage: number;
    categories_count: number;
    over_budget_count: number;
  };
  budget_details: BudgetStatus[];
}

interface AAAccount {
  id: string;
  account_type: string;
  bank_name: string;
  account_number_masked: string;
  balance: number;
  last_synced: string;
  is_active: boolean;
}

interface Insight {
  type: string;
  category: string;
  message: string;
  severity: 'INFO' | 'WARNING' | 'ALERT';
  amount?: number;
  current_amount?: number;
  previous_amount?: number;
}

const PersonalFinances: React.FC = () => {
  const { data, refreshData, updatePersonalFinance, isLoading } = useAppData();
  const [activeTab, setActiveTab] = useState<'overview' | 'transactions' | 'budgets' | 'accounts' | 'insights'>('overview');
  const [connectingAccount, setConnectingAccount] = useState(false);
  const [selectedPeriod, setSelectedPeriod] = useState('MONTHLY');
  const [showAddExpense, setShowAddExpense] = useState(false);
  const [showConnectBank, setShowConnectBank] = useState(false);
  
  // Use global data instead of local state
  const expenseSummary = data.personalFinance;
  const budgetOverview = data.personalFinance?.budget_overview;
  const linkedAccounts = data.accounts || [];
  const insights = data.personalFinance?.insights || [];
  const loading = data.loading;

  // New expense form state
  const [newExpense, setNewExpense] = useState({
    amount: '',
    category: 'Other',
    custom_category: '',
    description: '',
    expense_date: new Date().toISOString().split('T')[0],
    payment_method: 'CASH',
    tags: '',
    notes: ''
  });

  const categories = [
    'Food', 'Travel', 'Shopping', 'Entertainment', 'Bills', 'Medical', 'Education', 'Other'
  ];

  const paymentMethods = [
    { value: 'CASH', label: 'Cash', icon: Wallet },
    { value: 'UPI', label: 'UPI', icon: Smartphone },
    { value: 'CARD', label: 'Card', icon: CreditCard },
    { value: 'NET_BANKING', label: 'Net Banking', icon: Building2 }
  ];

  useEffect(() => {
    // Auto-hide Connect Bank modal if accounts are already connected
    if (linkedAccounts.length > 0) {
      setShowConnectBank(false);
    }
  }, [linkedAccounts]);

  // Refresh data when period changes
  useEffect(() => {
    if (selectedPeriod !== 'MONTHLY') {
      // Only refresh if period actually changed from default
      refreshData();
    }
  }, [selectedPeriod]);

  const handleAddExpense = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      const token = getAuthToken();
      const response = await fetch('/api/personal-finance/expenses', {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${token}`,
          'Content-Type': 'application/json'
        },
        body: JSON.stringify({
          ...newExpense,
          amount: parseFloat(newExpense.amount),
          tags: newExpense.tags ? newExpense.tags.split(',').map(tag => tag.trim()) : []
        })
      });

      if (response.ok) {
        setShowAddExpense(false);
        setNewExpense({
          amount: '',
          category: 'Other',
          custom_category: '',
          description: '',
          expense_date: new Date().toISOString().split('T')[0],
          payment_method: 'CASH',
          tags: '',
          notes: ''
        });
        refreshData(); // Refresh data
      }
    } catch (error) {
      console.error('Error adding expense:', error);
    }
  };

  const initiateAAConsent = async () => {
    setConnectingAccount(true);
    try {
      const token = getAuthToken();
      const response = await fetch('/api/personal-finance/aa/consent', {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${token}`,
          'Content-Type': 'application/json'
        }
      });

      if (response.ok) {
        const data = await response.json();
        if (data.success) {
          // Show success message
          alert(`✅ ${data.message || 'Bank accounts connected successfully!'}\n\nConsent ID: ${data.consent_id}\n\nYour transactions will now be synced automatically.`);
          
          // Close modal and refresh data
          setShowConnectBank(false);
          await refreshData(); // Refresh to show new accounts
        } else {
          alert(`❌ Failed to connect accounts: ${data.error || 'Unknown error'}`);
        }
      } else {
        const errorData = await response.json();
        alert(`❌ Connection failed: ${errorData.error || 'Server error'}`);
      }
    } catch (error) {
      console.error('Error initiating AA consent:', error);
      alert('❌ Network error. Please check your connection and try again.');
    } finally {
      setConnectingAccount(false);
    }
  };

  const formatCurrency = (amount: number) => {
    return new Intl.NumberFormat('en-IN', {
      style: 'currency',
      currency: 'INR',
      minimumFractionDigits: 0,
      maximumFractionDigits: 0,
    }).format(amount);
  };

  const getSourceIcon = (source: string) => {
    switch (source) {
      case 'MANUAL': return Wallet;
      case 'AI_BOOKING': return Smartphone;
      case 'GROUP_SHARE': return Building2;
      case 'BANK_SYNC': return CreditCard;
      default: return Wallet;
    }
  };

  const getStatusColor = (status: string) => {
    switch (status) {
      case 'ON_TRACK': return 'text-green-600';
      case 'NEAR_LIMIT': return 'text-yellow-600';
      case 'OVER_BUDGET': return 'text-red-600';
      default: return 'text-gray-600';
    }
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <RefreshCw className="w-8 h-8 animate-spin text-blue-600" />
      </div>
    );
  }

  return (
    <div className="max-w-7xl mx-auto p-6">
      {/* Header */}
      <div className="flex items-center justify-between mb-8">
        <div>
          <h1 className="text-3xl font-bold text-gray-900">Personal Finances</h1>
          <p className="text-gray-600 mt-1">Track all your expenses, budgets, and financial insights</p>
        </div>
        
        <div className="flex items-center space-x-4">
          <select
            value={selectedPeriod}
            onChange={(e) => setSelectedPeriod(e.target.value)}
            className="px-4 py-2 border rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500"
          >
            <option value="WEEKLY">This Week</option>
            <option value="MONTHLY">This Month</option>
            <option value="YEARLY">This Year</option>
          </select>
          
          <button
            onClick={() => setShowAddExpense(true)}
            className="bg-blue-600 text-white px-4 py-2 rounded-lg hover:bg-blue-700 flex items-center space-x-2"
          >
            <Plus className="w-4 h-4" />
            <span>Add Expense</span>
          </button>
        </div>
      </div>

      {/* Tab Navigation */}
      <div className="border-b border-gray-200 mb-6">
        <nav className="flex space-x-8">
          {[
            { id: 'overview', label: 'Overview', icon: BarChart },
            { id: 'transactions', label: 'Transactions', icon: Clock },
            { id: 'budgets', label: 'Budgets', icon: TrendingUp },
            { id: 'accounts', label: 'Bank Accounts', icon: Building2 },
            { id: 'insights', label: 'Insights', icon: PieChart }
          ].map((tab) => {
            const Icon = tab.icon;
            return (
              <button
                key={tab.id}
                onClick={() => setActiveTab(tab.id as any)}
                className={`flex items-center space-x-2 py-4 px-1 border-b-2 font-medium text-sm ${
                  activeTab === tab.id
                    ? 'border-blue-500 text-blue-600'
                    : 'border-transparent text-gray-500 hover:text-gray-700 hover:border-gray-300'
                }`}
              >
                <Icon className="w-4 h-4" />
                <span>{tab.label}</span>
              </button>
            );
          })}
        </nav>
      </div>

      {/* Overview Tab */}
      {activeTab === 'overview' && expenseSummary && (
        <div className="space-y-6">
          {/* Summary Cards */}
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
            <div className="bg-white p-6 rounded-xl shadow-sm border">
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-sm font-medium text-gray-600">Total Expenses</p>
                  <p className="text-2xl font-bold text-gray-900">
                    {formatCurrency(expenseSummary.summary.total_expenses)}
                  </p>
                </div>
                <TrendingDown className="w-8 h-8 text-red-500" />
              </div>
            </div>
            
            <div className="bg-white p-6 rounded-xl shadow-sm border">
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-sm font-medium text-gray-600">Transactions</p>
                  <p className="text-2xl font-bold text-gray-900">
                    {expenseSummary.summary.total_transactions}
                  </p>
                </div>
                <Clock className="w-8 h-8 text-blue-500" />
              </div>
            </div>
            
            <div className="bg-white p-6 rounded-xl shadow-sm border">
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-sm font-medium text-gray-600">Avg Transaction</p>
                  <p className="text-2xl font-bold text-gray-900">
                    {formatCurrency(expenseSummary.summary.avg_transaction)}
                  </p>
                </div>
                <BarChart className="w-8 h-8 text-green-500" />
              </div>
            </div>
            
            <div className="bg-white p-6 rounded-xl shadow-sm border">
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-sm font-medium text-gray-600">Account Balance</p>
                  <p className="text-2xl font-bold text-gray-900">
                    {expenseSummary.total_balance ? formatCurrency(expenseSummary.total_balance) : '₹0'}
                  </p>
                  <p className="text-xs text-gray-500 mt-1">
                    {linkedAccounts.length} account{linkedAccounts.length !== 1 ? 's' : ''} connected
                  </p>
                </div>
                <Wallet className="w-8 h-8 text-green-600" />
              </div>
            </div>
          </div>

          {/* Category Breakdown */}
          <div className="bg-white p-6 rounded-xl shadow-sm border">
            <h3 className="text-lg font-semibold mb-4">Spending by Category</h3>
            <div className="space-y-4">
              {expenseSummary.category_breakdown.map((category) => (
                <div key={category.category} className="flex items-center justify-between">
                  <div className="flex-1">
                    <div className="flex items-center justify-between mb-1">
                      <span className="font-medium">{category.display_category}</span>
                      <span className="text-sm text-gray-600">
                        {category.transaction_count} transactions
                      </span>
                    </div>
                    <div className="w-full bg-gray-200 rounded-full h-2">
                      <div
                        className="bg-blue-600 h-2 rounded-full"
                        style={{
                          width: `${Math.min((category.total_amount / expenseSummary.summary.total_expenses) * 100, 100)}%`
                        }}
                      />
                    </div>
                  </div>
                  <div className="ml-4 text-right">
                    <div className="font-semibold">{formatCurrency(category.total_amount)}</div>
                    <div className="text-sm text-gray-600">
                      Avg: {formatCurrency(category.avg_amount)}
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* Transactions Tab */}
      {activeTab === 'transactions' && expenseSummary && (
        <div className="bg-white rounded-xl shadow-sm border">
          <div className="p-6 border-b">
            <h3 className="text-lg font-semibold">Recent Transactions</h3>
          </div>
          <div className="divide-y">
            {expenseSummary.recent_transactions.map((transaction) => {
              const SourceIcon = getSourceIcon(transaction.source);
              return (
                <div key={transaction.id} className="p-6 hover:bg-gray-50">
                  <div className="flex items-center justify-between">
                    <div className="flex items-center space-x-4">
                      <div className="p-2 bg-gray-100 rounded-lg">
                        <SourceIcon className="w-5 h-5" />
                      </div>
                      <div>
                        <p className="font-medium">{transaction.description}</p>
                        <div className="flex items-center space-x-2 text-sm text-gray-600">
                          <span>{transaction.display_category}</span>
                          <span>•</span>
                          <span>{new Date(transaction.expense_date).toLocaleDateString()}</span>
                          <span>•</span>
                          <span>{transaction.payment_method}</span>
                        </div>
                      </div>
                    </div>
                    <div className="text-right">
                      <p className="font-semibold text-red-600">
                        -{formatCurrency(transaction.amount)}
                      </p>
                      {transaction.tags.length > 0 && (
                        <div className="flex flex-wrap gap-1 mt-1">
                          {transaction.tags.map((tag) => (
                            <span
                              key={tag}
                              className="px-2 py-1 bg-blue-100 text-blue-600 text-xs rounded"
                            >
                              {tag}
                            </span>
                          ))}
                        </div>
                      )}
                    </div>
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      )}

      {/* Budgets Tab */}
      {activeTab === 'budgets' && budgetOverview && (
        <div className="space-y-6">
          {/* Budget Overview */}
          <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
            <div className="bg-white p-6 rounded-xl shadow-sm border">
              <div className="flex items-center justify-between mb-2">
                <p className="text-sm font-medium text-gray-600">Total Budgeted</p>
                <TrendingUp className="w-5 h-5 text-blue-500" />
              </div>
              <p className="text-2xl font-bold">
                {formatCurrency(budgetOverview.overview.total_budgeted)}
              </p>
            </div>
            
            <div className="bg-white p-6 rounded-xl shadow-sm border">
              <div className="flex items-center justify-between mb-2">
                <p className="text-sm font-medium text-gray-600">Total Spent</p>
                <TrendingDown className="w-5 h-5 text-red-500" />
              </div>
              <p className="text-2xl font-bold">
                {formatCurrency(budgetOverview.overview.total_spent)}
              </p>
            </div>
            
            <div className="bg-white p-6 rounded-xl shadow-sm border">
              <div className="flex items-center justify-between mb-2">
                <p className="text-sm font-medium text-gray-600">Remaining</p>
                <Wallet className="w-5 h-5 text-green-500" />
              </div>
              <p className="text-2xl font-bold">
                {formatCurrency(budgetOverview.overview.total_remaining)}
              </p>
            </div>
          </div>

          {/* Budget Details */}
          <div className="bg-white rounded-xl shadow-sm border">
            <div className="p-6 border-b">
              <h3 className="text-lg font-semibold">Budget Status</h3>
            </div>
            <div className="divide-y">
              {budgetOverview.budget_details.map((budget) => (
                <div key={budget.category} className="p-6">
                  <div className="flex items-center justify-between mb-3">
                    <h4 className="font-medium">{budget.category}</h4>
                    <span className={`font-semibold ${getStatusColor(budget.status)}`}>
                      {budget.status.replace('_', ' ')}
                    </span>
                  </div>
                  
                  <div className="mb-2">
                    <div className="flex justify-between text-sm mb-1">
                      <span>Spent: {formatCurrency(budget.spent)}</span>
                      <span>Budget: {formatCurrency(budget.budgeted)}</span>
                    </div>
                    <div className="w-full bg-gray-200 rounded-full h-3">
                      <div
                        className={`h-3 rounded-full ${
                          budget.usage_percentage > 100 
                            ? 'bg-red-500' 
                            : budget.usage_percentage > budget.alert_threshold 
                              ? 'bg-yellow-500' 
                              : 'bg-green-500'
                        }`}
                        style={{
                          width: `${Math.min(budget.usage_percentage, 100)}%`
                        }}
                      />
                    </div>
                    <p className="text-xs text-gray-600 mt-1">
                      {budget.usage_percentage.toFixed(1)}% used • {budget.transaction_count} transactions
                    </p>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* Bank Accounts Tab */}
      {activeTab === 'accounts' && (
        <div className="space-y-6">
          {linkedAccounts.length === 0 ? (
            <div className="bg-white p-12 rounded-xl shadow-sm border text-center">
              <Building2 className="w-12 h-12 text-gray-400 mx-auto mb-4" />
              <h3 className="text-lg font-semibold mb-2">Connect Your Bank Accounts</h3>
              <p className="text-gray-600 mb-6">
                Automatically sync transactions from your bank accounts for complete expense tracking
              </p>
              <button
                onClick={() => setShowConnectBank(true)}
                className="bg-blue-600 text-white px-6 py-3 rounded-lg hover:bg-blue-700"
              >
                Connect Bank Account
              </button>
            </div>
          ) : (
            <div className="grid gap-6">
              {linkedAccounts.map((account) => (
                <div key={account.id} className="bg-white p-6 rounded-xl shadow-sm border">
                  <div className="flex items-center justify-between">
                    <div className="flex items-center space-x-4">
                      <div className="p-3 bg-blue-100 rounded-lg">
                        <Building2 className="w-6 h-6 text-blue-600" />
                      </div>
                      <div>
                        <h3 className="font-semibold">{account.bank_name}</h3>
                        <p className="text-gray-600">
                          {account.account_type} • {account.account_number_masked}
                        </p>
                        <p className="text-sm text-gray-500">
                          Last synced: {new Date(account.last_synced).toLocaleString()}
                        </p>
                      </div>
                    </div>
                    <div className="text-right">
                      <p className="font-semibold text-lg">
                        {formatCurrency(account.balance)}
                      </p>
                      <div className="flex items-center space-x-2 text-sm">
                        <div className={`w-2 h-2 rounded-full ${account.is_active ? 'bg-green-500' : 'bg-gray-400'}`} />
                        <span className={account.is_active ? 'text-green-600' : 'text-gray-600'}>
                          {account.is_active ? 'Active' : 'Inactive'}
                        </span>
                      </div>
                    </div>
                  </div>
                </div>
              ))}
              
              <button
                onClick={() => setShowConnectBank(true)}
                className="border-2 border-dashed border-gray-300 p-6 rounded-xl hover:border-blue-500 hover:bg-blue-50 transition-colors"
              >
                <div className="text-center">
                  <Plus className="w-8 h-8 text-gray-400 mx-auto mb-2" />
                  <p className="text-gray-600">Connect Another Account</p>
                </div>
              </button>
            </div>
          )}
        </div>
      )}

      {/* Insights Tab */}
      {activeTab === 'insights' && (
        <div className="space-y-4">
          {insights.length === 0 ? (
            <div className="bg-white p-12 rounded-xl shadow-sm border text-center">
              <PieChart className="w-12 h-12 text-gray-400 mx-auto mb-4" />
              <h3 className="text-lg font-semibold mb-2">No Insights Available</h3>
              <p className="text-gray-600">
                Add more expenses to generate personalized spending insights
              </p>
            </div>
          ) : (
            insights.map((insight, index) => (
              <div key={index} className={`bg-white p-6 rounded-xl shadow-sm border-l-4 ${
                insight.severity === 'ALERT' ? 'border-red-500' :
                insight.severity === 'WARNING' ? 'border-yellow-500' : 'border-blue-500'
              }`}>
                <div className="flex items-start space-x-3">
                  <div className={`p-2 rounded-lg ${
                    insight.severity === 'ALERT' ? 'bg-red-100 text-red-600' :
                    insight.severity === 'WARNING' ? 'bg-yellow-100 text-yellow-600' :
                    'bg-blue-100 text-blue-600'
                  }`}>
                    {insight.severity === 'ALERT' ? (
                      <AlertTriangle className="w-5 h-5" />
                    ) : insight.severity === 'WARNING' ? (
                      <Clock className="w-5 h-5" />
                    ) : (
                      <CheckCircle className="w-5 h-5" />
                    )}
                  </div>
                  <div className="flex-1">
                    <p className="font-medium mb-1">{insight.message}</p>
                    <p className="text-sm text-gray-600 capitalize">
                      {insight.type.replace('_', ' ').toLowerCase()} • {insight.category}
                    </p>
                  </div>
                </div>
              </div>
            ))
          )}
        </div>
      )}

      {/* Add Expense Modal */}
      {showAddExpense && (
        <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
          <div className="bg-white p-6 rounded-xl shadow-xl max-w-md w-full mx-4">
            <h3 className="text-lg font-semibold mb-4">Add New Expense</h3>
            <form onSubmit={handleAddExpense} className="space-y-4">
              <div>
                <label className="block text-sm font-medium mb-1">Amount (₹)</label>
                <input
                  type="number"
                  step="0.01"
                  required
                  value={newExpense.amount}
                  onChange={(e) => setNewExpense({...newExpense, amount: e.target.value})}
                  className="w-full p-3 border rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500"
                  placeholder="0.00"
                />
              </div>
              
              <div>
                <label className="block text-sm font-medium mb-1">Category</label>
                <select
                  value={newExpense.category}
                  onChange={(e) => setNewExpense({...newExpense, category: e.target.value})}
                  className="w-full p-3 border rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500"
                >
                  {categories.map((category) => (
                    <option key={category} value={category}>{category}</option>
                  ))}
                </select>
              </div>
              
              {newExpense.category === 'Other' && (
                <div>
                  <label className="block text-sm font-medium mb-1">Custom Category</label>
                  <input
                    type="text"
                    value={newExpense.custom_category}
                    onChange={(e) => setNewExpense({...newExpense, custom_category: e.target.value})}
                    className="w-full p-3 border rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500"
                    placeholder="Enter custom category"
                  />
                </div>
              )}
              
              <div>
                <label className="block text-sm font-medium mb-1">Description</label>
                <input
                  type="text"
                  required
                  value={newExpense.description}
                  onChange={(e) => setNewExpense({...newExpense, description: e.target.value})}
                  className="w-full p-3 border rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500"
                  placeholder="What did you spend on?"
                />
              </div>
              
              <div>
                <label className="block text-sm font-medium mb-1">Payment Method</label>
                <select
                  value={newExpense.payment_method}
                  onChange={(e) => setNewExpense({...newExpense, payment_method: e.target.value})}
                  className="w-full p-3 border rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500"
                >
                  {paymentMethods.map((method) => (
                    <option key={method.value} value={method.value}>{method.label}</option>
                  ))}
                </select>
              </div>
              
              <div>
                <label className="block text-sm font-medium mb-1">Date</label>
                <input
                  type="date"
                  required
                  value={newExpense.expense_date}
                  onChange={(e) => setNewExpense({...newExpense, expense_date: e.target.value})}
                  className="w-full p-3 border rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500"
                />
              </div>
              
              <div className="flex justify-end space-x-3 pt-4">
                <button
                  type="button"
                  onClick={() => setShowAddExpense(false)}
                  className="px-4 py-2 text-gray-600 hover:text-gray-800"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="bg-blue-600 text-white px-6 py-2 rounded-lg hover:bg-blue-700"
                >
                  Add Expense
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Connect Bank Modal */}
      {showConnectBank && (
        <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
          <div className="bg-white p-6 rounded-xl shadow-xl max-w-md w-full mx-4">
            <h3 className="text-lg font-semibold mb-4">Connect Bank Account</h3>
            <p className="text-gray-600 mb-6">
              Connect your bank account through Account Aggregator framework for automatic expense tracking.
            </p>
            <div className="space-y-4">
              <div className="flex items-center space-x-3 p-3 bg-green-50 rounded-lg">
                <CheckCircle className="w-5 h-5 text-green-600" />
                <span className="text-green-700">RBI Approved & Secure</span>
              </div>
              <div className="flex items-center space-x-3 p-3 bg-blue-50 rounded-lg">
                <ExternalLink className="w-5 h-5 text-blue-600" />
                <span className="text-blue-700">Direct Bank Integration</span>
              </div>
            </div>
            <div className="flex justify-end space-x-3 pt-6">
              <button
                onClick={() => setShowConnectBank(false)}
                className="px-4 py-2 text-gray-600 hover:text-gray-800"
              >
                Cancel
              </button>
              <button
                onClick={initiateAAConsent}
                disabled={connectingAccount}
                className={`px-6 py-2 rounded-lg text-white font-medium ${
                  connectingAccount 
                    ? 'bg-blue-400 cursor-not-allowed' 
                    : 'bg-blue-600 hover:bg-blue-700'
                }`}
              >
                {connectingAccount ? (
                  <div className="flex items-center space-x-2">
                    <div className="animate-spin rounded-full h-4 w-4 border-2 border-white border-t-transparent"></div>
                    <span>Connecting...</span>
                  </div>
                ) : (
                  'Connect Account'
                )}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

export default PersonalFinances;