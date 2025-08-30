import React, { useState, useEffect } from 'react';

interface ExpenseItem {
  expense_id: string;
  description: string;
  amount: number;
  category: string;
  commerce_type?: string;
  platform?: string;
  vendor_name?: string;
  created_at: string;
  status: string;
  payment_method?: string;
  expense_type: 'personal' | 'budget' | 'group';
}

interface PersonalExpenseAnalytics {
  summary: {
    total_transactions: number;
    total_spent: number;
    avg_transaction: number;
    platforms_used: number;
    commerce_types_used: number;
  };
  commerce_analytics: Array<{
    commerce_type: string;
    transaction_count: number;
    total_spent: number;
    avg_spent: number;
    max_spent: number;
    min_spent: number;
  }>;
  platform_analytics: Array<{
    platform: string;
    commerce_type: string;
    transaction_count: number;
    total_spent: number;
    avg_spent: number;
  }>;
  daily_trends: Array<{
    date: string;
    transaction_count: number;
    total_spent: number;
  }>;
  category_analytics: Array<{
    category: string;
    transaction_count: number;
    total_spent: number;
    avg_spent: number;
  }>;
  personal_expenses: Array<ExpenseItem>;
  budget_expenses: Array<ExpenseItem>;
  group_expenses: Array<ExpenseItem>;
  all_expenses: Array<ExpenseItem>;
  expense_type_breakdown: {
    personal_count: number;
    budget_count: number;
    group_count: number;
    total_all_expenses: number;
  };
  recent_expenses?: Array<ExpenseItem>;
  expense_categories?: Array<{
    category: string;
    count: number;
    total: number;
    percentage: number;
  }>;
  payment_methods?: Array<{
    method: string;
    count: number;
    total: number;
    percentage: number;
  }>;
  period_days: number;
}

interface AnalyticsTabProps {
  user: any;
}

