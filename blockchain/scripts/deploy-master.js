const { ethers, upgrades } = require("hardhat");
const fs = require("fs");
const path = require("path");

// Deployment addresses file
const DEPLOYMENTS_FILE = path.join(__dirname, "../deployments/deployed-contracts.json");
const ADDRESSES_FILE = path.join(__dirname, "../../backend/contracts/addresses.json");

async function main() {
  console.log("🚀 Starting SETC Master contract deployment to Base network...\n");

  // Get the deployer account
  const [deployer] = await ethers.getSigners();
  console.log(`📝 Deploying contracts with account: ${deployer.address}`);
  console.log(`💰 Account balance: ${ethers.formatEther(await deployer.provider.getBalance(deployer.address))} ETH\n`);

  // Get network info
  const network = await ethers.provider.getNetwork();
  console.log(`🌐 Network: ${network.name} (Chain ID: ${network.chainId})\n`);

  let deploymentData = {
    network: network.name,
    chainId: Number(network.chainId),
    deployer: deployer.address,
    deployedAt: new Date().toISOString(),
    contracts: {}
  };

  try {
    // Deploy SETC Master (UUPS Proxy)
    console.log("📄 Deploying SETCMaster with UUPS proxy...");
    const SETCMaster = await ethers.getContractFactory("SETCMaster");
    
    const setcMaster = await upgrades.deployProxy(
      SETCMaster,
      [], // initialize() takes no parameters
      { 
        kind: 'uups',
        initializer: 'initialize'
      }
    );
    
    await setcMaster.waitForDeployment();
    
    const setcMasterAddress = await setcMaster.getAddress();
    const implementationAddress = await upgrades.erc1967.getImplementationAddress(setcMasterAddress);
    
    console.log(`✅ SETCMaster Proxy deployed to: ${setcMasterAddress}`);
    console.log(`🔧 Implementation deployed to: ${implementationAddress}`);
    
    deploymentData.contracts.SETCMaster = {
      proxy: setcMasterAddress,
      implementation: implementationAddress,
      txHash: setcMaster.deploymentTransaction().hash,
      blockNumber: (await setcMaster.deploymentTransaction().wait()).blockNumber
    };

    // Verify initial state
    console.log("\n🔍 Verifying initial contract state...");
    const name = await setcMaster.name();
    const symbol = await setcMaster.symbol();
    const totalSupply = await setcMaster.totalSupply();
    const owner = await setcMaster.owner();
    
    console.log(`Token Name: ${name}`);
    console.log(`Token Symbol: ${symbol}`);
    console.log(`Total Supply: ${ethers.formatEther(totalSupply)} SETC`);
    console.log(`Owner: ${owner}`);

    // Save deployment data
    console.log("\n💾 Saving deployment data...");
    
    // Ensure deployments directory exists
    const deploymentsDir = path.dirname(DEPLOYMENTS_FILE);
    if (!fs.existsSync(deploymentsDir)) {
      fs.mkdirSync(deploymentsDir, { recursive: true });
    }
    
    // Save full deployment data
    fs.writeFileSync(DEPLOYMENTS_FILE, JSON.stringify(deploymentData, null, 2));
    console.log(`📁 Deployment data saved to: ${DEPLOYMENTS_FILE}`);

    // Create backend addresses file for integration
    const backendAddresses = {
      network: network.name,
      chainId: Number(network.chainId),
      updatedAt: new Date().toISOString(),
      contracts: {
        SETC_MASTER: setcMasterAddress,
        SETC_IMPLEMENTATION: implementationAddress
      }
    };

    // Ensure backend contracts directory exists
    const backendContractsDir = path.dirname(ADDRESSES_FILE);
    if (!fs.existsSync(backendContractsDir)) {
      fs.mkdirSync(backendContractsDir, { recursive: true });
    }
    
    fs.writeFileSync(ADDRESSES_FILE, JSON.stringify(backendAddresses, null, 2));
    console.log(`🔗 Backend addresses saved to: ${ADDRESSES_FILE}`);

    // Display deployment summary
    console.log("\n🎉 DEPLOYMENT SUMMARY");
    console.log("=====================");
    console.log(`Network: ${network.name} (${network.chainId})`);
    console.log(`Deployer: ${deployer.address}`);
    console.log(`\n📋 Contract Addresses:`);
    console.log(`SETCMaster Proxy: ${setcMasterAddress}`);
    console.log(`Implementation: ${implementationAddress}`);

    console.log(`\n🔍 Verify contracts with:`);
    const networkName = network.name === "base-sepolia" ? "baseSepolia" : network.name;
    console.log(`npx hardhat verify --network ${networkName} ${implementationAddress}`);

    console.log(`\n⬆️  Upgrade contract with:`);
    console.log(`npx hardhat run scripts/upgrade-master.js --network ${networkName}`);

    console.log("\n✨ Deployment completed successfully!");

  } catch (error) {
    console.error("❌ Deployment failed:", error);
    process.exit(1);
  }
}

// Handle async errors
main()
  .then(() => process.exit(0))
  .catch((error) => {
    console.error("💥 Deployment script failed:", error);
    process.exit(1);
  });