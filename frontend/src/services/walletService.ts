// Wallet Service for handling crypto wallet connections
export interface WalletConnection {
  isConnected: boolean;
  address: string;
  chainId?: number;
  balance?: string;
}

interface WalletListener {
  (connection: WalletConnection | null): void;
}

class WalletService {
  private connection: WalletConnection | null = null;
  private listeners: Set<WalletListener> = new Set();

  constructor() {
    // Initialize from storage on creation
    this.initializeFromStorage();
  }

  // Initialize wallet connection from localStorage
  initializeFromStorage(): void {
    try {
      const savedConnection = localStorage.getItem('finvoice-wallet');
      if (savedConnection) {
        this.connection = JSON.parse(savedConnection);
        this.notifyListeners();
      }
    } catch (error) {
      console.error('Error loading wallet from storage:', error);
      this.connection = null;
    }
  }

  // Connect to wallet (placeholder for actual wallet integration)
  async connectWallet(): Promise<WalletConnection> {
    try {
      // This would typically integrate with MetaMask, WalletConnect, etc.
      // For now, we'll simulate a wallet connection
      if (typeof window !== 'undefined' && window.ethereum) {
        // Request account access
        const accounts = await window.ethereum.request({ 
          method: 'eth_requestAccounts' 
        });
        
        if (accounts.length === 0) {
          throw new Error('No accounts found');
        }

        const address = accounts[0];
        
        // Get chain ID
        const chainId = await window.ethereum.request({ 
          method: 'eth_chainId' 
        });

        this.connection = {
          isConnected: true,
          address: address,
          chainId: parseInt(chainId, 16),
        };

        // Save to localStorage
        localStorage.setItem('finvoice-wallet', JSON.stringify(this.connection));
        this.notifyListeners();
        
        return this.connection;
      } else {
        // Fallback: simulate wallet connection for demo
        const simulatedAddress = '0x' + Math.random().toString(16).substr(2, 40);
        this.connection = {
          isConnected: true,
          address: simulatedAddress,
          chainId: 8453, // Base mainnet
        };
        
        localStorage.setItem('finvoice-wallet', JSON.stringify(this.connection));
        this.notifyListeners();
        
        return this.connection;
      }
    } catch (error: unknown) {
      console.error('Wallet connection failed:', error);
      const errorMessage = error instanceof Error ? error.message : 'Failed to connect wallet';
      throw new Error(errorMessage);
    }
  }

  // Disconnect wallet
  disconnectWallet(): void {
    this.connection = null;
    localStorage.removeItem('finvoice-wallet');
    this.notifyListeners();
  }

  // Get current connection status
  getConnection(): WalletConnection | null {
    return this.connection;
  }

  // Add listener for wallet connection changes
  addListener(listener: WalletListener): void {
    this.listeners.add(listener);
    // Immediately notify with current state
    listener(this.connection);
  }

  // Remove listener
  removeListener(listener: WalletListener): void {
    this.listeners.delete(listener);
  }

  // Notify all listeners of changes
  private notifyListeners(): void {
    this.listeners.forEach(listener => {
      try {
        listener(this.connection);
      } catch (error) {
        console.error('Error in wallet listener:', error);
      }
    });
  }

  // Check if wallet is connected
  isConnected(): boolean {
    return this.connection?.isConnected || false;
  }

  // Get wallet address
  getAddress(): string | null {
    return this.connection?.address || null;
  }
}

// Export types
export type { WalletListener };

// Create and export singleton instance
const walletService = new WalletService();
export default walletService;

// Extend window interface for TypeScript
declare global {
  interface Window {
    ethereum?: {
      request: (args: { method: string; params?: unknown[] }) => Promise<unknown>;
      isMetaMask?: boolean;
    };
  }
}