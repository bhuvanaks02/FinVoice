// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "@openzeppelin/contracts-upgradeable/token/ERC20/ERC20Upgradeable.sol";
import "@openzeppelin/contracts-upgradeable/token/ERC20/extensions/ERC20BurnableUpgradeable.sol";
import "@openzeppelin/contracts-upgradeable/access/OwnableUpgradeable.sol";
import "@openzeppelin/contracts-upgradeable/security/PausableUpgradeable.sol";
import "@openzeppelin/contracts-upgradeable/security/ReentrancyGuardUpgradeable.sol";
import "@openzeppelin/contracts-upgradeable/proxy/utils/Initializable.sol";
import "@openzeppelin/contracts-upgradeable/proxy/utils/UUPSUpgradeable.sol";

/**
 * @title SETCMaster
 * @dev Unified Settle Coin (SETC) contract with all functionality:
 * - ERC20 Token with advanced tokenomics
 * - Settlement system with staking and time-based rewards
 * - Credit scoring based on SETC holdings
 * - Banking SaaS integration for stakeable credit
 * - UUPS upgradeable pattern for future enhancements
 * 
 * Revolutionary features:
 * - Stake-to-settle expense management
 * - Dynamic credit limits based on token holdings
 * - Automatic liquidation for defaults
 * - Diminishing returns for repeat settlements
 * - Time-bound settlement enforcement
 */
