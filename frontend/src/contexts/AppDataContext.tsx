import React, { createContext, useContext, useState, useEffect, ReactNode } from 'react';

interface AppData {
  dashboard: any;
  personalFinance: any;
  groups: any[];
  orders: any[];
  accounts: any[];
  totalBalance: number;
  loading: boolean;
  lastUpdated: Date | null;
}

interface AppDataContextType {
  data: AppData;
  refreshData: () => Promise<void>;
  updatePersonalFinance: (data: any) => void;
  updateGroups: (groups: any[]) => void;
  updateOrders: (orders: any[]) => void;
  isLoading: boolean;
}

const AppDataContext = createContext<AppDataContextType | undefined>(undefined);

export const useAppData = () => {
  const context = useContext(AppDataContext);
  if (!context) {
    throw new Error('useAppData must be used within an AppDataProvider');
  }
  return context;
};

interface AppDataProviderProps {
  children: ReactNode;
}

export const AppDataProvider: React.FC<AppDataProviderProps> = ({ children }) => {
  const [data, setData] = useState<AppData>({
    dashboard: null,
    personalFinance: null,
    groups: [],
    orders: [],
    accounts: [],
    totalBalance: 0,
    loading: true,
    lastUpdated: null,
  });
  
  const [isLoading, setIsLoading] = useState(false);

  const refreshData = async () => {
    if (isLoading) return; // Prevent multiple simultaneous requests
    
    setIsLoading(true);
    try {
      const token = localStorage.getItem('access_token');
      if (!token) {
        throw new Error('No authentication token');
      }

      const headers = {
        'Authorization': `Bearer ${token}`,
        'Content-Type': 'application/json'
      };

      // Fetch all data in parallel
      const [dashboardRes, personalFinanceRes, groupsRes, ordersRes] = await Promise.all([
        fetch('/api/dashboard/summary', { headers }),
        fetch('/api/personal-finance/dashboard', { headers }),
        fetch('/api/groups', { headers }),
        fetch('/api/orders/live', { headers })
      ]);

      const [dashboardData, personalFinanceData, groupsData, ordersData] = await Promise.all([
        dashboardRes.ok ? dashboardRes.json() : null,
        personalFinanceRes.ok ? personalFinanceRes.json() : null,
        groupsRes.ok ? groupsRes.json() : null,
        ordersRes.ok ? ordersRes.json() : null
      ]);

      setData({
        dashboard: dashboardData,
        personalFinance: personalFinanceData,
        groups: groupsData?.groups || [],
        orders: ordersData?.orders || [],
        accounts: personalFinanceData?.accounts || [],
        totalBalance: personalFinanceData?.total_balance || 0,
        loading: false,
        lastUpdated: new Date(),
      });

    } catch (error) {
      console.error('Failed to refresh app data:', error);
      setData(prev => ({ ...prev, loading: false }));
    } finally {
      setIsLoading(false);
    }
  };

  const updatePersonalFinance = (newData: any) => {
    setData(prev => ({
      ...prev,
      personalFinance: newData,
      accounts: newData?.accounts || [],
      totalBalance: newData?.total_balance || 0,
      lastUpdated: new Date(),
    }));
  };

  const updateGroups = (groups: any[]) => {
    setData(prev => ({
      ...prev,
      groups,
      lastUpdated: new Date(),
    }));
  };

  const updateOrders = (orders: any[]) => {
    setData(prev => ({
      ...prev,
      orders,
      lastUpdated: new Date(),
    }));
  };

  // Initial load
  useEffect(() => {
    refreshData();
  }, []);

  // Auto-refresh every 30 seconds
  useEffect(() => {
    const interval = setInterval(refreshData, 30000);
    return () => clearInterval(interval);
  }, []);

  return (
    <AppDataContext.Provider value={{
      data,
      refreshData,
      updatePersonalFinance,
      updateGroups,
      updateOrders,
      isLoading
    }}>
      {children}
    </AppDataContext.Provider>
  );
};