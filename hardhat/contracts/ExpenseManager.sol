// SPDX-License-Identifier: MIT
pragma solidity ^0.8.19;

import "@openzeppelin/contracts-upgradeable/access/OwnableUpgradeable.sol";
import "@openzeppelin/contracts-upgradeable/proxy/utils/Initializable.sol";
import "@openzeppelin/contracts-upgradeable/proxy/utils/UUPSUpgradeable.sol";
import "@openzeppelin/contracts-upgradeable/security/PausableUpgradeable.sol";
import "@openzeppelin/contracts-upgradeable/security/ReentrancyGuardUpgradeable.sol";
import "./SettleCoin.sol";

/**
 * @title ExpenseManager
 * @dev UUPS Upgradeable contract for managing group expenses and settlements
 * @notice This contract handles group expense creation, splitting, and settlement tracking
 */
contract ExpenseManager is 
    Initializable,
    OwnableUpgradeable,
    PausableUpgradeable,
    UUPSUpgradeable,
    ReentrancyGuardUpgradeable
{
    /// @notice Version of the contract
    string public constant VERSION = "1.0.0";
    
    /// @notice SettleCoin contract interface
    SettleCoin public settleCoin;
    
    /// @notice Structure for group expenses
    struct GroupExpense {
        uint256 id;
        address creator;
        string description;
        uint256 totalAmount;
        address[] members;
        mapping(address => uint256) memberShares;
        mapping(address => bool) hasPaid;
        mapping(address => uint256) amountOwed;
        uint256 createdAt;
        bool isActive;
        bool isSettled;
        string category;
        string metadata; // JSON string for additional data
    }
    
    /// @notice Structure for expense groups
    struct ExpenseGroup {
        uint256 id;
        string name;
        address admin;
        address[] members;
        mapping(address => bool) isMember;
        mapping(address => bool) isAdmin;
        uint256[] expenseIds;
        uint256 createdAt;
        bool isActive;
        uint256 minTrustLevel;
        uint256 maxExpenseAmount;
    }
    
    /// @notice Structure for settlements between users
    struct UserSettlement {
        address from;
        address to;
        uint256 amount;
        uint256 expenseId;
        uint256 settlementId; // From SettleCoin contract
        bool isCompleted;
        uint256 createdAt;
    }
    
    /// @notice Mapping from expense ID to expense details
    mapping(uint256 => GroupExpense) public groupExpenses;
    
    /// @notice Mapping from group ID to group details
    mapping(uint256 => ExpenseGroup) public expenseGroups;
    
    /// @notice Mapping from user to their expense IDs
    mapping(address => uint256[]) public userExpenses;
    
    /// @notice Mapping from user to their group IDs
    mapping(address => uint256[]) public userGroups;
    
    /// @notice Mapping for user settlements
    mapping(bytes32 => UserSettlement) public userSettlements;
    
    /// @notice Counter for expense IDs
    uint256 public nextExpenseId;
    
    /// @notice Counter for group IDs
    uint256 public nextGroupId;
    
    /// @notice Total number of expenses created
    uint256 public totalExpenses;
    
    /// @notice Total number of groups created
    uint256 public totalGroups;
    
    /// @notice Total amount managed by the contract
    uint256 public totalAmountManaged;
    
    /// @notice Maximum number of members in a group
    uint256 public maxGroupMembers;
    
    /// @notice Maximum expense amount for trust level restrictions
    uint256 public maxExpenseAmount;

    /// @notice Events
    event GroupExpenseCreated(
        uint256 indexed expenseId,
        address indexed creator,
        uint256 totalAmount,
        address[] members
    );
    
    event ExpenseGroupCreated(
        uint256 indexed groupId,
        string name,
        address indexed admin,
        address[] members
    );
    
    event MemberAddedToGroup(
        uint256 indexed groupId,
        address indexed member,
        address indexed addedBy
    );
    
    event MemberRemovedFromGroup(
        uint256 indexed groupId,
        address indexed member,
        address indexed removedBy
    );
    
    event ExpenseShared(
        uint256 indexed expenseId,
        address indexed member,
        uint256 shareAmount
    );
    
    event ExpensePaymentMade(
        uint256 indexed expenseId,
        address indexed payer,
        uint256 amount
    );
    
    event SettlementRequested(
        bytes32 indexed settlementKey,
        address indexed from,
        address indexed to,
        uint256 amount,
        uint256 expenseId
    );
    
    event SettlementCompleted(
        bytes32 indexed settlementKey,
        uint256 indexed settleCoinSettlementId
    );
    
    event ExpenseSettled(
        uint256 indexed expenseId
    );

    /// @notice Custom errors
    error InvalidAmount();
    error InvalidMembers();
    error NotGroupMember();
    error NotGroupAdmin();
    error ExpenseNotFound();
    error GroupNotFound();
    error ExpenseAlreadySettled();
    error InsufficientTrustLevel();
    error MaxMembersExceeded();
    error AlreadyPaid();
    error InvalidShareDistribution();
    error UnauthorizedAccess();

    /// @custom:oz-upgrades-unsafe-allow constructor
    constructor() {
        _disableInitializers();
    }

    /**
     * @notice Initialize the contract
     * @param _initialOwner Address of the initial owner
     * @param _settleCoinAddress Address of the SettleCoin contract
     */
    function initialize(
        address _initialOwner,
        address _settleCoinAddress
    ) public initializer {
        __Ownable_init();
        __Pausable_init();
        __UUPSUpgradeable_init();
        __ReentrancyGuard_init();
        
        _transferOwnership(_initialOwner);
        
        settleCoin = SettleCoin(_settleCoinAddress);
        nextExpenseId = 1;
        nextGroupId = 1;
        maxGroupMembers = 50;
        maxExpenseAmount = 100000 * 100; // ₹1,00,000 (scaled by 100)
    }

    /**
     * @notice Create a new expense group
     * @param _name Name of the group
     * @param _members Initial members of the group
     * @param _minTrustLevel Minimum trust level required to join
     * @param _maxExpenseAmount Maximum expense amount for the group
     * @return groupId The ID of the created group
     */
    function createExpenseGroup(
        string memory _name,
        address[] memory _members,
        uint256 _minTrustLevel,
        uint256 _maxExpenseAmount
    ) external whenNotPaused returns (uint256) {
        if (_members.length == 0 || _members.length > maxGroupMembers) revert InvalidMembers();
        if (_maxExpenseAmount > maxExpenseAmount) revert InvalidAmount();
        
        // Check if creator meets minimum trust level
        if (settleCoin.getUserTrustLevel(msg.sender) < _minTrustLevel) {
            revert InsufficientTrustLevel();
        }
        
        uint256 groupId = nextGroupId++;
        ExpenseGroup storage group = expenseGroups[groupId];
        
        group.id = groupId;
        group.name = _name;
        group.admin = msg.sender;
        group.createdAt = block.timestamp;
        group.isActive = true;
        group.minTrustLevel = _minTrustLevel;
        group.maxExpenseAmount = _maxExpenseAmount;
        
        // Add admin as first member
        group.members.push(msg.sender);
        group.isMember[msg.sender] = true;
        group.isAdmin[msg.sender] = true;
        userGroups[msg.sender].push(groupId);
        
        // Add other members if they meet trust level requirements
        for (uint256 i = 0; i < _members.length; i++) {
            if (_members[i] != msg.sender && _members[i] != address(0)) {
                if (settleCoin.getUserTrustLevel(_members[i]) >= _minTrustLevel) {
                    group.members.push(_members[i]);
                    group.isMember[_members[i]] = true;
                    userGroups[_members[i]].push(groupId);
                }
            }
        }
        
        totalGroups++;
        
        emit ExpenseGroupCreated(groupId, _name, msg.sender, group.members);
        
        return groupId;
    }

    /**
     * @notice Create a new group expense
     * @param _groupId ID of the group (0 for ad-hoc expense)
     * @param _description Description of the expense
     * @param _totalAmount Total amount of the expense (in INR scaled by 100)
     * @param _members Members involved in the expense
     * @param _shares Share amounts for each member (must sum to _totalAmount)
     * @param _category Category of the expense
     * @return expenseId The ID of the created expense
     */
    function createGroupExpense(
        uint256 _groupId,
        string memory _description,
        uint256 _totalAmount,
        address[] memory _members,
        uint256[] memory _shares,
        string memory _category
    ) external whenNotPaused nonReentrant returns (uint256) {
        if (_totalAmount == 0) revert InvalidAmount();
        if (_members.length == 0 || _members.length != _shares.length) revert InvalidMembers();
        
        // Validate shares sum to total amount
        uint256 sharesSum = 0;
        for (uint256 i = 0; i < _shares.length; i++) {
            sharesSum += _shares[i];
        }
        if (sharesSum != _totalAmount) revert InvalidShareDistribution();
        
        // Check group membership and trust level if this is a group expense
        if (_groupId > 0) {
            ExpenseGroup storage group = expenseGroups[_groupId];
            if (group.id == 0) revert GroupNotFound();
            if (!group.isMember[msg.sender]) revert NotGroupMember();
            if (_totalAmount > group.maxExpenseAmount) revert InvalidAmount();
            
            // Verify all members are in the group and meet trust level
            for (uint256 i = 0; i < _members.length; i++) {
                if (!group.isMember[_members[i]]) revert NotGroupMember();
                if (settleCoin.getUserTrustLevel(_members[i]) < group.minTrustLevel) {
                    revert InsufficientTrustLevel();
                }
            }
        } else {
            // For ad-hoc expenses, check if all members can handle the expense amount
            for (uint256 i = 0; i < _members.length; i++) {
                if (!settleCoin.canJoinExpensiveGroup(_members[i], _totalAmount)) {
                    revert InsufficientTrustLevel();
                }
            }
        }
        
        uint256 expenseId = nextExpenseId++;
        GroupExpense storage expense = groupExpenses[expenseId];
        
        expense.id = expenseId;
        expense.creator = msg.sender;
        expense.description = _description;
        expense.totalAmount = _totalAmount;
        expense.members = _members;
        expense.createdAt = block.timestamp;
        expense.isActive = true;
        expense.isSettled = false;
        expense.category = _category;
        
        // Set member shares and amounts owed
        for (uint256 i = 0; i < _members.length; i++) {
            expense.memberShares[_members[i]] = _shares[i];
            expense.amountOwed[_members[i]] = _shares[i];
            expense.hasPaid[_members[i]] = false;
            
            userExpenses[_members[i]].push(expenseId);
            
            emit ExpenseShared(expenseId, _members[i], _shares[i]);
        }
        
        // Add to group if applicable
        if (_groupId > 0) {
            expenseGroups[_groupId].expenseIds.push(expenseId);
        }
        
        totalExpenses++;
        totalAmountManaged += _totalAmount;
        
        emit GroupExpenseCreated(expenseId, msg.sender, _totalAmount, _members);
        
        return expenseId;
    }

    /**
     * @notice Mark an expense as paid by the caller
     * @param _expenseId ID of the expense
     */
    function markExpenseAsPaid(uint256 _expenseId) external whenNotPaused nonReentrant {
        GroupExpense storage expense = groupExpenses[_expenseId];
        if (expense.id == 0) revert ExpenseNotFound();
        if (expense.isSettled) revert ExpenseAlreadySettled();
        if (expense.hasPaid[msg.sender]) revert AlreadyPaid();
        
        // Check if the caller is a member of this expense
        bool isMember = false;
        for (uint256 i = 0; i < expense.members.length; i++) {
            if (expense.members[i] == msg.sender) {
                isMember = true;
                break;
            }
        }
        if (!isMember) revert NotGroupMember();
        
        expense.hasPaid[msg.sender] = true;
        
        emit ExpensePaymentMade(_expenseId, msg.sender, expense.memberShares[msg.sender]);
        
        // Check if all members have paid
        bool allPaid = true;
        for (uint256 i = 0; i < expense.members.length; i++) {
            if (!expense.hasPaid[expense.members[i]]) {
                allPaid = false;
                break;
            }
        }
        
        if (allPaid) {
            expense.isSettled = true;
            emit ExpenseSettled(_expenseId);
        }
    }

    /**
     * @notice Create settlement requests for an expense
     * @param _expenseId ID of the expense to settle
     */
    function createSettlementRequests(uint256 _expenseId) external whenNotPaused nonReentrant {
        GroupExpense storage expense = groupExpenses[_expenseId];
        if (expense.id == 0) revert ExpenseNotFound();
        if (expense.isSettled) revert ExpenseAlreadySettled();
        
        // Only expense creator or group admin can trigger settlements
        bool canSettle = (expense.creator == msg.sender);
        if (!canSettle) {
            // Check if caller is admin of any group this expense belongs to
            for (uint256 i = 1; i <= totalGroups; i++) {
                ExpenseGroup storage group = expenseGroups[i];
                if (group.isAdmin[msg.sender]) {
                    for (uint256 j = 0; j < group.expenseIds.length; j++) {
                        if (group.expenseIds[j] == _expenseId) {
                            canSettle = true;
                            break;
                        }
                    }
                    if (canSettle) break;
                }
            }
        }
        if (!canSettle) revert UnauthorizedAccess();
        
        // Create settlements for unpaid members
        for (uint256 i = 0; i < expense.members.length; i++) {
            address member = expense.members[i];
            if (!expense.hasPaid[member] && expense.amountOwed[member] > 0) {
                
                // Create settlement request in SettleCoin contract
                uint256 settlementId = settleCoin.createSettlement(
                    member,
                    expense.amountOwed[member]
                );
                
                // Track the settlement
                bytes32 settlementKey = keccak256(abi.encodePacked(_expenseId, expense.creator, member));
                userSettlements[settlementKey] = UserSettlement({
                    from: expense.creator,
                    to: member,
                    amount: expense.amountOwed[member],
                    expenseId: _expenseId,
                    settlementId: settlementId,
                    isCompleted: false,
                    createdAt: block.timestamp
                });
                
                emit SettlementRequested(settlementKey, expense.creator, member, expense.amountOwed[member], _expenseId);
            }
        }
    }

    /**
     * @notice Complete a settlement (called when SettleCoin settlement is completed)
     * @param _expenseId ID of the expense
     * @param _payer Address of the payer
     */
    function completeSettlement(uint256 _expenseId, address _payer) external whenNotPaused {
        GroupExpense storage expense = groupExpenses[_expenseId];
        if (expense.id == 0) revert ExpenseNotFound();
        
        bytes32 settlementKey = keccak256(abi.encodePacked(_expenseId, expense.creator, _payer));
        UserSettlement storage settlement = userSettlements[settlementKey];
        
        if (settlement.isCompleted) return; // Already completed
        
        settlement.isCompleted = true;
        expense.hasPaid[_payer] = true;
        
        emit SettlementCompleted(settlementKey, settlement.settlementId);
        
        // Check if all members have paid
        bool allPaid = true;
        for (uint256 i = 0; i < expense.members.length; i++) {
            if (!expense.hasPaid[expense.members[i]]) {
                allPaid = false;
                break;
            }
        }
        
        if (allPaid) {
            expense.isSettled = true;
            emit ExpenseSettled(_expenseId);
        }
    }

    /**
     * @notice Add member to an expense group
     * @param _groupId ID of the group
     * @param _member Address of the member to add
     */
    function addMemberToGroup(uint256 _groupId, address _member) external whenNotPaused {
        ExpenseGroup storage group = expenseGroups[_groupId];
        if (group.id == 0) revert GroupNotFound();
        if (!group.isAdmin[msg.sender]) revert NotGroupAdmin();
        if (group.isMember[_member]) return; // Already a member
        if (group.members.length >= maxGroupMembers) revert MaxMembersExceeded();
        
        // Check trust level
        if (settleCoin.getUserTrustLevel(_member) < group.minTrustLevel) {
            revert InsufficientTrustLevel();
        }
        
        group.members.push(_member);
        group.isMember[_member] = true;
        userGroups[_member].push(_groupId);
        
        emit MemberAddedToGroup(_groupId, _member, msg.sender);
    }

    /**
     * @notice Remove member from an expense group
     * @param _groupId ID of the group
     * @param _member Address of the member to remove
     */
    function removeMemberFromGroup(uint256 _groupId, address _member) external whenNotPaused {
        ExpenseGroup storage group = expenseGroups[_groupId];
        if (group.id == 0) revert GroupNotFound();
        if (!group.isAdmin[msg.sender] && msg.sender != _member) revert NotGroupAdmin();
        if (!group.isMember[_member]) revert NotGroupMember();
        
        group.isMember[_member] = false;
        group.isAdmin[_member] = false;
        
        // Remove from members array
        for (uint256 i = 0; i < group.members.length; i++) {
            if (group.members[i] == _member) {
                group.members[i] = group.members[group.members.length - 1];
                group.members.pop();
                break;
            }
        }
        
        // Remove from user's groups
        uint256[] storage userGroupList = userGroups[_member];
        for (uint256 i = 0; i < userGroupList.length; i++) {
            if (userGroupList[i] == _groupId) {
                userGroupList[i] = userGroupList[userGroupList.length - 1];
                userGroupList.pop();
                break;
            }
        }
        
        emit MemberRemovedFromGroup(_groupId, _member, msg.sender);
    }

    // ==================== VIEW FUNCTIONS ====================

    /**
     * @notice Get expense details
     * @param _expenseId ID of the expense
     */
    function getExpense(uint256 _expenseId) external view returns (
        uint256 id,
        address creator,
        string memory description,
        uint256 totalAmount,
        address[] memory members,
        uint256 createdAt,
        bool isActive,
        bool isSettled,
        string memory category
    ) {
        GroupExpense storage expense = groupExpenses[_expenseId];
        return (
            expense.id,
            expense.creator,
            expense.description,
            expense.totalAmount,
            expense.members,
            expense.createdAt,
            expense.isActive,
            expense.isSettled,
            expense.category
        );
    }

    /**
     * @notice Get member's share in an expense
     * @param _expenseId ID of the expense
     * @param _member Address of the member
     */
    function getMemberExpenseDetails(uint256 _expenseId, address _member) external view returns (
        uint256 share,
        uint256 amountOwed,
        bool hasPaid
    ) {
        GroupExpense storage expense = groupExpenses[_expenseId];
        return (
            expense.memberShares[_member],
            expense.amountOwed[_member],
            expense.hasPaid[_member]
        );
    }

    /**
     * @notice Get group details
     * @param _groupId ID of the group
     */
    function getGroup(uint256 _groupId) external view returns (
        uint256 id,
        string memory name,
        address admin,
        address[] memory members,
        uint256[] memory expenseIds,
        uint256 createdAt,
        bool isActive,
        uint256 minTrustLevel,
        uint256 groupMaxExpenseAmount
    ) {
        ExpenseGroup storage group = expenseGroups[_groupId];
        return (
            group.id,
            group.name,
            group.admin,
            group.members,
            group.expenseIds,
            group.createdAt,
            group.isActive,
            group.minTrustLevel,
            group.maxExpenseAmount
        );
    }

    /**
     * @notice Get user's expenses
     * @param _user Address of the user
     * @return Array of expense IDs
     */
    function getUserExpenses(address _user) external view returns (uint256[] memory) {
        return userExpenses[_user];
    }

    /**
     * @notice Get user's groups
     * @param _user Address of the user
     * @return Array of group IDs
     */
    function getUserGroups(address _user) external view returns (uint256[] memory) {
        return userGroups[_user];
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
     * @notice Update maximum group members
     * @param _newMax New maximum number of members
     */
    function updateMaxGroupMembers(uint256 _newMax) external onlyOwner {
        maxGroupMembers = _newMax;
    }

    /**
     * @notice Update maximum expense amount
     * @param _newMax New maximum expense amount
     */
    function updateMaxExpenseAmount(uint256 _newMax) external onlyOwner {
        maxExpenseAmount = _newMax;
    }

    /**
     * @notice Update SettleCoin contract address
     * @param _newAddress New SettleCoin contract address
     */
    function updateSettleCoinAddress(address _newAddress) external onlyOwner {
        settleCoin = SettleCoin(_newAddress);
    }

    // ==================== UUPS UPGRADE FUNCTIONS ====================

    /**
     * @notice Authorize upgrade (only owner)
     */
    function _authorizeUpgrade(address newImplementation) internal override onlyOwner {}

    /**
     * @notice Get implementation version
     */
    function getVersion() external pure returns (string memory) {
        return VERSION;
    }
}