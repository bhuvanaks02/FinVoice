import React, { useState, useEffect } from 'react';
import { getAuthToken } from '../utils/auth';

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
  const [showAnalytics, setShowAnalytics] = useState(false);
  const [showBudgetModal, setShowBudgetModal] = useState(false);
  const [showGoalsModal, setShowGoalsModal] = useState(false);
  const [warnings, setWarnings] = useState<string[]>([]);
  const [insights, setInsights] = useState<string[]>([]);

  useEffect(() => {
    fetchBudgetData();
  }, [selectedPeriod]);

  const fetchBudgetData = async () => {
    setLoading(true);
    try {
      const response = await fetch(`/api/budget/overview?period=${selectedPeriod}`, {
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${getAuthToken()}`
        }
      });

      const data = await response.json();

      if (data.success) {
        // Transform backend data to match component interface
        const transformedData = {
          totalSpent: data.overview?.total_spent || 0,
          monthlyBudget: data.overview?.monthly_budget || 11000, // Sum of default budgets
          remaining: data.overview?.remaining || 0,
          categories: data.categories?.map((cat: any) => ({
            name: cat.category || cat.name,
            spent: cat.spent_amount || cat.spent || 0,
            budget: cat.budget_amount || cat.budget || 1000,
            percentage: cat.percentage || 0
          })) || []
        };

        setBudgetData(transformedData);
        setWarnings(data.warnings || []);
        setInsights(data.insights || []);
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

  const updateBudgetCategory = async (category: string, amount: number) => {
    try {
      const response = await fetch('/api/budget/categories', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${getAuthToken()}`
        },
        body: JSON.stringify({
          category,
          budget_amount: amount,
          period: selectedPeriod
        })
      });

      const data = await response.json();
      if (data.success) {
        fetchBudgetData(); // Refresh data
        return true;
      }
      return false;
    } catch (error) {
      console.error('Failed to update budget:', error);
      return false;
    }
  };

  const resetBudgets = async () => {
    try {
      const response = await fetch('/api/budget/reset', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${getAuthToken()}`
        },
        body: JSON.stringify({
          period: selectedPeriod
        })
      });

      const data = await response.json();
      if (data.success) {
        fetchBudgetData(); // Refresh data
        return true;
      }
      return false;
    } catch (error) {
      console.error('Failed to reset budgets:', error);
      return false;
    }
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
        <div style={{ fontSize: '48px', marginBottom: '10px', color: '#8B5CF6' }}>💰</div>
        <div>Budget data unavailable</div>
      </div>
    );
  }

  const overallPercentage = (budgetData.totalSpent / budgetData.monthlyBudget) * 100;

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
        <h2 style={{ color: '#8B5CF6', margin: 0, fontSize: '1.8rem' }}>Budget Overview</h2>
        <select
          value={selectedPeriod}
          onChange={(e) => setSelectedPeriod(e.target.value)}
          style={{
            backgroundColor: '#1A1A1A',
            color: '#FFFFFF',
            border: '1px solid #374151',
            padding: '10px 14px',
            borderRadius: '6px',
            fontSize: '16px'
          }}
        >
          <option value="week">This Week</option>
          <option value="month">This Month</option>
          <option value="quarter">This Quarter</option>
        </select>
      </div>

      {/* Content */}
      <div style={{
        flex: 1,
        overflowY: 'auto',
        paddingRight: '10px'
      }}>
        {/* Overall Budget Summary */}
        <div style={{
          backgroundColor: '#1A1A1A',
          border: '1px solid #374151',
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
            <h3 style={{ color: '#FFFFFF', margin: 0, fontSize: '1.4rem' }}>Monthly Budget</h3>
            <div style={{
              color: overallPercentage >= 90 ? '#EF4444' : '#8B5CF6',
              fontSize: '18px',
              fontWeight: 'bold'
            }}>
              {overallPercentage.toFixed(1)}% used
            </div>
          </div>

          {/* Progress Bar */}
          <div style={{
            backgroundColor: '#0F0F0F',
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
            color: '#FFFFFF'
          }}>
            <div>
              <div style={{ fontSize: '14px', color: '#9CA3AF' }}>Spent</div>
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

        {/* Warnings Section */}
        {warnings.length > 0 && (
          <div style={{
            backgroundColor: '#2d1b1b',
            border: '1px solid #f44336',
            borderRadius: '8px',
            padding: '15px',
            marginTop: '20px'
          }}>
            <h3 style={{ color: '#f44336', marginTop: 0, marginBottom: '15px' }}>
              ⚠️ Budget Alerts
            </h3>
            <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
              {warnings.map((warning, index) => (
                <div key={index} style={{
                  color: '#f44336',
                  fontSize: '14px',
                  padding: '8px',
                  backgroundColor: '#1a0f0f',
                  borderRadius: '4px',
                  border: '1px solid #f44336'
                }}>
                  {warning}
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Insights Section */}
        {insights.length > 0 && (
          <div style={{
            backgroundColor: '#1a1a1a',
            border: '1px solid #333',
            borderRadius: '8px',
            padding: '20px',
            marginTop: '20px'
          }}>
            <h3 style={{ color: '#fff', marginTop: 0, marginBottom: '15px' }}>
              💡 Insights
            </h3>
            <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
              {insights.map((insight, index) => (
                <div key={index} style={{
                  color: '#00d4aa',
                  fontSize: '14px',
                  padding: '8px',
                  backgroundColor: '#0a0a0a',
                  borderRadius: '4px'
                }}>
                  {insight}
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Quick Actions */}
        <div style={{
          display: 'flex',
          gap: '10px',
          marginTop: '20px'
        }}>
          <button
            onClick={() => setShowAnalytics(true)}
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
            onClick={() => setShowBudgetModal(true)}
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
            onClick={() => setShowGoalsModal(true)}
            style={{
              backgroundColor: '#333',
              color: '#fff',
              border: 'none',
              padding: '10px 20px',
              borderRadius: '6px',
              cursor: 'pointer'
            }}
          >
            📈 Goals
          </button>
        </div>
      </div>

      {/* Detailed Analytics Modal */}
      {showAnalytics && <DetailedAnalyticsModal
        isOpen={showAnalytics}
        onClose={() => setShowAnalytics(false)}
        budgetData={budgetData}
        period={selectedPeriod}
        getCategoryColor={getCategoryColor}
      />}

      {/* Budget Adjustment Modal */}
      {showBudgetModal && <BudgetAdjustmentModal
        isOpen={showBudgetModal}
        onClose={() => setShowBudgetModal(false)}
        budgetData={budgetData}
        onUpdate={updateBudgetCategory}
        onReset={resetBudgets}
        period={selectedPeriod}
      />}

      {/* Goals Modal */}
      {showGoalsModal && <GoalsModal
        isOpen={showGoalsModal}
        onClose={() => setShowGoalsModal(false)}
        budgetData={budgetData}
        period={selectedPeriod}
      />}
    </div>
  );
};

// Budget Adjustment Modal Component
interface BudgetAdjustmentModalProps {
  isOpen: boolean;
  onClose: () => void;
  budgetData: BudgetOverview | null;
  onUpdate: (category: string, amount: number) => Promise<boolean>;
  onReset: () => Promise<boolean>;
  period: string;
}

const BudgetAdjustmentModal: React.FC<BudgetAdjustmentModalProps> = ({
  isOpen, onClose, budgetData, onUpdate, onReset, period
}) => {
  const [editingCategory, setEditingCategory] = useState<string | null>(null);
  const [newAmount, setNewAmount] = useState<string>('');
  const [loading, setLoading] = useState(false);

  const handleUpdate = async (category: string, amount: number) => {
    setLoading(true);
    const success = await onUpdate(category, amount);
    if (success) {
      setEditingCategory(null);
      setNewAmount('');
    } else {
      alert('Failed to update budget');
    }
    setLoading(false);
  };

  const handleReset = async () => {
    if (confirm('Are you sure you want to reset all budgets to default values?')) {
      setLoading(true);
      const success = await onReset();
      if (success) {
        onClose();
      } else {
        alert('Failed to reset budgets');
      }
      setLoading(false);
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
        maxHeight: '90vh',
        overflow: 'auto',
        border: '1px solid #333'
      }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '20px' }}>
          <h3 style={{ color: '#00d4aa', margin: 0 }}>⚙️ Adjust Budget Categories</h3>
          <button
            onClick={onClose}
            style={{
              backgroundColor: 'transparent',
              color: '#fff',
              border: 'none',
              fontSize: '20px',
              cursor: 'pointer'
            }}
          >
            ✕
          </button>
        </div>

        {budgetData && (
          <div>
            <div style={{ marginBottom: '20px' }}>
              <div style={{ color: '#888', fontSize: '14px', marginBottom: '10px' }}>
                Current Period: {period}
              </div>
            </div>

            <div style={{ display: 'flex', flexDirection: 'column', gap: '15px' }}>
              {budgetData.categories.map((category, index) => (
                <div key={index} style={{
                  backgroundColor: '#0a0a0a',
                  padding: '15px',
                  borderRadius: '8px',
                  border: '1px solid #333'
                }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                    <div>
                      <div style={{ color: '#fff', fontWeight: 'bold', marginBottom: '5px' }}>
                        {category.name}
                      </div>
                      <div style={{ color: '#888', fontSize: '12px' }}>
                        Spent: ₹{category.spent.toFixed(0)} ({category.percentage.toFixed(1)}%)
                      </div>
                    </div>

                    <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                      {editingCategory === category.name ? (
                        <>
                          <input
                            type="number"
                            value={newAmount}
                            onChange={(e) => setNewAmount(e.target.value)}
                            placeholder={category.budget.toString()}
                            style={{
                              backgroundColor: '#333',
                              color: '#fff',
                              border: '1px solid #555',
                              padding: '5px 8px',
                              borderRadius: '4px',
                              width: '80px',
                              fontSize: '12px'
                            }}
                          />
                          <button
                            onClick={() => handleUpdate(category.name, parseFloat(newAmount) || category.budget)}
                            disabled={loading}
                            style={{
                              backgroundColor: '#00d4aa',
                              color: '#0a0a0a',
                              border: 'none',
                              padding: '5px 10px',
                              borderRadius: '4px',
                              fontSize: '12px',
                              cursor: loading ? 'not-allowed' : 'pointer'
                            }}
                          >
                            ✓
                          </button>
                          <button
                            onClick={() => {
                              setEditingCategory(null);
                              setNewAmount('');
                            }}
                            style={{
                              backgroundColor: '#f44336',
                              color: '#fff',
                              border: 'none',
                              padding: '5px 10px',
                              borderRadius: '4px',
                              fontSize: '12px',
                              cursor: 'pointer'
                            }}
                          >
                            ✕
                          </button>
                        </>
                      ) : (
                        <>
                          <span style={{ color: '#fff', fontWeight: 'bold' }}>
                            ₹{category.budget.toLocaleString()}
                          </span>
                          <button
                            onClick={() => {
                              setEditingCategory(category.name);
                              setNewAmount(category.budget.toString());
                            }}
                            style={{
                              backgroundColor: '#333',
                              color: '#fff',
                              border: 'none',
                              padding: '5px 10px',
                              borderRadius: '4px',
                              fontSize: '12px',
                              cursor: 'pointer'
                            }}
                          >
                            Edit
                          </button>
                        </>
                      )}
                    </div>
                  </div>
                </div>
              ))}
            </div>

            <div style={{
              display: 'flex',
              gap: '10px',
              justifyContent: 'flex-end',
              marginTop: '20px',
              paddingTop: '20px',
              borderTop: '1px solid #333'
            }}>
              <button
                onClick={handleReset}
                disabled={loading}
                style={{
                  backgroundColor: '#f44336',
                  color: '#fff',
                  border: 'none',
                  padding: '10px 20px',
                  borderRadius: '4px',
                  cursor: loading ? 'not-allowed' : 'pointer'
                }}
              >
                Reset to Defaults
              </button>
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
        )}
      </div>
    </div>
  );
};

// Goals Modal Component
interface GoalsModalProps {
  isOpen: boolean;
  onClose: () => void;
  budgetData: BudgetOverview | null;
  period: string;
}

const GoalsModal: React.FC<GoalsModalProps> = ({
  isOpen, onClose, budgetData, period
}) => {
  if (!isOpen) return null;

  const getSavingsGoal = () => {
    if (!budgetData) return 0;
    return Math.max(0, budgetData.remaining);
  };

  const getSpendingGoal = () => {
    if (!budgetData) return 0;
    return budgetData.monthlyBudget * 0.8; // Goal to spend only 80% of budget
  };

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
        maxHeight: '90vh',
        overflow: 'auto',
        border: '1px solid #333'
      }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '20px' }}>
          <h3 style={{ color: '#fff', margin: 0 }}>📈 Financial Goals</h3>
          <button
            onClick={onClose}
            style={{
              backgroundColor: 'transparent',
              color: '#fff',
              border: 'none',
              fontSize: '20px',
              cursor: 'pointer'
            }}
          >
            ✕
          </button>
        </div>

        {budgetData && (
          <div>
            <div style={{ color: '#888', fontSize: '14px', marginBottom: '20px' }}>
              Period: {period}
            </div>

            <div style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>
              {/* Savings Goal */}
              <div style={{
                backgroundColor: '#0a0a0a',
                padding: '20px',
                borderRadius: '8px',
                border: '1px solid #333'
              }}>
                <h4 style={{ color: '#4caf50', marginTop: 0 }}>💰 Savings Goal</h4>
                <div style={{ color: '#fff', fontSize: '18px', marginBottom: '10px' }}>
                  Target: ₹{getSavingsGoal().toLocaleString()}
                </div>
                <div style={{ color: '#888', fontSize: '14px' }}>
                  {budgetData.remaining > 0
                    ? `You're on track! You have ₹${budgetData.remaining.toLocaleString()} remaining to save.`
                    : `You've exceeded your budget by ₹${Math.abs(budgetData.remaining).toLocaleString()}. Consider reducing spending.`
                  }
                </div>
              </div>

              {/* Spending Goal */}
              <div style={{
                backgroundColor: '#0a0a0a',
                padding: '20px',
                borderRadius: '8px',
                border: '1px solid #333'
              }}>
                <h4 style={{ color: '#ff9800', marginTop: 0 }}>🎯 Spending Goal</h4>
                <div style={{ color: '#fff', fontSize: '18px', marginBottom: '10px' }}>
                  Target: Stay under ₹{getSpendingGoal().toLocaleString()} (80% of budget)
                </div>
                <div style={{ color: '#888', fontSize: '14px' }}>
                  Current spending: ₹{budgetData.totalSpent.toLocaleString()}
                  {budgetData.totalSpent <= getSpendingGoal()
                    ? ' ✅ You\'re meeting your spending goal!'
                    : ' ⚠️ Consider reducing spending to meet your goal.'
                  }
                </div>
                <div style={{
                  backgroundColor: '#333',
                  borderRadius: '4px',
                  height: '8px',
                  marginTop: '10px',
                  overflow: 'hidden'
                }}>
                  <div style={{
                    backgroundColor: budgetData.totalSpent <= getSpendingGoal() ? '#4caf50' : '#ff9800',
                    height: '100%',
                    width: `${Math.min((budgetData.totalSpent / getSpendingGoal()) * 100, 100)}%`,
                    transition: 'width 0.3s ease'
                  }} />
                </div>
              </div>

              {/* Category Goals */}
              <div style={{
                backgroundColor: '#0a0a0a',
                padding: '20px',
                borderRadius: '8px',
                border: '1px solid #333'
              }}>
                <h4 style={{ color: '#e94560', marginTop: 0 }}>📊 Category Goals</h4>
                {budgetData.categories.map((category, index) => (
                  <div key={index} style={{ marginBottom: '15px' }}>
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                      <span style={{ color: '#fff' }}>{category.name}</span>
                      <span style={{
                        color: category.percentage <= 75 ? '#4caf50' : category.percentage <= 90 ? '#ff9800' : '#f44336',
                        fontSize: '12px'
                      }}>
                        {category.percentage <= 75 ? '🟢 On Track' :
                          category.percentage <= 90 ? '🟡 Monitor' : '🔴 Over Budget'}
                      </span>
                    </div>
                    <div style={{ color: '#888', fontSize: '12px' }}>
                      Goal: Stay under 75% (₹{(category.budget * 0.75).toFixed(0)})
                    </div>
                  </div>
                ))}
              </div>
            </div>

            <div style={{
              display: 'flex',
              justifyContent: 'center',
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
        )}
      </div>
    </div>
  );
};

