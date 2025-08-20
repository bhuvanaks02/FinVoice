// SPDX-License-Identifier: MIT
pragma solidity ^0.8.19;

import "@openzeppelin/contracts-upgradeable/governance/GovernorUpgradeable.sol";
import "@openzeppelin/contracts-upgradeable/governance/extensions/GovernorCountingSimpleUpgradeable.sol";
import "@openzeppelin/contracts-upgradeable/governance/extensions/GovernorVotesUpgradeable.sol";
import "@openzeppelin/contracts-upgradeable/governance/extensions/GovernorVotesQuorumFractionUpgradeable.sol";
import "@openzeppelin/contracts-upgradeable/governance/extensions/GovernorTimelockControlUpgradeable.sol";
import "@openzeppelin/contracts-upgradeable/governance/extensions/GovernorSettingsUpgradeable.sol";
import "@openzeppelin/contracts-upgradeable/proxy/utils/Initializable.sol";
import "@openzeppelin/contracts-upgradeable/proxy/utils/UUPSUpgradeable.sol";
import "@openzeppelin/contracts-upgradeable/access/OwnableUpgradeable.sol";
import "@openzeppelin/contracts-upgradeable/governance/utils/IVotesUpgradeable.sol";
import "./SettleCoin.sol";

/**
 * @title FinVoiceGovernance
 * @dev Governance contract for FinVoice DAO using SettleCoin as voting token
 * Implements OpenZeppelin Governor with timelock, voting, and quorum features
 */
