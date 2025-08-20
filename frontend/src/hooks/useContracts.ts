import { useReadContract, useWriteContract, useWaitForTransactionReceipt } from 'wagmi'
import { useContractInteraction } from './useWallet'
import { parseEther, formatEther, type Address } from 'viem'
import { useState, useCallback } from 'react'

// SETL Token ABI (essential functions)
const SETL_TOKEN_ABI = [
  {
    inputs: [{ name: 'account', type: 'address' }],
    name: 'balanceOf',
    outputs: [{ name: '', type: 'uint256' }],
    stateMutability: 'view',
    type: 'function',
  },
  {
    inputs: [],
    name: 'totalSupply',
    outputs: [{ name: '', type: 'uint256' }],
    stateMutability: 'view',
    type: 'function',
  },
  {
    inputs: [{ name: '_user', type: 'address' }],
    name: 'getUserStats',
    outputs: [{
      components: [
        { name: 'totalSettlements', type: 'uint256' },
        { name: 'totalAmountSettled', type: 'uint256' },
        { name: 'averageSettlementTime', type: 'uint256' },
        { name: 'currentStreak', type: 'uint256' },
        { name: 'longestStreak', type: 'uint256' },
        { name: 'trustScore', type: 'uint256' },
        { name: 'stakedTokens', type: 'uint256' },
        { name: 'lastSettlementTime', type: 'uint256' },
        { name: 'isVerified', type: 'bool' },
      ],
      name: '',
      type: 'tuple',
    }],
    stateMutability: 'view',
    type: 'function',
  },
  {
    inputs: [{ name: '_user', type: 'address' }],
    name: 'getUserTrustLevel',
    outputs: [{ name: '', type: 'uint256' }],
    stateMutability: 'view',
    type: 'function',
  },
  {
    inputs: [
      { name: '_payee', type: 'address' },
      { name: '_amountINR', type: 'uint256' },
    ],
    name: 'createSettlement',
    outputs: [{ name: '', type: 'uint256' }],
    stateMutability: 'nonpayable',
    type: 'function',
  },
  {
    inputs: [{ name: '_settlementId', type: 'uint256' }],
    name: 'completeSettlement',
    outputs: [],
    stateMutability: 'nonpayable',
    type: 'function',
  },
  {
    inputs: [{ name: '_amount', type: 'uint256' }],
    name: 'stakeTokens',
    outputs: [],
    stateMutability: 'nonpayable',
    type: 'function',
  },
  {
    inputs: [{ name: '_amount', type: 'uint256' }],
    name: 'unstakeTokens',
    outputs: [],
    stateMutability: 'nonpayable',
    type: 'function',
  },
  {
    inputs: [
      { name: '_amountINR', type: 'uint256' },
      { name: '_payee', type: 'address' },
    ],
    name: 'estimateTokenReward',
    outputs: [{ name: '', type: 'uint256' }],
    stateMutability: 'view',
    type: 'function',
  },
] as const

// Expense Manager ABI
const EXPENSE_MANAGER_ABI = [
  {
    inputs: [
      { name: '_title', type: 'string' },
      { name: '_amount', type: 'uint256' },
      { name: '_category', type: 'string' },
      { name: '_participants', type: 'address[]' },
      { name: '_ipfsHash', type: 'string' },
    ],
    name: 'createExpense',
    outputs: [{ name: '', type: 'uint256' }],
    stateMutability: 'payable',
    type: 'function',
  },
  {
    inputs: [{ name: '_expenseId', type: 'uint256' }],
    name: 'getExpense',
    outputs: [{
      components: [
        { name: 'id', type: 'uint256' },
        { name: 'creator', type: 'address' },
        { name: 'title', type: 'string' },
        { name: 'amount', type: 'uint256' },
        { name: 'category', type: 'string' },
        { name: 'participants', type: 'address[]' },
        { name: 'settlements', type: 'uint256[]' },
        { name: 'ipfsHash', type: 'string' },
        { name: 'isActive', type: 'bool' },
        { name: 'createdAt', type: 'uint256' },
      ],
      name: '',
      type: 'tuple',
    }],
    stateMutability: 'view',
    type: 'function',
  },
  {
    inputs: [{ name: '_user', type: 'address' }],
    name: 'getUserExpenses',
    outputs: [{ name: '', type: 'uint256[]' }],
    stateMutability: 'view',
    type: 'function',
  },
] as const

