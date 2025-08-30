// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "@openzeppelin/contracts/token/ERC20/ERC20.sol";
import "@openzeppelin/contracts/token/ERC20/extensions/ERC20Burnable.sol";
import "@openzeppelin/contracts/access/Ownable.sol";
import "@openzeppelin/contracts/security/Pausable.sol";
import "@openzeppelin/contracts/security/ReentrancyGuard.sol";

/**
 * @title SETCToken
 * @dev Settle Coin (SETC) - Settlement-first token for group expense management
 * 
 * Features:
 * - Initial supply: 100,000 SETC
 * - Mintable for settlement rewards (with diminishing multipliers)
 * - Burnable for defaults and DEX trading fees
 * - Pausable for emergency situations
 * - Stakeable for expense participation
 */
contract SETCToken is ERC20, ERC20Burnable, Ownable, Pausable, ReentrancyGuard {
    // Token economics constants
    uint256 public constant INITIAL_SUPPLY = 100_000 * 10**18; // 100,000 SETC
    uint256 public constant MAX_SUPPLY = 1_000_000 * 10**18; // 1M SETC max supply
    
    // Settlement multiplier mechanics
    uint256 public baseMultiplier = 1500; // 1.5x base multiplier (basis points)
    uint256 public multiplierDecayRate = 10; // Decay rate per settlement between users
    uint256 public constant MIN_MULTIPLIER = 100; // 0.1x minimum multiplier
    uint256 public constant MAX_MULTIPLIER = 2000; // 2.0x maximum multiplier
    
    // Burn mechanics
    uint256 public constant SETTLEMENT_BURN_RATE = 100; // 1% burn rate (basis points)
    uint256 public constant DEX_BURN_RATE = 20; // 0.2% burn rate (basis points)
    
    // Authorized contracts
    mapping(address => bool) public authorizedMinters;
    mapping(address => bool) public authorizedBurners;
    
    // Settlement tracking for diminishing returns
    mapping(address => mapping(address => uint256)) public settlementCount;
    
    // Events
    event SettlementReward(address indexed user, uint256 amount, uint256 multiplier);
    event SettlementBurn(uint256 amount, string reason);
    event MultiplierUpdated(uint256 newBaseMultiplier);
    event AuthorizedMinterAdded(address indexed minter);
    event AuthorizedBurnerAdded(address indexed burner);
    
    constructor() ERC20("Settle Coin", "SETC") {
        // Mint initial supply to owner for distribution
        _mint(msg.sender, INITIAL_SUPPLY);
    }
    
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
    ) external onlyAuthorizedMinter whenNotPaused {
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
     * @dev Burn tokens for settlements, defaults, or DEX fees
     * @param amount Amount to burn
     * @param reason Reason for burning
     */
    function burnForSettlement(uint256 amount, string calldata reason) 
        external 
        onlyAuthorizedBurner 
        whenNotPaused 
    {
        _burn(msg.sender, amount);
        emit SettlementBurn(amount, reason);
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
    
    /**
     * @dev Add authorized minter (settlement contract)
     */
    function addAuthorizedMinter(address minter) external onlyOwner {
        authorizedMinters[minter] = true;
        emit AuthorizedMinterAdded(minter);
    }
    
    /**
     * @dev Add authorized burner (settlement/DEX contract)
     */
    function addAuthorizedBurner(address burner) external onlyOwner {
        authorizedBurners[burner] = true;
        emit AuthorizedBurnerAdded(burner);
    }
    
    /**
     * @dev Remove authorized minter
     */
    function removeAuthorizedMinter(address minter) external onlyOwner {
        authorizedMinters[minter] = false;
    }
    
    /**
     * @dev Remove authorized burner
     */
    function removeAuthorizedBurner(address burner) external onlyOwner {
        authorizedBurners[burner] = false;
    }
    
    /**
     * @dev Update base multiplier
     */
    function updateBaseMultiplier(uint256 newMultiplier) external onlyOwner {
        require(newMultiplier >= MIN_MULTIPLIER && newMultiplier <= MAX_MULTIPLIER, "Invalid multiplier");
        baseMultiplier = newMultiplier;
        emit MultiplierUpdated(newMultiplier);
    }
    
    /**
     * @dev Pause contract
     */
    function pause() external onlyOwner {
        _pause();
    }
    
    /**
     * @dev Unpause contract
     */
    function unpause() external onlyOwner {
        _unpause();
    }
    
    /**
     * @dev Override _beforeTokenTransfer to add pause functionality
     */
    function _beforeTokenTransfer(
        address from,
        address to,
        uint256 amount
    ) internal virtual override {
        super._beforeTokenTransfer(from, to, amount);
        require(!paused(), "Token transfers paused");
    }
    
    // Modifiers
    modifier onlyAuthorizedMinter() {
        require(authorizedMinters[msg.sender] || msg.sender == owner(), "Not authorized to mint");
        _;
    }
    
    modifier onlyAuthorizedBurner() {
        require(authorizedBurners[msg.sender] || msg.sender == owner(), "Not authorized to burn");
        _;
    }
}