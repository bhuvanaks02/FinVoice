// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "@openzeppelin/contracts/security/ReentrancyGuard.sol";
import "@openzeppelin/contracts/access/Ownable.sol";
import "@openzeppelin/contracts/security/Pausable.sol";
import "./SETCToken.sol";

/**
 * @title SETCCredit
 * @dev Credit system based on SETC token holdings - replacing traditional credit scoring
 * 
 * Features:
 * - Credit limits based on SETC token balance
 * - Dynamic risk-based pricing
 * - Automatic liquidation for defaults
 * - Integration with banking APIs
 * - Real-time credit assessment
 */
contract SETCCredit is ReentrancyGuard, Ownable, Pausable {
    SETCToken public immutable setcToken;
    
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
    
    // Credit assessment struct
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
    
    // Storage
    mapping(address => uint256[]) public userLoans;
    mapping(uint256 => LoanPosition) public loans;
    mapping(address => uint256) public userCreditLimits;
    mapping(address => uint256) public totalBorrowed;
    
    uint256 public nextLoanId = 1;
    uint256 public totalLoansIssued;
    uint256 public totalActivePrincipal;
    uint256 public totalLiquidated;
    
    // Authorized lenders (banks, fintechs)
    mapping(address => bool) public authorizedLenders;
    mapping(address => string) public lenderNames;
    
    // Events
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
    
    constructor(address _setcToken) {
        setcToken = SETCToken(_setcToken);
    }
    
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
        uint256 setcBalance = setcToken.balanceOf(user);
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
        require(setcToken.balanceOf(borrower) >= requiredStake, "Insufficient SETC for stake");
        
        // Assess credit
        CreditAssessment memory assessment = this.assessCredit(borrower, loanAmount);
        require(loanAmount <= assessment.creditLimit, "Exceeds credit limit");
        
        uint256 loanId = nextLoanId++;
        uint256 dueDate = block.timestamp + (durationDays * 1 days);
        
        // Stake borrower's SETC tokens
        setcToken.transferFrom(borrower, address(this), requiredStake);
        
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
            setcToken.transfer(loan.borrower, loan.stakedAmount);
            
            totalBorrowed[loan.borrower] -= loan.principalAmount;
            totalActivePrincipal -= loan.principalAmount;
        }
        
        emit LoanRepaid(loanId, loan.borrower, repayAmount);
    }
    
    /**
     * @dev Liquidate defaulted loan by selling staked SETC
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
        
        // Liquidate staked tokens (transfer to lender for sale)
        uint256 liquidatedAmount = loan.stakedAmount;
        setcToken.transfer(msg.sender, liquidatedAmount);
        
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
    
    /**
     * @dev Calculate required stake for loan amount and user
     */
    function _calculateRequiredStake(uint256 loanAmount, address user) internal view returns (uint256) {
        uint256 setcBalance = setcToken.balanceOf(user);
        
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
    
    // View functions
    function getUserLoans(address user) external view returns (uint256[] memory) {
        return userLoans[user];
    }
    
    function getLoanDetails(uint256 loanId) external view returns (LoanPosition memory) {
        return loans[loanId];
    }
    
    function calculateTotalDebt(uint256 loanId) external view returns (uint256) {
        return _calculateTotalDebt(loanId);
    }
    
    // Admin functions
    function addAuthorizedLender(address lender, string calldata name) external onlyOwner {
        authorizedLenders[lender] = true;
        lenderNames[lender] = name;
        emit LenderAuthorized(lender, name);
    }
    
    function removeAuthorizedLender(address lender) external onlyOwner {
        authorizedLenders[lender] = false;
        delete lenderNames[lender];
    }
    
    function pause() external onlyOwner {
        _pause();
    }
    
    function unpause() external onlyOwner {
        _unpause();
    }
    
    modifier onlyAuthorizedLender() {
        require(authorizedLenders[msg.sender] || msg.sender == owner(), "Not authorized lender");
        _;
    }
}