// Hook for SETL Token interactions
export const useSettleCoin = () => {
  const { userAddress, getContractConfig } = useContractInteraction()
  const { writeContract, data: hash, isPending: isWritePending } = useWriteContract()
  const { isLoading: isConfirming, isSuccess } = useWaitForTransactionReceipt({ hash })

  const contractConfig = getContractConfig('settleCoin')

  // Read user's SETL balance
  const { data: balance, refetch: refetchBalance } = useReadContract({
    ...contractConfig,
    abi: SETL_TOKEN_ABI,
    functionName: 'balanceOf',
    args: userAddress ? [userAddress] : undefined,
    query: { enabled: !!userAddress },
  })

  // Read user stats
  const { data: userStats, refetch: refetchUserStats } = useReadContract({
    ...contractConfig,
    abi: SETL_TOKEN_ABI,
    functionName: 'getUserStats',
    args: userAddress ? [userAddress] : undefined,
    query: { enabled: !!userAddress },
  })

  // Read user trust level
  const { data: trustLevel } = useReadContract({
    ...contractConfig,
    abi: SETL_TOKEN_ABI,
    functionName: 'getUserTrustLevel',
    args: userAddress ? [userAddress] : undefined,
    query: { enabled: !!userAddress },
  })

  // Read total supply
  const { data: totalSupply } = useReadContract({
    ...contractConfig,
    abi: SETL_TOKEN_ABI,
    functionName: 'totalSupply',
  })

  // Create settlement
  const createSettlement = useCallback(
    (payeeAddress: Address, amountINR: number) => {
      const amountScaled = BigInt(Math.round(amountINR * 100)) // Scale by 100 for precision
      
      return writeContract({
        ...contractConfig,
        abi: SETL_TOKEN_ABI,
        functionName: 'createSettlement',
        args: [payeeAddress, amountScaled],
      })
    },
    [writeContract, contractConfig]
  )

  // Complete settlement
  const completeSettlement = useCallback(
    (settlementId: bigint) => {
      return writeContract({
        ...contractConfig,
        abi: SETL_TOKEN_ABI,
        functionName: 'completeSettlement',
        args: [settlementId],
      })
    },
    [writeContract, contractConfig]
  )

  // Stake tokens
  const stakeTokens = useCallback(
    (amount: string) => {
      const amountWei = parseEther(amount)
      
      return writeContract({
        ...contractConfig,
        abi: SETL_TOKEN_ABI,
        functionName: 'stakeTokens',
        args: [amountWei],
      })
    },
    [writeContract, contractConfig]
  )

  // Unstake tokens
  const unstakeTokens = useCallback(
    (amount: string) => {
      const amountWei = parseEther(amount)
      
      return writeContract({
        ...contractConfig,
        abi: SETL_TOKEN_ABI,
        functionName: 'unstakeTokens',
        args: [amountWei],
      })
    },
    [writeContract, contractConfig]
  )

  // Estimate token reward
  useReadContract({
    ...contractConfig,
    abi: SETL_TOKEN_ABI,
    functionName: 'estimateTokenReward',
    args: [BigInt(0), userAddress || '0x0'], // Will be updated by calling refetchEstimate with params
    query: { enabled: false }, // Don't auto-fetch
  })

  const estimateReward = useCallback(
    async (amountINR: number, /* payeeAddress: Address */) => {
      // const amountScaled = BigInt(Math.round(amountINR * 100))
      // This would need a custom hook or direct contract call
      // For now, return a placeholder
      return BigInt(Math.round(amountINR * 0.1)) // 10% of amount as rough estimate
    },
    []
  )

  return {
    // State
    balance: balance ? formatEther(balance) : '0',
    balanceRaw: balance,
    userStats,
    trustLevel: trustLevel ? Number(trustLevel) : 0,
    totalSupply: totalSupply ? formatEther(totalSupply) : '0',
    
    // Transaction state
    isPending: isWritePending,
    isConfirming,
    isSuccess,
    hash,
    
    // Actions
    createSettlement,
    completeSettlement,
    stakeTokens,
    unstakeTokens,
    estimateReward,
    
    // Refresh functions
    refetchBalance,
    refetchUserStats,
  }
}

