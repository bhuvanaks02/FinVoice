/**
 * Web3 Service for FinVoice - SETL Token Integration
 * Handles blockchain interactions with Base network
 */

import Web3 from 'web3';
import { Contract } from 'web3-eth-contract';

// Contract ABI - This would normally be imported from generated files
const SETL_TOKEN_ABI = [
  // Core ERC20 functions
  {
    "inputs": [],
    "name": "name",
    "outputs": [{"internalType": "string", "name": "", "type": "string"}],
    "stateMutability": "view",
    "type": "function"
  },
  {
    "inputs": [],
    "name": "symbol", 
    "outputs": [{"internalType": "string", "name": "", "type": "string"}],
    "stateMutability": "view",
    "type": "function"
  },
  {
    "inputs": [],
    "name": "totalSupply",
    "outputs": [{"internalType": "uint256", "name": "", "type": "uint256"}],
    "stateMutability": "view",
    "type": "function"
  },
  {
    "inputs": [{"internalType": "address", "name": "account", "type": "address"}],
    "name": "balanceOf",
    "outputs": [{"internalType": "uint256", "name": "", "type": "uint256"}],
    "stateMutability": "view",
    "type": "function"
  },
  // SETL specific functions
  {
    "inputs": [
      {"internalType": "address", "name": "counterparty", "type": "address"},
      {"internalType": "uint256", "name": "amount", "type": "uint256"},
      {"internalType": "bytes32", "name": "proofHash", "type": "bytes32"}
    ],
    "name": "submitProofOfSettlement",
    "outputs": [],
    "stateMutability": "nonpayable",
    "type": "function"
  },
  {
    "inputs": [{"internalType": "bytes32", "name": "settlementHash", "type": "bytes32"}],
    "name": "verifySettlement",
    "outputs": [],
    "stateMutability": "nonpayable",
    "type": "function"
  },
  {
    "inputs": [],
    "name": "claimRewards",
    "outputs": [],
    "stateMutability": "nonpayable",
    "type": "function"
  },
  {
    "inputs": [{"internalType": "address", "name": "user", "type": "address"}],
    "name": "getUserReputation",
    "outputs": [
      {"internalType": "uint256", "name": "totalVolume", "type": "uint256"},
      {"internalType": "uint256", "name": "successful", "type": "uint256"},
      {"internalType": "uint256", "name": "failed", "type": "uint256"},
      {"internalType": "uint256", "name": "reputationScore", "type": "uint256"},
      {"internalType": "uint8", "name": "tier", "type": "uint8"},
      {"internalType": "uint256", "name": "pendingRewards_", "type": "uint256"},
      {"internalType": "string", "name": "tierName", "type": "string"}
    ],
    "stateMutability": "view",
    "type": "function"
  },
  {
    "inputs": [],
    "name": "getNetworkStats",
    "outputs": [
      {"internalType": "uint256", "name": "totalVolume", "type": "uint256"},
      {"internalType": "uint256", "name": "totalCount", "type": "uint256"},
      {"internalType": "uint256", "name": "totalRewards", "type": "uint256"},
      {"internalType": "uint256", "name": "treasuryBalance", "type": "uint256"},
      {"internalType": "uint256", "name": "averageSettlement", "type": "uint256"}
    ],
    "stateMutability": "view",
    "type": "function"
  },
  // Events
  {
    "anonymous": false,
    "inputs": [
      {"indexed": true, "internalType": "bytes32", "name": "settlementHash", "type": "bytes32"},
      {"indexed": true, "internalType": "address", "name": "settler", "type": "address"},
      {"indexed": false, "internalType": "uint256", "name": "amount", "type": "uint256"}
    ],
    "name": "SettlementSubmitted",
    "type": "event"
  },
  {
    "anonymous": false,
    "inputs": [
      {"indexed": true, "internalType": "bytes32", "name": "settlementHash", "type": "bytes32"},
      {"indexed": false, "internalType": "uint256", "name": "rewardAmount", "type": "uint256"}
    ],
    "name": "SettlementVerified",
    "type": "event"
  },
  {
    "anonymous": false,
    "inputs": [
      {"indexed": true, "internalType": "address", "name": "user", "type": "address"},
      {"indexed": false, "internalType": "uint256", "name": "amount", "type": "uint256"}
    ],
    "name": "RewardsClaimed",
    "type": "event"
  }
];

// Network configurations
const NETWORKS = {
  BASE_MAINNET: {
    chainId: 8453,
    name: 'Base',
    rpcUrl: 'https://mainnet.base.org',
    blockExplorerUrl: 'https://basescan.org'
  },
  BASE_SEPOLIA: {
    chainId: 84531,
    name: 'Base Sepolia Testnet',
    rpcUrl: 'https://sepolia.base.org',
    blockExplorerUrl: 'https://sepolia.basescan.org'
  }
};

interface UserReputation {
  totalVolume: string;
  successful: number;
  failed: number;
  reputationScore: number;
  tier: number;
  pendingRewards: string;
  tierName: string;
}

