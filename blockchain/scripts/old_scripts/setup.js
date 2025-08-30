const { ethers } = require("hardhat");
const fs = require("fs");
const path = require("path");

const DEPLOYMENTS_FILE = path.join(__dirname, "../deployments/deployed-contracts.json");

async function main() {
  console.log("⚙️  Setting up SETC contracts post-deployment...\n");

  // Check if deployment file exists
  if (!fs.existsSync(DEPLOYMENTS_FILE)) {
    console.error("❌ No deployment file found. Please deploy contracts first.");
    process.exit(1);
  }

  // Load deployment data
  const deploymentData = JSON.parse(fs.readFileSync(DEPLOYMENTS_FILE, 'utf8'));
  const contracts = deploymentData.contracts;

  // Get contract instances
  const setcToken = await ethers.getContractAt("SETCToken", contracts.SETCToken.address);
  const setcSettlement = await ethers.getContractAt("SETCSettlement", contracts.SETCSettlement.address);
  const setcCredit = await ethers.getContractAt("SETCCredit", contracts.SETCCredit.address);

  console.log(`📋 Setting up contracts on ${deploymentData.network}\n`);

  try {
    // Check current setup
    console.log("🔍 Checking current contract setup...");
    const isSettlementMinter = await setcToken.authorizedMinters(contracts.SETCSettlement.address);
    const isSettlementBurner = await setcToken.authorizedBurners(contracts.SETCSettlement.address);
    
    console.log(`Settlement contract minter status: ${isSettlementMinter}`);
    console.log(`Settlement contract burner status: ${isSettlementBurner}\n`);

    // Setup additional configurations if needed
    if (!isSettlementMinter) {
      console.log("🔐 Adding settlement contract as authorized minter...");
      await setcToken.addAuthorizedMinter(contracts.SETCSettlement.address);
      console.log("✅ Settlement contract authorized as minter");
    }

    if (!isSettlementBurner) {
      console.log("🔥 Adding settlement contract as authorized burner...");
      await setcToken.addAuthorizedBurner(contracts.SETCSettlement.address);
      console.log("✅ Settlement contract authorized as burner");
    }

    // Display token info
    console.log("\n📊 Token Information:");
    const name = await setcToken.name();
    const symbol = await setcToken.symbol();
    const decimals = await setcToken.decimals();
    const totalSupply = await setcToken.totalSupply();
    const owner = await setcToken.owner();

    console.log(`Name: ${name}`);
    console.log(`Symbol: ${symbol}`);
    console.log(`Decimals: ${decimals}`);
    console.log(`Total Supply: ${ethers.formatEther(totalSupply)} SETC`);
    console.log(`Owner: ${owner}`);

    // Display settlement contract info
    console.log("\n🤝 Settlement Contract Information:");
    const nextExpenseId = await setcSettlement.nextExpenseId();
    const totalStaked = await setcSettlement.totalStaked();
    const baseRewardAmount = await setcSettlement.baseRewardAmount();

    console.log(`Next Expense ID: ${nextExpenseId}`);
    console.log(`Total Staked: ${ethers.formatEther(totalStaked)} SETC`);
    console.log(`Base Reward Amount: ${ethers.formatEther(baseRewardAmount)} SETC`);

    // Display credit contract info
    console.log("\n💳 Credit Contract Information:");
    const nextLoanId = await setcCredit.nextLoanId();
    const totalLoansIssued = await setcCredit.totalLoansIssued();
    const totalActivePrincipal = await setcCredit.totalActivePrincipal();

    console.log(`Next Loan ID: ${nextLoanId}`);
    console.log(`Total Loans Issued: ${totalLoansIssued}`);
    console.log(`Total Active Principal: ${ethers.formatEther(totalActivePrincipal)} USD`);

    // Optional: Setup demo data (uncomment if needed)
    // console.log("\n🎯 Setting up demo data...");
    // await setupDemoData(setcToken, setcSettlement, setcCredit);

    console.log("\n✨ Contract setup completed successfully!");

  } catch (error) {
    console.error("❌ Setup failed:", error);
    process.exit(1);
  }
}

async function setupDemoData(setcToken, setcSettlement, setcCredit) {
  const [owner] = await ethers.getSigners();
  
  // Distribute some tokens for testing (only on testnets)
  const network = await ethers.provider.getNetwork();
  if (network.chainId === 84532n) { // Base Sepolia only
    console.log("🎁 Distributing demo SETC tokens...");
    
    // Create some demo addresses
    const demoAddresses = [
      "0x742d35Cc6634C0532925a3b8D8003C4c0F1f0c5F", // Replace with actual test addresses
      "0x8ba1f109551bD432803012645Hac136c4a10BB1f"   // Replace with actual test addresses
    ];

    for (const addr of demoAddresses) {
      try {
        const balance = await setcToken.balanceOf(addr);
        if (balance === 0n) {
          await setcToken.transfer(addr, ethers.parseEther("1000")); // 1000 SETC
          console.log(`💰 Sent 1000 SETC to ${addr}`);
        }
      } catch (error) {
        console.log(`⚠️  Skipped ${addr}: ${error.message}`);
      }
    }
  }
}

main()
  .then(() => process.exit(0))
  .catch((error) => {
    console.error("💥 Setup script failed:", error);
    process.exit(1);
  });