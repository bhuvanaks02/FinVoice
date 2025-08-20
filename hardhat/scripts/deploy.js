import pkg from "hardhat";
const { ethers, upgrades } = pkg;
import fs from "fs";
import path from "path";
import { fileURLToPath } from "url";

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

async function main() {
  console.log("🚀 Starting FinVoice Contract Deployment...");
  console.log("====================================================");

  // Get deployment network
  const network = await ethers.provider.getNetwork();
  console.log(`📡 Deploying to network: ${network.name} (chainId: ${network.chainId})`);

  // Get deployer account
  const [deployer] = await ethers.getSigners();
  console.log(`👤 Deploying with account: ${deployer.address}`);
  
  const balance = await ethers.provider.getBalance(deployer.address);
  console.log(`💰 Account balance: ${ethers.formatEther(balance)} ETH`);

  // Deployment results storage
  const deploymentResults = {
    network: network.name,
    chainId: network.chainId,
    deployer: deployer.address,
    timestamp: new Date().toISOString(),
    contracts: {}
  };

    try {
        // Deploy SettleCoin (UUPS Proxy)
        console.log("\n📝 Deploying SettleCoin contract...");
        const SettleCoin = await ethers.getContractFactory("SettleCoin");
        
        const settleCoinProxy = await upgrades.deployProxy(
            SettleCoin,
            [deployer.address], // initialOwner
            {
                kind: 'uups',
                initializer: 'initialize'
            }
        );
        
        await settleCoinProxy.waitForDeployment();
        console.log("✅ SettleCoin deployed to:", await settleCoinProxy.getAddress());
        
        // Deploy ExpenseManager (UUPS Proxy)
        console.log("\n📝 Deploying ExpenseManager contract...");
        const ExpenseManager = await ethers.getContractFactory("ExpenseManager");
        
        const expenseManagerProxy = await upgrades.deployProxy(
            ExpenseManager,
            [deployer.address, await settleCoinProxy.getAddress()], // initialOwner, settleCoinAddress
            {
                kind: 'uups',
                initializer: 'initialize'
            }
        );
        
        await expenseManagerProxy.waitForDeployment();
        console.log("✅ ExpenseManager deployed to:", await expenseManagerProxy.getAddress());

        // Get implementation addresses
        const settleCoinImplAddress = await upgrades.erc1967.getImplementationAddress(await settleCoinProxy.getAddress());
        const expenseManagerImplAddress = await upgrades.erc1967.getImplementationAddress(await expenseManagerProxy.getAddress());
        
        console.log("\n📋 Deployment Summary:");
        console.log("=====================");
        console.log("SettleCoin Proxy:", await settleCoinProxy.getAddress());
        console.log("SettleCoin Implementation:", settleCoinImplAddress);
        console.log("ExpenseManager Proxy:", await expenseManagerProxy.getAddress());
        console.log("ExpenseManager Implementation:", expenseManagerImplAddress);
        console.log("Deployer:", deployer.address);
        console.log("Network:", network.name, "Chain ID:", network.chainId);

        // Verify initial setup
        console.log("\n🔍 Verifying initial setup...");
        
        const settleCoinName = await settleCoinProxy.name();
        const settleCoinSymbol = await settleCoinProxy.symbol();
        const settleCoinVersion = await settleCoinProxy.getVersion();
        const settleCoinOwner = await settleCoinProxy.owner();
        
        console.log("SettleCoin Name:", settleCoinName);
        console.log("SettleCoin Symbol:", settleCoinSymbol);
        console.log("SettleCoin Version:", settleCoinVersion);
        console.log("SettleCoin Owner:", settleCoinOwner);
        
        const expenseManagerVersion = await expenseManagerProxy.getVersion();
        const expenseManagerOwner = await expenseManagerProxy.owner();
        const expenseManagerSettleCoin = await expenseManagerProxy.settleCoin();
        
        console.log("ExpenseManager Version:", expenseManagerVersion);
        console.log("ExpenseManager Owner:", expenseManagerOwner);
        console.log("ExpenseManager SettleCoin:", expenseManagerSettleCoin);

        // Test basic functionality
        console.log("\n🧪 Testing basic functionality...");
        
        // Check initial trust levels
        const bronzeLevel = await settleCoinProxy.getTrustLevelDetails(0);
        const silverLevel = await settleCoinProxy.getTrustLevelDetails(1);
        const goldLevel = await settleCoinProxy.getTrustLevelDetails(2);
        
        console.log("Bronze Level:", bronzeLevel[0], "Min Stake:", bronzeLevel[1].toString());
        console.log("Silver Level:", silverLevel[0], "Min Stake:", silverLevel[1].toString());
        console.log("Gold Level:", goldLevel[0], "Min Stake:", goldLevel[1].toString());

        // Create deployment info for backend
        const deploymentInfo = {
            network: {
                name: network.name,
                chainId: network.chainId.toString()
            },
            contracts: {
                SettleCoin: {
                    proxy: await settleCoinProxy.getAddress(),
                    implementation: settleCoinImplAddress
                },
                ExpenseManager: {
                    proxy: await expenseManagerProxy.getAddress(),
                    implementation: expenseManagerImplAddress
                }
            },
            deployer: deployer.address,
            deployedAt: new Date().toISOString(),
            txHashes: {
                settleCoin: settleCoinProxy.deploymentTransaction()?.hash,
                expenseManager: expenseManagerProxy.deploymentTransaction()?.hash
            }
        };

        // Save deployment info
        const deploymentsDir = path.join(__dirname, "../deployments");
        if (!fs.existsSync(deploymentsDir)) {
            fs.mkdirSync(deploymentsDir, { recursive: true });
        }
        
        const deploymentFile = path.join(deploymentsDir, `${network.name}_${network.chainId}.json`);
        fs.writeFileSync(deploymentFile, JSON.stringify(deploymentInfo, null, 2));
        console.log("\n💾 Deployment info saved to:", deploymentFile);

        // Update .env file
        const envPath = path.join(__dirname, "../../.env");
        let envContent = "";
        
        if (fs.existsSync(envPath)) {
            envContent = fs.readFileSync(envPath, "utf8");
        }
        
        // Update or add contract addresses
        const updateEnvVar = (key, value) => {
            const regex = new RegExp(`^${key}=.*$`, "m");
            if (envContent.match(regex)) {
                envContent = envContent.replace(regex, `${key}=${value}`);
            } else {
                envContent += `\n${key}=${value}`;
            }
        };
        
        updateEnvVar("SETTL_CONTRACT_ADDRESS", await settleCoinProxy.getAddress());
        updateEnvVar("EXPENSE_MANAGER_ADDRESS", await expenseManagerProxy.getAddress());
        updateEnvVar("CHAIN_ID", network.chainId.toString());
        
        fs.writeFileSync(envPath, envContent);
        console.log("✅ Updated .env file with contract addresses");

        // Create frontend config
        const frontendConfig = {
            contracts: {
                SettleCoin: {
                    address: await settleCoinProxy.getAddress(),
                    abi: [] // ABI would be added here in a real deployment
                },
                ExpenseManager: {
                    address: await expenseManagerProxy.getAddress(),
                    abi: [] // ABI would be added here in a real deployment
                }
            },
            network: {
                chainId: network.chainId.toString(),
                name: network.name,
                rpcUrl: network.chainId === 8453n ? "https://mainnet.base.org" : 
                       network.chainId === 84531n ? "https://goerli.base.org" : 
                       "http://localhost:8545"
            }
        };
        
        const frontendConfigPath = path.join(__dirname, "../../frontend/src/contracts.json");
        fs.writeFileSync(frontendConfigPath, JSON.stringify(frontendConfig, null, 2));
        console.log("✅ Created frontend config file");

        console.log("\n🎉 Deployment completed successfully!");
        console.log("\nNext steps:");
        console.log("1. Update your .env file with the contract addresses (already done)");
        console.log("2. Verify contracts on Basescan (if on mainnet/testnet)");
        console.log("3. Test the contracts with the frontend");
        console.log("4. Fund the contracts with initial tokens if needed");
        
        if (network.chainId === 8453 || network.chainId === 84531) {
            console.log("\n🔍 To verify contracts on Basescan:");
            console.log(`npx hardhat verify --network ${network.name} ${settleCoinImplAddress}`);
            console.log(`npx hardhat verify --network ${network.name} ${expenseManagerImplAddress}`);
        }

    } catch (error) {
        console.error("❌ Deployment failed:", error);
        process.exit(1);
    }
}

// Handle errors
main()
    .then(() => process.exit(0))
    .catch((error) => {
        console.error("❌ Deployment script failed:", error);
        process.exit(1);
    });