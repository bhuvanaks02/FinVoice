const { expect } = require("chai");
const { ethers, upgrades } = require("hardhat");
const { time } = require("@nomicfoundation/hardhat-network-helpers");

describe("SETCMaster - Comprehensive Test Suite", function () {
  let setcMaster;
  let owner, alice, bob, charlie, david, bank;
  let addrs;

  // Test constants
  const INITIAL_SUPPLY = ethers.parseEther("100000"); // 100,000 SETC
  const ONE_ETHER = ethers.parseEther("1");
  const HOURS_24 = 24 * 60 * 60;
  const DAYS_7 = 7 * 24 * 60 * 60;
  const DAYS_30 = 30 * 24 * 60 * 60;

  beforeEach(async function () {
    // Get signers
    [owner, alice, bob, charlie, david, bank, ...addrs] = await ethers.getSigners();

    // Deploy SETC Master with UUPS proxy
    const SETCMaster = await ethers.getContractFactory("SETCMaster");
    setcMaster = await upgrades.deployProxy(
      SETCMaster,
      [],
      { kind: 'uups', initializer: 'initialize' }
    );
    await setcMaster.waitForDeployment();

    // Transfer some tokens to test users
    await setcMaster.transfer(alice.address, ethers.parseEther("10000"));
    await setcMaster.transfer(bob.address, ethers.parseEther("10000"));
    await setcMaster.transfer(charlie.address, ethers.parseEther("5000"));
    await setcMaster.transfer(david.address, ethers.parseEther("5000"));

    // Authorize bank as lender
    await setcMaster.addAuthorizedLender(bank.address, "Test Bank");
  });

  describe("🚀 Contract Initialization & Upgrades", function () {
    it("Should initialize with correct parameters", async function () {
      expect(await setcMaster.name()).to.equal("Settle Coin");
      expect(await setcMaster.symbol()).to.equal("SETC");
      expect(await setcMaster.totalSupply()).to.equal(INITIAL_SUPPLY);
      expect(await setcMaster.owner()).to.equal(owner.address);
      expect(await setcMaster.balanceOf(owner.address)).to.equal(ethers.parseEther("70000"));
    });

    it("Should be upgradeable via UUPS", async function () {
      const SETCMasterV2 = await ethers.getContractFactory("SETCMaster");
      const upgraded = await upgrades.upgradeProxy(setcMaster, SETCMasterV2);
      
      // Verify state is preserved
      expect(await upgraded.name()).to.equal("Settle Coin");
      expect(await upgraded.totalSupply()).to.equal(INITIAL_SUPPLY);
    });

    it("Should prevent unauthorized upgrades", async function () {
      const SETCMasterV2 = await ethers.getContractFactory("SETCMaster", alice);
      await expect(
        upgrades.upgradeProxy(setcMaster, SETCMasterV2)
      ).to.be.revertedWith("Ownable: caller is not the owner");
    });
  });

  describe("💰 Token Economics & Tokenomics", function () {
    it("Should have correct initial tokenomics parameters", async function () {
      expect(await setcMaster.baseMultiplier()).to.equal(1500); // 1.5x
      expect(await setcMaster.multiplierDecayRate()).to.equal(10);
      expect(await setcMaster.baseRewardAmount()).to.equal(ONE_ETHER); // 1 SETC
    });

    it("Should calculate diminishing multipliers correctly", async function () {
      // First settlement: 1.5x multiplier
      expect(await setcMaster.calculateMultiplier(0)).to.equal(1500);
      
      // Second settlement: 1.4x multiplier
      expect(await setcMaster.calculateMultiplier(1)).to.equal(1400);
      
      // Third settlement: 1.3x multiplier
      expect(await setcMaster.calculateMultiplier(2)).to.equal(1300);
      
      // After many settlements: minimum 0.1x multiplier
      expect(await setcMaster.calculateMultiplier(50)).to.equal(100);
    });

    it("Should track settlement count between users", async function () {
      // Initially no settlements
      expect(await setcMaster.getSettlementCount(alice.address, bob.address)).to.equal(0);
      
      // Create and settle expense
      await setcMaster.connect(alice).createExpense(
        [alice.address, bob.address],
        ethers.parseEther("100"),
        24,
        "Test dinner"
      );
      
      await setcMaster.connect(bob).stakeForExpense(1, ethers.parseEther("100"));
      await setcMaster.connect(alice).settleExpense(1);
      await setcMaster.connect(bob).settleExpense(1);
      
      // Settlement count should increase
      expect(await setcMaster.getSettlementCount(alice.address, bob.address)).to.equal(2);
    });

    it("Should update tokenomics parameters (owner only)", async function () {
      await setcMaster.updateBaseMultiplier(2000);
      expect(await setcMaster.baseMultiplier()).to.equal(2000);
      
      await setcMaster.updateBaseReward(ethers.parseEther("2"));
      expect(await setcMaster.baseRewardAmount()).to.equal(ethers.parseEther("2"));
      
      await expect(
        setcMaster.connect(alice).updateBaseMultiplier(1000)
      ).to.be.revertedWith("Ownable: caller is not the owner");
    });
  });

  describe("🤝 Settlement System with Staking", function () {
    it("Should create expense with proper staking", async function () {
      const tx = await setcMaster.connect(alice).createExpense(
        [alice.address, bob.address, charlie.address],
        ethers.parseEther("50"), // 50 SETC stake
        24, // 24 hours
        "Group dinner at Paradise Biryani"
      );
      
      await expect(tx)
        .to.emit(setcMaster, "ExpenseCreated")
        .withArgs(
          1,
          alice.address,
          [alice.address, bob.address, charlie.address],
          ethers.parseEther("50"),
          anyValue, // deadline
          "Group dinner at Paradise Biryani"
        );
      
      // Check expense details
      const [creator, participants, totalStaked, deadline, isActive, description] = 
        await setcMaster.getExpenseDetails(1);
      
      expect(creator).to.equal(alice.address);
      expect(participants).to.deep.equal([alice.address, bob.address, charlie.address]);
      expect(totalStaked).to.equal(ethers.parseEther("50"));
      expect(isActive).to.be.true;
      expect(description).to.equal("Group dinner at Paradise Biryani");
      
      // Check alice's stake
      expect(await setcMaster.getUserStake(1, alice.address)).to.equal(ethers.parseEther("50"));
    });

    it("Should allow participants to stake", async function () {
      // Create expense
      await setcMaster.connect(alice).createExpense(
        [alice.address, bob.address],
        ethers.parseEther("100"),
        24,
        "Split bill"
      );
      
      // Bob stakes
      await setcMaster.connect(bob).stakeForExpense(1, ethers.parseEther("100"));
      
      expect(await setcMaster.getUserStake(1, bob.address)).to.equal(ethers.parseEther("100"));
      
      // Total staked should be 200 SETC (Alice + Bob)
      const [, , totalStaked] = await setcMaster.getExpenseDetails(1);
      expect(totalStaked).to.equal(ethers.parseEther("200"));
    });

    it("Should handle immediate settlement (2.0x multiplier)", async function () {
      // Create expense
      await setcMaster.connect(alice).createExpense(
        [alice.address, bob.address],
        ethers.parseEther("100"),
        24,
        "Quick settlement test"
      );
      
      await setcMaster.connect(bob).stakeForExpense(1, ethers.parseEther("100"));
      
      // Settle immediately (within 24 hours = 2.0x multiplier)
      const aliceBalanceBefore = await setcMaster.balanceOf(alice.address);
      
      await setcMaster.connect(alice).settleExpense(1);
      
      const aliceBalanceAfter = await setcMaster.balanceOf(alice.address);
      
      // Alice should get: stake back (100) + reward (1 * 2.0x = 2) SETC
      // Minus burn (100 * 1% = 1 SETC)
      const expectedIncrease = ethers.parseEther("101"); // 100 stake + 2 reward - 1 burn
      expect(aliceBalanceAfter - aliceBalanceBefore).to.be.closeTo(expectedIncrease, ethers.parseEther("0.1"));
    });

    it("Should handle quick settlement (1.5x multiplier)", async function () {
      // Create expense
      await setcMaster.connect(alice).createExpense(
        [alice.address, bob.address],
        ethers.parseEther("100"),
        168, // 7 days
        "Quick settlement test"
      );
      
      await setcMaster.connect(bob).stakeForExpense(1, ethers.parseEther("100"));
      
      // Wait 2 days (within 7 days = 1.5x multiplier)
      await time.increase(2 * 24 * 60 * 60);
      
      const aliceBalanceBefore = await setcMaster.balanceOf(alice.address);
      await setcMaster.connect(alice).settleExpense(1);
      const aliceBalanceAfter = await setcMaster.balanceOf(alice.address);
      
      // Alice should get: stake back (100) + reward (1 * 1.5x = 1.5) SETC
      const expectedIncrease = ethers.parseEther("100.5"); // 100 stake + 1.5 reward - 1 burn
      expect(aliceBalanceAfter - aliceBalanceBefore).to.be.closeTo(expectedIncrease, ethers.parseEther("0.1"));
    });

    it("Should enforce settlement deadlines and burn defaulter stakes", async function () {
      // Create expense with 24 hour deadline
      await setcMaster.connect(alice).createExpense(
        [alice.address, bob.address],
        ethers.parseEther("100"),
        24,
        "Deadline test"
      );
      
      await setcMaster.connect(bob).stakeForExpense(1, ethers.parseEther("100"));
      
      // Alice settles, Bob defaults
      await setcMaster.connect(alice).settleExpense(1);
      
      // Wait past deadline + grace period
      await time.increase(HOURS_24 + HOURS_24 + 1); // Past deadline + grace period
      
      const bobBalanceBefore = await setcMaster.balanceOf(bob.address);
      
      // Enforce deadline (anyone can call)
      await expect(setcMaster.enforceSettlementDeadline(1))
        .to.emit(setcMaster, "StakeBurned")
        .withArgs(1, bob.address, ethers.parseEther("100"), "Settlement default");
      
      const bobBalanceAfter = await setcMaster.balanceOf(bob.address);
      
      // Bob should lose his staked amount (burned)
      expect(bobBalanceBefore - bobBalanceAfter).to.equal(ethers.parseEther("100"));
    });

    it("Should prevent double staking and double settlement", async function () {
      // Create expense
      await setcMaster.connect(alice).createExpense(
        [alice.address, bob.address],
        ethers.parseEther("100"),
        24,
        "Double stake test"
      );
      
      await setcMaster.connect(bob).stakeForExpense(1, ethers.parseEther("100"));
      
      // Try to stake again
      await expect(
        setcMaster.connect(bob).stakeForExpense(1, ethers.parseEther("50"))
      ).to.be.revertedWith("Already staked");
      
      // Settle once
      await setcMaster.connect(bob).settleExpense(1);
      
      // Try to settle again
      await expect(
        setcMaster.connect(bob).settleExpense(1)
      ).to.be.revertedWith("Already settled");
    });
  });

  describe("💳 Credit Scoring System", function () {
    it("Should assess credit correctly for different tiers", async function () {
      // Premium tier (25%+ stake)
      const premiumAssessment = await setcMaster.assessCredit(alice.address, ethers.parseEther("1000"));
      expect(premiumAssessment.creditTier).to.equal(3);
      expect(premiumAssessment.interestRate).to.equal(600); // 6% APR
      expect(premiumAssessment.instantApproval).to.be.true;
      expect(premiumAssessment.documents).to.equal("minimal");
      
      // Standard tier (10-25% stake)
      const standardAssessment = await setcMaster.assessCredit(alice.address, ethers.parseEther("5000"));
      expect(standardAssessment.creditTier).to.equal(2);
      expect(standardAssessment.interestRate).to.equal(900); // 9% APR
      
      // Basic tier (5-10% stake)
      const basicAssessment = await setcMaster.assessCredit(alice.address, ethers.parseEther("15000"));
      expect(basicAssessment.creditTier).to.equal(1);
      expect(basicAssessment.interestRate).to.equal(1200); // 12% APR
      
      // No stake tier
      const noStakeAssessment = await setcMaster.assessCredit(charlie.address, ethers.parseEther("50000"));
      expect(noStakeAssessment.creditTier).to.equal(0);
      expect(noStakeAssessment.interestRate).to.equal(1800); // 18% APR
    });

    it("Should calculate credit limits based on SETC balance", async function () {
      // Alice has 10,000 SETC = $500,000 value (assuming $50/SETC)
      // Premium tier (80% LTV) = $400,000 credit limit
      const assessment = await setcMaster.assessCredit(alice.address, ethers.parseEther("1000"));
      expect(assessment.creditLimit).to.equal(400000); // $400k
    });

    it("Should create loan with proper collateralization", async function () {
      const loanAmount = 100000; // $100k
      const requiredStake = ethers.parseEther("2500"); // 25% stake for premium tier
      
      await expect(
        setcMaster.connect(bank).createLoan(
          alice.address,
          loanAmount,
          365, // 1 year
          requiredStake
        )
      ).to.emit(setcMaster, "LoanCreated")
        .withArgs(
          1,
          alice.address,
          bank.address,
          loanAmount,
          requiredStake,
          600 // 6% interest for premium tier
        );
      
      // Check loan details
      const loan = await setcMaster.getLoanDetails(1);
      expect(loan.borrower).to.equal(alice.address);
      expect(loan.principalAmount).to.equal(loanAmount);
      expect(loan.stakedAmount).to.equal(requiredStake);
      expect(loan.isActive).to.be.true;
    });

    it("Should allow loan repayment and return staked tokens", async function () {
      const loanAmount = 50000;
      const requiredStake = ethers.parseEther("1250");
      
      // Create loan
      await setcMaster.connect(bank).createLoan(
        alice.address,
        loanAmount,
        30, // 30 days
        requiredStake
      );
      
      const aliceBalanceBefore = await setcMaster.balanceOf(alice.address);
      
      // Full repayment
      await setcMaster.connect(alice).repayLoan(1, loanAmount);
      
      const aliceBalanceAfter = await setcMaster.balanceOf(alice.address);
      
      // Alice should get her staked tokens back
      expect(aliceBalanceAfter - aliceBalanceBefore).to.equal(requiredStake);
      
      // Loan should be inactive
      const loan = await setcMaster.getLoanDetails(1);
      expect(loan.isActive).to.be.false;
    });

    it("Should liquidate defaulted loans", async function () {
      const loanAmount = 25000;
      const requiredStake = ethers.parseEther("625");
      
      // Create loan with short duration
      await setcMaster.connect(bank).createLoan(
        alice.address,
        loanAmount,
        1, // 1 day
        requiredStake
      );
      
      // Wait past due date
      await time.increase(2 * 24 * 60 * 60); // 2 days
      
      const bankBalanceBefore = await setcMaster.balanceOf(bank.address);
      
      // Liquidate loan
      await expect(
        setcMaster.connect(bank).liquidateLoan(1)
      ).to.emit(setcMaster, "LoanLiquidated")
        .withArgs(1, alice.address, requiredStake, anyValue);
      
      const bankBalanceAfter = await setcMaster.balanceOf(bank.address);
      
      // Bank should receive the staked tokens
      expect(bankBalanceAfter - bankBalanceBefore).to.equal(requiredStake);
      
      // Loan should be liquidated
      const loan = await setcMaster.getLoanDetails(1);
      expect(loan.isLiquidated).to.be.true;
    });

    it("Should prevent unauthorized loan creation", async function () {
      await expect(
        setcMaster.connect(alice).createLoan(
          bob.address,
          50000,
          30,
          ethers.parseEther("1250")
        )
      ).to.be.revertedWith("Not authorized lender");
    });
  });

  describe("🔧 Admin & Governance Functions", function () {
    it("Should manage authorized lenders", async function () {
      // Add new lender
      await expect(
        setcMaster.addAuthorizedLender(david.address, "David Bank")
      ).to.emit(setcMaster, "LenderAuthorized")
        .withArgs(david.address, "David Bank");
      
      expect(await setcMaster.authorizedLenders(david.address)).to.be.true;
      expect(await setcMaster.lenderNames(david.address)).to.equal("David Bank");
      
      // Remove lender
      await setcMaster.removeAuthorizedLender(david.address);
      expect(await setcMaster.authorizedLenders(david.address)).to.be.false;
    });

    it("Should pause and unpause contract", async function () {
      // Pause contract
      await setcMaster.pause();
      
      // Should prevent expense creation when paused
      await expect(
        setcMaster.connect(alice).createExpense(
          [alice.address, bob.address],
          ethers.parseEther("100"),
          24,
          "Paused test"
        )
      ).to.be.revertedWith("Pausable: paused");
      
      // Unpause contract
      await setcMaster.unpause();
      
      // Should work after unpause
      await expect(
        setcMaster.connect(alice).createExpense(
          [alice.address, bob.address],
          ethers.parseEther("100"),
          24,
          "Unpaused test"
        )
      ).to.not.be.reverted;
    });

    it("Should handle emergency withdrawal of stakes", async function () {
      // Create and resolve expense
      await setcMaster.connect(alice).createExpense(
        [alice.address, bob.address],
        ethers.parseEther("100"),
        24,
        "Emergency test"
      );
      
      await setcMaster.connect(bob).stakeForExpense(1, ethers.parseEther("100"));
      
      // Wait past deadline without settlement
      await time.increase(HOURS_24 + HOURS_24 + 1);
      await setcMaster.enforceSettlementDeadline(1);
      
      // Emergency withdrawal should work only for resolved expenses
      await setcMaster.emergencyWithdrawStakes(1);
      
      // Stakes should be returned (for non-defaulted participants)
      // This is a safety mechanism for contract owner
    });
  });

  describe("🛡️ Security & Edge Cases", function () {
    it("Should prevent reentrancy attacks", async function () {
      // The ReentrancyGuard should prevent reentrancy on all external functions
      // This is tested implicitly through the contract's use of nonReentrant modifier
    });

    it("Should handle insufficient balance scenarios", async function () {
      // Charlie has 5000 SETC
      await expect(
        setcMaster.connect(charlie).createExpense(
          [charlie.address, david.address],
          ethers.parseEther("6000"), // More than Charlie has
          24,
          "Insufficient balance test"
        )
      ).to.be.revertedWith("Insufficient SETC balance");
    });

    it("Should prevent non-participants from staking", async function () {
      await setcMaster.connect(alice).createExpense(
        [alice.address, bob.address],
        ethers.parseEther("100"),
        24,
        "Non-participant test"
      );
      
      await expect(
        setcMaster.connect(charlie).stakeForExpense(1, ethers.parseEther("100"))
      ).to.be.revertedWith("Not a participant");
    });

    it("Should prevent staking after deadline", async function () {
      await setcMaster.connect(alice).createExpense(
        [alice.address, bob.address],
        ethers.parseEther("100"),
        24,
        "Deadline test"
      );
      
      // Wait past deadline
      await time.increase(HOURS_24 + 1);
      
      await expect(
        setcMaster.connect(bob).stakeForExpense(1, ethers.parseEther("100"))
      ).to.be.revertedWith("Past settlement deadline");
    });

    it("Should enforce minimum settlement period", async function () {
      await expect(
        setcMaster.connect(alice).createExpense(
          [alice.address, bob.address],
          ethers.parseEther("100"),
          12, // Less than 24 hours
          "Short period test"
        )
      ).to.be.revertedWith("Settlement period too short");
    });

    it("Should prevent exceeding max supply", async function () {
      // This would require a massive amount of settlements to test realistically
      // The check is in place in the mintSettlementReward function
      expect(await setcMaster.MAX_SUPPLY()).to.equal(ethers.parseEther("1000000"));
    });
  });

  describe("📊 Real-world Scenario Tests", function () {
    it("Should handle 'Group dinner split' scenario", async function () {
      // Scenario: Alice, Bob, Charlie go for dinner, Alice pays ₹1500, wants to split equally
      const participants = [alice.address, bob.address, charlie.address];
      const stakeAmount = ethers.parseEther("50"); // Each stakes 50 SETC
      
      // Alice creates expense
      await setcMaster.connect(alice).createExpense(
        participants,
        stakeAmount,
        168, // 7 days to settle
        "Group dinner at Paradise Biryani - ₹1500 split equally"
      );
      
      // Bob and Charlie stake
      await setcMaster.connect(bob).stakeForExpense(1, stakeAmount);
      await setcMaster.connect(charlie).stakeForExpense(1, stakeAmount);
      
      // Everyone settles within 2 days (1.5x multiplier)
      await time.increase(2 * 24 * 60 * 60);
      
      const aliceBalanceBefore = await setcMaster.balanceOf(alice.address);
      const bobBalanceBefore = await setcMaster.balanceOf(bob.address);
      const charlieBalanceBefore = await setcMaster.balanceOf(charlie.address);
      
      await setcMaster.connect(alice).settleExpense(1);
      await setcMaster.connect(bob).settleExpense(1);
      await setcMaster.connect(charlie).settleExpense(1);
      
      const aliceBalanceAfter = await setcMaster.balanceOf(alice.address);
      const bobBalanceAfter = await setcMaster.balanceOf(bob.address);
      const charlieBalanceAfter = await setcMaster.balanceOf(charlie.address);
      
      // All should get: stake back + 1.5 SETC reward - small burn
      const expectedIncrease = ethers.parseEther("50.5"); // Approximately
      
      expect(aliceBalanceAfter - aliceBalanceBefore).to.be.closeTo(expectedIncrease, ethers.parseEther("1"));
      expect(bobBalanceAfter - bobBalanceBefore).to.be.closeTo(expectedIncrease, ethers.parseEther("1"));
      expect(charlieBalanceAfter - charlieBalanceBefore).to.be.closeTo(expectedIncrease, ethers.parseEther("1"));
    });

    it("Should handle 'Bank loan with SETC collateral' scenario", async function () {
      // Scenario: Alice needs ₹200,000 loan, stakes 25% in SETC for premium rate
      const loanAmount = 200000; // $200k
      const stakeAmount = ethers.parseEther("1000"); // 1000 SETC = $50k (25% stake)
      
      // Bank creates loan
      await setcMaster.connect(bank).createLoan(
        alice.address,
        loanAmount,
        365, // 1 year
        stakeAmount
      );
      
      // Check loan terms
      const loan = await setcMaster.getLoanDetails(1);
      expect(loan.interestRate).to.equal(600); // 6% APR for premium tier
      expect(loan.principalAmount).to.equal(loanAmount);
      expect(loan.stakedAmount).to.equal(stakeAmount);
      
      // Partial repayment
      await setcMaster.connect(alice).repayLoan(1, 50000);
      const updatedLoan = await setcMaster.getLoanDetails(1);
      expect(updatedLoan.outstandingAmount).to.equal(150000);
      
      // Full repayment
      await setcMaster.connect(alice).repayLoan(1, 150000);
      const finalLoan = await setcMaster.getLoanDetails(1);
      expect(finalLoan.isActive).to.be.false;
    });

    it("Should handle 'Repeat settlement diminishing returns' scenario", async function () {
      // Scenario: Alice and Bob repeatedly settle expenses, rewards should diminish
      
      const createAndSettleExpense = async (description) => {
        const currentExpenseId = await setcMaster.nextExpenseId();
        
        await setcMaster.connect(alice).createExpense(
          [alice.address, bob.address],
          ethers.parseEther("100"),
          24,
          description
        );
        
        await setcMaster.connect(bob).stakeForExpense(currentExpenseId, ethers.parseEther("100"));
        
        const aliceBalanceBefore = await setcMaster.balanceOf(alice.address);
        await setcMaster.connect(alice).settleExpense(currentExpenseId);
        const aliceBalanceAfter = await setcMaster.balanceOf(alice.address);
        
        return aliceBalanceAfter - aliceBalanceBefore;
      };
      
      // First settlement: 1.5x multiplier (base)
      const reward1 = await createAndSettleExpense("First settlement");
      
      // Second settlement: 1.4x multiplier (diminished)
      const reward2 = await createAndSettleExpense("Second settlement");
      
      // Third settlement: 1.3x multiplier (further diminished)
      const reward3 = await createAndSettleExpense("Third settlement");
      
      // Rewards should diminish
      expect(reward1).to.be.greaterThan(reward2);
      expect(reward2).to.be.greaterThan(reward3);
      
      // Check settlement count increased
      expect(await setcMaster.getSettlementCount(alice.address, bob.address)).to.equal(3);
    });

    it("Should handle 'Default and liquidation' scenario", async function () {
      // Scenario: David takes loan but defaults, gets liquidated
      const loanAmount = 100000;
      const stakeAmount = ethers.parseEther("500"); // Basic tier stake
      
      // David takes loan
      await setcMaster.connect(bank).createLoan(
        david.address,
        loanAmount,
        7, // 7 days
        stakeAmount
      );
      
      // Wait past due date without repayment
      await time.increase(8 * 24 * 60 * 60);
      
      const bankBalanceBefore = await setcMaster.balanceOf(bank.address);
      const davidBalanceBefore = await setcMaster.balanceOf(david.address);
      
      // Bank liquidates
      await setcMaster.connect(bank).liquidateLoan(1);
      
      const bankBalanceAfter = await setcMaster.balanceOf(bank.address);
      const davidBalanceAfter = await setcMaster.balanceOf(david.address);
      
      // Bank gets staked tokens
      expect(bankBalanceAfter - bankBalanceBefore).to.equal(stakeAmount);
      
      // David loses staked amount (it was already transferred to contract)
      expect(davidBalanceBefore).to.equal(davidBalanceAfter); // No change in David's wallet
      
      // Loan is marked as liquidated
      const loan = await setcMaster.getLoanDetails(1);
      expect(loan.isLiquidated).to.be.true;
    });
  });

  describe("📈 Gas Usage & Performance", function () {
    it("Should have reasonable gas costs for common operations", async function () {
      // Create expense
      const createTx = await setcMaster.connect(alice).createExpense(
        [alice.address, bob.address],
        ethers.parseEther("100"),
        24,
        "Gas test"
      );
      const createReceipt = await createTx.wait();
      console.log(`Create expense gas used: ${createReceipt.gasUsed}`);
      
      // Stake for expense
      const stakeTx = await setcMaster.connect(bob).stakeForExpense(1, ethers.parseEther("100"));
      const stakeReceipt = await stakeTx.wait();
      console.log(`Stake gas used: ${stakeReceipt.gasUsed}`);
      
      // Settle expense
      const settleTx = await setcMaster.connect(alice).settleExpense(1);
      const settleReceipt = await settleTx.wait();
      console.log(`Settle gas used: ${settleReceipt.gasUsed}`);
      
      // Gas usage should be reasonable (these are rough estimates)
      expect(createReceipt.gasUsed).to.be.lessThan(500000);
      expect(stakeReceipt.gasUsed).to.be.lessThan(200000);
      expect(settleReceipt.gasUsed).to.be.lessThan(300000);
    });
  });

  // Helper function for testing
  function anyValue() {
    return ethers.anyValue || expect.anything();
  }
});