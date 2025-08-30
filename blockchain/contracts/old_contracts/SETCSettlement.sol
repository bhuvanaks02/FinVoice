// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "@openzeppelin/contracts/security/ReentrancyGuard.sol";
import "@openzeppelin/contracts/access/Ownable.sol";
import "@openzeppelin/contracts/security/Pausable.sol";
import "./SETCToken.sol";

/**
 * @title SETCSettlement
 * @dev Settlement contract for group expenses with staking and time-based enforcement
 * 
 * Features:
 * - Stake-to-create expenses
 * - Time-bound settlements with automatic enforcement
 * - Reward multipliers for early settlement
 * - Burn penalties for defaults
 * - Diminishing returns for repeat settlements
 */
contract SETCSettlement is ReentrancyGuard, Ownable, Pausable {
    SETCToken public immutable setcToken;
    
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
    
    // Burn rates for penalties
    uint256 public constant DEFAULT_BURN_RATE = 10000; // 100% - lose entire stake
    uint256 public constant GRACE_PERIOD_BURN_RATE = 500; // 5% per day
    
    // Base reward amount
    uint256 public baseRewardAmount = 1 * 10**18; // 1 SETC base reward
    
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
    
    // Storage
    mapping(uint256 => ExpenseStake) public expenses;
    mapping(address => UserBalance) public userBalances;
    mapping(address => uint256[]) public userExpenses;
    
    uint256 public nextExpenseId = 1;
    uint256 public totalStaked;
    uint256 public totalBurned;
    uint256 public totalRewardsDistributed;
    
    // Events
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
    
    constructor(address _setcToken) {
        setcToken = SETCToken(_setcToken);
    }
    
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
        
        // Check if creator has sufficient balance
        require(setcToken.balanceOf(msg.sender) >= stakeAmount, "Insufficient SETC balance");
        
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
        
        // Mint reward (using token's settlement reward function for diminishing returns)
        setcToken.mintSettlementReward(
            msg.sender, 
            rewardAmount, 
            expense.creator, 
            msg.sender
        );
        
        userBalances[msg.sender].totalRewards += rewardAmount;
        totalRewardsDistributed += rewardAmount;
        
        // Burn small percentage for tokenomics
        uint256 burnAmount = (stakeAmount * setcToken.SETTLEMENT_BURN_RATE()) / 10000;
        if (burnAmount > 0) {
            setcToken.burnForSettlement(burnAmount, "Settlement burn");
            totalBurned += burnAmount;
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
                
                setcToken.burnForSettlement(burnAmount, "Default penalty");
                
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
        setcToken.transferFrom(user, address(this), amount);
        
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
    
    // View functions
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
    
    // Admin functions
    function updateBaseReward(uint256 newBaseReward) external onlyOwner {
        baseRewardAmount = newBaseReward;
    }
    
    function pause() external onlyOwner {
        _pause();
    }
    
    function unpause() external onlyOwner {
        _unpause();
    }
    
    // Emergency functions
    function emergencyWithdrawStakes(uint256 expenseId) external onlyOwner {
        ExpenseStake storage expense = expenses[expenseId];
        require(!expense.isActive, "Expense still active");
        
        for (uint i = 0; i < expense.participants.length; i++) {
            address participant = expense.participants[i];
            uint256 stakeAmount = expense.stakes[participant];
            
            if (stakeAmount > 0) {
                setcToken.transfer(participant, stakeAmount);
                expense.stakes[participant] = 0;
                userBalances[participant].stakedAmount -= stakeAmount;
                totalStaked -= stakeAmount;
            }
        }
    }
}