const AnalyticsTab: React.FC<AnalyticsTabProps> = ({ user }) => {
  const [analyticsData, setAnalyticsData] = useState<PersonalExpenseAnalytics | null>(null);
  const [loading, setLoading] = useState(false);
  const [selectedPeriod, setSelectedPeriod] = useState('30');
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    fetchAnalyticsData();
  }, [selectedPeriod]);

  const fetchAnalyticsData = async () => {
    setLoading(true);
    setError(null);
    try {
      // Use the intelligent agent to get analytics data
      const response = await fetch('/api/conversation/text', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${localStorage.getItem('access_token')}`
        },
        body: JSON.stringify({
          message: `get my spending analytics for the last ${selectedPeriod} days`,
          conversation_id: 'analytics'
        })
      });

      const data = await response.json();

      if (data.success && data.function_result?.analytics) {
        setAnalyticsData(data.function_result.analytics);
      } else {
        setError('Failed to fetch analytics data');
        setAnalyticsData(null);
      }
    } catch (error) {
      console.error('Failed to fetch analytics data:', error);
      setError('Failed to connect to server');
    } finally {
      setLoading(false);
    }
  };

  const formatCurrency = (amount: number) => {
    return `₹${amount.toFixed(2)}`;
  };

  const getCommerceTypeIcon = (type: string) => {
    switch (type) {
      case 'ride': return '🚗';
      case 'food': return '🍕';
      case 'ecommerce': return '📦';
      case 'qcommerce': return '🛒';
      default: return '💰';
    }
  };

  const getPlatformColor = (platform: string) => {
    const colors = {
      'uber': '#000000',
      'ola': '#00c853',
      'zomato': '#cb202d',
      'swiggy': '#fc8019',
      'amazon': '#ff9900',
      'flipkart': '#047bd6',
      'blinkit': '#e23744',
      'zepto': '#7c3aed'
    };
    return colors[platform.toLowerCase() as keyof typeof colors] || '#6b7280';
  };

  const getCategoryIcon = (category: string) => {
    const icons = {
      'Travel': '🚗',
      'Food': '🍕', 
      'Shopping': '🛍️',
      'Groceries': '🛒',
      'Entertainment': '🎬',
      'Bills': '💳',
      'Medical': '🏥',
      'Education': '📚'
    };
    return icons[category as keyof typeof icons] || '💰';
  };

  const getStatusColor = (status: string) => {
    const colors = {
      'confirmed': '#4ade80',
      'pending': '#fbbf24',
      'completed': '#22c55e',
      'cancelled': '#ef4444',
      'processing': '#3b82f6'
    };
    return colors[status.toLowerCase() as keyof typeof colors] || '#6b7280';
  };

  const formatDate = (dateString: string) => {
    const date = new Date(dateString);
    const now = new Date();
    const diffTime = Math.abs(now.getTime() - date.getTime());
    const diffDays = Math.floor(diffTime / (1000 * 60 * 60 * 24));
    
    if (diffDays === 0) {
      return `Today ${date.toLocaleTimeString('en-US', { hour: '2-digit', minute: '2-digit' })}`;
    } else if (diffDays === 1) {
      return `Yesterday ${date.toLocaleTimeString('en-US', { hour: '2-digit', minute: '2-digit' })}`;
    } else if (diffDays < 7) {
      return `${diffDays} days ago`;
    } else {
      return date.toLocaleDateString('en-US', { month: 'short', day: 'numeric' });
    }
  };

  if (loading) {
    return (
      <div style={{ 
        display: 'flex', 
        justifyContent: 'center', 
        alignItems: 'center', 
        height: '400px',
        color: '#fff' 
      }}>
        Loading analytics...
      </div>
    );
  }

  if (error) {
    return (
      <div style={{ 
        display: 'flex', 
        flexDirection: 'column',
        justifyContent: 'center', 
        alignItems: 'center', 
        height: '400px',
        color: '#fff',
        backgroundColor: '#1a1a1a',
        borderRadius: '8px',
        padding: '40px',
        textAlign: 'center'
      }}>
        <h3 style={{ color: '#e94560', marginBottom: '10px' }}>No Analytics Data</h3>
        <p style={{ marginBottom: '20px', color: '#888' }}>
          Start using FinVoice commerce features to see your spending analytics!
        </p>
        <button
          onClick={fetchAnalyticsData}
          style={{
            backgroundColor: '#e94560',
            color: '#fff',
            border: 'none',
            padding: '10px 20px',
            borderRadius: '6px',
            cursor: 'pointer'
          }}
        >
          Try Again
        </button>
      </div>
    );
  }

  if (!analyticsData || !analyticsData.summary.total_transactions) {
    return (
      <div style={{ 
        display: 'flex', 
        flexDirection: 'column',
        justifyContent: 'center', 
        alignItems: 'center', 
        height: '400px',
        color: '#fff',
        backgroundColor: '#1a1a1a',
        borderRadius: '8px',
        padding: '40px',
        textAlign: 'center'
      }}>
        <h3 style={{ color: '#e94560', marginBottom: '10px' }}>Start Your Journey!</h3>
        <p style={{ marginBottom: '20px', color: '#888' }}>
          Book rides, order food, shop online, or track expenses to see detailed analytics here.
        </p>
        <div style={{ display: 'flex', gap: '15px', flexWrap: 'wrap', justifyContent: 'center' }}>
          <span style={{ backgroundColor: '#333', padding: '8px 12px', borderRadius: '4px' }}>🚗 Book Rides</span>
          <span style={{ backgroundColor: '#333', padding: '8px 12px', borderRadius: '4px' }}>🍕 Order Food</span>
          <span style={{ backgroundColor: '#333', padding: '8px 12px', borderRadius: '4px' }}>📦 Shop Online</span>
          <span style={{ backgroundColor: '#333', padding: '8px 12px', borderRadius: '4px' }}>🛒 Buy Groceries</span>
        </div>
      </div>
    );
  }

  const summary = analyticsData.summary;

  return (
    <div style={{ padding: '20px', color: '#fff' }}>
      {/* Period Selector */}
      <div style={{ marginBottom: '30px', display: 'flex', alignItems: 'center', gap: '20px' }}>
        <h2 style={{ color: '#e94560', margin: 0 }}>Spending Analytics</h2>
        <select
          value={selectedPeriod}
          onChange={(e) => setSelectedPeriod(e.target.value)}
          style={{
            backgroundColor: '#333',
            color: '#fff',
            border: '1px solid #555',
            padding: '8px 12px',
            borderRadius: '4px'
          }}
        >
          <option value="7">Last 7 days</option>
          <option value="30">Last 30 days</option>
          <option value="90">Last 90 days</option>
        </select>
      </div>

      {/* Summary Cards */}
      <div style={{ 
        display: 'grid', 
        gridTemplateColumns: 'repeat(auto-fit, minmax(250px, 1fr))',
        gap: '20px',
        marginBottom: '30px'
      }}>
        <div style={{ backgroundColor: '#1a1a1a', padding: '20px', borderRadius: '8px' }}>
          <h4 style={{ margin: '0 0 10px 0', color: '#888' }}>Total Spent</h4>
          <p style={{ fontSize: '24px', fontWeight: 'bold', color: '#e94560', margin: 0 }}>
            {formatCurrency(summary.total_spent || 0)}
          </p>
        </div>
        
        <div style={{ backgroundColor: '#1a1a1a', padding: '20px', borderRadius: '8px' }}>
          <h4 style={{ margin: '0 0 10px 0', color: '#888' }}>Transactions</h4>
          <p style={{ fontSize: '24px', fontWeight: 'bold', color: '#00d4aa', margin: 0 }}>
            {summary.total_transactions || 0}
          </p>
        </div>
        
        <div style={{ backgroundColor: '#1a1a1a', padding: '20px', borderRadius: '8px' }}>
          <h4 style={{ margin: '0 0 10px 0', color: '#888' }}>Average Order</h4>
          <p style={{ fontSize: '24px', fontWeight: 'bold', color: '#ffa726', margin: 0 }}>
            {formatCurrency(summary.avg_transaction || 0)}
          </p>
        </div>
        
        <div style={{ backgroundColor: '#1a1a1a', padding: '20px', borderRadius: '8px' }}>
          <h4 style={{ margin: '0 0 10px 0', color: '#888' }}>Platforms Used</h4>
          <p style={{ fontSize: '24px', fontWeight: 'bold', color: '#ab47bc', margin: 0 }}>
            {summary.platforms_used || 0}
          </p>
        </div>
      </div>

      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(400px, 1fr))', gap: '30px' }}>
        
        {/* Commerce Type Breakdown */}
        {analyticsData.commerce_analytics?.length > 0 && (
          <div style={{ backgroundColor: '#1a1a1a', padding: '20px', borderRadius: '8px' }}>
            <h3 style={{ marginTop: 0, color: '#fff' }}>By Commerce Type</h3>
            <div style={{ display: 'flex', flexDirection: 'column', gap: '15px' }}>
              {analyticsData.commerce_analytics.map((commerce, index) => {
                const percentage = (commerce.total_spent / summary.total_spent) * 100;
                return (
                  <div key={index} style={{ display: 'flex', alignItems: 'center', gap: '15px' }}>
                    <span style={{ fontSize: '24px' }}>{getCommerceTypeIcon(commerce.commerce_type)}</span>
                    <div style={{ flex: 1 }}>
                      <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '5px' }}>
                        <span style={{ fontWeight: 'bold', textTransform: 'capitalize' }}>
                          {commerce.commerce_type}
                        </span>
                        <span style={{ color: '#e94560' }}>
                          {formatCurrency(commerce.total_spent)}
                        </span>
                      </div>
                      <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '12px', color: '#888' }}>
                        <span>{commerce.transaction_count} orders</span>
                        <span>{percentage.toFixed(1)}%</span>
                      </div>
                      <div style={{ 
                        backgroundColor: '#333', 
                        height: '6px', 
                        borderRadius: '3px',
                        marginTop: '8px'
                      }}>
                        <div style={{ 
                          backgroundColor: '#e94560', 
                          height: '100%', 
                          borderRadius: '3px',
                          width: `${percentage}%`
                        }} />
                      </div>
                    </div>
                  </div>
                );
              })}
            </div>
          </div>
        )}

        {/* Platform Breakdown */}
        {analyticsData.platform_analytics?.length > 0 && (
          <div style={{ backgroundColor: '#1a1a1a', padding: '20px', borderRadius: '8px' }}>
            <h3 style={{ marginTop: 0, color: '#fff' }}>By Platform</h3>
            <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
              {analyticsData.platform_analytics.slice(0, 8).map((platform, index) => (
                <div key={index} style={{ 
                  display: 'flex', 
                  justifyContent: 'space-between', 
                  alignItems: 'center',
                  padding: '10px',
                  backgroundColor: '#0a0a0a',
                  borderRadius: '6px',
                  borderLeft: `4px solid ${getPlatformColor(platform.platform)}`
                }}>
                  <div>
                    <div style={{ fontWeight: 'bold', textTransform: 'capitalize' }}>
                      {platform.platform}
                    </div>
                    <div style={{ fontSize: '12px', color: '#888' }}>
                      {platform.transaction_count} orders • {platform.commerce_type}
                    </div>
                  </div>
                  <div style={{ textAlign: 'right' }}>
                    <div style={{ color: '#e94560', fontWeight: 'bold' }}>
                      {formatCurrency(platform.total_spent)}
                    </div>
                    <div style={{ fontSize: '12px', color: '#888' }}>
                      Avg: {formatCurrency(platform.avg_spent)}
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Daily Trends */}
        {analyticsData.daily_trends?.length > 0 && (
          <div style={{ backgroundColor: '#1a1a1a', padding: '20px', borderRadius: '8px', gridColumn: 'span 2' }}>
            <h3 style={{ marginTop: 0, color: '#fff' }}>Daily Spending Trend</h3>
            <div style={{ display: 'flex', alignItems: 'end', gap: '8px', height: '150px', padding: '20px 0' }}>
              {analyticsData.daily_trends.slice(-14).map((day, index) => {
                const maxAmount = Math.max(...analyticsData.daily_trends.map(d => d.total_spent));
                const height = maxAmount > 0 ? (day.total_spent / maxAmount) * 100 : 0;
                const date = new Date(day.date);
                
                return (
                  <div key={index} style={{ 
                    display: 'flex', 
                    flexDirection: 'column', 
                    alignItems: 'center', 
                    flex: 1,
                    gap: '10px'
                  }}>
                    <div
                      style={{
                        width: '20px',
                        height: `${height}px`,
                        backgroundColor: day.total_spent > 0 ? '#e94560' : '#333',
                        borderRadius: '4px',
                        transition: 'all 0.3s ease'
                      }}
                      title={`${date.toLocaleDateString()}: ${formatCurrency(day.total_spent)}`}
                    />
                    <span style={{ 
                      fontSize: '10px', 
                      color: '#888',
                      transform: 'rotate(-45deg)',
                      transformOrigin: 'center'
                    }}>
                      {date.getDate()}/{date.getMonth() + 1}
                    </span>
                  </div>
                );
              })}
            </div>
          </div>
        )}
      </div>

      {/* All Expense Types Section */}
      <div style={{ marginTop: '40px' }}>
        
        {/* Expense Type Summary Cards */}
        {analyticsData.expense_type_breakdown && (
          <div style={{ marginBottom: '30px' }}>
            <h2 style={{ color: '#e94560', marginBottom: '20px' }}>Expense Overview</h2>
            <div style={{ 
              display: 'grid', 
              gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))',
              gap: '20px'
            }}>
              <div style={{ backgroundColor: '#1a1a1a', padding: '20px', borderRadius: '8px', border: '2px solid #e94560' }}>
                <h4 style={{ margin: '0 0 10px 0', color: '#e94560' }}>Personal Expenses</h4>
                <p style={{ fontSize: '24px', fontWeight: 'bold', color: '#fff', margin: 0 }}>
                  {analyticsData.expense_type_breakdown.personal_count}
                </p>
                <p style={{ fontSize: '12px', color: '#888', margin: '5px 0 0 0' }}>Commerce transactions</p>
              </div>
              
              <div style={{ backgroundColor: '#1a1a1a', padding: '20px', borderRadius: '8px', border: '2px solid #00d4aa' }}>
                <h4 style={{ margin: '0 0 10px 0', color: '#00d4aa' }}>Budget Expenses</h4>
                <p style={{ fontSize: '24px', fontWeight: 'bold', color: '#fff', margin: 0 }}>
                  {analyticsData.expense_type_breakdown.budget_count}
                </p>
                <p style={{ fontSize: '12px', color: '#888', margin: '5px 0 0 0' }}>Budget items</p>
              </div>
              
              <div style={{ backgroundColor: '#1a1a1a', padding: '20px', borderRadius: '8px', border: '2px solid #ffa726' }}>
                <h4 style={{ margin: '0 0 10px 0', color: '#ffa726' }}>Group Expenses</h4>
                <p style={{ fontSize: '24px', fontWeight: 'bold', color: '#fff', margin: 0 }}>
                  {analyticsData.expense_type_breakdown.group_count}
                </p>
                <p style={{ fontSize: '12px', color: '#888', margin: '5px 0 0 0' }}>Group transactions</p>
              </div>
            </div>
          </div>
        )}

        {/* Personal Expenses */}
        {analyticsData.personal_expenses && analyticsData.personal_expenses.length > 0 && (
          <div style={{ marginBottom: '40px' }}>
            <h3 style={{ color: '#e94560', marginBottom: '20px' }}>Personal Expenses ({analyticsData.personal_expenses.length})</h3>
            <div style={{ backgroundColor: '#1a1a1a', padding: '20px', borderRadius: '8px' }}>
              <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
                {analyticsData.personal_expenses.slice(0, 15).map((expense, index) => (
                  <div key={index} style={{ 
                    display: 'flex', 
                    alignItems: 'center', 
                    justifyContent: 'space-between',
                    padding: '15px',
                    backgroundColor: '#0a0a0a',
                    borderRadius: '8px',
                    borderLeft: `4px solid ${getPlatformColor(expense.platform || 'default')}`
                  }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '15px' }}>
                      <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                        <span style={{ fontSize: '24px' }}>
                          {getCategoryIcon(expense.category)}
                        </span>
                        <div>
                          <div style={{ fontWeight: 'bold', fontSize: '16px' }}>
                            {expense.description}
                          </div>
                          <div style={{ fontSize: '12px', color: '#888', display: 'flex', gap: '10px' }}>
                            {expense.vendor_name && <span>{expense.vendor_name}</span>}
                            {expense.vendor_name && <span>•</span>}
                            <span style={{ textTransform: 'capitalize' }}>{expense.platform || 'Direct'}</span>
                            {expense.expense_id && <span>•</span>}
                            {expense.expense_id && <span>{expense.expense_id}</span>}
                          </div>
                        </div>
                      </div>
                    </div>
                    
                    <div style={{ textAlign: 'right' }}>
                      <div style={{ 
                        color: '#e94560', 
                        fontWeight: 'bold', 
                        fontSize: '16px' 
                      }}>
                        {formatCurrency(expense.amount)}
                      </div>
                      <div style={{ fontSize: '12px', color: '#888', display: 'flex', alignItems: 'center', gap: '8px', justifyContent: 'flex-end' }}>
                        <span>{formatDate(expense.created_at)}</span>
                        <div style={{ 
                          width: '8px', 
                          height: '8px', 
                          borderRadius: '50%',
                          backgroundColor: getStatusColor(expense.status)
                        }}></div>
                        <span style={{ textTransform: 'capitalize' }}>{expense.status}</span>
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>
        )}

        {/* Budget Expenses */}
        {analyticsData.budget_expenses && analyticsData.budget_expenses.length > 0 && (
          <div style={{ marginBottom: '40px' }}>
            <h3 style={{ color: '#00d4aa', marginBottom: '20px' }}>Budget Expenses ({analyticsData.budget_expenses.length})</h3>
            <div style={{ backgroundColor: '#1a1a1a', padding: '20px', borderRadius: '8px' }}>
              <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
                {analyticsData.budget_expenses.slice(0, 15).map((expense, index) => (
                  <div key={index} style={{ 
                    display: 'flex', 
                    alignItems: 'center', 
                    justifyContent: 'space-between',
                    padding: '15px',
                    backgroundColor: '#0a0a0a',
                    borderRadius: '8px',
                    borderLeft: `4px solid #00d4aa`
                  }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '15px' }}>
                      <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                        <span style={{ fontSize: '24px' }}>📊</span>
                        <div>
                          <div style={{ fontWeight: 'bold', fontSize: '16px' }}>
                            {expense.description}
                          </div>
                          <div style={{ fontSize: '12px', color: '#888', display: 'flex', gap: '10px' }}>
                            <span>Budget Category: {expense.category}</span>
                            <span>•</span>
                            <span>{expense.expense_id}</span>
                          </div>
                        </div>
                      </div>
                    </div>
                    
                    <div style={{ textAlign: 'right' }}>
                      <div style={{ 
                        color: '#00d4aa', 
                        fontWeight: 'bold', 
                        fontSize: '16px' 
                      }}>
                        {formatCurrency(expense.amount)}
                      </div>
                      <div style={{ fontSize: '12px', color: '#888', display: 'flex', alignItems: 'center', gap: '8px', justifyContent: 'flex-end' }}>
                        <span>{formatDate(expense.created_at)}</span>
                        <div style={{ 
                          width: '8px', 
                          height: '8px', 
                          borderRadius: '50%',
                          backgroundColor: '#00d4aa'
                        }}></div>
                        <span style={{ textTransform: 'capitalize' }}>{expense.status}</span>
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>
        )}

        {/* Group Expenses */}
        {analyticsData.group_expenses && analyticsData.group_expenses.length > 0 && (
          <div style={{ marginBottom: '40px' }}>
            <h3 style={{ color: '#ffa726', marginBottom: '20px' }}>Group Expenses ({analyticsData.group_expenses.length})</h3>
            <div style={{ backgroundColor: '#1a1a1a', padding: '20px', borderRadius: '8px' }}>
              <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
                {analyticsData.group_expenses.slice(0, 15).map((expense, index) => (
                  <div key={index} style={{ 
                    display: 'flex', 
                    alignItems: 'center', 
                    justifyContent: 'space-between',
                    padding: '15px',
                    backgroundColor: '#0a0a0a',
                    borderRadius: '8px',
                    borderLeft: `4px solid #ffa726`
                  }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '15px' }}>
                      <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                        <span style={{ fontSize: '24px' }}>👥</span>
                        <div>
                          <div style={{ fontWeight: 'bold', fontSize: '16px' }}>
                            {expense.description}
                          </div>
                          <div style={{ fontSize: '12px', color: '#888', display: 'flex', gap: '10px' }}>
                            <span>Group Expense</span>
                            <span>•</span>
                            <span>{expense.category}</span>
                            <span>•</span>
                            <span>{expense.expense_id}</span>
                          </div>
                        </div>
                      </div>
                    </div>
                    
                    <div style={{ textAlign: 'right' }}>
                      <div style={{ 
                        color: '#ffa726', 
                        fontWeight: 'bold', 
                        fontSize: '16px' 
                      }}>
                        {formatCurrency(expense.amount)}
                      </div>
                      <div style={{ fontSize: '12px', color: '#888', display: 'flex', alignItems: 'center', gap: '8px', justifyContent: 'flex-end' }}>
                        <span>{formatDate(expense.created_at)}</span>
                        <div style={{ 
                          width: '8px', 
                          height: '8px', 
                          borderRadius: '50%',
                          backgroundColor: getStatusColor(expense.status)
                        }}></div>
                        <span style={{ textTransform: 'capitalize' }}>{expense.status}</span>
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>
        )}

        {/* All Expenses Combined */}
        {analyticsData.all_expenses && analyticsData.all_expenses.length > 0 && (
          <div>
            <h3 style={{ color: '#ab47bc', marginBottom: '20px' }}>All Recent Transactions ({analyticsData.all_expenses.length})</h3>
            <div style={{ backgroundColor: '#1a1a1a', padding: '20px', borderRadius: '8px' }}>
              <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
                {analyticsData.all_expenses.slice(0, 20).map((expense, index) => (
                  <div key={index} style={{ 
                    display: 'flex', 
                    alignItems: 'center', 
                    justifyContent: 'space-between',
                    padding: '15px',
                    backgroundColor: '#0a0a0a',
                    borderRadius: '8px',
                    borderLeft: `4px solid ${
                      expense.expense_type === 'personal' ? '#e94560' :
                      expense.expense_type === 'budget' ? '#00d4aa' : '#ffa726'
                    }`
                  }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '15px' }}>
                      <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                        <span style={{ fontSize: '24px' }}>
                          {expense.expense_type === 'personal' ? getCategoryIcon(expense.category) :
                           expense.expense_type === 'budget' ? '📊' : '👥'}
                        </span>
                        <div>
                          <div style={{ fontWeight: 'bold', fontSize: '16px' }}>
                            {expense.description}
                          </div>
                          <div style={{ fontSize: '12px', color: '#888', display: 'flex', gap: '10px' }}>
                            <span style={{ 
                              backgroundColor: expense.expense_type === 'personal' ? '#e94560' :
                                              expense.expense_type === 'budget' ? '#00d4aa' : '#ffa726',
                              padding: '2px 6px',
                              borderRadius: '3px',
                              textTransform: 'capitalize'
                            }}>
                              {expense.expense_type}
                            </span>
                            {expense.vendor_name && <span>• {expense.vendor_name}</span>}
                            {expense.platform && <span>• {expense.platform}</span>}
                          </div>
                        </div>
                      </div>
                    </div>
                    
                    <div style={{ textAlign: 'right' }}>
                      <div style={{ 
                        color: expense.expense_type === 'personal' ? '#e94560' :
                               expense.expense_type === 'budget' ? '#00d4aa' : '#ffa726',
                        fontWeight: 'bold', 
                        fontSize: '16px' 
                      }}>
                        {formatCurrency(expense.amount)}
                      </div>
                      <div style={{ fontSize: '12px', color: '#888', display: 'flex', alignItems: 'center', gap: '8px', justifyContent: 'flex-end' }}>
                        <span>{formatDate(expense.created_at)}</span>
                        <div style={{ 
                          width: '8px', 
                          height: '8px', 
                          borderRadius: '50%',
                          backgroundColor: getStatusColor(expense.status)
                        }}></div>
                        <span style={{ textTransform: 'capitalize' }}>{expense.status}</span>
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};

export default AnalyticsTab;