contract SETCMaster is 
    Initializable,
    ERC20Upgradeable,
    ERC20BurnableUpgradeable,
    OwnableUpgradeable,
    PausableUpgradeable,
    ReentrancyGuardUpgradeable,
    UUPSUpgradeable
{
    
    // ==================== TOKEN ECONOMICS CONSTANTS ====================
    
    uint256 public constant INITIAL_SUPPLY = 100_000 * 10**18; // 100,000 SETC
    uint256 public constant MAX_SUPPLY = 1_000_000 * 10**18; // 1M SETC max supply
    
    // Settlement multiplier mechanics
    uint256 public baseMultiplier; // 1.5x base multiplier (basis points)
    uint256 public multiplierDecayRate; // Decay rate per settlement between users
    uint256 public constant MIN_MULTIPLIER = 100; // 0.1x minimum multiplier
    uint256 public constant MAX_MULTIPLIER = 2000; // 2.0x maximum multiplier
    
    // Burn mechanics
    uint256 public constant SETTLEMENT_BURN_RATE = 100; // 1% burn rate (basis points)
    uint256 public constant DEX_BURN_RATE = 20; // 0.2% burn rate (basis points)
    
    // ==================== SETTLEMENT CONSTANTS ====================
    
    // Settlement time constants
    uint256 public constant IMMEDIATE_SETTLEMENT_HOURS = 24;
    uint256 public constant QUICK_SETTLEMENT_HOURS = 168; // 7 days
    uint256 public constant STANDARD_SETTLEMENT_HOURS = 720; // 30 days
    uint256 public constant GRACE_PERIOD_HOURS = 24;
    
    // Reward multipliers (basis points)
    uint256 public constant IMMEDIATE_MULTIPLIER = 2000; // 2.0x
    uint256 public constant QUICK_MULTIPLIER = 1500; // 1.5x
    uint256 public constant STANDARD_MULTIPLIER = 1100; // 1.1x
    uint256 public constant LATE_MULTIPLIER = 1000; // 1.0x
    
    // Base reward amount
    uint256 public baseRewardAmount;
    
    // ==================== CREDIT SYSTEM CONSTANTS ====================
    
    // Credit tier constants
    uint256 public constant PREMIUM_STAKE_RATIO = 2500; // 25%+ stake = premium tier
    uint256 public constant STANDARD_STAKE_RATIO = 1000; // 10-25% stake = standard tier
    uint256 public constant BASIC_STAKE_RATIO = 500; // 5-10% stake = basic tier
    
    // LTV (Loan-to-Value) ratios in basis points
    uint256 public constant PREMIUM_LTV = 8000; // 80% LTV for premium
    uint256 public constant STANDARD_LTV = 6000; // 60% LTV for standard
    uint256 public constant BASIC_LTV = 4000; // 40% LTV for basic
    uint256 public constant DEFAULT_LTV = 2000; // 20% LTV for no stake
    
    // Interest rates in basis points (annual)
    uint256 public constant PREMIUM_RATE = 600; // 6% APR
    uint256 public constant STANDARD_RATE = 900; // 9% APR
    uint256 public constant BASIC_RATE = 1200; // 12% APR
    uint256 public constant DEFAULT_RATE = 1800; // 18% APR
    
    // ==================== STRUCTS ====================
    
    struct ExpenseStake {
        uint256 expenseId;
        address creator;
        address[] participants;
        mapping(address => uint256) stakes;
        mapping(address => bool) settlementStatus;
        uint256 settlementDeadline;
        uint256 totalStaked;
        uint256 createTime;
        bool isActive;
        bool isResolved;
        string description;
    }
    
    struct UserBalance {
        uint256 stakedAmount;
        uint256 availableBalance;
        uint256 totalRewards;
        uint256 totalBurned;
    }
    
    struct CreditAssessment {
        uint256 setcBalance;
        uint256 stakedAmount;
        uint256 loanAmount;
        uint256 stakeRatio; // basis points
        uint256 creditLimit;
        uint256 interestRate; // basis points
        uint8 creditTier; // 0=no stake, 1=basic, 2=standard, 3=premium
        bool instantApproval;
        string documents; // required documentation level
    }
    
    struct LoanPosition {
        uint256 loanId;
        address borrower;
        uint256 principalAmount;
        uint256 stakedAmount;
        uint256 interestRate;
        uint256 startTime;
        uint256 dueDate;
        uint256 outstandingAmount;
        bool isActive;
        bool isLiquidated;
    }
    
    // ==================== STORAGE ====================
    
    // Settlement tracking for diminishing returns
    mapping(address => mapping(address => uint256)) public settlementCount;
    
    // Expense management
    mapping(uint256 => ExpenseStake) public expenses;
    mapping(address => UserBalance) public userBalances;
    mapping(address => uint256[]) public userExpenses;
    uint256 public nextExpenseId;
    uint256 public totalStaked;
    uint256 public totalBurned;
    uint256 public totalRewardsDistributed;
    
    // Credit system
    mapping(address => uint256[]) public userLoans;
    mapping(uint256 => LoanPosition) public loans;
    mapping(address => uint256) public userCreditLimits;
    mapping(address => uint256) public totalBorrowed;
    uint256 public nextLoanId;
    uint256 public totalLoansIssued;
    uint256 public totalActivePrincipal;
    uint256 public totalLiquidated;
    
    // Authorized lenders (banks, fintechs)
    mapping(address => bool) public authorizedLenders;
    mapping(address => string) public lenderNames;
    
    // ==================== EVENTS ====================
    
    // Token events
    event SettlementReward(address indexed user, uint256 amount, uint256 multiplier);
    event SettlementBurn(uint256 amount, string reason);
    event MultiplierUpdated(uint256 newBaseMultiplier);
    
    // Settlement events
    event ExpenseCreated(
        uint256 indexed expenseId,
        address indexed creator,
        address[] participants,
        uint256 stakeAmount,
        uint256 deadline,
        string description
    );
    
    event ExpenseSettled(
        uint256 indexed expenseId,
        address indexed settler,
        uint256 rewardAmount,
        uint256 multiplier
    );
    
    event StakeBurned(
        uint256 indexed expenseId,
        address indexed defaulter,
        uint256 burnedAmount,
        string reason
    );
    
    event DeadlineEnforced(
        uint256 indexed expenseId,
        address[] defaulters,
        uint256 totalBurned
    );
    
    // Credit events
    event CreditAssessed(
        address indexed user,
        uint256 creditLimit,
        uint256 interestRate,
        uint8 creditTier
    );
    
    event LoanCreated(
        uint256 indexed loanId,
        address indexed borrower,
        address indexed lender,
        uint256 amount,
        uint256 stakedAmount,
        uint256 interestRate
    );
    
    event LoanRepaid(
        uint256 indexed loanId,
        address indexed borrower,
        uint256 amount
    );
    
    event LoanLiquidated(
        uint256 indexed loanId,
        address indexed borrower,
        uint256 liquidatedAmount,
        uint256 remainingDebt
    );
    
    event LenderAuthorized(address indexed lender, string name);
    
    // ==================== INITIALIZATION ====================
    
    /// @custom:oz-upgrades-unsafe-allow constructor
    constructor() {
        _disableInitializers();
    }
    
    function initialize() public initializer {
        __ERC20_init("Settle Coin", "SETC");
        __ERC20Burnable_init();
        __Ownable_init();
        __Pausable_init();
        __ReentrancyGuard_init();
        __UUPSUpgradeable_init();
        
        // Initialize token economics
        baseMultiplier = 1500; // 1.5x base multiplier (basis points)
        multiplierDecayRate = 10; // Decay rate per settlement between users
        baseRewardAmount = 1 * 10**18; // 1 SETC base reward
        
        // Initialize counters
        nextExpenseId = 1;
        nextLoanId = 1;
        
        // Mint initial supply to owner for distribution
        _mint(msg.sender, INITIAL_SUPPLY);
    }
    
    function _authorizeUpgrade(address newImplementation) internal override onlyOwner {}
    
    // ==================== TOKEN FUNCTIONS ====================
    
    /**
     * @dev Mint settlement rewards with diminishing multiplier
     * @param to Address to mint tokens to
     * @param baseAmount Base reward amount before multiplier
     * @param user1 First user in settlement pair
     * @param user2 Second user in settlement pair
     */
    function mintSettlementReward(
        address to, 
        uint256 baseAmount, 
        address user1, 
        address user2
    ) internal {
        require(totalSupply() + baseAmount <= MAX_SUPPLY, "Exceeds max supply");
        
        // Calculate diminishing multiplier
        uint256 settlements = settlementCount[user1][user2] + settlementCount[user2][user1];
        uint256 multiplier = calculateMultiplier(settlements);
        
        // Calculate final reward amount
        uint256 rewardAmount = (baseAmount * multiplier) / 10000;
        
        // Update settlement count
        settlementCount[user1][user2]++;
        
        // Mint reward tokens
        _mint(to, rewardAmount);
        
        emit SettlementReward(to, rewardAmount, multiplier);
    }
    
    /**
     * @dev Calculate multiplier based on settlement count between users
     * @param settlements Number of previous settlements
     * @return multiplier Multiplier in basis points
     */
    function calculateMultiplier(uint256 settlements) public view returns (uint256) {
        if (settlements == 0) return baseMultiplier;
        
        uint256 reduction = settlements * multiplierDecayRate;
        uint256 multiplier = baseMultiplier > reduction ? baseMultiplier - reduction : MIN_MULTIPLIER;
        
        return multiplier < MIN_MULTIPLIER ? MIN_MULTIPLIER : multiplier;
    }
    
    /**
     * @dev Get settlement count between two users
     */
    function getSettlementCount(address user1, address user2) external view returns (uint256) {
        return settlementCount[user1][user2] + settlementCount[user2][user1];
    }
    
    // ==================== SETTLEMENT FUNCTIONS ====================
    
    /**
     * @dev Create expense with stake requirement
     * @param participants Array of participant addresses (including creator)
     * @param stakeAmount Amount each participant must stake
     * @param settlementHours Hours until settlement deadline
     * @param description Expense description
     */
    function createExpense(
        address[] calldata participants,
        uint256 stakeAmount,
        uint256 settlementHours,
        string calldata description
    ) external whenNotPaused nonReentrant {
        require(participants.length > 1, "Need at least 2 participants");
        require(stakeAmount > 0, "Stake amount must be > 0");
        require(settlementHours >= IMMEDIATE_SETTLEMENT_HOURS, "Settlement period too short");
        require(balanceOf(msg.sender) >= stakeAmount, "Insufficient SETC balance");
        
        uint256 expenseId = nextExpenseId++;
        uint256 deadline = block.timestamp + (settlementHours * 1 hours);
        
        // Initialize expense
        ExpenseStake storage expense = expenses[expenseId];
        expense.expenseId = expenseId;
        expense.creator = msg.sender;
        expense.participants = participants;
        expense.settlementDeadline = deadline;
        expense.createTime = block.timestamp;
        expense.isActive = true;
        expense.description = description;
        
        // Stake creator's tokens immediately
        _stakeTokens(msg.sender, expenseId, stakeAmount);
        
        // Add to user's expenses
        for (uint i = 0; i < participants.length; i++) {
            userExpenses[participants[i]].push(expenseId);
        }
        
        emit ExpenseCreated(expenseId, msg.sender, participants, stakeAmount, deadline, description);
    }
    
    /**
     * @dev Participant stakes tokens for expense
     * @param expenseId Expense ID
     * @param stakeAmount Amount to stake
     */
    function stakeForExpense(uint256 expenseId, uint256 stakeAmount) 
        external 
        whenNotPaused 
        nonReentrant 
    {
        ExpenseStake storage expense = expenses[expenseId];
        require(expense.isActive, "Expense not active");
        require(block.timestamp < expense.settlementDeadline, "Past settlement deadline");
        require(expense.stakes[msg.sender] == 0, "Already staked");
        require(_isParticipant(expenseId, msg.sender), "Not a participant");
        
        _stakeTokens(msg.sender, expenseId, stakeAmount);
    }
    
    /**
     * @dev Settle expense and mint rewards
     * @param expenseId Expense ID
     */
    function settleExpense(uint256 expenseId) external whenNotPaused nonReentrant {
        ExpenseStake storage expense = expenses[expenseId];
        require(expense.isActive, "Expense not active");
        require(_isParticipant(expenseId, msg.sender), "Not a participant");
        require(!expense.settlementStatus[msg.sender], "Already settled");
        require(expense.stakes[msg.sender] > 0, "No stake found");
        
        // Mark as settled
        expense.settlementStatus[msg.sender] = true;
        
        // Calculate reward multiplier based on timing
        uint256 multiplier = _calculateTimeMultiplier(expense.createTime);
        uint256 rewardAmount = (baseRewardAmount * multiplier) / 10000;
        
        // Return stake
        uint256 stakeAmount = expense.stakes[msg.sender];
        userBalances[msg.sender].stakedAmount -= stakeAmount;
        userBalances[msg.sender].availableBalance += stakeAmount;
        totalStaked -= stakeAmount;
        
        // Mint reward (using internal settlement reward function for diminishing returns)
        mintSettlementReward(
            msg.sender, 
            rewardAmount, 
            expense.creator, 
            msg.sender
        );
        
        userBalances[msg.sender].totalRewards += rewardAmount;
        totalRewardsDistributed += rewardAmount;
        
        // Burn small percentage for tokenomics
        uint256 burnAmount = (stakeAmount * SETTLEMENT_BURN_RATE) / 10000;
        if (burnAmount > 0) {
            _burn(address(this), burnAmount);
            totalBurned += burnAmount;
            emit SettlementBurn(burnAmount, "Settlement burn");
        }
        
        emit ExpenseSettled(expenseId, msg.sender, rewardAmount, multiplier);
        
        // Check if all participants settled
        if (_allParticipantsSettled(expenseId)) {
            expense.isActive = false;
            expense.isResolved = true;
        }
    }
    
    /**
     * @dev Enforce settlement deadline and burn defaulter stakes
     * @param expenseId Expense ID
     */
    function enforceSettlementDeadline(uint256 expenseId) external whenNotPaused {
        ExpenseStake storage expense = expenses[expenseId];
        require(expense.isActive, "Expense not active");
        require(block.timestamp > expense.settlementDeadline + (GRACE_PERIOD_HOURS * 1 hours), 
                "Still in grace period");
        
        address[] memory defaulters = new address[](expense.participants.length);
        uint256 defaulterCount = 0;
        uint256 totalBurnedAmount = 0;
        
        // Process each participant
        for (uint i = 0; i < expense.participants.length; i++) {
            address participant = expense.participants[i];
            
            if (expense.stakes[participant] > 0 && !expense.settlementStatus[participant]) {
                // Burn defaulter's stake
                uint256 stakeAmount = expense.stakes[participant];
                uint256 burnAmount = stakeAmount; // 100% burn for defaults
                
                userBalances[participant].stakedAmount -= stakeAmount;
                userBalances[participant].totalBurned += burnAmount;
                totalStaked -= stakeAmount;
                totalBurned += burnAmount;
                
                _burn(address(this), burnAmount);
                
                defaulters[defaulterCount] = participant;
                defaulterCount++;
                totalBurnedAmount += burnAmount;
                
                emit StakeBurned(expenseId, participant, burnAmount, "Settlement default");
            }
        }
        
        expense.isActive = false;
        expense.isResolved = true;
        
        // Emit deadline enforcement event
        address[] memory actualDefaulters = new address[](defaulterCount);
        for (uint i = 0; i < defaulterCount; i++) {
            actualDefaulters[i] = defaulters[i];
        }
        
        emit DeadlineEnforced(expenseId, actualDefaulters, totalBurnedAmount);
    }
    
    // ==================== CREDIT SYSTEM FUNCTIONS ====================
    
    /**
     * @dev Assess credit for a user based on SETC holdings
     * @param user User address
     * @param requestedAmount Requested loan amount
     * @return assessment Credit assessment struct
     */
    function assessCredit(address user, uint256 requestedAmount) 
        external 
        view 
        returns (CreditAssessment memory assessment) 
    {
        uint256 setcBalance = balanceOf(user);
        uint256 stakedAmount = requestedAmount > 0 ? _calculateRequiredStake(requestedAmount, user) : 0;
        
        // Calculate stake ratio if loan amount provided
        uint256 stakeRatio = requestedAmount > 0 ? (stakedAmount * 10000) / requestedAmount : 0;
        
        // Determine credit tier
        uint8 creditTier = _determineCreditTier(stakeRatio);
        
        // Calculate credit limit based on current balance
        uint256 creditLimit = _calculateCreditLimit(setcBalance, creditTier);
        
        // Get interest rate
        uint256 interestRate = _getInterestRate(creditTier);
        
        // Determine approval requirements
        bool instantApproval = creditTier >= 2; // Standard tier and above
        string memory documents = creditTier >= 3 ? "minimal" : 
                                 creditTier >= 1 ? "standard" : "full_documentation";
        
        assessment = CreditAssessment({
            setcBalance: setcBalance,
            stakedAmount: stakedAmount,
            loanAmount: requestedAmount,
            stakeRatio: stakeRatio,
            creditLimit: creditLimit,
            interestRate: interestRate,
            creditTier: creditTier,
            instantApproval: instantApproval,
            documents: documents
        });
    }
    
    /**
     * @dev Create loan with SETC stake collateral
     * @param borrower Borrower address
     * @param loanAmount Loan amount
     * @param durationDays Loan duration in days
     * @param requiredStake Required SETC stake amount
     */
    function createLoan(
        address borrower,
        uint256 loanAmount,
        uint256 durationDays,
        uint256 requiredStake
    ) external onlyAuthorizedLender whenNotPaused nonReentrant {
        require(loanAmount > 0, "Loan amount must be > 0");
        require(durationDays > 0, "Duration must be > 0");
        require(balanceOf(borrower) >= requiredStake, "Insufficient SETC for stake");
        
        // Assess credit
        CreditAssessment memory assessment = this.assessCredit(borrower, loanAmount);
        require(loanAmount <= assessment.creditLimit, "Exceeds credit limit");
        
        uint256 loanId = nextLoanId++;
        uint256 dueDate = block.timestamp + (durationDays * 1 days);
        
        // Stake borrower's SETC tokens
        _transfer(borrower, address(this), requiredStake);
        
        // Create loan position
        loans[loanId] = LoanPosition({
            loanId: loanId,
            borrower: borrower,
            principalAmount: loanAmount,
            stakedAmount: requiredStake,
            interestRate: assessment.interestRate,
            startTime: block.timestamp,
            dueDate: dueDate,
            outstandingAmount: loanAmount,
            isActive: true,
            isLiquidated: false
        });
        
        // Update user tracking
        userLoans[borrower].push(loanId);
        totalBorrowed[borrower] += loanAmount;
        
        // Update global stats
        totalLoansIssued++;
        totalActivePrincipal += loanAmount;
        
        emit LoanCreated(loanId, borrower, msg.sender, loanAmount, requiredStake, assessment.interestRate);
    }
    
    /**
     * @dev Repay loan and unlock staked tokens
     * @param loanId Loan ID
     * @param repayAmount Amount to repay
     */
    function repayLoan(uint256 loanId, uint256 repayAmount) 
        external 
        whenNotPaused 
        nonReentrant 
    {
        LoanPosition storage loan = loans[loanId];
        require(loan.isActive, "Loan not active");
        require(msg.sender == loan.borrower, "Not the borrower");
        require(repayAmount <= loan.outstandingAmount, "Exceeds outstanding amount");
        
        loan.outstandingAmount -= repayAmount;
        
        if (loan.outstandingAmount == 0) {
            // Full repayment - return staked tokens
            loan.isActive = false;
            _transfer(address(this), loan.borrower, loan.stakedAmount);
            
            totalBorrowed[loan.borrower] -= loan.principalAmount;
            totalActivePrincipal -= loan.principalAmount;
        }
        
        emit LoanRepaid(loanId, loan.borrower, repayAmount);
    }
    
    /**
     * @dev Liquidate defaulted loan by transferring staked SETC to lender
     * @param loanId Loan ID
     */
    function liquidateLoan(uint256 loanId) 
        external 
        onlyAuthorizedLender 
        whenNotPaused 
        nonReentrant 
    {
        LoanPosition storage loan = loans[loanId];
        require(loan.isActive, "Loan not active");
        require(block.timestamp > loan.dueDate, "Loan not yet due");
        require(!loan.isLiquidated, "Already liquidated");
        
        // Calculate total debt with interest
        uint256 totalDebt = _calculateTotalDebt(loanId);
        
        // Transfer staked tokens to lender for liquidation
        uint256 liquidatedAmount = loan.stakedAmount;
        _transfer(address(this), msg.sender, liquidatedAmount);
        
        // Mark as liquidated
        loan.isActive = false;
        loan.isLiquidated = true;
        
        // Update tracking
        totalBorrowed[loan.borrower] -= loan.principalAmount;
        totalActivePrincipal -= loan.principalAmount;
        totalLiquidated += liquidatedAmount;
        
        uint256 remainingDebt = totalDebt > liquidatedAmount ? totalDebt - liquidatedAmount : 0;
        
        emit LoanLiquidated(loanId, loan.borrower, liquidatedAmount, remainingDebt);
    }
    
    // ==================== INTERNAL FUNCTIONS ====================
    
    /**
     * @dev Calculate time-based multiplier for rewards
     */
    function _calculateTimeMultiplier(uint256 createTime) internal view returns (uint256) {
        uint256 elapsed = block.timestamp - createTime;
        
        if (elapsed <= IMMEDIATE_SETTLEMENT_HOURS * 1 hours) {
            return IMMEDIATE_MULTIPLIER;
        } else if (elapsed <= QUICK_SETTLEMENT_HOURS * 1 hours) {
            return QUICK_MULTIPLIER;
        } else if (elapsed <= STANDARD_SETTLEMENT_HOURS * 1 hours) {
            return STANDARD_MULTIPLIER;
        } else {
            return LATE_MULTIPLIER;
        }
    }
    
    /**
     * @dev Internal function to stake tokens
     */
    function _stakeTokens(address user, uint256 expenseId, uint256 amount) internal {
        _transfer(user, address(this), amount);
        
        expenses[expenseId].stakes[user] = amount;
        expenses[expenseId].totalStaked += amount;
        userBalances[user].stakedAmount += amount;
        totalStaked += amount;
    }
    
    /**
     * @dev Check if address is participant in expense
     */
    function _isParticipant(uint256 expenseId, address user) internal view returns (bool) {
        ExpenseStake storage expense = expenses[expenseId];
        for (uint i = 0; i < expense.participants.length; i++) {
            if (expense.participants[i] == user) {
                return true;
            }
        }
        return false;
    }
    
    /**
     * @dev Check if all participants have settled
     */
    function _allParticipantsSettled(uint256 expenseId) internal view returns (bool) {
        ExpenseStake storage expense = expenses[expenseId];
        for (uint i = 0; i < expense.participants.length; i++) {
            address participant = expense.participants[i];
            if (expense.stakes[participant] > 0 && !expense.settlementStatus[participant]) {
                return false;
            }
        }
        return true;
    }
    
    /**
     * @dev Calculate required stake for loan amount and user
     */
    function _calculateRequiredStake(uint256 loanAmount, address user) internal view returns (uint256) {
        uint256 setcBalance = balanceOf(user);
        
        // Try to determine optimal stake for best tier
        uint256 premiumStake = (loanAmount * PREMIUM_STAKE_RATIO) / 10000;
        uint256 standardStake = (loanAmount * STANDARD_STAKE_RATIO) / 10000;
        uint256 basicStake = (loanAmount * BASIC_STAKE_RATIO) / 10000;
        
        if (setcBalance >= premiumStake) return premiumStake;
        if (setcBalance >= standardStake) return standardStake;
        if (setcBalance >= basicStake) return basicStake;
        
        return setcBalance; // Use whatever they have
    }
    
    /**
     * @dev Determine credit tier based on stake ratio
     */
    function _determineCreditTier(uint256 stakeRatio) internal pure returns (uint8) {
        if (stakeRatio >= PREMIUM_STAKE_RATIO) return 3; // Premium
        if (stakeRatio >= STANDARD_STAKE_RATIO) return 2; // Standard
        if (stakeRatio >= BASIC_STAKE_RATIO) return 1; // Basic
        return 0; // No stake
    }
    
    /**
     * @dev Calculate credit limit based on SETC balance and tier
     */
    function _calculateCreditLimit(uint256 setcBalance, uint8 creditTier) internal pure returns (uint256) {
        uint256 ltv;
        
        if (creditTier == 3) ltv = PREMIUM_LTV;
        else if (creditTier == 2) ltv = STANDARD_LTV;
        else if (creditTier == 1) ltv = BASIC_LTV;
        else ltv = DEFAULT_LTV;
        
        // Assume 1 SETC = $50 for calculation (would be replaced with oracle in production)
        uint256 dollarValue = setcBalance * 50;
        return (dollarValue * ltv) / 10000;
    }
    
    /**
     * @dev Get interest rate for credit tier
     */
    function _getInterestRate(uint8 creditTier) internal pure returns (uint256) {
        if (creditTier == 3) return PREMIUM_RATE;
        if (creditTier == 2) return STANDARD_RATE;
        if (creditTier == 1) return BASIC_RATE;
        return DEFAULT_RATE;
    }
    
    /**
     * @dev Calculate total debt including interest
     */
    function _calculateTotalDebt(uint256 loanId) internal view returns (uint256) {
        LoanPosition storage loan = loans[loanId];
        uint256 timeElapsed = block.timestamp - loan.startTime;
        uint256 annualInterest = (loan.principalAmount * loan.interestRate) / 10000;
        uint256 accruedInterest = (annualInterest * timeElapsed) / 365 days;
        
        return loan.outstandingAmount + accruedInterest;
    }
    
    // ==================== VIEW FUNCTIONS ====================
    
    function getExpenseDetails(uint256 expenseId) external view returns (
        address creator,
        address[] memory participants,
        uint256 expenseTotalStaked,
        uint256 deadline,
        bool isActive,
        string memory description
    ) {
        ExpenseStake storage expense = expenses[expenseId];
        return (
            expense.creator,
            expense.participants,
            expense.totalStaked,
            expense.settlementDeadline,
            expense.isActive,
            expense.description
        );
    }
    
    function getUserStake(uint256 expenseId, address user) external view returns (uint256) {
        return expenses[expenseId].stakes[user];
    }
    
    function getUserSettlementStatus(uint256 expenseId, address user) external view returns (bool) {
        return expenses[expenseId].settlementStatus[user];
    }
    
    function getUserExpenses(address user) external view returns (uint256[] memory) {
        return userExpenses[user];
    }
    
    function getUserLoans(address user) external view returns (uint256[] memory) {
        return userLoans[user];
    }
    
    function getLoanDetails(uint256 loanId) external view returns (LoanPosition memory) {
        return loans[loanId];
    }
    
    function calculateTotalDebt(uint256 loanId) external view returns (uint256) {
        return _calculateTotalDebt(loanId);
    }
    
    // ==================== ADMIN FUNCTIONS ====================
    
    function addAuthorizedLender(address lender, string calldata name) external onlyOwner {
        authorizedLenders[lender] = true;
        lenderNames[lender] = name;
        emit LenderAuthorized(lender, name);
    }
    
    function removeAuthorizedLender(address lender) external onlyOwner {
        authorizedLenders[lender] = false;
        delete lenderNames[lender];
    }
    
    function updateBaseMultiplier(uint256 newMultiplier) external onlyOwner {
        require(newMultiplier >= MIN_MULTIPLIER && newMultiplier <= MAX_MULTIPLIER, "Invalid multiplier");
        baseMultiplier = newMultiplier;
        emit MultiplierUpdated(newMultiplier);
    }
    
    function updateBaseReward(uint256 newBaseReward) external onlyOwner {
        baseRewardAmount = newBaseReward;
    }
    
    function updateMultiplierDecayRate(uint256 newDecayRate) external onlyOwner {
        multiplierDecayRate = newDecayRate;
    }
    
    function pause() external onlyOwner {
        _pause();
    }
    
    function unpause() external onlyOwner {
        _unpause();
    }
    
    // ==================== EMERGENCY FUNCTIONS ====================
    
    function emergencyWithdrawStakes(uint256 expenseId) external onlyOwner {
        ExpenseStake storage expense = expenses[expenseId];
        require(!expense.isActive, "Expense still active");
        
        for (uint i = 0; i < expense.participants.length; i++) {
            address participant = expense.participants[i];
            uint256 stakeAmount = expense.stakes[participant];
            
            if (stakeAmount > 0) {
                _transfer(address(this), participant, stakeAmount);
                expense.stakes[participant] = 0;
                userBalances[participant].stakedAmount -= stakeAmount;
                totalStaked -= stakeAmount;
            }
        }
    }
    
    // ==================== OVERRIDES ====================
    
    function _beforeTokenTransfer(
        address from,
        address to,
        uint256 amount
    ) internal override whenNotPaused {
        super._beforeTokenTransfer(from, to, amount);
    }
    
    // Modifiers
    modifier onlyAuthorizedLender() {
        require(authorizedLenders[msg.sender] || msg.sender == owner(), "Not authorized lender");
        _;
    }
}