interface NetworkStats {
  totalVolume: string;
  totalCount: number;
  totalRewards: string;
  treasuryBalance: string;
  averageSettlement: string;
}

interface SettlementSubmission {
  counterparty: string;
  amount: string;
  proofData: any;
}

class Web3Service {
  private web3: Web3 | null = null;
  private contract: Contract | null = null;
  private account: string | null = null;
  private chainId: number | null = null;
  
  // This would be set from environment or contract deployment
  private readonly CONTRACT_ADDRESS = process.env.REACT_APP_SETL_TOKEN_ADDRESS || '';
  private readonly DEFAULT_NETWORK = NETWORKS.BASE_SEPOLIA; // Use testnet by default

  /**
   * Initialize Web3 and connect to wallet
   */
  async initialize(): Promise<boolean> {
    try {
      // Check if MetaMask is installed
      if (!window.ethereum) {
        throw new Error('MetaMask is not installed. Please install MetaMask to use blockchain features.');
      }

      // Initialize Web3
      this.web3 = new Web3(window.ethereum);

      // Request account access
      const accounts = await window.ethereum.request({ 
        method: 'eth_requestAccounts' 
      });
      
      if (accounts.length === 0) {
        throw new Error('No accounts found. Please connect your wallet.');
      }

      this.account = accounts[0];
      this.chainId = await this.web3.eth.getChainId();

      // Initialize contract
      if (this.CONTRACT_ADDRESS) {
        this.contract = new this.web3.eth.Contract(SETL_TOKEN_ABI, this.CONTRACT_ADDRESS);
      }

      // Check if we're on the correct network
      if (this.chainId !== this.DEFAULT_NETWORK.chainId) {
        await this.switchNetwork();
      }

      // Listen for account changes
      window.ethereum.on('accountsChanged', this.handleAccountsChanged.bind(this));
      window.ethereum.on('chainChanged', this.handleChainChanged.bind(this));

      console.log('✅ Web3 initialized successfully');
      console.log(`Connected account: ${this.account}`);
      console.log(`Network: ${this.chainId}`);

      return true;

    } catch (error) {
      console.error('❌ Web3 initialization failed:', error);
      throw error;
    }
  }

  /**
   * Switch to Base network
   */
  async switchNetwork(): Promise<boolean> {
    try {
      if (!window.ethereum) {
        throw new Error('MetaMask is not available');
      }

      const network = this.DEFAULT_NETWORK;

      await window.ethereum.request({
        method: 'wallet_switchEthereumChain',
        params: [{ chainId: `0x${network.chainId.toString(16)}` }],
      });

      return true;

    } catch (switchError: any) {
      // This error code indicates that the chain has not been added to MetaMask
      if (switchError.code === 4902) {
        try {
          await this.addNetwork();
          return true;
        } catch (addError) {
          console.error('Failed to add network:', addError);
          throw addError;
        }
      } else {
        console.error('Failed to switch network:', switchError);
        throw switchError;
      }
    }
  }

  /**
   * Add Base network to MetaMask
   */
  async addNetwork(): Promise<void> {
    const network = this.DEFAULT_NETWORK;

    await window.ethereum.request({
      method: 'wallet_addEthereumChain',
      params: [
        {
          chainId: `0x${network.chainId.toString(16)}`,
          chainName: network.name,
          nativeCurrency: {
            name: 'Ethereum',
            symbol: 'ETH',
            decimals: 18,
          },
          rpcUrls: [network.rpcUrl],
          blockExplorerUrls: [network.blockExplorerUrl],
        },
      ],
    });
  }

  /**
   * Get user's SETL token balance
   */
  async getUserBalance(): Promise<string> {
    try {
      if (!this.contract || !this.account) {
        throw new Error('Web3 not initialized');
      }

      const balance = await this.contract.methods.balanceOf(this.account).call();
      return this.web3!.utils.fromWei(balance, 'ether');

    } catch (error) {
      console.error('Error fetching user balance:', error);
      throw error;
    }
  }

  /**
   * Get user reputation data
   */
  async getUserReputation(): Promise<UserReputation> {
    try {
      if (!this.contract || !this.account) {
        throw new Error('Web3 not initialized');
      }

      const reputation = await this.contract.methods.getUserReputation(this.account).call();
      
      return {
        totalVolume: this.web3!.utils.fromWei(reputation.totalVolume, 'ether'),
        successful: parseInt(reputation.successful),
        failed: parseInt(reputation.failed),
        reputationScore: parseInt(reputation.reputationScore),
        tier: parseInt(reputation.tier),
        pendingRewards: this.web3!.utils.fromWei(reputation.pendingRewards_, 'ether'),
        tierName: reputation.tierName
      };

    } catch (error) {
      console.error('Error fetching user reputation:', error);
      throw error;
    }
  }