// Detailed Analytics Modal Component with Charts
interface DetailedAnalyticsModalProps {
  isOpen: boolean;
  onClose: () => void;
  budgetData: BudgetOverview | null;
  period: string;
  getCategoryColor: (percentage: number) => string;
}

const DetailedAnalyticsModal: React.FC<DetailedAnalyticsModalProps> = ({
  isOpen, onClose, budgetData, period, getCategoryColor
}) => {
  const [activeView, setActiveView] = useState<'overview' | 'pie' | 'trends' | 'daily'>('overview');

  if (!isOpen || !budgetData) return null;

  // Generate pie chart data
  const generatePieChart = () => {
    const totalSpent = budgetData.categories.reduce((sum, cat) => sum + cat.spent, 0);
    const chartSize = 200;
    const centerX = chartSize / 2;
    const centerY = chartSize / 2;
    const radius = 80;

    let currentAngle = 0;
    const paths = budgetData.categories.map((category, index) => {
      const percentage = totalSpent > 0 ? (category.spent / totalSpent) * 100 : 0;
      const angle = (percentage / 100) * 360;
      const startAngle = currentAngle;
      const endAngle = currentAngle + angle;

      currentAngle += angle;

      if (percentage === 0) return null;

      const startX = centerX + radius * Math.cos((startAngle - 90) * Math.PI / 180);
      const startY = centerY + radius * Math.sin((startAngle - 90) * Math.PI / 180);
      const endX = centerX + radius * Math.cos((endAngle - 90) * Math.PI / 180);
      const endY = centerY + radius * Math.sin((endAngle - 90) * Math.PI / 180);

      const largeArcFlag = angle > 180 ? 1 : 0;

      const pathData = [
        `M ${centerX} ${centerY}`,
        `L ${startX} ${startY}`,
        `A ${radius} ${radius} 0 ${largeArcFlag} 1 ${endX} ${endY}`,
        'Z'
      ].join(' ');

      return {
        path: pathData,
        color: getCategoryColor(category.percentage),
        category: category.name,
        amount: category.spent,
        percentage: percentage
      };
    }).filter(Boolean);

    return paths;
  };

  // Generate bar chart data for trends
  const generateBarChart = () => {
    const maxSpent = Math.max(...budgetData.categories.map(cat => cat.spent));
    return budgetData.categories.map((category, index) => ({
      ...category,
      barHeight: maxSpent > 0 ? (category.spent / maxSpent) * 150 : 0,
      x: index * 80 + 40
    }));
  };

  // Generate daily spending simulation
  const generateDailyData = () => {
    const days = [];
    const currentDate = new Date();
    const daysInPeriod = period === 'week' ? 7 : period === 'month' ? 30 : 90;

    for (let i = daysInPeriod - 1; i >= 0; i--) {
      const date = new Date(currentDate);
      date.setDate(date.getDate() - i);

      // Simulate spending data (in real app, this would come from API)
      const dailySpending = Math.random() * (budgetData.totalSpent / daysInPeriod) * 2;
      days.push({
        date: date.toLocaleDateString('en-IN', { month: 'short', day: 'numeric' }),
        amount: dailySpending,
        dayOfWeek: date.getDay()
      });
    }
    return days;
  };

  const pieData = generatePieChart();
  const barData = generateBarChart();
  const dailyData = generateDailyData();
  const maxDailySpending = Math.max(...dailyData.map(d => d.amount));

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
        width: '90%',
        maxWidth: '1000px',
        maxHeight: '90vh',
        overflow: 'auto',
        border: '1px solid #333'
      }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '20px' }}>
          <h3 style={{ color: '#e94560', margin: 0 }}>📊 Detailed Budget Analytics</h3>
          <button
            onClick={onClose}
            style={{
              backgroundColor: 'transparent',
              color: '#fff',
              border: 'none',
              fontSize: '20px',
              cursor: 'pointer'
            }}
          >
            ✕
          </button>
        </div>

        {/* Navigation Tabs */}
        <div style={{
          display: 'flex',
          gap: '10px',
          marginBottom: '20px',
          borderBottom: '1px solid #333',
          paddingBottom: '10px'
        }}>
          {[
            { key: 'overview', label: '📋 Overview', icon: '📋' },
            { key: 'pie', label: '🥧 Distribution', icon: '🥧' },
            { key: 'trends', label: '📈 Categories', icon: '📈' },
            { key: 'daily', label: '📅 Daily Trends', icon: '📅' }
          ].map(tab => (
            <button
              key={tab.key}
              onClick={() => setActiveView(tab.key as any)}
              style={{
                backgroundColor: activeView === tab.key ? '#e94560' : 'transparent',
                color: '#fff',
                border: '1px solid #333',
                padding: '8px 16px',
                borderRadius: '4px',
                cursor: 'pointer',
                fontSize: '12px'
              }}
            >
              {tab.label}
            </button>
          ))}
        </div>

        {/* Overview Tab */}
        {activeView === 'overview' && (
          <div>
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: '15px', marginBottom: '20px' }}>
              <div style={{ backgroundColor: '#0a0a0a', padding: '15px', borderRadius: '8px', textAlign: 'center' }}>
                <div style={{ color: '#888', fontSize: '12px' }}>Total Budget</div>
                <div style={{ color: '#00d4aa', fontSize: '20px', fontWeight: 'bold' }}>
                  ₹{budgetData.monthlyBudget.toLocaleString()}
                </div>
              </div>
              <div style={{ backgroundColor: '#0a0a0a', padding: '15px', borderRadius: '8px', textAlign: 'center' }}>
                <div style={{ color: '#888', fontSize: '12px' }}>Total Spent</div>
                <div style={{ color: '#f44336', fontSize: '20px', fontWeight: 'bold' }}>
                  ₹{budgetData.totalSpent.toLocaleString()}
                </div>
              </div>
              <div style={{ backgroundColor: '#0a0a0a', padding: '15px', borderRadius: '8px', textAlign: 'center' }}>
                <div style={{ color: '#888', fontSize: '12px' }}>Remaining</div>
                <div style={{ color: budgetData.remaining > 0 ? '#4caf50' : '#f44336', fontSize: '20px', fontWeight: 'bold' }}>
                  ₹{Math.abs(budgetData.remaining).toLocaleString()}
                </div>
              </div>
              <div style={{ backgroundColor: '#0a0a0a', padding: '15px', borderRadius: '8px', textAlign: 'center' }}>
                <div style={{ color: '#888', fontSize: '12px' }}>Usage</div>
                <div style={{ color: '#ff9800', fontSize: '20px', fontWeight: 'bold' }}>
                  {((budgetData.totalSpent / budgetData.monthlyBudget) * 100).toFixed(1)}%
                </div>
              </div>
            </div>

            <h4 style={{ color: '#fff', marginBottom: '15px' }}>Category Details</h4>
            {budgetData.categories.map((category, index) => (
              <div key={index} style={{
                backgroundColor: '#0a0a0a',
                padding: '15px',
                borderRadius: '8px',
                marginBottom: '10px',
                border: category.percentage >= 90 ? '1px solid #f44336' : '1px solid #333'
              }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '8px' }}>
                  <span style={{ color: '#fff', fontWeight: 'bold' }}>{category.name}</span>
                  <span style={{
                    color: category.percentage >= 90 ? '#f44336' : '#888',
                    fontSize: '14px'
                  }}>
                    ₹{category.spent.toFixed(0)} / ₹{category.budget} ({category.percentage.toFixed(1)}%)
                  </span>
                </div>
                <div style={{
                  backgroundColor: '#333',
                  borderRadius: '4px',
                  height: '8px',
                  overflow: 'hidden'
                }}>
                  <div style={{
                    backgroundColor: getCategoryColor(category.percentage),
                    height: '100%',
                    width: `${Math.min(category.percentage, 100)}%`,
                    transition: 'width 0.3s ease'
                  }} />
                </div>
              </div>
            ))}
          </div>
        )}

        {/* Pie Chart Tab */}
        {activeView === 'pie' && (
          <div style={{ display: 'flex', gap: '30px', alignItems: 'center', justifyContent: 'center' }}>
            <div>
              <h4 style={{ color: '#fff', textAlign: 'center', marginBottom: '20px' }}>Spending Distribution</h4>
              <svg width="200" height="200" style={{ display: 'block' }}>
                {pieData.map((slice, index) => (
                  <g key={index}>
                    <path
                      d={slice.path}
                      fill={slice.color}
                      stroke="#1a1a1a"
                      strokeWidth="2"
                    />
                  </g>
                ))}
                <circle
                  cx="100"
                  cy="100"
                  r="40"
                  fill="#1a1a1a"
                  stroke="#333"
                  strokeWidth="2"
                />
                <text
                  x="100"
                  y="95"
                  textAnchor="middle"
                  fill="#fff"
                  fontSize="12"
                  fontWeight="bold"
                >
                  Total
                </text>
                <text
                  x="100"
                  y="110"
                  textAnchor="middle"
                  fill="#00d4aa"
                  fontSize="14"
                  fontWeight="bold"
                >
                  ₹{budgetData.totalSpent.toFixed(0)}
                </text>
              </svg>
            </div>

            <div style={{ maxHeight: '200px', overflow: 'auto' }}>
              <h4 style={{ color: '#fff', marginBottom: '15px' }}>Legend</h4>
              {pieData.map((slice, index) => (
                <div key={index} style={{ display: 'flex', alignItems: 'center', gap: '10px', marginBottom: '8px' }}>
                  <div style={{
                    width: '16px',
                    height: '16px',
                    backgroundColor: slice.color,
                    borderRadius: '2px'
                  }} />
                  <span style={{ color: '#fff', fontSize: '14px' }}>
                    {slice.category}: ₹{slice.amount.toFixed(0)} ({slice.percentage.toFixed(1)}%)
                  </span>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Bar Chart Tab */}
        {activeView === 'trends' && (
          <div>
            <h4 style={{ color: '#fff', textAlign: 'center', marginBottom: '20px' }}>Category Spending Comparison</h4>
            <div style={{ display: 'flex', justifyContent: 'center' }}>
              <svg width="600" height="250" style={{ backgroundColor: '#0a0a0a', borderRadius: '8px' }}>
                {/* Grid lines */}
                {[0, 25, 50, 75, 100].map(y => (
                  <line
                    key={y}
                    x1="40"
                    y1={200 - (y * 1.5)}
                    x2="560"
                    y2={200 - (y * 1.5)}
                    stroke="#333"
                    strokeWidth="1"
                  />
                ))}

                {/* Bars */}
                {barData.map((category, index) => (
                  <g key={index}>
                    <rect
                      x={category.x - 25}
                      y={200 - category.barHeight}
                      width="50"
                      height={category.barHeight}
                      fill={getCategoryColor(category.percentage)}
                      rx="4"
                    />
                    <text
                      x={category.x}
                      y={220}
                      textAnchor="middle"
                      fill="#fff"
                      fontSize="10"
                    >
                      {category.name}
                    </text>
                    <text
                      x={category.x}
                      y={195 - category.barHeight}
                      textAnchor="middle"
                      fill="#fff"
                      fontSize="10"
                      fontWeight="bold"
                    >
                      ₹{category.spent.toFixed(0)}
                    </text>
                  </g>
                ))}

                {/* Y-axis labels */}
                {[0, 25, 50, 75, 100].map(y => (
                  <text
                    key={y}
                    x="35"
                    y={205 - (y * 1.5)}
                    textAnchor="end"
                    fill="#888"
                    fontSize="10"
                  >
                    {y}%
                  </text>
                ))}
              </svg>
            </div>
          </div>
        )}

        {/* Daily Trends Tab */}
        {activeView === 'daily' && (
          <div>
            <h4 style={{ color: '#fff', textAlign: 'center', marginBottom: '20px' }}>
              Daily Spending Trends - {period.charAt(0).toUpperCase() + period.slice(1)}
            </h4>
            <div style={{ display: 'flex', justifyContent: 'center', marginBottom: '20px' }}>
              <svg width="800" height="300" style={{ backgroundColor: '#0a0a0a', borderRadius: '8px' }}>
                {/* Grid lines */}
                {[0, 50, 100, 150, 200].map(y => (
                  <line
                    key={y}
                    x1="60"
                    y1={250 - y}
                    x2="780"
                    y2={250 - y}
                    stroke="#333"
                    strokeWidth="1"
                  />
                ))}

                {/* Daily bars */}
                {dailyData.map((day, index) => {
                  const barHeight = maxDailySpending > 0 ? (day.amount / maxDailySpending) * 200 : 0;
                  const x = 60 + (index * (720 / dailyData.length));
                  const barWidth = (720 / dailyData.length) - 2;

                  return (
                    <g key={index}>
                      <rect
                        x={x}
                        y={250 - barHeight}
                        width={barWidth}
                        height={barHeight}
                        fill={day.dayOfWeek === 0 || day.dayOfWeek === 6 ? '#ff9800' : '#00d4aa'}
                        rx="2"
                      />
                      {index % Math.ceil(dailyData.length / 10) === 0 && (
                        <text
                          x={x + barWidth / 2}
                          y={270}
                          textAnchor="middle"
                          fill="#fff"
                          fontSize="10"
                        >
                          {day.date}
                        </text>
                      )}
                      <text
                        x={x + barWidth / 2}
                        y={245 - barHeight}
                        textAnchor="middle"
                        fill="#fff"
                        fontSize="8"
                      >
                        ₹{day.amount.toFixed(0)}
                      </text>
                    </g>
                  );
                })}

                {/* Y-axis labels */}
                {[0, 50, 100, 150, 200].map(y => {
                  const value = maxDailySpending * (y / 200);
                  return (
                    <text
                      key={y}
                      x="55"
                      y={255 - y}
                      textAnchor="end"
                      fill="#888"
                      fontSize="10"
                    >
                      ₹{value.toFixed(0)}
                    </text>
                  );
                })}
              </svg>
            </div>

            <div style={{ display: 'flex', justifyContent: 'center', gap: '20px' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '5px' }}>
                <div style={{ width: '12px', height: '12px', backgroundColor: '#00d4aa', borderRadius: '2px' }} />
                <span style={{ color: '#888', fontSize: '12px' }}>Weekdays</span>
              </div>
              <div style={{ display: 'flex', alignItems: 'center', gap: '5px' }}>
                <div style={{ width: '12px', height: '12px', backgroundColor: '#ff9800', borderRadius: '2px' }} />
                <span style={{ color: '#888', fontSize: '12px' }}>Weekends</span>
              </div>
            </div>
          </div>
        )}

        <div style={{ display: 'flex', justifyContent: 'center', marginTop: '20px', paddingTop: '20px', borderTop: '1px solid #333' }}>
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

export default BudgetTab;