// Wallet Service for FinVoice - Phase 2 Implementation
// Handles wallet connection and SETC blockchain interactions

import { ethers } from 'ethers';
import type { WalletConnection, SETCBalance, WalletError } from '../types/wallet';

// Re-export types for convenience
export type { WalletConnection, SETCBalance, WalletError };

// Contract addresses and ABI
const CONTRACT_ADDRESS = '0xe7f1725E7734CE288F8367e1Bb143E90bb3F0512';
const SETC_ABI = [
    // ERC20 Functions
    "function balanceOf(address owner) view returns (uint256)",
    "function transfer(address to, uint256 amount) returns (bool)",
    "function transferFrom(address from, address to, uint256 amount) returns (bool)",
    "function approve(address spender, uint256 amount) returns (bool)",
    "function allowance(address owner, address spender) view returns (uint256)",
    "function name() view returns (string)",
    "function symbol() view returns (string)",
    "function decimals() view returns (uint8)",
    "function totalSupply() view returns (uint256)",
    
    // SETC-specific functions
    "function createExpense(address[] participants, uint256 stakeAmount, uint256 settlementHours, string description)",
    "function stakeForExpense(uint256 expenseId, uint256 stakeAmount)",
    "function settleExpense(uint256 expenseId)",
    "function enforceSettlementDeadline(uint256 expenseId)",
    "function getExpenseDetails(uint256 expenseId) view returns (address, address[], uint256, uint256, bool, string)",
    "function getUserStake(uint256 expenseId, address user) view returns (uint256)",
    "function getUserSettlementStatus(uint256 expenseId, address user) view returns (bool)",
    "function getUserExpenses(address user) view returns (uint256[])",
    
    // Events
    "event ExpenseCreated(uint256 indexed expenseId, address indexed creator, address[] participants, uint256 stakeAmount, uint256 deadline, string description)",
    "event ExpenseSettled(uint256 indexed expenseId, address indexed settler, uint256 rewardAmount, uint256 multiplier)",
    "event StakeBurned(uint256 indexed expenseId, address indexed defaulter, uint256 burnedAmount, string reason)",
    "event DeadlineEnforced(uint256 indexed expenseId, address[] defaulters, uint256 totalBurned)"
];


class WalletService {
    private connection: WalletConnection | null = null;
    private listeners: ((connection: WalletConnection | null) => void)[] = [];
    private setcContract: ethers.Contract | null = null;
    private provider: ethers.BrowserProvider | null = null;

    // Check if MetaMask is available
    isMetaMaskAvailable(): boolean {
        return typeof window !== 'undefined' &&
            typeof (window as any).ethereum !== 'undefined' &&
            (window as any).ethereum.isMetaMask;
    }

    // Connect to MetaMask wallet
    async connectWallet(): Promise<WalletConnection> {
        try {
            if (!this.isMetaMaskAvailable()) {
                throw new Error('MetaMask is not installed. Please install MetaMask to use wallet features.');
            }

            const ethereum = (window as any).ethereum;

            // Request account access
            const accounts = await ethereum.request({ method: 'eth_requestAccounts' });

            if (!accounts || accounts.length === 0) {
                throw new Error('No accounts found. Please connect your wallet.');
            }

            const address = accounts[0];
            const chainId = await ethereum.request({ method: 'eth_chainId' });

            // Initialize ethers provider and signer
            this.provider = new ethers.BrowserProvider(ethereum);
            const signer = await this.provider.getSigner();

            // Initialize SETC contract
            this.setcContract = new ethers.Contract(CONTRACT_ADDRESS, SETC_ABI, signer);

            this.connection = {
                address,
                chainId: parseInt(chainId, 16),
                isConnected: true,
                provider: ethereum,
                signer: signer
            };

            // Listen for account changes
            ethereum.on('accountsChanged', this.handleAccountsChanged.bind(this));
            ethereum.on('chainChanged', this.handleChainChanged.bind(this));

            // Notify listeners
            this.notifyListeners();

            // Store connection in localStorage
            localStorage.setItem('wallet_connected', 'true');
            localStorage.setItem('wallet_address', address);

            return this.connection;
        } catch (error) {
            console.error('Wallet connection error:', error);
            throw error;
        }
    }

    // Disconnect wallet
    disconnectWallet(): void {
        this.connection = null;
        localStorage.removeItem('wallet_connected');
        localStorage.removeItem('wallet_address');
        this.notifyListeners();
    }

    // Get current connection
    getConnection(): WalletConnection | null {
        return this.connection;
    }

    // Check if wallet is connected
    isConnected(): boolean {
        return this.connection?.isConnected || false;
    }

    // Get wallet address
    getAddress(): string | null {
        return this.connection?.address || null;
    }

    // Handle account changes
    private handleAccountsChanged(accounts: string[]): void {
        if (accounts.length === 0) {
            // User disconnected wallet
            this.disconnectWallet();
        } else {
            // User switched accounts
            if (this.connection) {
                this.connection.address = accounts[0];
                localStorage.setItem('wallet_address', accounts[0]);
                this.notifyListeners();
            }
        }
    }

    // Handle chain changes
    private handleChainChanged(chainId: string): void {
        if (this.connection) {
            this.connection.chainId = parseInt(chainId, 16);
            this.notifyListeners();
        }
    }

    // Add connection listener
    addListener(listener: (connection: WalletConnection | null) => void): void {
        this.listeners.push(listener);
    }

    // Remove connection listener
    removeListener(listener: (connection: WalletConnection | null) => void): void {
        this.listeners = this.listeners.filter(l => l !== listener);
    }

    // Notify all listeners
    private notifyListeners(): void {
        this.listeners.forEach(listener => listener(this.connection));
    }

