import React, { useState, useEffect } from 'react'
import {
  Button,
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
  Typography,
  Box,
  Avatar,
  Chip,
  IconButton,
  Alert,
  CircularProgress,
  Divider,
} from '@mui/material'
import {
  AccountBalanceWallet,
  ContentCopy,
  ExitToApp,
  SwapHoriz,
  CheckCircle,
  Error as ErrorIcon,
} from '@mui/icons-material'
import { ConnectButton } from '@rainbow-me/rainbowkit'
import { useWallet } from '../hooks/useWallet'
import { useAuthStore } from '../store/authStore'
import { useSignMessage } from 'wagmi'

interface WalletConnectorProps {
  open: boolean
  onClose: () => void
}

export const WalletConnector: React.FC<WalletConnectorProps> = ({ open, onClose }) => {
  const {
    address,
    isConnected,
    isConnecting,
    // balance,
    formattedBalance,
    isCorrectChain,
    switchToBaseNetwork,
    disconnect,
  } = useWallet()
  
  const { user, loginWithWallet, linkWallet, isAuthenticated } = useAuthStore()
  const { signMessage, data: signature, isPending: isSigning } = useSignMessage()
  
  const [isLinking, setIsLinking] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [showSignMessage, setShowSignMessage] = useState(false)

  useEffect(() => {
    if (signature && address) {
      handleWalletAuth()
    }
  }, [signature, address])

  const generateSignMessage = (walletAddress: string): string => {
    const timestamp = Date.now()
    return `Sign this message to authenticate with FinVoice:

Wallet: ${walletAddress}
Timestamp: ${timestamp}
Nonce: ${Math.random().toString(36).substring(2)}

This request will not trigger a blockchain transaction or cost any gas fees.`
  }

  const handleWalletAuth = async () => {
    if (!address || !signature) return

    setIsLinking(true)
    setError(null)

    try {
      if (isAuthenticated && user) {
        // Link wallet to existing account
        await linkWallet(address, signature)
      } else {
        // Login or register with wallet
        await loginWithWallet(address, signature)
      }
      
      setShowSignMessage(false)
      onClose()
    } catch (err: any) {
      setError(err.message || 'Failed to authenticate with wallet')
    } finally {
      setIsLinking(false)
    }
  }

  const handleSignRequest = async () => {
    if (!address) return

    setError(null)
    const message = generateSignMessage(address)
    
    try {
      await signMessage({ message })
      setShowSignMessage(true)
    } catch (err: any) {
      setError(err.message || 'Failed to sign message')
    }
  }

  const handleNetworkSwitch = async () => {
    setError(null)
    try {
      await switchToBaseNetwork()
    } catch (err: any) {
      setError(err.message || 'Failed to switch network')
    }
  }

  const copyToClipboard = (text: string) => {
    navigator.clipboard.writeText(text)
  }

  const formatAddress = (addr: string) => {
    return `${addr.slice(0, 6)}...${addr.slice(-4)}`
  }

  const handleDisconnect = () => {
    disconnect()
    onClose()
  }

  return (
    <Dialog open={open} onClose={onClose} maxWidth="sm" fullWidth>
      <DialogTitle>
        <Box display="flex" alignItems="center" gap={1}>
          <AccountBalanceWallet color="primary" />
          <Typography variant="h6">
            {isConnected ? 'Wallet Connected' : 'Connect Wallet'}
          </Typography>
        </Box>
      </DialogTitle>

      <DialogContent>
        {error && (
          <Alert severity="error" sx={{ mb: 2 }} onClose={() => setError(null)}>
            {error}
          </Alert>
        )}

        {!isConnected ? (
          <Box textAlign="center" py={2}>
            <Typography variant="body2" color="text.secondary" mb={3}>
              Connect your MetaMask wallet to access FinVoice features and earn SETL tokens
            </Typography>
            
            <ConnectButton.Custom>
              {({ openConnectModal, connectModalOpen }) => (
                <Button
                  variant="contained"
                  size="large"
                  onClick={openConnectModal}
                  disabled={connectModalOpen || isConnecting}
                  startIcon={isConnecting ? <CircularProgress size={20} /> : <AccountBalanceWallet />}
                  fullWidth
                >
                  {isConnecting ? 'Connecting...' : 'Connect MetaMask'}
                </Button>
              )}
            </ConnectButton.Custom>

            <Typography variant="caption" display="block" mt={2} color="text.secondary">
              Don't have MetaMask? <a href="https://metamask.io" target="_blank" rel="noopener">Download here</a>
            </Typography>
          </Box>
        ) : (
          <Box>
            {/* Wallet Info */}
            <Box display="flex" alignItems="center" gap={2} mb={2}>
              <Avatar sx={{ bgcolor: 'primary.main' }}>
                <AccountBalanceWallet />
              </Avatar>
              <Box flex={1}>
                <Box display="flex" alignItems="center" gap={1} mb={1}>
                  <Typography variant="subtitle1">
                    {formatAddress(address!)}
                  </Typography>
                  <IconButton size="small" onClick={() => copyToClipboard(address!)}>
                    <ContentCopy fontSize="small" />
                  </IconButton>
                </Box>
                <Typography variant="body2" color="text.secondary">
                  Balance: {formattedBalance ? `${parseFloat(formattedBalance).toFixed(4)} ETH` : '0 ETH'}
                </Typography>
              </Box>
            </Box>

            {/* Network Status */}
            <Box mb={2}>
              {isCorrectChain ? (
                <Chip
                  icon={<CheckCircle />}
                  label="Base Network"
                  color="success"
                  variant="outlined"
                />
              ) : (
                <Box>
                  <Chip
                    icon={<ErrorIcon />}
                    label="Wrong Network"
                    color="error"
                    variant="outlined"
                  />
                  <Button
                    size="small"
                    startIcon={<SwapHoriz />}
                    onClick={handleNetworkSwitch}
                    sx={{ ml: 1 }}
                  >
                    Switch to Base
                  </Button>
                </Box>
              )}
            </Box>

            <Divider sx={{ my: 2 }} />

            {/* Authentication Actions */}
            {user?.walletAddress === address ? (
              <Alert severity="success" icon={<CheckCircle />}>
                Wallet is linked to your FinVoice account
              </Alert>
            ) : (
              <Box>
                <Typography variant="body2" color="text.secondary" mb={2}>
                  {isAuthenticated 
                    ? 'Link this wallet to your FinVoice account to earn SETL tokens'
                    : 'Sign a message to authenticate with your wallet (no gas fees)'
                  }
                </Typography>

                <Button
                  variant="contained"
                  fullWidth
                  onClick={handleSignRequest}
                  disabled={isSigning || isLinking || !isCorrectChain}
                  startIcon={
                    (isSigning || isLinking) ? <CircularProgress size={20} /> : <AccountBalanceWallet />
                  }
                >
                  {isSigning 
                    ? 'Sign Message...' 
                    : isLinking 
                    ? 'Authenticating...'
                    : isAuthenticated 
                    ? 'Link Wallet' 
                    : 'Sign to Login'
                  }
                </Button>

                {showSignMessage && (
                  <Alert severity="info" sx={{ mt: 2 }}>
                    Check your wallet to sign the authentication message
                  </Alert>
                )}
              </Box>
            )}

            <Divider sx={{ my: 2 }} />

            {/* Wallet Actions */}
            <Box display="flex" gap={1}>
              <Button
                variant="outlined"
                startIcon={<ExitToApp />}
                onClick={handleDisconnect}
                fullWidth
              >
                Disconnect
              </Button>
            </Box>
          </Box>
        )}
      </DialogContent>

      <DialogActions>
        <Button onClick={onClose}>
          {isConnected ? 'Close' : 'Cancel'}
        </Button>
      </DialogActions>
    </Dialog>
  )
}

export default WalletConnector