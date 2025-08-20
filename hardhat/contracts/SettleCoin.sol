// SPDX-License-Identifier: MIT
pragma solidity ^0.8.19;

import "@openzeppelin/contracts-upgradeable/token/ERC20/ERC20Upgradeable.sol";
import "@openzeppelin/contracts-upgradeable/access/OwnableUpgradeable.sol";
import "@openzeppelin/contracts-upgradeable/proxy/utils/Initializable.sol";
import "@openzeppelin/contracts-upgradeable/proxy/utils/UUPSUpgradeable.sol";
import "@openzeppelin/contracts-upgradeable/security/PausableUpgradeable.sol";
import "@openzeppelin/contracts-upgradeable/security/ReentrancyGuardUpgradeable.sol";

/**
 * @title SettleCoin
 * @dev UUPS Upgradeable ERC20 token for FinVoice settlement rewards
 * @notice This contract implements the SETL token economy for the FinVoice platform
 * Users earn SETL tokens by settling expenses on time and maintaining good payment behavior
 */
contract SettleCoin is 
    Initializable,
    ERC20Upgradeable,
    OwnableUpgradeable,
    PausableUpgradeable,
    UUPSUpgradeable,
    ReentrancyGuardUpgradeable
{
    /// @notice Version of the contract for upgrade tracking
    string public constant VERSION = "1.0.0";
    
    /// @notice Maximum supply of SETL tokens (1 billion)
    uint256 public constant MAX_SUPPLY = 1_000_000_000 * 10**18;
    
    /// @notice Base tokens earned per 100 INR settled
    uint256 public constant TOKENS_PER_100_INR = 10;
    
    /// @notice Bonus tokens for early settlement (within 1 hour)
    uint256 public constant EARLY_SETTLEMENT_BONUS = 5;
    
    /// @notice Bonus tokens for maintaining streak
    uint256 public constant STREAK_BONUS = 5;
    
    /// @notice Minimum streak length to earn bonus
    uint256 public constant MIN_STREAK_FOR_BONUS = 10;
    
    /// @notice Maximum tokens that can be minted per settlement
    uint256 public constant MAX_TOKENS_PER_SETTLEMENT = 1000 * 10**18;

    /// @notice Structure to track individual settlements
    struct Settlement {
        uint256 id;
        address payer;
        address payee;
        uint256 amountINR;
        uint256 settlementTime;
        uint256 tokensEarned;
        bool completed;
        bool verified;
        uint256 createdAt;
    }

    /// @notice Structure to track user statistics and reputation
    struct UserStats {
        uint256 totalSettlements;
        uint256 totalAmountSettled;
        uint256 averageSettlementTime;
        uint256 currentStreak;
        uint256 longestStreak;
        uint256 trustScore;
        uint256 stakedTokens;
        uint256 lastSettlementTime;
        bool isVerified;
    }

    /// @notice Structure for trust level definitions
    struct TrustLevel {
        string name;
        uint256 minStakedTokens;
        uint256 maxGroupExpense;
        uint256 votingPower;
        bool canCreateGroups;
    }

    /// @notice Mapping from settlement ID to settlement details
    mapping(uint256 => Settlement) public settlements;
    
    /// @notice Mapping from user address to their statistics
    mapping(address => UserStats) public userStats;
    
    /// @notice Mapping from user address to array of their settlement IDs
    mapping(address => uint256[]) public userSettlements;
    
    /// @notice Mapping for trust levels
    mapping(uint256 => TrustLevel) public trustLevels;
    
    /// @notice Counter for settlement IDs
    uint256 public nextSettlementId;
    
    /// @notice Total number of settlements created
    uint256 public totalSettlements;
    
    /// @notice Total amount settled in INR (scaled by 100 for precision)
    uint256 public totalAmountSettled;
    
    /// @notice Contract for handling staking rewards
    address public stakingRewardsContract;
    
    /// @notice Minimum time between settlements to prevent spam (in seconds)
    uint256 public minSettlementInterval;

    /// @notice Events
    event SettlementCreated(
        uint256 indexed settlementId,
        address indexed payer,
        address indexed payee,
        uint256 amountINR
    );
    
    event SettlementCompleted(
        uint256 indexed settlementId,
        address indexed payee,
        uint256 tokensEarned,
        uint256 completionTime
    );
    
    event SettlementVerified(
        uint256 indexed settlementId,
        address indexed verifier
    );
    
    event TokensStaked(
        address indexed user,
        uint256 amount
    );
    
    event TokensUnstaked(
        address indexed user,
        uint256 amount
    );
    
    event TrustLevelUpdated(
        address indexed user,
        uint256 newTrustLevel
    );
    
    event StakingRewardsContractUpdated(
        address indexed oldContract,
        address indexed newContract
    );

    /// @notice Custom errors
    error InvalidAmount();
    error SettlementNotFound();
    error SettlementAlreadyCompleted();
    error UnauthorizedPayee();
    error InsufficientStakedTokens();
    error InvalidTrustLevel();
    error SettlementTooSoon();
    error MaxSupplyExceeded();
    error ContractPaused();

    /// @custom:oz-upgrades-unsafe-allow constructor
    constructor() {
        _disableInitializers();
    }

    /**
     * @notice Initialize the contract
     * @param _initialOwner Address of the initial owner
     */
    function initialize(address _initialOwner) public initializer {
        __ERC20_init("SettleCoin", "SETL");
        __Ownable_init();
        __Pausable_init();
        __UUPSUpgradeable_init();
        __ReentrancyGuard_init();
        
        _transferOwnership(_initialOwner);
        
        nextSettlementId = 1;
        minSettlementInterval = 60; // 1 minute
        
        // Initialize trust levels
        _initializeTrustLevels();
        
        // Mint initial supply for liquidity and rewards
        _mint(_initialOwner, 10_000_000 * 10**18); // 10M tokens for initial liquidity
    }

    /**
     * @notice Initialize trust level system
     */
    function _initializeTrustLevels() internal {
        trustLevels[0] = TrustLevel("Bronze", 0, 500 * 100, 1, false);
        trustLevels[1] = TrustLevel("Silver", 100 * 10**18, 2000 * 100, 2, false);
        trustLevels[2] = TrustLevel("Gold", 1000 * 10**18, 10000 * 100, 5, true);
        trustLevels[3] = TrustLevel("Platinum", 5000 * 10**18, 50000 * 100, 10, true);
        trustLevels[4] = TrustLevel("Diamond", 10000 * 10**18, type(uint256).max, 20, true);
    }

    /**
     * @notice Create a new settlement request
     * @param _payee Address of the person who should pay
     * @param _amountINR Amount in INR (scaled by 100 for precision, e.g., ₹100.50 = 10050)
     * @return settlementId The ID of the created settlement
     */
    function createSettlement(
        address _payee,
        uint256 _amountINR
    ) external whenNotPaused nonReentrant returns (uint256) {
        if (_payee == address(0) || _amountINR == 0) revert InvalidAmount();
        
        UserStats storage payerStats = userStats[msg.sender];
        
        // Check minimum interval between settlements
        if (block.timestamp < payerStats.lastSettlementTime + minSettlementInterval) {
            revert SettlementTooSoon();
        }
        
        uint256 settlementId = nextSettlementId++;
        
        settlements[settlementId] = Settlement({
            id: settlementId,
            payer: msg.sender,
            payee: _payee,
            amountINR: _amountINR,
            settlementTime: 0,
            tokensEarned: 0,
            completed: false,
            verified: false,
            createdAt: block.timestamp
        });
        
        userSettlements[msg.sender].push(settlementId);
        userSettlements[_payee].push(settlementId);
        totalSettlements++;
        
        payerStats.lastSettlementTime = block.timestamp;
        
        emit SettlementCreated(settlementId, msg.sender, _payee, _amountINR);
        
        return settlementId;
    }

    /**
     * @notice Complete a settlement and mint SETL tokens
     * @param _settlementId ID of the settlement to complete
     */
    function completeSettlement(uint256 _settlementId) external whenNotPaused nonReentrant {
        Settlement storage settlement = settlements[_settlementId];
        
        if (settlement.id == 0) revert SettlementNotFound();
        if (settlement.completed) revert SettlementAlreadyCompleted();
        if (settlement.payee != msg.sender) revert UnauthorizedPayee();
        
        settlement.completed = true;
        settlement.settlementTime = block.timestamp;
        
        // Calculate tokens to mint
        uint256 tokensToMint = _calculateTokenReward(settlement, msg.sender);
        settlement.tokensEarned = tokensToMint;
        
        // Update user statistics
        _updateUserStats(msg.sender, settlement);
        
        // Mint tokens to the payee
        if (tokensToMint > 0 && totalSupply() + tokensToMint <= MAX_SUPPLY) {
            _mint(msg.sender, tokensToMint);
        }
        
        totalAmountSettled += settlement.amountINR;
        
        emit SettlementCompleted(_settlementId, msg.sender, tokensToMint, block.timestamp);
    }

    /**
     * @notice Calculate token reward for a settlement
     * @param _settlement The settlement details
     * @param _payee Address of the payee
     * @return tokensToMint Amount of tokens to mint
     */
    function _calculateTokenReward(
        Settlement memory _settlement,
        address _payee
    ) internal view returns (uint256) {
        // Base tokens: 10 SETL per 100 INR
        uint256 baseTokens = (_settlement.amountINR * TOKENS_PER_100_INR * 10**18) / (100 * 100);
        
        uint256 bonusTokens = 0;
        UserStats memory payeeStats = userStats[_payee];
        
        // Early settlement bonus (within 1 hour)
        uint256 timeTaken = block.timestamp - _settlement.createdAt;
        if (timeTaken <= 3600) { // 1 hour
            bonusTokens += EARLY_SETTLEMENT_BONUS * 10**18;
        }
        
        // Streak bonus
        if (payeeStats.currentStreak >= MIN_STREAK_FOR_BONUS) {
            bonusTokens += STREAK_BONUS * 10**18;
        }
        
        // Trust level multiplier
        uint256 trustLevel = getUserTrustLevel(_payee);
        if (trustLevel >= 2) { // Gold level and above
            bonusTokens += (baseTokens * 10) / 100; // 10% bonus
        }
        
        uint256 totalTokens = baseTokens + bonusTokens;
        
        // Cap the maximum tokens per settlement
        if (totalTokens > MAX_TOKENS_PER_SETTLEMENT) {
            totalTokens = MAX_TOKENS_PER_SETTLEMENT;
        }
        
        return totalTokens;
    }

    /**
     * @notice Update user statistics after settlement
     * @param _user Address of the user
     * @param _settlement The completed settlement
     */
    function _updateUserStats(address _user, Settlement memory _settlement) internal {
        UserStats storage stats = userStats[_user];
        
        stats.totalSettlements++;
        stats.totalAmountSettled += _settlement.amountINR;
        
        // Update settlement time tracking
        uint256 timeTaken = _settlement.settlementTime - _settlement.createdAt;
        if (stats.totalSettlements == 1) {
            stats.averageSettlementTime = timeTaken;
        } else {
            stats.averageSettlementTime = (stats.averageSettlementTime * (stats.totalSettlements - 1) + timeTaken) / stats.totalSettlements;
        }
        
        // Update streak
        if (stats.lastSettlementTime > 0 && block.timestamp - stats.lastSettlementTime <= 7 days) {
            stats.currentStreak++;
        } else {
            stats.currentStreak = 1;
        }
        
        if (stats.currentStreak > stats.longestStreak) {
            stats.longestStreak = stats.currentStreak;
        }
        
        stats.lastSettlementTime = block.timestamp;
        
        // Update trust score
        uint256 scoreIncrease = 10;
        if (timeTaken <= 3600) scoreIncrease += 5; // Early settlement bonus
        if (stats.currentStreak >= 5) scoreIncrease += 3; // Streak bonus
        
        stats.trustScore += scoreIncrease;
    }

    /**
     * @notice Stake SETL tokens to increase trust level
     * @param _amount Amount of tokens to stake
     */
    function stakeTokens(uint256 _amount) external whenNotPaused nonReentrant {
        if (_amount == 0) revert InvalidAmount();
        if (balanceOf(msg.sender) < _amount) revert InsufficientStakedTokens();
        
        _transfer(msg.sender, address(this), _amount);
        userStats[msg.sender].stakedTokens += _amount;
        
        emit TokensStaked(msg.sender, _amount);
        emit TrustLevelUpdated(msg.sender, getUserTrustLevel(msg.sender));
    }

    /**
     * @notice Unstake SETL tokens
     * @param _amount Amount of tokens to unstake
     */
    function unstakeTokens(uint256 _amount) external whenNotPaused nonReentrant {
        UserStats storage stats = userStats[msg.sender];
        if (_amount == 0 || stats.stakedTokens < _amount) revert InsufficientStakedTokens();
        
        stats.stakedTokens -= _amount;
        _transfer(address(this), msg.sender, _amount);
        
        emit TokensUnstaked(msg.sender, _amount);
        emit TrustLevelUpdated(msg.sender, getUserTrustLevel(msg.sender));
    }

    /**
     * @notice Get user's trust level based on staked tokens
     * @param _user Address of the user
     * @return trustLevel The trust level (0-4)
     */
    function getUserTrustLevel(address _user) public view returns (uint256) {
        uint256 staked = userStats[_user].stakedTokens;
        
        if (staked >= trustLevels[4].minStakedTokens) return 4; // Diamond
        if (staked >= trustLevels[3].minStakedTokens) return 3; // Platinum
        if (staked >= trustLevels[2].minStakedTokens) return 2; // Gold
        if (staked >= trustLevels[1].minStakedTokens) return 1; // Silver
        return 0; // Bronze
    }

    /**
     * @notice Get trust level details
     * @param _level The trust level (0-4)
     */
    function getTrustLevelDetails(uint256 _level) external view returns (
        string memory name,
        uint256 minStakedTokens,
        uint256 maxGroupExpense,
        uint256 votingPower,
        bool canCreateGroups
    ) {
        if (_level > 4) revert InvalidTrustLevel();
        
        TrustLevel memory level = trustLevels[_level];
        return (level.name, level.minStakedTokens, level.maxGroupExpense, level.votingPower, level.canCreateGroups);
    }

    /**
     * @notice Check if user can join expensive group based on their trust level
     * @param _user Address of the user
     * @param _expenseAmount Amount of the group expense (in INR scaled by 100)
     * @return canJoin Whether the user can join the group
     */
    function canJoinExpensiveGroup(address _user, uint256 _expenseAmount) external view returns (bool) {
        uint256 trustLevel = getUserTrustLevel(_user);
        return _expenseAmount <= trustLevels[trustLevel].maxGroupExpense;
    }

    /**
     * @notice Get user's complete statistics
     * @param _user Address of the user
     * @return stats The user's statistics
     */
    function getUserStats(address _user) external view returns (UserStats memory) {
        return userStats[_user];
    }

    /**
     * @notice Get settlement details
     * @param _settlementId ID of the settlement
     * @return settlement The settlement details
     */
    function getSettlement(uint256 _settlementId) external view returns (Settlement memory) {
        return settlements[_settlementId];
    }

    /**
     * @notice Get user's settlement IDs
     * @param _user Address of the user
     * @return settlementIds Array of settlement IDs
     */
    function getUserSettlements(address _user) external view returns (uint256[] memory) {
        return userSettlements[_user];
    }

    /**
     * @notice Estimate token reward for a potential settlement
     * @param _amountINR Amount in INR (scaled by 100)
     * @param _payee Address of the potential payee
     * @return estimatedTokens Estimated token reward
     */
    function estimateTokenReward(uint256 _amountINR, address _payee) external view returns (uint256) {
        Settlement memory mockSettlement = Settlement({
            id: 0,
            payer: address(0),
            payee: _payee,
            amountINR: _amountINR,
            settlementTime: 0,
            tokensEarned: 0,
            completed: false,
            verified: false,
            createdAt: block.timestamp
        });
        
        return _calculateTokenReward(mockSettlement, _payee);
    }

    // ==================== ADMIN FUNCTIONS ====================

    /**
     * @notice Pause the contract
     */
    function pause() external onlyOwner {
        _pause();
    }

    /**
     * @notice Unpause the contract
     */
    function unpause() external onlyOwner {
        _unpause();
    }

    /**
     * @notice Update minimum settlement interval
     * @param _newInterval New minimum interval in seconds
     */
    function updateMinSettlementInterval(uint256 _newInterval) external onlyOwner {
        minSettlementInterval = _newInterval;
    }

    /**
     * @notice Update staking rewards contract
     * @param _newContract Address of the new staking rewards contract
     */
    function updateStakingRewardsContract(address _newContract) external onlyOwner {
        address oldContract = stakingRewardsContract;
        stakingRewardsContract = _newContract;
        emit StakingRewardsContractUpdated(oldContract, _newContract);
    }

    /**
     * @notice Emergency mint function (only owner)
     * @param _to Address to mint tokens to
     * @param _amount Amount of tokens to mint
     */
    function emergencyMint(address _to, uint256 _amount) external onlyOwner {
        if (totalSupply() + _amount > MAX_SUPPLY) revert MaxSupplyExceeded();
        _mint(_to, _amount);
    }

    /**
     * @notice Verify a settlement (for dispute resolution)
     * @param _settlementId ID of the settlement to verify
     */
    function verifySettlement(uint256 _settlementId) external onlyOwner {
        Settlement storage settlement = settlements[_settlementId];
        if (settlement.id == 0) revert SettlementNotFound();
        
        settlement.verified = true;
        emit SettlementVerified(_settlementId, msg.sender);
    }

    // ==================== UUPS UPGRADE FUNCTIONS ====================

    /**
     * @notice Authorize upgrade (only owner)
     * @param newImplementation Address of the new implementation
     */
    function _authorizeUpgrade(address newImplementation) internal override onlyOwner {}

    /**
     * @notice Get implementation version
     * @return version The current version
     */
    function getVersion() external pure returns (string memory) {
        return VERSION;
    }
}