  /**
   * Get network statistics
   */
  async getNetworkStats(): Promise<NetworkStats> {
    try {
      if (!this.contract) {
        throw new Error('Web3 not initialized');
      }

      const stats = await this.contract.methods.getNetworkStats().call();
      
      return {
        totalVolume: this.web3!.utils.fromWei(stats.totalVolume, 'ether'),
        totalCount: parseInt(stats.totalCount),
        totalRewards: this.web3!.utils.fromWei(stats.totalRewards, 'ether'),
        treasuryBalance: this.web3!.utils.fromWei(stats.treasuryBalance, 'ether'),
        averageSettlement: this.web3!.utils.fromWei(stats.averageSettlement, 'ether')
      };

    } catch (error) {
      console.error('Error fetching network stats:', error);
      throw error;
    }
  }

  /**
   * Submit proof of settlement
   */
  async submitProofOfSettlement(submission: SettlementSubmission): Promise<string> {
    try {
      if (!this.contract || !this.account || !this.web3) {
        throw new Error('Web3 not initialized');
      }

      // Convert amount to wei
      const amountWei = this.web3.utils.toWei(submission.amount, 'ether');
      
      // Generate proof hash (in production, this would be more sophisticated)
      const proofHash = this.web3.utils.keccak256(
        JSON.stringify(submission.proofData)
      );

      // Estimate gas
      const gasEstimate = await this.contract.methods
        .submitProofOfSettlement(submission.counterparty, amountWei, proofHash)
        .estimateGas({ from: this.account });

      // Execute transaction
      const result = await this.contract.methods
        .submitProofOfSettlement(submission.counterparty, amountWei, proofHash)
        .send({
          from: this.account,
          gas: gasEstimate,
        });

      console.log('✅ Settlement submitted:', result.transactionHash);
      return result.transactionHash;

    } catch (error) {
      console.error('Error submitting settlement:', error);
      throw error;
    }
  }

  /**
   * Claim rewards
   */
  async claimRewards(): Promise<string> {
    try {
      if (!this.contract || !this.account) {
        throw new Error('Web3 not initialized');
      }

      // Estimate gas
      const gasEstimate = await this.contract.methods
        .claimRewards()
        .estimateGas({ from: this.account });

      // Execute transaction
      const result = await this.contract.methods
        .claimRewards()
        .send({
          from: this.account,
          gas: gasEstimate,
        });

      console.log('✅ Rewards claimed:', result.transactionHash);
      return result.transactionHash;

    } catch (error) {
      console.error('Error claiming rewards:', error);
      throw error;
    }
  }

  /**
   * Subscribe to contract events
   */
  subscribeToEvents(callback: (event: any) => void): void {
    if (!this.contract) {
      console.error('Contract not initialized');
      return;
    }

    // Subscribe to SettlementSubmitted events
    this.contract.events.SettlementSubmitted({
      filter: { settler: this.account },
      fromBlock: 'latest'
    })
    .on('data', (event) => {
      console.log('Settlement submitted event:', event);
      callback({ type: 'SettlementSubmitted', data: event });
    });

    // Subscribe to SettlementVerified events
    this.contract.events.SettlementVerified({
      fromBlock: 'latest'
    })
    .on('data', (event) => {
      console.log('Settlement verified event:', event);
      callback({ type: 'SettlementVerified', data: event });
    });

    // Subscribe to RewardsClaimed events
    this.contract.events.RewardsClaimed({
      filter: { user: this.account },
      fromBlock: 'latest'
    })
    .on('data', (event) => {
      console.log('Rewards claimed event:', event);
      callback({ type: 'RewardsClaimed', data: event });
    });
  }

  /**
   * Get transaction receipt
   */
  async getTransactionReceipt(hash: string) {
    if (!this.web3) {
      throw new Error('Web3 not initialized');
    }
    return await this.web3.eth.getTransactionReceipt(hash);
  }

  /**
   * Handle account changes
   */
  private handleAccountsChanged(accounts: string[]) {
    if (accounts.length === 0) {
      console.log('Please connect to MetaMask.');
      this.account = null;
    } else {
      this.account = accounts[0];
      console.log('Account changed to:', this.account);
    }
  }

  /**
   * Handle chain changes
   */
  private handleChainChanged(chainId: string) {
    this.chainId = parseInt(chainId, 16);
    console.log('Chain changed to:', this.chainId);
    
    // Reload the page on chain change as recommended by MetaMask
    window.location.reload();
  }

  /**
   * Disconnect wallet
   */
  disconnect() {
    this.web3 = null;
    this.contract = null;
    this.account = null;
    this.chainId = null;
  }

  /**
   * Get current account
   */
  getCurrentAccount(): string | null {
    return this.account;
  }

  /**
   * Get current chain ID
   */
  getCurrentChainId(): number | null {
    return this.chainId;
  }

  /**
   * Check if Web3 is initialized
   */
  isInitialized(): boolean {
    return this.web3 !== null && this.account !== null;
  }
}

// Global service instance
export const web3Service = new Web3Service();
export default web3Service;

// Type declarations for window.ethereum
declare global {
  interface Window {
    ethereum?: any;
  }
}