# Old Contracts (Deprecated)

These are the original modular contracts that have been replaced by the unified `SETCMaster.sol` contract.

## Files:
- `SETCToken.sol` - Original ERC20 token with tokenomics
- `SETCSettlement.sol` - Settlement system with staking
- `SETCCredit.sol` - Credit scoring system

## Why Replaced:
- **Gas Efficiency**: Single contract eliminates cross-contract calls
- **Simplicity**: One address to manage instead of three
- **Atomic Operations**: All operations in single transaction
- **Easier Integration**: Backend only needs to track one contract

## Current Contract:
Use `../SETCMaster.sol` for all new deployments and integrations.

## Deployment:
These contracts are no longer deployed. Use the unified deployment scripts for `SETCMaster.sol`.