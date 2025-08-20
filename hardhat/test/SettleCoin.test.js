import { expect } from "chai";
import { ethers, upgrades } from "hardhat";
import { loadFixture } from "@nomicfoundation/hardhat-network-helpers";

describe("SettleCoin", function () {
    async function deploySettleCoinFixture() {
        const [owner, user1, user2, user3] = await ethers.getSigners();
        
        const SettleCoin = await ethers.getContractFactory("SettleCoin");
        const settleCoin = await upgrades.deployProxy(
            SettleCoin,
            [owner.address],
            { kind: 'uups', initializer: 'initialize' }
        );
        
        await settleCoin.deployed();
        
        return { settleCoin, owner, user1, user2, user3 };
    }

    describe("Deployment", function () {
        it("Should deploy with correct initial values", async function () {
            const { settleCoin, owner } = await loadFixture(deploySettleCoinFixture);
            
            expect(await settleCoin.name()).to.equal("SettleCoin");
            expect(await settleCoin.symbol()).to.equal("SETL");
            expect(await settleCoin.owner()).to.equal(owner.address);
            expect(await settleCoin.getVersion()).to.equal("1.0.0");
            expect(await settleCoin.nextSettlementId()).to.equal(1);
        });

        it("Should have correct trust levels initialized", async function () {
            const { settleCoin } = await loadFixture(deploySettleCoinFixture);
            
            const bronze = await settleCoin.getTrustLevelDetails(0);
            expect(bronze[0]).to.equal("Bronze");
            expect(bronze[1]).to.equal(0); // minStakedTokens
            expect(bronze[2]).to.equal(500 * 100); // maxGroupExpense
            
            const gold = await settleCoin.getTrustLevelDetails(2);
            expect(gold[0]).to.equal("Gold");
            expect(gold[1]).to.equal(ethers.utils.parseEther("1000")); // minStakedTokens
        });

        it("Should mint initial supply to owner", async function () {
            const { settleCoin, owner } = await loadFixture(deploySettleCoinFixture);
            
            const initialSupply = ethers.utils.parseEther("10000000"); // 10M tokens
            expect(await settleCoin.balanceOf(owner.address)).to.equal(initialSupply);
        });
    });

    describe("Settlement Creation", function () {
        it("Should create a settlement successfully", async function () {
            const { settleCoin, owner, user1 } = await loadFixture(deploySettleCoinFixture);
            
            const amountINR = 10000; // ₹100.00
            await expect(settleCoin.createSettlement(user1.address, amountINR))
                .to.emit(settleCoin, "SettlementCreated")
                .withArgs(1, owner.address, user1.address, amountINR);
            
            const settlement = await settleCoin.getSettlement(1);
            expect(settlement.id).to.equal(1);
            expect(settlement.payer).to.equal(owner.address);
            expect(settlement.payee).to.equal(user1.address);
            expect(settlement.amountINR).to.equal(amountINR);
            expect(settlement.completed).to.equal(false);
        });

        it("Should fail with invalid parameters", async function () {
            const { settleCoin } = await loadFixture(deploySettleCoinFixture);
            
            await expect(settleCoin.createSettlement(ethers.constants.AddressZero, 1000))
                .to.be.revertedWithCustomError(settleCoin, "InvalidAmount");
            
            await expect(settleCoin.createSettlement(settleCoin.address, 0))
                .to.be.revertedWithCustomError(settleCoin, "InvalidAmount");
        });

        it("Should increment settlement ID correctly", async function () {
            const { settleCoin, owner, user1, user2 } = await loadFixture(deploySettleCoinFixture);
            
            await settleCoin.createSettlement(user1.address, 1000);
            await settleCoin.createSettlement(user2.address, 2000);
            
            expect(await settleCoin.nextSettlementId()).to.equal(3);
            expect(await settleCoin.totalSettlements()).to.equal(2);
        });
    });

    describe("Settlement Completion", function () {
        it("Should complete settlement and mint tokens", async function () {
            const { settleCoin, owner, user1 } = await loadFixture(deploySettleCoinFixture);
            
            const amountINR = 10000; // ₹100.00
            await settleCoin.createSettlement(user1.address, amountINR);
            
            const initialBalance = await settleCoin.balanceOf(user1.address);
            
            await expect(settleCoin.connect(user1).completeSettlement(1))
                .to.emit(settleCoin, "SettlementCompleted")
                .withArgs(1, user1.address, ethers.utils.parseEther("10"), await ethers.provider.getBlock("latest").then(b => b.timestamp + 1));
            
            const settlement = await settleCoin.getSettlement(1);
            expect(settlement.completed).to.equal(true);
            expect(settlement.tokensEarned).to.equal(ethers.utils.parseEther("10"));
            
            const finalBalance = await settleCoin.balanceOf(user1.address);
            expect(finalBalance.sub(initialBalance)).to.equal(ethers.utils.parseEther("10"));
        });

        it("Should calculate early settlement bonus", async function () {
            const { settleCoin, owner, user1 } = await loadFixture(deploySettleCoinFixture);
            
            const amountINR = 10000; // ₹100.00
            await settleCoin.createSettlement(user1.address, amountINR);
            
            // Complete settlement immediately (should get early bonus)
            await settleCoin.connect(user1).completeSettlement(1);
            
            const settlement = await settleCoin.getSettlement(1);
            // Base tokens (10) + early bonus (5) = 15 tokens
            expect(settlement.tokensEarned).to.equal(ethers.utils.parseEther("15"));
        });

        it("Should update user statistics", async function () {
            const { settleCoin, owner, user1 } = await loadFixture(deploySettleCoinFixture);
            
            await settleCoin.createSettlement(user1.address, 10000);
            await settleCoin.connect(user1).completeSettlement(1);
            
            const userStats = await settleCoin.getUserStats(user1.address);
            expect(userStats.totalSettlements).to.equal(1);
            expect(userStats.totalAmountSettled).to.equal(10000);
            expect(userStats.currentStreak).to.equal(1);
            expect(userStats.trustScore).to.be.gt(0);
        });

        it("Should fail if not called by payee", async function () {
            const { settleCoin, owner, user1, user2 } = await loadFixture(deploySettleCoinFixture);
            
            await settleCoin.createSettlement(user1.address, 10000);
            
            await expect(settleCoin.connect(user2).completeSettlement(1))
                .to.be.revertedWithCustomError(settleCoin, "UnauthorizedPayee");
        });

        it("Should fail if already completed", async function () {
            const { settleCoin, owner, user1 } = await loadFixture(deploySettleCoinFixture);
            
            await settleCoin.createSettlement(user1.address, 10000);
            await settleCoin.connect(user1).completeSettlement(1);
            
            await expect(settleCoin.connect(user1).completeSettlement(1))
                .to.be.revertedWithCustomError(settleCoin, "SettlementAlreadyCompleted");
        });
    });

    describe("Token Staking", function () {
        it("Should allow staking tokens", async function () {
            const { settleCoin, owner, user1 } = await loadFixture(deploySettleCoinFixture);
            
            // Transfer some tokens to user1
            await settleCoin.transfer(user1.address, ethers.utils.parseEther("1000"));
            
            const stakeAmount = ethers.utils.parseEther("500");
            await expect(settleCoin.connect(user1).stakeTokens(stakeAmount))
                .to.emit(settleCoin, "TokensStaked")
                .withArgs(user1.address, stakeAmount);
            
            const userStats = await settleCoin.getUserStats(user1.address);
            expect(userStats.stakedTokens).to.equal(stakeAmount);
            
            // Check that tokens are transferred to contract
            expect(await settleCoin.balanceOf(settleCoin.address)).to.equal(stakeAmount);
        });

        it("Should update trust level when staking", async function () {
            const { settleCoin, owner, user1 } = await loadFixture(deploySettleCoinFixture);
            
            // Transfer tokens to user1
            await settleCoin.transfer(user1.address, ethers.utils.parseEther("2000"));
            
            // Initially Bronze (level 0)
            expect(await settleCoin.getUserTrustLevel(user1.address)).to.equal(0);
            
            // Stake 100 tokens -> Silver (level 1)
            await settleCoin.connect(user1).stakeTokens(ethers.utils.parseEther("100"));
            expect(await settleCoin.getUserTrustLevel(user1.address)).to.equal(1);
            
            // Stake 900 more tokens (1000 total) -> Gold (level 2)
            await settleCoin.connect(user1).stakeTokens(ethers.utils.parseEther("900"));
            expect(await settleCoin.getUserTrustLevel(user1.address)).to.equal(2);
        });

        it("Should allow unstaking tokens", async function () {
            const { settleCoin, owner, user1 } = await loadFixture(deploySettleCoinFixture);
            
            await settleCoin.transfer(user1.address, ethers.utils.parseEther("1000"));
            await settleCoin.connect(user1).stakeTokens(ethers.utils.parseEther("500"));
            
            const unstakeAmount = ethers.utils.parseEther("200");
            await expect(settleCoin.connect(user1).unstakeTokens(unstakeAmount))
                .to.emit(settleCoin, "TokensUnstaked")
                .withArgs(user1.address, unstakeAmount);
            
            const userStats = await settleCoin.getUserStats(user1.address);
            expect(userStats.stakedTokens).to.equal(ethers.utils.parseEther("300"));
        });

        it("Should fail with insufficient balance for staking", async function () {
            const { settleCoin, user1 } = await loadFixture(deploySettleCoinFixture);
            
            await expect(settleCoin.connect(user1).stakeTokens(ethers.utils.parseEther("100")))
                .to.be.revertedWithCustomError(settleCoin, "InsufficientStakedTokens");
        });
    });

    describe("Trust Level System", function () {
        it("Should check group eligibility correctly", async function () {
            const { settleCoin, owner, user1 } = await loadFixture(deploySettleCoinFixture);
            
            // Bronze level: max ₹500
            expect(await settleCoin.canJoinExpensiveGroup(user1.address, 500 * 100)).to.equal(true);
            expect(await settleCoin.canJoinExpensiveGroup(user1.address, 600 * 100)).to.equal(false);
            
            // Upgrade to Silver: max ₹2000
            await settleCoin.transfer(user1.address, ethers.utils.parseEther("1000"));
            await settleCoin.connect(user1).stakeTokens(ethers.utils.parseEther("100"));
            
            expect(await settleCoin.canJoinExpensiveGroup(user1.address, 2000 * 100)).to.equal(true);
            expect(await settleCoin.canJoinExpensiveGroup(user1.address, 2001 * 100)).to.equal(false);
        });

        it("Should return correct trust level details", async function () {
            const { settleCoin } = await loadFixture(deploySettleCoinFixture);
            
            const silverDetails = await settleCoin.getTrustLevelDetails(1);
            expect(silverDetails[0]).to.equal("Silver");
            expect(silverDetails[1]).to.equal(ethers.utils.parseEther("100"));
            expect(silverDetails[2]).to.equal(2000 * 100);
            expect(silverDetails[3]).to.equal(2); // voting power
            expect(silverDetails[4]).to.equal(false); // canCreateGroups
        });
    });

    describe("Token Reward Estimation", function () {
        it("Should estimate token rewards correctly", async function () {
            const { settleCoin, user1 } = await loadFixture(deploySettleCoinFixture);
            
            const amountINR = 10000; // ₹100.00
            const estimatedReward = await settleCoin.estimateTokenReward(amountINR, user1.address);
            
            // Base reward for ₹100 = 10 tokens + early settlement bonus = 15 tokens
            expect(estimatedReward).to.equal(ethers.utils.parseEther("15"));
        });

        it("Should include trust level bonus in estimation", async function () {
            const { settleCoin, owner, user1 } = await loadFixture(deploySettleCoinFixture);
            
            // Upgrade user to Gold level
            await settleCoin.transfer(user1.address, ethers.utils.parseEther("2000"));
            await settleCoin.connect(user1).stakeTokens(ethers.utils.parseEther("1000"));
            
            const amountINR = 10000; // ₹100.00
            const estimatedReward = await settleCoin.estimateTokenReward(amountINR, user1.address);
            
            // Base (10) + early bonus (5) + gold level bonus (1) = 16 tokens
            expect(estimatedReward).to.equal(ethers.utils.parseEther("16"));
        });
    });

    describe("Admin Functions", function () {
        it("Should allow owner to pause and unpause", async function () {
            const { settleCoin, owner, user1 } = await loadFixture(deploySettleCoinFixture);
            
            await settleCoin.pause();
            
            await expect(settleCoin.createSettlement(user1.address, 1000))
                .to.be.revertedWith("Pausable: paused");
            
            await settleCoin.unpause();
            
            await expect(settleCoin.createSettlement(user1.address, 1000))
                .to.emit(settleCoin, "SettlementCreated");
        });

        it("Should allow emergency mint", async function () {
            const { settleCoin, owner, user1 } = await loadFixture(deploySettleCoinFixture);
            
            const mintAmount = ethers.utils.parseEther("1000");
            await settleCoin.emergencyMint(user1.address, mintAmount);
            
            expect(await settleCoin.balanceOf(user1.address)).to.equal(mintAmount);
        });

        it("Should not allow emergency mint beyond max supply", async function () {
            const { settleCoin, owner, user1 } = await loadFixture(deploySettleCoinFixture);
            
            const maxSupply = await settleCoin.MAX_SUPPLY();
            const currentSupply = await settleCoin.totalSupply();
            const excessAmount = maxSupply.sub(currentSupply).add(1);
            
            await expect(settleCoin.emergencyMint(user1.address, excessAmount))
                .to.be.revertedWithCustomError(settleCoin, "MaxSupplyExceeded");
        });

        it("Should only allow owner to call admin functions", async function () {
            const { settleCoin, user1 } = await loadFixture(deploySettleCoinFixture);
            
            await expect(settleCoin.connect(user1).pause())
                .to.be.revertedWith("Ownable: caller is not the owner");
            
            await expect(settleCoin.connect(user1).emergencyMint(user1.address, 1000))
                .to.be.revertedWith("Ownable: caller is not the owner");
        });
    });

    describe("UUPS Upgradeability", function () {
        it("Should be upgradeable by owner", async function () {
            const { settleCoin, owner } = await loadFixture(deploySettleCoinFixture);
            
            const SettleCoinV2 = await ethers.getContractFactory("SettleCoin");
            
            await expect(upgrades.upgradeProxy(settleCoin.address, SettleCoinV2))
                .to.not.be.reverted;
        });

        it("Should maintain state after upgrade", async function () {
            const { settleCoin, owner, user1 } = await loadFixture(deploySettleCoinFixture);
            
            // Create some state
            await settleCoin.createSettlement(user1.address, 10000);
            const originalSettlement = await settleCoin.getSettlement(1);
            
            // Upgrade contract
            const SettleCoinV2 = await ethers.getContractFactory("SettleCoin");
            const upgraded = await upgrades.upgradeProxy(settleCoin.address, SettleCoinV2);
            
            // Check state is preserved
            const preservedSettlement = await upgraded.getSettlement(1);
            expect(preservedSettlement.id).to.equal(originalSettlement.id);
            expect(preservedSettlement.payer).to.equal(originalSettlement.payer);
            expect(preservedSettlement.payee).to.equal(originalSettlement.payee);
        });
    });
});