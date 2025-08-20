import { useAccount, useConnect, useDisconnect, useBalance, useChainId, useSwitchChain } from 'wagmi'
import { useContractAddresses } from '../config/wagmi'
import { base, baseSepolia } from 'wagmi/chains'
import { useCallback, useEffect } from 'react'

export interface WalletState {
  address?: string
  isConnected: boolean
  isConnecting: boolean
  isReconnecting: boolean
  chainId?: number
  balance?: bigint
  formattedBalance?: string
  isCorrectChain: boolean
}

export interface WalletActions {
  connect: () => void
  disconnect: () => void
  switchToBaseNetwork: () => Promise<void>
  switchToTestnet: () => Promise<void>
}

export const useWallet = (): WalletState & WalletActions => {
  const { address, isConnected, isConnecting, isReconnecting } = useAccount()
  const { connect, connectors } = useConnect()
  const { disconnect } = useDisconnect()
  const chainId = useChainId()
  const { switchChain } = useSwitchChain()
  
  const { data: balance } = useBalance({
    address,
    query: { enabled: !!address },
  })

  // Check if we're on a supported Base network
  const isCorrectChain = chainId === base.id || chainId === baseSepolia.id || chainId === 1337 // localhost

  const connectWallet = useCallback(() => {
    const metamaskConnector = connectors.find((c) => c.name === 'MetaMask')
    if (metamaskConnector) {
      connect({ connector: metamaskConnector })
    } else {
      // Fallback to first available connector
      connect({ connector: connectors[0] })
    }
  }, [connect, connectors])

  const switchToBaseNetwork = useCallback(async () => {
    try {
      await switchChain({ chainId: base.id })
    } catch (error) {
      console.error('Failed to switch to Base network:', error)
      throw error
    }
  }, [switchChain])

  const switchToTestnet = useCallback(async () => {
    try {
      await switchChain({ chainId: baseSepolia.id })
    } catch (error) {
      console.error('Failed to switch to Base Sepolia:', error)
      throw error
    }
  }, [switchChain])

  // Auto-switch to Base network if connected to unsupported chain
  useEffect(() => {
    if (isConnected && !isCorrectChain) {
      console.log('Connected to unsupported chain, prompting to switch to Base')
    }
  }, [isConnected, isCorrectChain])

  return {
    address,
    isConnected,
    isConnecting,
    isReconnecting,
    chainId,
    balance: balance?.value,
    formattedBalance: balance?.formatted,
    isCorrectChain,
    connect: connectWallet,
    disconnect,
    switchToBaseNetwork,
    switchToTestnet,
  }
}

// Hook for contract interactions
export const useContractInteraction = () => {
  const { address, chainId } = useAccount()
  const contractAddresses = useContractAddresses()

  const getContractConfig = useCallback((contractName: keyof typeof contractAddresses) => {
    const contractAddress = contractAddresses[contractName]
    
    if (!contractAddress) {
      throw new Error(`Contract ${contractName} not deployed on chain ${chainId}`)
    }

    return {
      address: contractAddress,
      chainId,
    }
  }, [contractAddresses, chainId])

  return {
    userAddress: address,
    chainId,
    contractAddresses,
    getContractConfig,
    isConnected: !!address,
  }
}