// Hook for Expense Manager interactions
export const useExpenseManager = () => {
  const { userAddress, getContractConfig } = useContractInteraction()
  const { writeContract, data: hash, isPending: isWritePending } = useWriteContract()
  const { isLoading: isConfirming, isSuccess } = useWaitForTransactionReceipt({ hash })

  const contractConfig = getContractConfig('expenseManager')

  // Read user's expenses
  const { data: userExpenseIds, refetch: refetchExpenses } = useReadContract({
    ...contractConfig,
    abi: EXPENSE_MANAGER_ABI,
    functionName: 'getUserExpenses',
    args: userAddress ? [userAddress] : undefined,
    query: { enabled: !!userAddress },
  })

  // Create expense
  const createExpense = useCallback(
    (
      title: string,
      amount: string, // Amount in ETH
      category: string,
      participants: Address[],
      ipfsHash: string
    ) => {
      const amountWei = parseEther(amount)
      
      return writeContract({
        ...contractConfig,
        abi: EXPENSE_MANAGER_ABI,
        functionName: 'createExpense',
        args: [title, amountWei, category, participants, ipfsHash],
        value: amountWei, // Send ETH with the transaction
      })
    },
    [writeContract, contractConfig]
  )

  // Get expense details (this would need to be called separately for each expense)
  const getExpense = useCallback(
    (/* expenseId: bigint */) => {
      // This would need to be implemented as a separate read call
      // or use a different pattern for fetching multiple expenses
      return null
    },
    []
  )

  return {
    // State
    userExpenseIds: userExpenseIds || [],
    
    // Transaction state
    isPending: isWritePending,
    isConfirming,
    isSuccess,
    hash,
    
    // Actions
    createExpense,
    getExpense,
    
    // Refresh functions
    refetchExpenses,
  }
}

// Combined hook for all contract interactions
export const useFinVoiceContracts = () => {
  const settleCoin = useSettleCoin()
  const expenseManager = useExpenseManager()
  const { userAddress, isConnected, chainId } = useContractInteraction()

  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  // Create expense and settlement in one flow
  const createExpenseWithSettlement = useCallback(
    async (
      title: string,
      amount: string,
      category: string,
      participants: Address[],
      ipfsHash: string = ''
    ) => {
      if (!userAddress || participants.length === 0) {
        throw new Error('Invalid parameters')
      }

      setLoading(true)
      setError(null)

      try {
        // First create the expense
        await expenseManager.createExpense(title, amount, category, participants, ipfsHash)
        
        // Wait for confirmation
        if (!expenseManager.isSuccess) {
          throw new Error('Expense creation failed')
        }

        // Create settlements for each participant
        const amountINR = parseFloat(amount) * 4500 // Rough ETH to INR conversion
        const amountPerPerson = amountINR / participants.length

        for (const participant of participants) {
          if (participant !== userAddress) {
            await settleCoin.createSettlement(participant, amountPerPerson)
          }
        }

      } catch (err: any) {
        setError(err.message || 'Transaction failed')
        throw err
      } finally {
        setLoading(false)
      }
    },
    [userAddress, settleCoin, expenseManager]
  )

  return {
    // Individual contract hooks
    settleCoin,
    expenseManager,
    
    // Combined operations
    createExpenseWithSettlement,
    
    // General state
    userAddress,
    isConnected,
    chainId,
    loading,
    error,
    setError,
  }
}