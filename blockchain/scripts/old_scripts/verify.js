const hre = require("hardhat");
const fs = require("fs");
const path = require("path");

const DEPLOYMENTS_FILE = path.join(__dirname, "../deployments/deployed-contracts.json");

async function main() {
  console.log("🔍 Starting contract verification...\n");

  // Check if deployment file exists
  if (!fs.existsSync(DEPLOYMENTS_FILE)) {
    console.error("❌ No deployment file found. Please deploy contracts first.");
    process.exit(1);
  }

  // Load deployment data
  const deploymentData = JSON.parse(fs.readFileSync(DEPLOYMENTS_FILE, 'utf8'));
  const contracts = deploymentData.contracts;

  console.log(`📋 Verifying contracts on ${deploymentData.network} (Chain ID: ${deploymentData.chainId})\n`);

  try {
    // Verify SETC Token
    console.log("🔎 Verifying SETCToken...");
    await hre.run("verify:verify", {
      address: contracts.SETCToken.address,
      constructorArguments: []
    });
    console.log("✅ SETCToken verified successfully!");

    // Verify SETC Settlement
    console.log("\n🔎 Verifying SETCSettlement...");
    await hre.run("verify:verify", {
      address: contracts.SETCSettlement.address,
      constructorArguments: [contracts.SETCToken.address]
    });
    console.log("✅ SETCSettlement verified successfully!");

    // Verify SETC Credit
    console.log("\n🔎 Verifying SETCCredit...");
    await hre.run("verify:verify", {
      address: contracts.SETCCredit.address,
      constructorArguments: [contracts.SETCToken.address]
    });
    console.log("✅ SETCCredit verified successfully!");

    console.log("\n🎉 All contracts verified successfully!");
    console.log("\n🌐 View on BaseScan:");
    
    const baseScanUrl = deploymentData.chainId === 8453 ? "https://basescan.org" : "https://sepolia.basescan.org";
    console.log(`SETCToken: ${baseScanUrl}/address/${contracts.SETCToken.address}`);
    console.log(`SETCSettlement: ${baseScanUrl}/address/${contracts.SETCSettlement.address}`);
    console.log(`SETCCredit: ${baseScanUrl}/address/${contracts.SETCCredit.address}`);

  } catch (error) {
    console.error("❌ Verification failed:", error);
    
    if (error.message.includes("Already Verified")) {
      console.log("ℹ️  Some contracts may already be verified");
    } else {
      process.exit(1);
    }
  }
}

main()
  .then(() => process.exit(0))
  .catch((error) => {
    console.error("💥 Verification script failed:", error);
    process.exit(1);
  });