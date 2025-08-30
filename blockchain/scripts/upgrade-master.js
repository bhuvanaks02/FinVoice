const { ethers, upgrades } = require("hardhat");
const fs = require("fs");
const path = require("path");

const DEPLOYMENTS_FILE = path.join(__dirname, "../deployments/deployed-contracts.json");

async function main() {
  console.log("🔄 Starting SETC Master contract upgrade...\n");

  // Check if deployment file exists
  if (!fs.existsSync(DEPLOYMENTS_FILE)) {
    console.error("❌ No deployment file found. Please deploy contracts first.");
    process.exit(1);
  }

  // Load deployment data
  const deploymentData = JSON.parse(fs.readFileSync(DEPLOYMENTS_FILE, 'utf8'));
  const proxyAddress = deploymentData.contracts.SETCMaster.proxy;

  console.log(`🔍 Upgrading proxy at: ${proxyAddress}`);

  try {
    // Get the contract factory
    const SETCMasterV2 = await ethers.getContractFactory("SETCMaster");
    
    // Upgrade the proxy
    console.log("⬆️  Upgrading to new implementation...");
    const upgraded = await upgrades.upgradeProxy(proxyAddress, SETCMasterV2);
    
    await upgraded.waitForDeployment();
    
    const newImplementationAddress = await upgrades.erc1967.getImplementationAddress(proxyAddress);
    
    console.log(`✅ Contract upgraded successfully!`);
    console.log(`📍 Proxy address (unchanged): ${proxyAddress}`);
    console.log(`🆕 New implementation: ${newImplementationAddress}`);

    // Update deployment data
    deploymentData.contracts.SETCMaster.implementation = newImplementationAddress;
    deploymentData.contracts.SETCMaster.lastUpgrade = new Date().toISOString();
    
    fs.writeFileSync(DEPLOYMENTS_FILE, JSON.stringify(deploymentData, null, 2));
    console.log(`📁 Deployment data updated`);

    // Verify contract is still working
    console.log("\n🔍 Verifying upgraded contract...");
    const name = await upgraded.name();
    const symbol = await upgraded.symbol();
    const owner = await upgraded.owner();
    
    console.log(`Token Name: ${name}`);
    console.log(`Token Symbol: ${symbol}`);
    console.log(`Owner: ${owner}`);
    
    console.log("\n🎉 Upgrade completed successfully!");

  } catch (error) {
    console.error("❌ Upgrade failed:", error);
    process.exit(1);
  }
}

main()
  .then(() => process.exit(0))
  .catch((error) => {
    console.error("💥 Upgrade script failed:", error);
    process.exit(1);
  });