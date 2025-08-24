import React, { useState, useEffect } from 'react';

interface AnalyticsData {
  period: string;
  totals: {
    spent_by_me: number;
    my_actual_share: number;
    difference: number;
  };
  daily_trends: { [date: string]: { paid: number; share: number } };
  category_breakdown: { [category: string]: { paid: number; share: number } };
  insights: string[];
}

interface AnalyticsTabProps {
  user: any;
}

const AnalyticsTab: React.FC<AnalyticsTabProps> = ({ user }) => {
  const [analyticsData, setAnalyticsData] = useState<AnalyticsData | null>(null);
  const [loading, setLoading] = useState(false);
  const [selectedPeriod, setSelectedPeriod] = useState('30');

  useEffect(() => {
    fetchAnalyticsData();
  }, [selectedPeriod]);

  const fetchAnalyticsData = async () => {
    setLoading(true);
    try {
      const response = await fetch(`/api/analytics?period=${selectedPeriod}`, {
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${localStorage.getItem('access_token')}`
        }
      });

      const data = await response.json();

      if (data.success) {
        setAnalyticsData(data.analytics);
      } else {
        console.error('Failed to fetch analytics data:', data.error);
        setAnalyticsData(null);
      }
    } catch (error) {
      console.error('Failed to fetch analytics data:', error);
    } finally {
      setLoading(false);
    }
  };

  const getSpendingTrendChart = () => {
    if (!analyticsData?.daily_trends) return null;

    const dates = Object.keys(analyticsData.daily_trends).slice(-7); // Last 7 days
    const maxAmount = Math.max(
      ...dates.map(date => Math.max(
        analyticsData.daily_trends[date].paid,
        analyticsData.daily_trends[date].share
      ))
    );

    return (
      <div style={{
        backgroundColor: '#0a0a0a',
        padding: '20px',
        borderRadius: '8px',
        marginBottom: '20px'
      }}>
        <h4 style={{ color: '#fff', marginTop: 0 }}>Daily Spending Trend (Last 7 Days)</h4>
        <div style={{ display: 'flex', alignItems: 'end', gap: '10px', height: '150px' }}>
          {dates.map(date => {
            const dayData = analyticsData.daily_trends[date];
            const paidHeight = (dayData.paid / maxAmount) * 120;
            const shareHeight = (dayData.share / maxAmount) * 120;
            
            return (
              <div key={date} style={{ 
                display: 'flex', 
                flexDirection: 'column', 
                alignItems: 'center', 
                flex: 1 
              }}>
                <div style={{ display: 'flex', alignItems: 'end', gap: '2px', height: '120px' }}>
                  <div
                    style={{
                      width: '12px',
                      height: `${paidHeight}px`,
                      backgroundColor: '#e94560',
                      borderRadius: '2px'
                    }}
                    title={`Paid: ₹${dayData.paid}`}
                  />
                  <div
                    style={{
                      width: '12px',
                      height: `${shareHeight}px`,
                      backgroundColor: '#00d4aa',
                      borderRadius: '2px'
                    }}
                    title={`Share: ₹${dayData.share}`}
                  />
                </div>
                <div style={{ 
                  color: '#888', 
                  fontSize: '10px', 
                  marginTop: '5px',
                  transform: 'rotate(-45deg)',
                  transformOrigin: 'center'
                }}>
                  {new Date(date).getDate()}
                </div>
              </div>
            );
          })}
        </div>
        <div style={{ display: 'flex', gap: '20px', marginTop: '10px', fontSize: '12px' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '5px' }}>
            <div style={{ width: '12px', height: '12px', backgroundColor: '#e94560', borderRadius: '2px' }} />
            <span style={{ color: '#888' }}>Amount I Paid</span>
          </div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '5px' }}>
            <div style={{ width: '12px', height: '12px', backgroundColor: '#00d4aa', borderRadius: '2px' }} />
            <span style={{ color: '#888' }}>My Actual Share</span>
          </div>
        </div>
      </div>
    );
  };

  const getCategoryChart = () => {
    if (!analyticsData?.category_breakdown) return null;

    const categories = Object.entries(analyticsData.category_breakdown);
    const maxAmount = Math.max(...categories.map(([_, data]) => Math.max(data.paid, data.share)));

    return (
      <div style={{
        backgroundColor: '#0a0a0a',
        padding: '20px',
        borderRadius: '8px',
        marginBottom: '20px'
      }}>
        <h4 style={{ color: '#fff', marginTop: 0 }}>Category Breakdown</h4>
        <div style={{ display: 'flex', flexDirection: 'column', gap: '15px' }}>
          {categories.map(([category, data]) => {
            const paidPercentage = (data.paid / maxAmount) * 100;
            const sharePercentage = (data.share / maxAmount) * 100;
            
            return (
              <div key={category}>
                <div style={{
                  display: 'flex',
                  justifyContent: 'space-between',
                  alignItems: 'center',
                  marginBottom: '8px'
                }}>
                  <span style={{ color: '#fff', textTransform: 'capitalize' }}>{category}</span>
                  <div style={{ color: '#888', fontSize: '14px' }}>
                    Paid: ₹{data.paid.toFixed(0)} | Share: ₹{data.share.toFixed(0)}
                  </div>
                </div>
                <div style={{
                  backgroundColor: '#333',
                  borderRadius: '10px',
                  height: '20px',
                  position: 'relative',
                  overflow: 'hidden'
                }}>
                  <div style={{
                    position: 'absolute',
                    top: 0,
                    left: 0,
                    height: '50%',
                    width: `${paidPercentage}%`,
                    backgroundColor: '#e94560',
                    transition: 'width 0.3s ease'
                  }} />
                  <div style={{
                    position: 'absolute',
                    bottom: 0,
                    left: 0,
                    height: '50%',
                    width: `${sharePercentage}%`,
                    backgroundColor: '#00d4aa',
                    transition: 'width 0.3s ease'
                  }} />
                </div>
              </div>
            );
          })}
        </div>
      </div>
    );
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
        Loading analytics data...
      </div>
    );
  }

  if (!analyticsData) {
    return (
      <div style={{
        textAlign: 'center',
        padding: '40px',
        color: '#888'
      }}>
        <div style={{ fontSize: '48px', marginBottom: '10px' }}>📊</div>
        <div>Analytics data unavailable</div>
        <div style={{ fontSize: '14px', marginTop: '10px' }}>
          Start adding expenses to see your spending patterns
        </div>
      </div>
    );
  }

  return (
    <div style={{ padding: '20px' }}>
      {/* Header */}
      <div style={{
        display: 'flex',
        justifyContent: 'space-between',
        alignItems: 'center',
        marginBottom: '20px'
      }}>
        <h2 style={{ color: '#e94560', margin: 0 }}>Analytics & Insights</h2>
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
          <option value="7">Last 7 days</option>
          <option value="30">Last 30 days</option>
          <option value="90">Last 3 months</option>
        </select>
      </div>

      {/* Summary Cards */}
      <div style={{
        display: 'grid',
        gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))',
        gap: '15px',
        marginBottom: '30px'
      }}>
        <div style={{
          backgroundColor: '#1a1a1a',
          border: '1px solid #333',
          borderRadius: '8px',
          padding: '20px',
          textAlign: 'center'
        }}>
          <div style={{
            color: '#e94560',
            fontSize: '24px',
            fontWeight: 'bold',
            marginBottom: '5px'
          }}>
            ₹{analyticsData.totals.spent_by_me.toFixed(2)}
          </div>
          <div style={{ color: '#888', fontSize: '14px' }}>
            Total Paid by Me
          </div>
        </div>

        <div style={{
          backgroundColor: '#1a1a1a',
          border: '1px solid #333',
          borderRadius: '8px',
          padding: '20px',
          textAlign: 'center'
        }}>
          <div style={{
            color: '#00d4aa',
            fontSize: '24px',
            fontWeight: 'bold',
            marginBottom: '5px'
          }}>
            ₹{analyticsData.totals.my_actual_share.toFixed(2)}
          </div>
          <div style={{ color: '#888', fontSize: '14px' }}>
            My Actual Share
          </div>
        </div>

        <div style={{
          backgroundColor: '#1a1a1a',
          border: '1px solid #333',
          borderRadius: '8px',
          padding: '20px',
          textAlign: 'center'
        }}>
          <div style={{
            color: analyticsData.totals.difference > 0 ? '#4caf50' : '#f44336',
            fontSize: '24px',
            fontWeight: 'bold',
            marginBottom: '5px'
          }}>
            {analyticsData.totals.difference > 0 ? '+' : ''}₹{analyticsData.totals.difference.toFixed(2)}
          </div>
          <div style={{ color: '#888', fontSize: '14px' }}>
            {analyticsData.totals.difference > 0 ? 'You are owed' : 'You owe others'}
          </div>
        </div>
      </div>

      {/* Charts */}
      {getSpendingTrendChart()}
      {getCategoryChart()}

      {/* Insights */}
      <div style={{
        backgroundColor: '#1a1a1a',
        border: '1px solid #333',
        borderRadius: '8px',
        padding: '20px',
        marginBottom: '20px'
      }}>
        <h3 style={{ color: '#fff', marginTop: 0, marginBottom: '15px' }}>
          💡 AI Insights
        </h3>
        <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
          {analyticsData.insights.map((insight, index) => (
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

      {/* Spending Pattern Analysis */}
      <div style={{
        backgroundColor: '#1a1a1a',
        border: '1px solid #333',
        borderRadius: '8px',
        padding: '20px'
      }}>
        <h3 style={{ color: '#fff', marginTop: 0, marginBottom: '15px' }}>
          📈 Spending Pattern Analysis
        </h3>
        <div style={{ display: 'flex', flexDirection: 'column', gap: '10px', fontSize: '14px' }}>
          <div style={{
            color: '#4caf50',
            padding: '8px',
            backgroundColor: '#0a0a0a',
            borderRadius: '4px'
          }}>
            🎯 Most active spending period: {analyticsData.period}
          </div>
          <div style={{
            color: '#ff9800',
            padding: '8px',
            backgroundColor: '#0a0a0a',
            borderRadius: '4px'
          }}>
            📊 Total categories tracked: {Object.keys(analyticsData.category_breakdown).length}
          </div>
          <div style={{
            color: '#2196f3',
            padding: '8px',
            backgroundColor: '#0a0a0a',
            borderRadius: '4px'
          }}>
            💳 Average daily spending: ₹{(analyticsData.totals.my_actual_share / parseInt(selectedPeriod)).toFixed(2)}
          </div>
        </div>
      </div>

      {/* Export Options */}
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
          onClick={() => {
            const csvData = Object.entries(analyticsData.daily_trends)
              .map(([date, data]) => `${date},${data.paid},${data.share}`)
              .join('\n');
            console.log('Export CSV:', csvData);
          }}
        >
          📊 Export CSV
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
          onClick={() => {
            const reportData = {
              period: analyticsData.period,
              summary: analyticsData.totals,
              insights: analyticsData.insights
            };
            console.log('Generate Report:', reportData);
          }}
        >
          📄 Generate Report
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
          onClick={fetchAnalyticsData}
        >
          🔄 Refresh Data
        </button>
      </div>
    </div>
  );
};

export default AnalyticsTab;