contract FinVoiceGovernance is 
    Initializable,
    GovernorUpgradeable,
    GovernorSettingsUpgradeable,
    GovernorCountingSimpleUpgradeable,
    GovernorVotesUpgradeable,
    GovernorVotesQuorumFractionUpgradeable,
    GovernorTimelockControlUpgradeable,
    UUPSUpgradeable,
    OwnableUpgradeable
{
    // Custom proposal types for FinVoice ecosystem
    enum ProposalType {
        General,            // General governance proposal
        ParameterChange,    // Change system parameters
        TrustLevelUpdate,   // Update trust level requirements
        FeatureRequest,     // New feature implementation
        BugFix,            // Bug fix prioritization
        PartnershipVote,   // Partnership decisions
        TreasurySpend,     // Treasury fund allocation
        Emergency          // Emergency protocol changes
    }
    
    // Enhanced proposal structure with metadata
    struct ProposalMetadata {
        uint256 proposalId;
        ProposalType proposalType;
        string title;
        string description;
        string category;
        address proposer;
        uint256 requestedAmount; // For treasury proposals
        address beneficiary;     // For treasury proposals
        string[] tags;
        uint256 priority;        // 1-5 scale
        bool isExecutable;
        mapping(address => bool) hasVoted;
        mapping(address => uint8) voteChoice; // 0=Against, 1=For, 2=Abstain
        uint256 totalVotingPower;
    }
    
    // Voting delegation with categories
    struct VotingDelegation {
        address delegate;
        ProposalType[] categories; // Categories for which this delegation applies
        uint256 delegatedAmount;
        uint256 timestamp;
        bool isActive;
    }
    
    // Voter profile for enhanced governance
    struct VoterProfile {
        uint256 totalProposalsVoted;
        uint256 proposalsCreated;
        uint256 delegatedVotingPower;
        uint256 ownVotingPower;
        uint256 lastVoteTimestamp;
        uint256 participationScore;
        bool isDelegate;
        bool isVerified;
        string[] expertiseAreas;
    }
    
    // State variables
    SettleCoin public settleCoin;
    
    // Enhanced governance data
    mapping(uint256 => ProposalMetadata) public proposalMetadata;
    mapping(address => VoterProfile) public voterProfiles;
    mapping(address => mapping(ProposalType => VotingDelegation)) public votingDelegations;
    mapping(ProposalType => uint256) public categoryQuorums; // Custom quorums per category
    mapping(address => mapping(uint256 => bool)) public hasVotedOnProposal;
    
    // Governance configuration
    uint256 public minimumStakeForDelegate; // Minimum stake to become delegate
    uint256 public participationRewardRate; // Rewards for active participation
    uint256 public proposalCreationReward; // Rewards for creating proposals
    
    // Statistics and metrics
    uint256 public totalProposalsCreated;
    uint256 public totalVoterParticipation;
    uint256 public averageParticipationRate;
    uint256 public treasuryBalance;
    
    // Emergency governance
    address public emergencyCouncil;
    mapping(address => bool) public emergencyMembers;
    uint256 public emergencyQuorum;
    
    // Events
    event ProposalCreatedWithMetadata(
        uint256 indexed proposalId,
        ProposalType indexed proposalType,
        string title,
        address indexed proposer
    );
    
    event VoteCastWithReason(
        address indexed voter,
        uint256 indexed proposalId,
        uint8 support,
        uint256 weight,
        string reason
    );
    
    event DelegationCreated(
        address indexed delegator,
        address indexed delegate,
        ProposalType[] categories,
        uint256 amount
    );
    
    event DelegationRevoked(
        address indexed delegator,
        address indexed delegate,
        ProposalType category
    );
    
    event VoterProfileUpdated(
        address indexed voter,
        uint256 participationScore
    );
    
    event EmergencyActionExecuted(
        address indexed executor,
        string action
    );
    
    event TreasuryFundsAllocated(
        uint256 indexed proposalId,
        address beneficiary,
        uint256 amount
    );
    
    /// @custom:oz-upgrades-unsafe-allow constructor
    constructor() {
        _disableInitializers();
    }
    
    function initialize(
        IVotesUpgradeable _token,
        TimelockControllerUpgradeable _timelock,
        address _initialOwner,
        address _emergencyCouncil
    ) public initializer {
        __Governor_init("FinVoice Governance");
        __GovernorSettings_init(
            7200, /* 1 day voting delay */
            50400, /* 1 week voting period */
            1000e18 /* 1000 SETL proposal threshold */
        );
        __GovernorCountingSimple_init();
        __GovernorVotes_init(_token);
        __GovernorVotesQuorumFraction_init(4); // 4% quorum
        __GovernorTimelockControl_init(_timelock);
        __UUPSUpgradeable_init();
        __Ownable_init();
        
        _transferOwnership(_initialOwner);
        
        settleCoin = SettleCoin(address(_token));
        emergencyCouncil = _emergencyCouncil;
        
        // Initialize governance parameters
        minimumStakeForDelegate = 5000e18; // 5000 SETL tokens
        participationRewardRate = 10e18; // 10 SETL per vote
        proposalCreationReward = 100e18; // 100 SETL per proposal
        emergencyQuorum = 3; // Require 3 emergency council members
        
        // Initialize category-specific quorums
        categoryQuorums[ProposalType.General] = 4; // 4%
        categoryQuorums[ProposalType.ParameterChange] = 6; // 6%
        categoryQuorums[ProposalType.TrustLevelUpdate] = 5; // 5%
        categoryQuorums[ProposalType.FeatureRequest] = 3; // 3%
        categoryQuorums[ProposalType.BugFix] = 2; // 2%
        categoryQuorums[ProposalType.PartnershipVote] = 5; // 5%
        categoryQuorums[ProposalType.TreasurySpend] = 8; // 8%
        categoryQuorums[ProposalType.Emergency] = 10; // 10%
        
        // Add initial emergency council members
        emergencyMembers[_emergencyCouncil] = true;
        emergencyMembers[_initialOwner] = true;
    }
    
    /**
     * @dev Create a new proposal with enhanced metadata
     */
    function proposeWithMetadata(
        address[] memory targets,
        uint256[] memory values,
        bytes[] memory calldatas,
        string memory description,
        ProposalType proposalType,
        string memory title,
        string memory category,
        uint256 priority,
        bool isExecutable
    ) public returns (uint256) {
        // Check voting power requirement
        require(getVotes(msg.sender, block.number - 1) >= proposalThreshold(), "Insufficient voting power");
        
        // Create the proposal
        uint256 proposalId = propose(targets, values, calldatas, description);
        
        // Store metadata
        ProposalMetadata storage metadata = proposalMetadata[proposalId];
        metadata.proposalId = proposalId;
        metadata.proposalType = proposalType;
        metadata.title = title;
        metadata.description = description;
        metadata.category = category;
        metadata.proposer = msg.sender;
        metadata.priority = priority;
        metadata.isExecutable = isExecutable;
        
        // Update statistics
        totalProposalsCreated++;
        
        // Reward proposal creation
        if (address(settleCoin) != address(0) && proposalCreationReward > 0) {
            settleCoin.transfer(msg.sender, proposalCreationReward);
        }
        
        emit ProposalCreatedWithMetadata(proposalId, proposalType, title, msg.sender);
        
        return proposalId;
    }
    
    /**
     * @dev Enhanced voting with reason and delegation support
     */
    function castVoteWithReasonAndParams(
        uint256 proposalId,
        uint8 support,
        string calldata reason,
        bytes memory params
    ) public virtual override(IGovernorUpgradeable, GovernorUpgradeable) returns (uint256) {
        address voter = msg.sender;
        
        // Check if voter has already voted
        require(!hasVotedOnProposal[voter][proposalId], "Already voted");
        
        // Get voting power including delegated votes
        uint256 totalWeight = _getVotingPowerWithDelegation(voter, proposalId);
        
        // Cast the vote
        uint256 weight = _castVote(proposalId, voter, support, reason, params);
        
        // Update metadata
        ProposalMetadata storage metadata = proposalMetadata[proposalId];
        metadata.hasVoted[voter] = true;
        metadata.voteChoice[voter] = support;
        metadata.totalVotingPower += weight;
        
        // Update voter profile
        VoterProfile storage profile = voterProfiles[voter];
        profile.totalProposalsVoted++;
        profile.lastVoteTimestamp = block.timestamp;
        _updateParticipationScore(voter);
        
        // Mark as voted to prevent double voting
        hasVotedOnProposal[voter][proposalId] = true;
        
        // Reward participation
        if (address(settleCoin) != address(0) && participationRewardRate > 0) {
            settleCoin.transfer(voter, participationRewardRate);
        }
        
        emit VoteCastWithReason(voter, proposalId, support, weight, reason);
        
        return weight;
    }
    
    /**
     * @dev Delegate voting power for specific categories
     */
    function delegateByCategory(
        address delegate,
        ProposalType[] memory categories,
        uint256 amount
    ) external {
        require(delegate != address(0), "Invalid delegate");
        require(delegate != msg.sender, "Cannot delegate to self");
        require(amount > 0, "Amount must be positive");
        require(settleCoin.balanceOf(msg.sender) >= amount, "Insufficient balance");
        require(voterProfiles[delegate].isDelegate, "Address not registered as delegate");
        
        for (uint256 i = 0; i < categories.length; i++) {
            VotingDelegation storage delegation = votingDelegations[msg.sender][categories[i]];
            
            // If already delegated, revoke previous delegation
            if (delegation.isActive) {
                _revokeDelegation(msg.sender, categories[i]);
            }
            
            delegation.delegate = delegate;
            delegation.categories = categories;
            delegation.delegatedAmount = amount;
            delegation.timestamp = block.timestamp;
            delegation.isActive = true;
        }
        
        // Transfer tokens to escrow (delegate contract holds them)
        settleCoin.transferFrom(msg.sender, address(this), amount);
        
        // Update profiles
        voterProfiles[msg.sender].delegatedVotingPower += amount;
        voterProfiles[delegate].delegatedVotingPower += amount;
        
        emit DelegationCreated(msg.sender, delegate, categories, amount);
    }
    
    /**
     * @dev Revoke delegation for a specific category
     */
    function revokeDelegation(ProposalType category) external {
        _revokeDelegation(msg.sender, category);
    }
    
    /**
     * @dev Register as a delegate
     */
    function registerAsDelegate(string[] memory expertiseAreas) external {
        require(settleCoin.balanceOf(msg.sender) >= minimumStakeForDelegate, "Insufficient stake");
        require(settleCoin.getUserTrustLevel(msg.sender) >= 2, "Minimum Gold trust level required");
        
        VoterProfile storage profile = voterProfiles[msg.sender];
        profile.isDelegate = true;
        profile.expertiseAreas = expertiseAreas;
        profile.isVerified = true;
    }
    
    /**
     * @dev Execute emergency action (requires emergency council)
     */
    function executeEmergencyAction(
        address target,
        uint256 value,
        bytes memory data,
        string memory description
    ) external {
        require(emergencyMembers[msg.sender], "Not emergency council member");
        
        // For emergency actions, we bypass normal timelock
        (bool success, ) = target.call{value: value}(data);
        require(success, "Emergency action failed");
        
        emit EmergencyActionExecuted(msg.sender, description);
    }
    
    /**
     * @dev Get voting power including delegated votes
     */
    function _getVotingPowerWithDelegation(address voter, uint256 proposalId) internal view returns (uint256) {
        uint256 baseVotingPower = getVotes(voter, proposalSnapshot(proposalId));
        uint256 delegatedPower = 0;
        
        ProposalMetadata storage metadata = proposalMetadata[proposalId];
        
        // Add delegated voting power for this proposal type
        // Implementation would iterate through all delegations to this voter
        // for the specific proposal category
        
        return baseVotingPower + delegatedPower;
    }
    
    /**
     * @dev Update participation score based on voting activity
     */
    function _updateParticipationScore(address voter) internal {
        VoterProfile storage profile = voterProfiles[voter];
        
        // Calculate participation score based on various factors
        uint256 baseScore = profile.totalProposalsVoted * 10;
        uint256 proposalBonus = profile.proposalsCreated * 25;
        uint256 delegationBonus = profile.isDelegate ? 100 : 0;
        uint256 trustBonus = settleCoin.getUserTrustLevel(voter) * 20;
        
        profile.participationScore = baseScore + proposalBonus + delegationBonus + trustBonus;
        
        emit VoterProfileUpdated(voter, profile.participationScore);
    }
    
    /**
     * @dev Internal function to revoke delegation
     */
    function _revokeDelegation(address delegator, ProposalType category) internal {
        VotingDelegation storage delegation = votingDelegations[delegator][category];
        require(delegation.isActive, "No active delegation");
        
        address delegate = delegation.delegate;
        uint256 amount = delegation.delegatedAmount;
        
        delegation.isActive = false;
        
        // Return tokens to delegator
        settleCoin.transfer(delegator, amount);
        
        // Update profiles
        voterProfiles[delegator].delegatedVotingPower -= amount;
        voterProfiles[delegate].delegatedVotingPower -= amount;
        
        emit DelegationRevoked(delegator, delegate, category);
    }
    
    /**
     * @dev Override quorum to use category-specific quorums
     */
    function quorum(uint256 proposalId) public view virtual override(IGovernorUpgradeable, GovernorVotesQuorumFractionUpgradeable) returns (uint256) {
        ProposalMetadata storage metadata = proposalMetadata[proposalId];
        uint256 categoryQuorum = categoryQuorums[metadata.proposalType];
        
        if (categoryQuorum > 0) {
            return (token.getPastTotalSupply(proposalSnapshot(proposalId)) * categoryQuorum) / 100;
        }
        
        return super.quorum(proposalId);
    }
    
    /**
     * @dev Get proposal metadata
     */
    function getProposalMetadata(uint256 proposalId) external view returns (
        ProposalType proposalType,
        string memory title,
        string memory description,
        string memory category,
        address proposer,
        uint256 requestedAmount,
        address beneficiary,
        uint256 priority,
        bool isExecutable
    ) {
        ProposalMetadata storage metadata = proposalMetadata[proposalId];
        return (
            metadata.proposalType,
            metadata.title,
            metadata.description,
            metadata.category,
            metadata.proposer,
            metadata.requestedAmount,
            metadata.beneficiary,
            metadata.priority,
            metadata.isExecutable
        );
    }
    
    /**
     * @dev Get voter profile information
     */
    function getVoterProfile(address voter) external view returns (VoterProfile memory) {
        return voterProfiles[voter];
    }
    
    /**
     * @dev Get governance statistics
     */
    function getGovernanceStats() external view returns (
        uint256 _totalProposals,
        uint256 _totalVoters,
        uint256 _averageParticipation,
        uint256 _treasuryBalance
    ) {
        return (
            totalProposalsCreated,
            totalVoterParticipation,
            averageParticipationRate,
            treasuryBalance
        );
    }
    
    // Admin functions
    function updateProposalThreshold(uint256 newThreshold) external onlyOwner {
        _setProposalThreshold(newThreshold);
    }
    
    function updateCategoryQuorum(ProposalType category, uint256 newQuorum) external onlyOwner {
        categoryQuorums[category] = newQuorum;
    }
    
    function addEmergencyMember(address member) external onlyOwner {
        emergencyMembers[member] = true;
    }
    
    function removeEmergencyMember(address member) external onlyOwner {
        emergencyMembers[member] = false;
    }
    
    function updateRewardRates(uint256 participationRate, uint256 creationRate) external onlyOwner {
        participationRewardRate = participationRate;
        proposalCreationReward = creationRate;
    }
    
    // Required overrides
    function votingDelay() public view override(IGovernorUpgradeable, GovernorSettingsUpgradeable) returns (uint256) {
        return super.votingDelay();
    }
    
    function votingPeriod() public view override(IGovernorUpgradeable, GovernorSettingsUpgradeable) returns (uint256) {
        return super.votingPeriod();
    }
    
    function proposalThreshold() public view override(GovernorUpgradeable, GovernorSettingsUpgradeable) returns (uint256) {
        return super.proposalThreshold();
    }
    
    function state(uint256 proposalId) public view virtual override(GovernorUpgradeable, GovernorTimelockControlUpgradeable) returns (ProposalState) {
        return super.state(proposalId);
    }
    
    function _execute(
        uint256 proposalId,
        address[] memory targets,
        uint256[] memory values,
        bytes[] memory calldatas,
        bytes32 descriptionHash
    ) internal override(GovernorUpgradeable, GovernorTimelockControlUpgradeable) {
        super._execute(proposalId, targets, values, calldatas, descriptionHash);
    }
    
    function _cancel(
        address[] memory targets,
        uint256[] memory values,
        bytes[] memory calldatas,
        bytes32 descriptionHash
    ) internal override(GovernorUpgradeable, GovernorTimelockControlUpgradeable) returns (uint256) {
        return super._cancel(targets, values, calldatas, descriptionHash);
    }
    
    function _executor() internal view override(GovernorUpgradeable, GovernorTimelockControlUpgradeable) returns (address) {
        return super._executor();
    }
    
    function supportsInterface(bytes4 interfaceId)
        public
        view
        override(GovernorUpgradeable, GovernorTimelockControlUpgradeable)
        returns (bool)
    {
        return super.supportsInterface(interfaceId);
    }
    
    function _authorizeUpgrade(address newImplementation) internal override onlyOwner {}
    
    function version() public view virtual override(IGovernorUpgradeable, GovernorUpgradeable) returns (string memory) {
        return "1.0.0";
    }
}