const { ethers } = require("hardhat");
const fs = require("fs");
const path = require("path");

// Deployment addresses file
const DEPLOYMENTS_FILE = path.join(__dirname, "../deployments/deployed-contracts.json");
const ADDRESSES_FILE = path.join(__dirname, "../../backend/contracts/addresses.json");

async function main() {
  console.log("🚀 Starting SETC contract deployment to Base network...\n");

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
    // Deploy SETC Token
    console.log("📄 Deploying SETCToken...");
    const SETCToken = await ethers.getContractFactory("SETCToken");
    const setcToken = await SETCToken.deploy();
    await setcToken.waitForDeployment();
    
    const setcTokenAddress = await setcToken.getAddress();
    console.log(`✅ SETCToken deployed to: ${setcTokenAddress}`);
    
    deploymentData.contracts.SETCToken = {
      address: setcTokenAddress,
      txHash: setcToken.deploymentTransaction().hash,
      blockNumber: (await setcToken.deploymentTransaction().wait()).blockNumber
    };

    // Deploy SETC Settlement
    console.log("\n📄 Deploying SETCSettlement...");
    const SETCSettlement = await ethers.getContractFactory("SETCSettlement");
    const setcSettlement = await SETCSettlement.deploy(setcTokenAddress);
    await setcSettlement.waitForDeployment();
    
    const setcSettlementAddress = await setcSettlement.getAddress();
    console.log(`✅ SETCSettlement deployed to: ${setcSettlementAddress}`);
    
    deploymentData.contracts.SETCSettlement = {
      address: setcSettlementAddress,
      txHash: setcSettlement.deploymentTransaction().hash,
      blockNumber: (await setcSettlement.deploymentTransaction().wait()).blockNumber
    };

    // Deploy SETC Credit
    console.log("\n📄 Deploying SETCCredit...");
    const SETCCredit = await ethers.getContractFactory("SETCCredit");
    const setcCredit = await SETCCredit.deploy(setcTokenAddress);
    await setcCredit.waitForDeployment();
    
    const setcCreditAddress = await setcCredit.getAddress();
    console.log(`✅ SETCCredit deployed to: ${setcCreditAddress}`);
    
    deploymentData.contracts.SETCCredit = {
      address: setcCreditAddress,
      txHash: setcCredit.deploymentTransaction().hash,
      blockNumber: (await setcCredit.deploymentTransaction().wait()).blockNumber
    };

    // Setup contract permissions
    console.log("\n⚙️  Setting up contract permissions...");
    
    // Authorize settlement contract to mint rewards
    console.log("🔐 Authorizing SETCSettlement as minter...");
    await setcToken.addAuthorizedMinter(setcSettlementAddress);
    
    // Authorize settlement contract to burn tokens
    console.log("🔥 Authorizing SETCSettlement as burner...");
    await setcToken.addAuthorizedBurner(setcSettlementAddress);
    
    console.log("✅ Contract permissions configured successfully!");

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
        SETC_TOKEN: setcTokenAddress,
        SETC_SETTLEMENT: setcSettlementAddress,
        SETC_CREDIT: setcCreditAddress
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
    console.log(`SETCToken: ${setcTokenAddress}`);
    console.log(`SETCSettlement: ${setcSettlementAddress}`);
    console.log(`SETCCredit: ${setcCreditAddress}`);

    console.log(`\n🔍 Verify contracts with:`);
    console.log(`npx hardhat verify --network ${network.name === "base-sepolia" ? "baseSepolia" : network.name} ${setcTokenAddress}`);
    console.log(`npx hardhat verify --network ${network.name === "base-sepolia" ? "baseSepolia" : network.name} ${setcSettlementAddress} ${setcTokenAddress}`);
    console.log(`npx hardhat verify --network ${network.name === "base-sepolia" ? "baseSepolia" : network.name} ${setcCreditAddress} ${setcTokenAddress}`);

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