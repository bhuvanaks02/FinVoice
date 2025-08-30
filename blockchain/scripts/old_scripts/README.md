# Old Deployment Scripts (Deprecated)

These scripts were used for the original 3-contract modular approach and are no longer used.

## Files:
- `deploy.js` - Deploy SETCToken, SETCSettlement, SETCCredit separately
- `verify.js` - Verify the 3 contracts on BaseScan
- `setup.js` - Setup permissions between the 3 contracts

## Current Scripts:
Use these scripts in the parent directory:
- `../deploy-master.js` - Deploy unified SETCMaster contract with UUPS proxy
- `../upgrade-master.js` - Upgrade SETCMaster to new implementation
- `../verify.js` - Verify SETCMaster on BaseScan (needs updating)

## Migration:
All functionality has been consolidated into `SETCMaster.sol`. No migration needed for new deployments.