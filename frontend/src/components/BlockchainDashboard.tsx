import React, { useState, useEffect } from 'react';
import {
  Box,
  Card,
  CardContent,
  Typography,
  Button,
  Grid,
  TextField,
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
  Chip,
  LinearProgress,
  Alert,
  Tooltip,
  IconButton,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  Paper,
  Avatar
} from '@mui/material';
import {
  AccountBalance,
  TrendingUp,
  Security,
  Verified,
  Star,
  Diamond,
  EmojiEvents,
  Send,
  Receipt,
  Info,
  Refresh,
  Warning
} from '@mui/icons-material';
import { useTheme } from '@mui/material/styles';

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

interface Settlement {
  hash: string;
  amount: string;
  timestamp: number;
  settler: string;
  counterparty: string;
  verified: boolean;
  rewardsPaid: string;
}

const BlockchainDashboard: React.FC = () => {
  const theme = useTheme();
  const [userReputation, setUserReputation] = useState<UserReputation | null>(null);
  const [networkStats, setNetworkStats] = useState<NetworkStats | null>(null);
  const [recentSettlements, setRecentSettlements] = useState<Settlement[]>([]);
  const [userBalance, setUserBalance] = useState<string>('0');
  const [loading, setLoading] = useState(true);
  const [submitDialogOpen, setSubmitDialogOpen] = useState(false);
  const [claimDialogOpen, setClaimDialogOpen] = useState(false);
  
  // Settlement form state
  const [settlementForm, setSettlementForm] = useState({
    counterparty: '',
    amount: '',
    description: ''
  });

  const tierColors = {
    0: '#CD7F32', // Bronze
    1: '#C0C0C0', // Silver
    2: '#FFD700', // Gold
    3: '#E5E4E2', // Platinum
    4: '#B9F2FF'  // Diamond
  };

  const tierIcons = {
    0: <EmojiEvents sx={{ color: tierColors[0] }} />,
    1: <EmojiEvents sx={{ color: tierColors[1] }} />,
    2: <EmojiEvents sx={{ color: tierColors[2] }} />,
    3: <Star sx={{ color: tierColors[3] }} />,
    4: <Diamond sx={{ color: tierColors[4] }} />
  };

  useEffect(() => {
    fetchBlockchainData();
  }, []);

  const fetchBlockchainData = async () => {
    try {
      setLoading(true);
      
      // Fetch user reputation
      const reputationResponse = await fetch('/api/blockchain/reputation');
      if (reputationResponse.ok) {
        const reputationData = await reputationResponse.json();
        setUserReputation(reputationData.reputation);
      }

      // Fetch network stats
      const statsResponse = await fetch('/api/blockchain/network/stats');
      if (statsResponse.ok) {
        const statsData = await statsResponse.json();
        setNetworkStats(statsData.network_stats);
      }

      // Fetch recent settlements (mock data for now)
      setRecentSettlements([
        {
          hash: '0xabc123...',
          amount: '150.50',
          timestamp: Date.now() - 3600000,
          settler: '0x456def...',
          counterparty: '0x789ghi...',
          verified: true,
          rewardsPaid: '3.76'
        }
      ]);

      // Fetch user balance (mock data)
      setUserBalance('1,234.56');

    } catch (error) {
      console.error('Error fetching blockchain data:', error);
    } finally {
      setLoading(false);
    }
  };

  const handleSubmitSettlement = async () => {
    try {
      const response = await fetch('/api/blockchain/pos/submit', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          transaction_data: {
            counterparty: settlementForm.counterparty,
            amount: settlementForm.amount,
            description: settlementForm.description
          },
          settlement_proof: {
            timestamp: Date.now(),
            proof_hash: 'generated_hash_here'
          }
        })
      });

      if (response.ok) {
        setSubmitDialogOpen(false);
        setSettlementForm({ counterparty: '', amount: '', description: '' });
        fetchBlockchainData(); // Refresh data
      }
    } catch (error) {
      console.error('Error submitting settlement:', error);
    }
  };

  const handleClaimRewards = async () => {
    try {
      const response = await fetch('/api/blockchain/rewards/claim', {
        method: 'POST'
      });

      if (response.ok) {
        setClaimDialogOpen(false);
        fetchBlockchainData(); // Refresh data
      }
    } catch (error) {
      console.error('Error claiming rewards:', error);
    }
  };

  if (loading) {
    return (
      <Box sx={{ p: 3 }}>
        <Typography variant="h4" gutterBottom>Blockchain Dashboard</Typography>
        <LinearProgress />
        <Typography variant="body2" sx={{ mt: 2 }}>Loading blockchain data...</Typography>
      </Box>
    );
  }

  return (
    <Box sx={{ p: 3 }}>
      <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mb: 3 }}>
        <Typography variant="h4" gutterBottom>
          🔗 Blockchain Dashboard
        </Typography>
        <Button
          variant="outlined"
          startIcon={<Refresh />}
          onClick={fetchBlockchainData}
        >
          Refresh
        </Button>
      </Box>

      {/* User Overview Cards */}
      <Grid container spacing={3} sx={{ mb: 3 }}>
        <Grid item xs={12} md={3}>
          <Card>
            <CardContent>
              <Box sx={{ display: 'flex', alignItems: 'center', mb: 2 }}>
                <AccountBalance sx={{ mr: 1, color: 'primary.main' }} />
                <Typography variant="h6">SETL Balance</Typography>
              </Box>
              <Typography variant="h4" color="primary">
                {userBalance}
              </Typography>
              <Typography variant="body2" color="text.secondary">
                SettleCoin Tokens
              </Typography>
            </CardContent>
          </Card>
        </Grid>

        <Grid item xs={12} md={3}>
          <Card>
            <CardContent>
              <Box sx={{ display: 'flex', alignItems: 'center', mb: 2 }}>
                {userReputation && tierIcons[userReputation.tier]}
                <Typography variant="h6" sx={{ ml: 1 }}>Tier Status</Typography>
              </Box>
              <Box sx={{ display: 'flex', alignItems: 'center' }}>
                <Typography variant="h5" sx={{ mr: 1 }}>
                  {userReputation?.tierName || 'Bronze'}
                </Typography>
                <Chip
                  label={`Tier ${userReputation?.tier || 0}`}
                  size="small"
                  sx={{ 
                    bgcolor: userReputation ? tierColors[userReputation.tier] : tierColors[0],
                    color: 'white'
                  }}
                />
              </Box>
              <Typography variant="body2" color="text.secondary">
                Rep Score: {userReputation?.reputationScore || 0}
              </Typography>
            </CardContent>
          </Card>
        </Grid>

        <Grid item xs={12} md={3}>
          <Card>
            <CardContent>
              <Box sx={{ display: 'flex', alignItems: 'center', mb: 2 }}>
                <TrendingUp sx={{ mr: 1, color: 'success.main' }} />
                <Typography variant="h6">Pending Rewards</Typography>
              </Box>
              <Typography variant="h4" color="success.main">
                {userReputation?.pendingRewards || '0'} SETL
              </Typography>
              <Button
                variant="contained"
                size="small"
                sx={{ mt: 1 }}
                onClick={() => setClaimDialogOpen(true)}
                disabled={!userReputation?.pendingRewards || userReputation.pendingRewards === '0'}
              >
                Claim Rewards
              </Button>
            </CardContent>
          </Card>
        </Grid>

        <Grid item xs={12} md={3}>
          <Card>
            <CardContent>
              <Box sx={{ display: 'flex', alignItems: 'center', mb: 2 }}>
                <Verified sx={{ mr: 1, color: 'info.main' }} />
                <Typography variant="h6">Settlements</Typography>
              </Box>
              <Typography variant="h4">
                {userReputation?.successful || 0}
              </Typography>
              <Typography variant="body2" color="text.secondary">
                Successful ({userReputation?.failed || 0} failed)
              </Typography>
            </CardContent>
          </Card>
        </Grid>
      </Grid>

      {/* Network Statistics */}
      <Card sx={{ mb: 3 }}>
        <CardContent>
          <Typography variant="h6" gutterBottom>
            📊 Network Statistics
          </Typography>
          <Grid container spacing={2}>
            <Grid item xs={12} md={2.4}>
              <Box sx={{ textAlign: 'center' }}>
                <Typography variant="h5" color="primary">
                  {networkStats?.totalVolume || '0'} SETL
                </Typography>
                <Typography variant="body2" color="text.secondary">
                  Total Volume
                </Typography>
              </Box>
            </Grid>
            <Grid item xs={12} md={2.4}>
              <Box sx={{ textAlign: 'center' }}>
                <Typography variant="h5" color="secondary">
                  {networkStats?.totalCount || 0}
                </Typography>
                <Typography variant="body2" color="text.secondary">
                  Total Settlements
                </Typography>
              </Box>
            </Grid>
            <Grid item xs={12} md={2.4}>
              <Box sx={{ textAlign: 'center' }}>
                <Typography variant="h5" color="success.main">
                  {networkStats?.totalRewards || '0'} SETL
                </Typography>
                <Typography variant="body2" color="text.secondary">
                  Rewards Paid
                </Typography>
              </Box>
            </Grid>
            <Grid item xs={12} md={2.4}>
              <Box sx={{ textAlign: 'center' }}>
                <Typography variant="h5" color="warning.main">
                  {networkStats?.treasuryBalance || '0'} SETL
                </Typography>
                <Typography variant="body2" color="text.secondary">
                  Treasury Balance
                </Typography>
              </Box>
            </Grid>
            <Grid item xs={12} md={2.4}>
              <Box sx={{ textAlign: 'center' }}>
                <Typography variant="h5">
                  {networkStats?.averageSettlement || '0'} SETL
                </Typography>
                <Typography variant="body2" color="text.secondary">
                  Avg Settlement
                </Typography>
              </Box>
            </Grid>
          </Grid>
        </CardContent>
      </Card>

      {/* Action Buttons */}
      <Box sx={{ display: 'flex', gap: 2, mb: 3 }}>
        <Button
          variant="contained"
          startIcon={<Send />}
          onClick={() => setSubmitDialogOpen(true)}
        >
          Submit Settlement
        </Button>
        <Button
          variant="outlined"
          startIcon={<Receipt />}
        >
          View History
        </Button>
        <Button
          variant="outlined"
          startIcon={<Security />}
        >
          Security Settings
        </Button>
      </Box>

      {/* Recent Settlements Table */}
      <Card>
        <CardContent>
          <Typography variant="h6" gutterBottom>
            📋 Recent Settlements
          </Typography>
          {recentSettlements.length > 0 ? (
            <TableContainer>
              <Table>
                <TableHead>
                  <TableRow>
                    <TableCell>Hash</TableCell>
                    <TableCell>Amount</TableCell>
                    <TableCell>Time</TableCell>
                    <TableCell>Status</TableCell>
                    <TableCell>Rewards</TableCell>
                  </TableRow>
                </TableHead>
                <TableBody>
                  {recentSettlements.map((settlement, index) => (
                    <TableRow key={index}>
                      <TableCell>
                        <Typography variant="body2" sx={{ fontFamily: 'monospace' }}>
                          {settlement.hash}
                        </Typography>
                      </TableCell>
                      <TableCell>
                        <Typography variant="body2">
                          {settlement.amount} SETL
                        </Typography>
                      </TableCell>
                      <TableCell>
                        <Typography variant="body2">
                          {new Date(settlement.timestamp).toLocaleString()}
                        </Typography>
                      </TableCell>
                      <TableCell>
                        <Chip
                          label={settlement.verified ? 'Verified' : 'Pending'}
                          color={settlement.verified ? 'success' : 'warning'}
                          size="small"
                        />
                      </TableCell>
                      <TableCell>
                        <Typography variant="body2" color="success.main">
                          +{settlement.rewardsPaid} SETL
                        </Typography>
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </TableContainer>
          ) : (
            <Alert severity="info">
              No recent settlements found. Submit your first settlement to start earning SETL rewards!
            </Alert>
          )}
        </CardContent>
      </Card>

      {/* Submit Settlement Dialog */}
      <Dialog open={submitDialogOpen} onClose={() => setSubmitDialogOpen(false)} maxWidth="sm" fullWidth>
        <DialogTitle>Submit Proof of Settlement</DialogTitle>
        <DialogContent>
          <TextField
            fullWidth
            label="Counterparty Address"
            margin="normal"
            value={settlementForm.counterparty}
            onChange={(e) => setSettlementForm({ ...settlementForm, counterparty: e.target.value })}
            placeholder="0x..."
          />
          <TextField
            fullWidth
            label="Settlement Amount (SETL)"
            type="number"
            margin="normal"
            value={settlementForm.amount}
            onChange={(e) => setSettlementForm({ ...settlementForm, amount: e.target.value })}
          />
          <TextField
            fullWidth
            label="Description (Optional)"
            multiline
            rows={3}
            margin="normal"
            value={settlementForm.description}
            onChange={(e) => setSettlementForm({ ...settlementForm, description: e.target.value })}
          />
          <Alert severity="info" sx={{ mt: 2 }}>
            <Typography variant="body2">
              Settlement rewards: {settlementForm.amount ? (parseFloat(settlementForm.amount) * 0.025).toFixed(3) : '0'} SETL
            </Typography>
          </Alert>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setSubmitDialogOpen(false)}>Cancel</Button>
          <Button 
            onClick={handleSubmitSettlement} 
            variant="contained"
            disabled={!settlementForm.counterparty || !settlementForm.amount}
          >
            Submit Settlement
          </Button>
        </DialogActions>
      </Dialog>

      {/* Claim Rewards Dialog */}
      <Dialog open={claimDialogOpen} onClose={() => setClaimDialogOpen(false)}>
        <DialogTitle>Claim Rewards</DialogTitle>
        <DialogContent>
          <Typography variant="body1" gutterBottom>
            You have <strong>{userReputation?.pendingRewards || '0'} SETL</strong> in pending rewards.
          </Typography>
          <Typography variant="body2" color="text.secondary">
            Claiming rewards will mint new SETL tokens directly to your wallet.
          </Typography>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setClaimDialogOpen(false)}>Cancel</Button>
          <Button onClick={handleClaimRewards} variant="contained" color="success">
            Claim {userReputation?.pendingRewards || '0'} SETL
          </Button>
        </DialogActions>
      </Dialog>
    </Box>
  );
};

export default BlockchainDashboard;