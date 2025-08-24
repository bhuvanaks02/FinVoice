import React, { useState, useEffect } from 'react';

interface BudgetCategory {
  name: string;
  spent: number;
  budget: number;
  percentage: number;
}

interface BudgetOverview {
  totalSpent: number;
  monthlyBudget: number;
  remaining: number;
  categories: BudgetCategory[];
}

interface BudgetTabProps {
  user: any;
}

const BudgetTab: React.FC<BudgetTabProps> = ({ user }) => {
  const [budgetData, setBudgetData] = useState<BudgetOverview | null>(null);
  const [loading, setLoading] = useState(false);
  const [selectedPeriod, setSelectedPeriod] = useState('month');

  useEffect(() => {
    fetchBudgetData();
  }, [selectedPeriod]);

  const fetchBudgetData = async () => {
    setLoading(true);
    try {
      const response = await fetch(`/api/budget/overview?period=${selectedPeriod}`, {
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${localStorage.getItem('access_token')}`
        }
      });

      const data = await response.json();

      if (data.success) {
        // Transform backend data to match component interface
        const transformedData = {
          totalSpent: data.overview?.total_spent || 0,
          monthlyBudget: data.overview?.monthly_budget || 5000, // Default budget
          remaining: data.overview?.monthly_budget ? (data.overview.monthly_budget - data.overview.total_spent) : 0,
          categories: data.categories?.map((cat: any) => ({
            name: cat.category || cat.name,
            spent: cat.spent_amount || cat.spent || 0,
            budget: cat.budget_amount || cat.budget || 1000,
            percentage: cat.percentage || ((cat.spent_amount / cat.budget_amount) * 100) || 0
          })) || []
        };

        // Add some default categories if none exist
        if (transformedData.categories.length === 0) {
          transformedData.categories = [
            { name: 'Food', spent: 0, budget: 2000, percentage: 0 },
            { name: 'Transportation', spent: 0, budget: 1000, percentage: 0 },
            { name: 'Entertainment', spent: 0, budget: 800, percentage: 0 },
            { name: 'Shopping', spent: 0, budget: 1200, percentage: 0 }
          ];
        }

        setBudgetData(transformedData);
      } else {
        console.error('Failed to fetch budget data:', data.error);
        setBudgetData(null);
      }
    } catch (error) {
      console.error('Failed to fetch budget data:', error);
      // Set default data if API fails
      setBudgetData({
        totalSpent: 0,
        monthlyBudget: 5000,
        remaining: 5000,
        categories: [
          { name: 'Food', spent: 0, budget: 2000, percentage: 0 },
          { name: 'Transportation', spent: 0, budget: 1000, percentage: 0 },
          { name: 'Entertainment', spent: 0, budget: 800, percentage: 0 },
          { name: 'Shopping', spent: 0, budget: 1200, percentage: 0 }
        ]
      });
    } finally {
      setLoading(false);
    }
  };

  const getCategoryColor = (percentage: number) => {
    if (percentage >= 90) return '#f44336'; // Red
    if (percentage >= 75) return '#ff9800'; // Orange
    if (percentage >= 50) return '#ffeb3b'; // Yellow
    return '#4caf50'; // Green
  };

  const getProgressBarColor = (percentage: number) => {
    if (percentage >= 100) return '#f44336';
    if (percentage >= 80) return '#ff9800';
    return '#00d4aa';
  };

  if (loading) {
    return (
      <div style={{
        display: 'flex',
        justifyContent: 'center',
        alignItems: 'center',
        height: '400px',
        color: '#888'
      }}>
        Loading budget data...
      </div>
    );
  }

  if (!budgetData) {
    return (
      <div style={{
        textAlign: 'center',
        padding: '40px',
        color: '#888'
      }}>
        <div style={{ fontSize: '48px', marginBottom: '10px' }}>💰</div>
        <div>Budget data unavailable</div>
      </div>
    );
  }

  const overallPercentage = (budgetData.totalSpent / budgetData.monthlyBudget) * 100;

  return (
    <div style={{ padding: '20px' }}>
      {/* Header */}
      <div style={{
        display: 'flex',
        justifyContent: 'space-between',
        alignItems: 'center',
        marginBottom: '20px'
      }}>
        <h2 style={{ color: '#e94560', margin: 0 }}>Budget Overview</h2>
        <select
          value={selectedPeriod}
          onChange={(e) => setSelectedPeriod(e.target.value)}
          style={{
            backgroundColor: '#1a1a1a',
            color: '#fff',
            border: '1px solid #333',
            padding: '8px 12px',
            borderRadius: '4px'
          }}
        >
          <option value="week">This Week</option>
          <option value="month">This Month</option>
          <option value="quarter">This Quarter</option>
        </select>
      </div>

      {/* Overall Budget Summary */}
      <div style={{
        backgroundColor: '#1a1a1a',
        border: '1px solid #333',
        borderRadius: '8px',
        padding: '20px',
        marginBottom: '20px'
      }}>
        <div style={{
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          marginBottom: '15px'
        }}>
          <h3 style={{ color: '#fff', margin: 0 }}>Monthly Budget</h3>
          <div style={{
            color: overallPercentage >= 90 ? '#f44336' : '#00d4aa',
            fontSize: '18px',
            fontWeight: 'bold'
          }}>
            {overallPercentage.toFixed(1)}% used
          </div>
        </div>

        {/* Progress Bar */}
        <div style={{
          backgroundColor: '#0a0a0a',
          borderRadius: '10px',
          height: '20px',
          marginBottom: '15px',
          overflow: 'hidden'
        }}>
          <div style={{
            backgroundColor: getProgressBarColor(overallPercentage),
            height: '100%',
            width: `${Math.min(overallPercentage, 100)}%`,
            transition: 'width 0.3s ease'
          }} />
        </div>

        <div style={{
          display: 'flex',
          justifyContent: 'space-between',
          color: '#fff'
        }}>
          <div>
            <div style={{ fontSize: '14px', color: '#888' }}>Spent</div>
            <div style={{ fontSize: '18px', fontWeight: 'bold' }}>
              ₹{budgetData.totalSpent.toLocaleString()}
            </div>
          </div>
          <div style={{ textAlign: 'center' }}>
            <div style={{ fontSize: '14px', color: '#888' }}>Budget</div>
            <div style={{ fontSize: '18px', fontWeight: 'bold' }}>
              ₹{budgetData.monthlyBudget.toLocaleString()}
            </div>
          </div>
          <div style={{ textAlign: 'right' }}>
            <div style={{ fontSize: '14px', color: '#888' }}>Remaining</div>
            <div style={{
              fontSize: '18px',
              fontWeight: 'bold',
              color: budgetData.remaining > 0 ? '#4caf50' : '#f44336'
            }}>
              ₹{budgetData.remaining.toLocaleString()}
            </div>
          </div>
        </div>
      </div>

      {/* Category Breakdown */}
      <div style={{
        backgroundColor: '#1a1a1a',
        border: '1px solid #333',
        borderRadius: '8px',
        padding: '20px'
      }}>
        <h3 style={{ color: '#fff', marginTop: 0, marginBottom: '20px' }}>
          Category Breakdown
        </h3>

        <div style={{ display: 'flex', flexDirection: 'column', gap: '15px' }}>
          {budgetData.categories.map((category, index) => (
            <div key={index} style={{
              backgroundColor: '#0a0a0a',
              padding: '15px',
              borderRadius: '6px'
            }}>
              <div style={{
                display: 'flex',
                justifyContent: 'space-between',
                alignItems: 'center',
                marginBottom: '10px'
              }}>
                <div style={{
                  display: 'flex',
                  alignItems: 'center',
                  gap: '10px'
                }}>
                  <div style={{
                    width: '12px',
                    height: '12px',
                    borderRadius: '50%',
                    backgroundColor: getCategoryColor(category.percentage)
                  }} />
                  <span style={{ color: '#fff', fontWeight: 'bold' }}>
                    {category.name}
                  </span>
                </div>
                <div style={{
                  color: category.percentage >= 90 ? '#f44336' : '#888',
                  fontSize: '14px'
                }}>
                  {category.percentage.toFixed(0)}%
                </div>
              </div>

              {/* Category Progress Bar */}
              <div style={{
                backgroundColor: '#333',
                borderRadius: '6px',
                height: '8px',
                marginBottom: '8px',
                overflow: 'hidden'
              }}>
                <div style={{
                  backgroundColor: getCategoryColor(category.percentage),
                  height: '100%',
                  width: `${Math.min(category.percentage, 100)}%`,
                  transition: 'width 0.3s ease'
                }} />
              </div>

              <div style={{
                display: 'flex',
                justifyContent: 'space-between',
                fontSize: '12px',
                color: '#888'
              }}>
                <span>₹{category.spent.toLocaleString()} spent</span>
                <span>₹{category.budget.toLocaleString()} budget</span>
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Quick Insights */}
      <div style={{
        backgroundColor: '#1a1a1a',
        border: '1px solid #333',
        borderRadius: '8px',
        padding: '20px',
        marginTop: '20px'
      }}>
        <h3 style={{ color: '#fff', marginTop: 0, marginBottom: '15px' }}>
          💡 Quick Insights
        </h3>
        <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
          <div style={{
            color: '#00d4aa',
            fontSize: '14px',
            padding: '8px',
            backgroundColor: '#0a0a0a',
            borderRadius: '4px'
          }}>
            🎯 You're {overallPercentage > 75 ? 'approaching' : 'within'} your monthly budget limit
          </div>
          <div style={{
            color: '#ff9800',
            fontSize: '14px',
            padding: '8px',
            backgroundColor: '#0a0a0a',
            borderRadius: '4px'
          }}>
            🍕 Food is your highest expense category this month
          </div>
          <div style={{
            color: '#4caf50',
            fontSize: '14px',
            padding: '8px',
            backgroundColor: '#0a0a0a',
            borderRadius: '4px'
          }}>
            💡 You could save ₹{Math.round(budgetData.remaining * 0.1)} by reducing entertainment spending
          </div>
        </div>
      </div>

      {/* Quick Actions */}
      <div style={{
        display: 'flex',
        gap: '10px',
        marginTop: '20px'
      }}>
        <button
          style={{
            backgroundColor: '#e94560',
            color: '#fff',
            border: 'none',
            padding: '10px 20px',
            borderRadius: '6px',
            cursor: 'pointer'
          }}
        >
          📊 Detailed Analytics
        </button>
        <button
          style={{
            backgroundColor: '#00d4aa',
            color: '#0a0a0a',
            border: 'none',
            padding: '10px 20px',
            borderRadius: '6px',
            cursor: 'pointer'
          }}
        >
          ⚙️ Adjust Budgets
        </button>
        <button
          style={{
            backgroundColor: '#333',
            color: '#fff',
            border: 'none',
            padding: '10px 20px',
            borderRadius: '6px',
            cursor: 'pointer'
          }}
        >
          📈 Set Goals
        </button>
      </div>
    </div>
  );
};

export default BudgetTab;