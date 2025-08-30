# SETC (Settle Coin) Blockchain Infrastructure

Revolutionary settlement-first token economy for expense management and stakeable credit scoring.

## Overview

SETC is a utility token that creates the first stakeable credit infrastructure:
- **Settlement-First**: Users stake SETC to create expenses, earn rewards for settlements
- **Time-Based Enforcement**: Automatic deadline enforcement with burn penalties
- **Stakeable Credit**: Credit limits based on SETC token holdings
- **Banking SaaS**: Trust-as-a-Service API for replacing traditional credit scoring

## Smart Contracts

### 1. SETCToken.sol
The main ERC20 token with advanced tokenomics:
- **Initial Supply**: 100,000 SETC
- **Max Supply**: 1,000,000 SETC
- **Minting**: Settlement rewards with diminishing multipliers
- **Burning**: Default penalties, DEX fees, governance costs

### 2. SETCSettlement.sol
Expense settlement with staking requirements:
- **Stake-to-Create**: Users must stake SETC to create expenses
- **Time-Bound Settlements**: Configurable settlement deadlines
- **Reward Multipliers**: Early settlement bonuses (1.1x - 2.0x)
- **Automatic Enforcement**: Burn defaulter stakes after deadlines

### 3. SETCCredit.sol
Stakeable credit scoring system:
- **Dynamic Credit Limits**: Based on SETC balance and stake ratio
- **Risk-Based Pricing**: Interest rates from 6-18% based on stake
- **Instant Liquidation**: Auto-sell SETC for loan defaults
- **Banking Integration**: API for lenders and fintechs

## Quick Start

### Prerequisites
- Node.js 18+
- npm or yarn
- Base network wallet with ETH for gas

### Installation
```bash
cd blockchain
npm install
```

### Configuration
1. Copy `.env.example` to `.env`
2. Add your private key and API keys:
```env
PRIVATE_KEY=your_private_key_here
BASE_RPC_URL=https://mainnet.base.org
BASE_SEPOLIA_RPC_URL=https://sepolia.base.org
BASESCAN_API_KEY=your_basescan_api_key_here
```

### Deployment

#### Test on Base Sepolia
```bash
# Deploy all contracts
npm run deploy:baseSepolia

# Verify contracts
npm run verify:baseSepolia  

# Setup permissions and configurations
npm run setup:baseSepolia
```

#### Deploy to Base Mainnet
```bash
# Deploy all contracts
npm run deploy:base

# Verify contracts  
npm run verify:base

# Setup permissions and configurations
npm run setup:base
```

## Contract Addresses

After deployment, contract addresses are automatically saved to:
- `deployments/deployed-contracts.json` - Full deployment data
- `../backend/contracts/addresses.json` - Backend integration file

## Usage Examples

### Create Expense Settlement
```solidity
// User stakes 10 SETC to create expense split
uint256 stakeAmount = 10 * 10**18;
address[] memory participants = [user1, user2, user3];
string memory description = "Group dinner at Paradise Biryani";

setcSettlement.createExpense(participants, stakeAmount, 168, description); // 7 day deadline
```

### Settlement with Rewards
```solidity
// Settle within 24 hours = 2.0x multiplier reward
setcSettlement.settleExpense(expenseId);
// User receives: original stake + (base_reward * 2.0x) SETC tokens
```

### Credit Assessment
```solidity
// Assess credit for 100,000 loan amount
SETCCredit.CreditAssessment memory assessment = setcCredit.assessCredit(borrower, 100000);

// Results based on SETC holdings:
// 25%+ stake = 6% APR, instant approval, minimal docs
// 10-25% stake = 9% APR, quick approval, standard docs
// 5-10% stake = 12% APR, normal approval, basic docs
// <5% stake = 18% APR, traditional CIBIL assessment
```

## Tokenomics

### Supply Mechanics
```
Initial Distribution:
├── 40,000 SETC (40%) → Airdrop to early adopters
├── 40,000 SETC (40%) → DEX Liquidity Pool  
└── 20,000 SETC (20%) → Treasury (founders & growth)

Supply Control:
✅ Minting: Settlement rewards (diminishing multipliers)
❌ Burning: 1% per settlement + 0.2% DEX fees + penalties
🎯 Result: Supply grows only when network is used
```

### Reward System
- **Immediate Settlement** (0-24h): 2.0x multiplier
- **Quick Settlement** (1-7 days): 1.5x multiplier  
- **Standard Settlement** (7-30 days): 1.1x multiplier
- **Late Settlement** (30+ days): 1.0x multiplier
- **Default/No Settlement**: 0x multiplier (100% stake burned)

## Network Configuration

### Base Mainnet
- **Chain ID**: 8453
- **RPC**: https://mainnet.base.org
- **Explorer**: https://basescan.org

### Base Sepolia Testnet  
- **Chain ID**: 84532
- **RPC**: https://sepolia.base.org
- **Explorer**: https://sepolia.basescan.org
- **Faucet**: https://www.coinbase.com/faucets/base-ethereum-sepolia-faucet

## Scripts

```bash
# Compile contracts
npm run compile

# Run tests
npm run test

# Deploy to localhost
npm run node                 # Start local hardhat node
npm run deploy:localhost     # Deploy to local network

# Deploy to testnets
npm run deploy:baseSepolia   # Deploy to Base Sepolia

# Deploy to mainnet  
npm run deploy:base          # Deploy to Base Mainnet

# Verify contracts
npm run verify:baseSepolia   # Verify on Base Sepolia
npm run verify:base          # Verify on Base Mainnet

# Setup contracts post-deployment
npm run setup:baseSepolia    # Configure permissions and settings
npm run setup:base           # Configure permissions and settings

# Utilities
npm run clean               # Clean artifacts and cache
npm run gas                 # Run tests with gas reporting
npm run size                # Check contract sizes
npm run coverage            # Test coverage report
```

## Backend Integration

After deployment, contract addresses are automatically saved to `../backend/contracts/addresses.json`:

```json
{
  "network": "base-sepolia",
  "chainId": 84532,
  "updatedAt": "2025-01-31T10:30:00.000Z",
  "contracts": {
    "SETC_TOKEN": "0x...",
    "SETC_SETTLEMENT": "0x...", 
    "SETC_CREDIT": "0x..."
  }
}
```

Your backend can import this file to interact with deployed contracts.

## Security

- **OpenZeppelin 4.9.6**: Battle-tested contract templates
- **Pausable**: Emergency pause functionality 
- **ReentrancyGuard**: Protection against reentrancy attacks
- **Access Control**: Owner and role-based permissions
- **Safe Math**: Built-in overflow protection in Solidity 0.8.20+

## Gas Optimization

- **Optimized Compiler**: Settings tuned for gas efficiency
- **Batch Operations**: Multiple actions in single transaction
- **Storage Packing**: Efficient struct packing
- **Event Logging**: Efficient off-chain data availability

## License

MIT - See [LICENSE](LICENSE) file for details.

## Support

For technical support or questions:
- Create an issue in this repository
- Contact the FinVoice development team

---

**⚡ Ready to revolutionize credit scoring with stakeable tokenomics!**