    // Initialize wallet connection from localStorage
    async initializeFromStorage(): Promise<void> {
        const isConnected = localStorage.getItem('wallet_connected') === 'true';
        const address = localStorage.getItem('wallet_address');

        if (isConnected && address && this.isMetaMaskAvailable()) {
            try {
                const ethereum = (window as any).ethereum;
                const accounts = await ethereum.request({ method: 'eth_accounts' });

                if (accounts && accounts.length > 0 && accounts[0] === address) {
                    const chainId = await ethereum.request({ method: 'eth_chainId' });

                    // Initialize ethers provider and signer
                    this.provider = new ethers.BrowserProvider(ethereum);
                    const signer = await this.provider.getSigner();

                    // Initialize SETC contract
                    this.setcContract = new ethers.Contract(CONTRACT_ADDRESS, SETC_ABI, signer);

                    this.connection = {
                        address,
                        chainId: parseInt(chainId, 16),
                        isConnected: true,
                        provider: ethereum,
                        signer: signer
                    };

                    // Set up listeners
                    ethereum.on('accountsChanged', this.handleAccountsChanged.bind(this));
                    ethereum.on('chainChanged', this.handleChainChanged.bind(this));

                    this.notifyListeners();
                } else {
                    // Account mismatch, clear storage
                    this.disconnectWallet();
                }
            } catch (error) {
                console.error('Error initializing wallet from storage:', error);
                this.disconnectWallet();
            }
        }
    }

    // Get SETC token balance from backend API
    async getSETCBalance(): Promise<SETCBalance> {
        try {
            if (!this.connection) {
                return { balance: 0, formattedBalance: '0.00' };
            }

            // Use backend API instead of direct contract calls
            const response = await fetch(`http://localhost:5000/api/setc/balance/${this.connection.address}`);
            const data = await response.json();

            if (data.success && typeof data.balance === 'number') {
                return {
                    balance: data.balance,
                    formattedBalance: data.formatted_balance || data.balance.toFixed(2)
                };
            } else {
                console.warn('Backend balance API returned unexpected data:', data);
                return { balance: 0, formattedBalance: '0.00' };
            }
        } catch (error) {
            console.error('Error getting SETC balance from backend:', error);
            return { balance: 0, formattedBalance: '0.00' };
        }
    }

    // Get user reputation from backend API
    async getUserReputation(): Promise<any> {
        try {
            if (!this.connection) {
                return {
                    score: 100,
                    tier: 'copper',
                    total_settlements: 0,
                    successful_settlements: 0,
                    balance: 0
                };
            }

            // Use backend API which includes reputation data
            const response = await fetch(`http://localhost:5000/api/setc/balance/${this.connection.address}`);
            const data = await response.json();

            if (data.success && data.reputation) {
                return data.reputation;
            } else {
                // Fallback to default reputation
                return {
                    score: 100,
                    tier: 'copper',
                    total_settlements: 0,
                    successful_settlements: 0,
                    balance: 0
                };
            }
        } catch (error) {
            console.error('Error getting user reputation from backend:', error);
            return {
                score: 100,
                tier: 'copper',
                total_settlements: 0,
                successful_settlements: 0,
                balance: 0
            };
        }
    }

    // Create expense with staking
    async createExpense(participants: string[], stakeAmount: number, settlementHours: number, description: string): Promise<any> {
        try {
            if (!this.setcContract) {
                throw new Error('Contract not initialized');
            }

            const stakeAmountWei = ethers.parseEther(stakeAmount.toString());
            const tx = await this.setcContract.createExpense(
                participants,
                stakeAmountWei,
                settlementHours,
                description
            );

            return await tx.wait();
        } catch (error) {
            console.error('Error creating expense:', error);
            throw error;
        }
    }

    // Stake for expense
    async stakeForExpense(expenseId: number, stakeAmount: number): Promise<any> {
        try {
            if (!this.setcContract) {
                throw new Error('Contract not initialized');
            }

            const stakeAmountWei = ethers.parseEther(stakeAmount.toString());
            const tx = await this.setcContract.stakeForExpense(expenseId, stakeAmountWei);
            return await tx.wait();
        } catch (error) {
            console.error('Error staking for expense:', error);
            throw error;
        }
    }

    // Settle expense
    async settleExpense(expenseId: number): Promise<any> {
        try {
            if (!this.setcContract) {
                throw new Error('Contract not initialized');
            }

            const tx = await this.setcContract.settleExpense(expenseId);
            return await tx.wait();
        } catch (error) {
            console.error('Error settling expense:', error);
            throw error;
        }
    }

    // Liquidate defaulted expense
    async liquidateExpense(expenseId: number): Promise<any> {
        try {
            if (!this.setcContract) {
                throw new Error('Contract not initialized');
            }

            const tx = await this.setcContract.enforceSettlementDeadline(expenseId);
            return await tx.wait();
        } catch (error) {
            console.error('Error liquidating expense:', error);
            throw error;
        }
    }

    // Get expense details
    async getExpenseDetails(expenseId: number): Promise<any> {
        try {
            if (!this.setcContract) {
                throw new Error('Contract not initialized');
            }

            const details = await this.setcContract.getExpenseDetails(expenseId);
            return {
                creator: details[0],
                participants: details[1],
                totalStaked: ethers.formatEther(details[2]),
                deadline: Number(details[3]),
                isActive: details[4],
                description: details[5]
            };
        } catch (error) {
            console.error('Error getting expense details:', error);
            throw error;
        }
    }

    // Backward compatibility
    async getSETLBalance(): Promise<number> {
        const balance = await this.getSETCBalance();
        return balance.balance;
    }
}

// Export singleton instance
export const walletService = new WalletService();
export default walletService;

