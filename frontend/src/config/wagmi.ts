import { getDefaultConfig } from '@rainbow-me/rainbowkit'
import { base, baseSepolia, localhost } from 'wagmi/chains'
import { http } from 'wagmi'
// import { createConfig } from 'wagmi'

// Chain configurations for Base network (FinVoice's target)
export const supportedChains = [
  base,
  baseSepolia,
  localhost,
] as const

// Wagmi configuration with RainbowKit
export const config = getDefaultConfig({
  appName: 'FinVoice - AI Voice Commerce',
  projectId: import.meta.env.VITE_WALLETCONNECT_PROJECT_ID || 'your-walletconnect-project-id',
  chains: supportedChains,
  transports: {
    [base.id]: http(import.meta.env.VITE_BASE_RPC_URL || 'https://mainnet.base.org'),
    [baseSepolia.id]: http(import.meta.env.VITE_BASE_TESTNET_RPC_URL || 'https://sepolia.base.org'),
    [localhost.id]: http('http://localhost:8545'),
  },
  ssr: false, // We're using Vite, not Next.js
})

// Contract addresses (will be populated from environment)
export const contractAddresses = {
  [base.id]: {
    settleCoin: import.meta.env.VITE_SETTL_CONTRACT_ADDRESS as `0x${string}`,
    expenseManager: import.meta.env.VITE_EXPENSE_MANAGER_ADDRESS as `0x${string}`,
    paymentGateway: import.meta.env.VITE_PAYMENT_GATEWAY_ADDRESS as `0x${string}`,
  },
  [baseSepolia.id]: {
    settleCoin: import.meta.env.VITE_SETTL_CONTRACT_ADDRESS_TESTNET as `0x${string}`,
    expenseManager: import.meta.env.VITE_EXPENSE_MANAGER_ADDRESS_TESTNET as `0x${string}`,
    paymentGateway: import.meta.env.VITE_PAYMENT_GATEWAY_ADDRESS_TESTNET as `0x${string}`,
  },
  [localhost.id]: {
    settleCoin: '0x5FbDB2315678afecb367f032d93F642f64180aa3' as `0x${string}`, // Hardhat default
    expenseManager: '0xe7f1725E7734CE288F8367e1Bb143E90bb3F0512' as `0x${string}`, // Hardhat default
    paymentGateway: '0x9fE46736679d2D9a65F0992F2272dE9f3c7fa6e0' as `0x${string}`, // Hardhat default
  },
} as const

// Helper function to get contract address for current chain
export const getContractAddress = (chainId: number, contractName: keyof typeof contractAddresses[84532]) => {
  const addresses = contractAddresses[chainId as keyof typeof contractAddresses]
  return addresses?.[contractName]
}

// Custom hook to get current chain contract addresses
export const useContractAddresses = () => {
  const chainId = 8453 // Base mainnet as default
  return contractAddresses[chainId as keyof typeof contractAddresses] || contractAddresses[84532] // Fallback to Base Sepolia
}