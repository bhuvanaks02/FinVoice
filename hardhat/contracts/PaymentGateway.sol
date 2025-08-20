// SPDX-License-Identifier: MIT
pragma solidity ^0.8.19;

import "@openzeppelin/contracts-upgradeable/access/OwnableUpgradeable.sol";
import "@openzeppelin/contracts-upgradeable/proxy/utils/Initializable.sol";
import "@openzeppelin/contracts-upgradeable/proxy/utils/UUPSUpgradeable.sol";
import "@openzeppelin/contracts-upgradeable/security/ReentrancyGuardUpgradeable.sol";
import "@openzeppelin/contracts-upgradeable/security/PausableUpgradeable.sol";
import "./SettleCoin.sol";

/**
 * @title PaymentGateway
 * @dev UUPS Upgradeable contract for handling payments through various gateways
 * Integrates with Razorpay, UPI, and other payment providers
 */
contract PaymentGateway is 
    Initializable,
    OwnableUpgradeable,
    PausableUpgradeable,
    UUPSUpgradeable,
    ReentrancyGuardUpgradeable
{
    // Payment methods supported
    enum PaymentMethod { UPI, Card, NetBanking, Wallet, Crypto }
    
    // Payment status tracking
    enum PaymentStatus { Pending, Completed, Failed, Refunded, Disputed }
    
    // Payment transaction structure
    struct PaymentTransaction {
        uint256 id;
        address payer;
        address payee;
        uint256 amount;
        PaymentMethod method;
        PaymentStatus status;
        string gatewayTxnId;
        string gatewayReference;
        uint256 createdAt;
        uint256 completedAt;
        uint256 feeAmount;
        string metadata;
        bool isSettlementPayment;
        uint256 settlementId;
    }
    
    // Gateway configuration
    struct GatewayConfig {
        string name;
        bool isActive;
        uint256 feePercentage; // Basis points (100 = 1%)
        uint256 minAmount;
        uint256 maxAmount;
        mapping(PaymentMethod => bool) supportedMethods;
        address gatewayAddress;
        string apiEndpoint;
    }
    
    // Merchant configuration for gateway integration
    struct MerchantConfig {
        string merchantId;
        string apiKey;
        string secretKey;
        bool isVerified;
        uint256 dailyLimit;
        uint256 monthlyLimit;
        uint256 dailyProcessed;
        uint256 monthlyProcessed;
        uint256 lastResetDay;
        uint256 lastResetMonth;
    }
    
    // UPI specific configuration
    struct UPIConfig {
        string vpa; // Virtual Payment Address
        string merchantCode;
        string merchantName;
        bool isActive;
        uint256 qrCodeVersion;
    }
    
    // Refund request structure
    struct RefundRequest {
        uint256 txnId;
        uint256 refundAmount;
        string reason;
        address requestedBy;
        uint256 requestedAt;
        PaymentStatus status;
        string gatewayRefundId;
    }
    
    // State variables
    SettleCoin public settleCoin;
    
    // Mappings
    mapping(uint256 => PaymentTransaction) public transactions;
    mapping(string => GatewayConfig) public gateways;
    mapping(address => MerchantConfig) public merchants;
    mapping(string => UPIConfig) public upiConfigs;
    mapping(uint256 => RefundRequest) public refundRequests;
    mapping(address => uint256[]) public userTransactions;
    mapping(string => uint256) public gatewayTxnToId;
    
    // Counters
    uint256 public nextTxnId;
    uint256 public nextRefundId;
    
    // Configuration
    uint256 public defaultFeePercentage; // 250 = 2.5%
    uint256 public maxTransactionAmount;
    uint256 public minTransactionAmount;
    address public feeCollector;
    
    // Statistics
    uint256 public totalTransactions;
    uint256 public totalVolume;
    uint256 public totalFees;
    uint256 public successfulTransactions;
    uint256 public failedTransactions;
    
    // Events
    event PaymentInitiated(
        uint256 indexed txnId,
        address indexed payer,
        address indexed payee,
        uint256 amount,
        PaymentMethod method
    );
    
    event PaymentCompleted(
        uint256 indexed txnId,
        string gatewayTxnId,
        uint256 feeAmount
    );
    
    event PaymentFailed(
        uint256 indexed txnId,
        string reason
    );
    
    event RefundInitiated(
        uint256 indexed refundId,
        uint256 indexed txnId,
        uint256 amount
    );
    
    event RefundCompleted(
        uint256 indexed refundId,
        string gatewayRefundId
    );
    
    event GatewayConfigured(
        string indexed gatewayName,
        address gatewayAddress
    );
    
    event MerchantRegistered(
        address indexed merchant,
        string merchantId
    );
    
    /// @custom:oz-upgrades-unsafe-allow constructor
    constructor() {
        _disableInitializers();
    }
    
    function initialize(
        address _settleCoin,
        address _initialOwner,
        address _feeCollector
    ) public initializer {
        __Ownable_init();
        __Pausable_init();
        __UUPSUpgradeable_init();
        __ReentrancyGuard_init();
        
        _transferOwnership(_initialOwner);
        
        settleCoin = SettleCoin(_settleCoin);
        feeCollector = _feeCollector;
        
        // Initialize configuration
        nextTxnId = 1;
        nextRefundId = 1;
        defaultFeePercentage = 250; // 2.5%
        maxTransactionAmount = 500000 * 100; // ₹5,00,000
        minTransactionAmount = 100; // ₹1.00
        
        // Configure default gateways
        _initializeDefaultGateways();
    }
    
    /**
     * @dev Initialize default payment gateways
     */
    function _initializeDefaultGateways() internal {
        // Razorpay configuration
        GatewayConfig storage razorpay = gateways["razorpay"];
        razorpay.name = "Razorpay";
        razorpay.isActive = true;
        razorpay.feePercentage = 200; // 2%
        razorpay.minAmount = 100; // ₹1
        razorpay.maxAmount = 500000 * 100; // ₹5,00,000
        razorpay.gatewayAddress = address(0);
        razorpay.apiEndpoint = "https://api.razorpay.com/v1/";
        razorpay.supportedMethods[PaymentMethod.UPI] = true;
        razorpay.supportedMethods[PaymentMethod.Card] = true;
        razorpay.supportedMethods[PaymentMethod.NetBanking] = true;
        razorpay.supportedMethods[PaymentMethod.Wallet] = true;
        
        // UPI configuration
        GatewayConfig storage upi = gateways["upi"];
        upi.name = "UPI Direct";
        upi.isActive = true;
        upi.feePercentage = 0; // No fee for UPI
        upi.minAmount = 100; // ₹1
        upi.maxAmount = 100000 * 100; // ₹1,00,000
        upi.supportedMethods[PaymentMethod.UPI] = true;
    }
    
    /**
     * @dev Initiate a payment transaction
     */
    function initiatePayment(
        address _payee,
        uint256 _amount,
        PaymentMethod _method,
        string memory _gatewayName,
        string memory _metadata,
        bool _isSettlementPayment,
        uint256 _settlementId
    ) external whenNotPaused nonReentrant returns (uint256) {
        require(_payee != address(0), "Invalid payee");
        require(_amount >= minTransactionAmount, "Amount too small");
        require(_amount <= maxTransactionAmount, "Amount too large");
        
        GatewayConfig storage gateway = gateways[_gatewayName];
        require(gateway.isActive, "Gateway not active");
        require(gateway.supportedMethods[_method], "Payment method not supported");
        require(_amount >= gateway.minAmount && _amount <= gateway.maxAmount, "Amount out of gateway limits");
        
        uint256 txnId = nextTxnId++;
        
        // Calculate fee
        uint256 feeAmount = (_amount * gateway.feePercentage) / 10000;
        
        transactions[txnId] = PaymentTransaction({
            id: txnId,
            payer: msg.sender,
            payee: _payee,
            amount: _amount,
            method: _method,
            status: PaymentStatus.Pending,
            gatewayTxnId: "",
            gatewayReference: "",
            createdAt: block.timestamp,
            completedAt: 0,
            feeAmount: feeAmount,
            metadata: _metadata,
            isSettlementPayment: _isSettlementPayment,
            settlementId: _settlementId
        });
        
        userTransactions[msg.sender].push(txnId);
        userTransactions[_payee].push(txnId);
        
        totalTransactions++;
        
        emit PaymentInitiated(txnId, msg.sender, _payee, _amount, _method);
        
        return txnId;
    }
    
    /**
     * @dev Complete a payment transaction (called by gateway or oracle)
     */
    function completePayment(
        uint256 _txnId,
        string memory _gatewayTxnId,
        string memory _gatewayReference
    ) external onlyOwner {
        PaymentTransaction storage txn = transactions[_txnId];
        require(txn.status == PaymentStatus.Pending, "Transaction not pending");
        
        txn.status = PaymentStatus.Completed;
        txn.gatewayTxnId = _gatewayTxnId;
        txn.gatewayReference = _gatewayReference;
        txn.completedAt = block.timestamp;
        
        // Update statistics
        successfulTransactions++;
        totalVolume += txn.amount;
        totalFees += txn.feeAmount;
        
        // If this is a settlement payment, complete the settlement
        if (txn.isSettlementPayment && txn.settlementId > 0) {
            // Integrate with SettleCoin to complete settlement
            settleCoin.completeSettlement(txn.settlementId);
        }
        
        gatewayTxnToId[_gatewayTxnId] = _txnId;
        
        emit PaymentCompleted(_txnId, _gatewayTxnId, txn.feeAmount);
    }
    
    /**
     * @dev Mark payment as failed
     */
    function failPayment(
        uint256 _txnId,
        string memory _reason
    ) external onlyOwner {
        PaymentTransaction storage txn = transactions[_txnId];
        require(txn.status == PaymentStatus.Pending, "Transaction not pending");
        
        txn.status = PaymentStatus.Failed;
        
        failedTransactions++;
        
        emit PaymentFailed(_txnId, _reason);
    }
    
    /**
     * @dev Initiate refund for a transaction
     */
    function initiateRefund(
        uint256 _txnId,
        uint256 _refundAmount,
        string memory _reason
    ) external whenNotPaused returns (uint256) {
        PaymentTransaction storage txn = transactions[_txnId];
        require(txn.status == PaymentStatus.Completed, "Transaction not completed");
        require(msg.sender == txn.payer || msg.sender == txn.payee || msg.sender == owner(), "Unauthorized");
        require(_refundAmount > 0 && _refundAmount <= txn.amount, "Invalid refund amount");
        
        uint256 refundId = nextRefundId++;
        
        refundRequests[refundId] = RefundRequest({
            txnId: _txnId,
            refundAmount: _refundAmount,
            reason: _reason,
            requestedBy: msg.sender,
            requestedAt: block.timestamp,
            status: PaymentStatus.Pending,
            gatewayRefundId: ""
        });
        
        emit RefundInitiated(refundId, _txnId, _refundAmount);
        
        return refundId;
    }
    
    /**
     * @dev Complete refund processing
     */
    function completeRefund(
        uint256 _refundId,
        string memory _gatewayRefundId
    ) external onlyOwner {
        RefundRequest storage refund = refundRequests[_refundId];
        require(refund.status == PaymentStatus.Pending, "Refund not pending");
        
        refund.status = PaymentStatus.Completed;
        refund.gatewayRefundId = _gatewayRefundId;
        
        // Update original transaction if full refund
        PaymentTransaction storage txn = transactions[refund.txnId];
        if (refund.refundAmount == txn.amount) {
            txn.status = PaymentStatus.Refunded;
        }
        
        emit RefundCompleted(_refundId, _gatewayRefundId);
    }
    
    /**
     * @dev Register merchant for gateway access
     */
    function registerMerchant(
        address _merchant,
        string memory _merchantId,
        string memory _apiKey,
        uint256 _dailyLimit,
        uint256 _monthlyLimit
    ) external onlyOwner {
        merchants[_merchant] = MerchantConfig({
            merchantId: _merchantId,
            apiKey: _apiKey,
            secretKey: "",
            isVerified: true,
            dailyLimit: _dailyLimit,
            monthlyLimit: _monthlyLimit,
            dailyProcessed: 0,
            monthlyProcessed: 0,
            lastResetDay: block.timestamp / 1 days,
            lastResetMonth: block.timestamp / 30 days
        });
        
        emit MerchantRegistered(_merchant, _merchantId);
    }
    
    /**
     * @dev Configure UPI settings
     */
    function configureUPI(
        string memory _identifier,
        string memory _vpa,
        string memory _merchantCode,
        string memory _merchantName
    ) external onlyOwner {
        upiConfigs[_identifier] = UPIConfig({
            vpa: _vpa,
            merchantCode: _merchantCode,
            merchantName: _merchantName,
            isActive: true,
            qrCodeVersion: 1
        });
    }
    
    /**
     * @dev Generate UPI payment URL
     */
    function generateUPIURL(
        string memory _upiId,
        uint256 _amount,
        string memory _note
    ) external view returns (string memory) {
        UPIConfig memory config = upiConfigs[_upiId];
        require(config.isActive, "UPI config not active");
        
        // Generate UPI URL format: upi://pay?pa=VPA&pn=NAME&am=AMOUNT&cu=INR&tn=NOTE
        return string(abi.encodePacked(
            "upi://pay?pa=", config.vpa,
            "&pn=", config.merchantName,
            "&am=", _uint2str(_amount / 100), // Convert from paisa to rupees
            "&cu=INR",
            "&tn=", _note,
            "&mc=", config.merchantCode
        ));
    }
    
    /**
     * @dev Get transaction details
     */
    function getTransaction(uint256 _txnId) external view returns (
        PaymentTransaction memory transaction
    ) {
        return transactions[_txnId];
    }
    
    /**
     * @dev Get user's transaction history
     */
    function getUserTransactions(address _user) external view returns (uint256[] memory) {
        return userTransactions[_user];
    }
    
    /**
     * @dev Get payment statistics
     */
    function getPaymentStats() external view returns (
        uint256 _totalTransactions,
        uint256 _totalVolume,
        uint256 _totalFees,
        uint256 _successfulTransactions,
        uint256 _failedTransactions,
        uint256 _successRate
    ) {
        _totalTransactions = totalTransactions;
        _totalVolume = totalVolume;
        _totalFees = totalFees;
        _successfulTransactions = successfulTransactions;
        _failedTransactions = failedTransactions;
        _successRate = totalTransactions > 0 ? (successfulTransactions * 100) / totalTransactions : 0;
    }
    
    /**
     * @dev Verify payment gateway callback
     */
    function verifyGatewayCallback(
        uint256 _txnId,
        string memory _gatewayTxnId,
        string memory _signature,
        bytes32 _hash
    ) external view returns (bool) {
        // Implementation would depend on specific gateway signature verification
        // This is a placeholder for the actual verification logic
        PaymentTransaction memory txn = transactions[_txnId];
        bytes32 expectedHash = keccak256(abi.encodePacked(
            txn.amount,
            _gatewayTxnId,
            txn.payer,
            txn.payee
        ));
        
        return expectedHash == _hash;
    }
    
    /**
     * @dev Convert uint to string (helper function)
     */
    function _uint2str(uint256 _i) internal pure returns (string memory) {
        if (_i == 0) {
            return "0";
        }
        uint256 j = _i;
        uint256 len;
        while (j != 0) {
            len++;
            j /= 10;
        }
        bytes memory bstr = new bytes(len);
        uint256 k = len;
        while (_i != 0) {
            k = k - 1;
            uint8 temp = (48 + uint8(_i - _i / 10 * 10));
            bytes1 b1 = bytes1(temp);
            bstr[k] = b1;
            _i /= 10;
        }
        return string(bstr);
    }
    
    // Admin functions
    function pause() external onlyOwner {
        _pause();
    }
    
    function unpause() external onlyOwner {
        _unpause();
    }
    
    function updateFeeCollector(address _newCollector) external onlyOwner {
        feeCollector = _newCollector;
    }
    
    function updateTransactionLimits(uint256 _min, uint256 _max) external onlyOwner {
        minTransactionAmount = _min;
        maxTransactionAmount = _max;
    }
    
    function configureGateway(
        string memory _gatewayName,
        bool _isActive,
        uint256 _feePercentage,
        uint256 _minAmount,
        uint256 _maxAmount,
        address _gatewayAddress
    ) external onlyOwner {
        GatewayConfig storage gateway = gateways[_gatewayName];
        gateway.name = _gatewayName;
        gateway.isActive = _isActive;
        gateway.feePercentage = _feePercentage;
        gateway.minAmount = _minAmount;
        gateway.maxAmount = _maxAmount;
        gateway.gatewayAddress = _gatewayAddress;
        
        emit GatewayConfigured(_gatewayName, _gatewayAddress);
    }
    
    function withdrawFees() external onlyOwner {
        require(feeCollector != address(0), "Fee collector not set");
        // Implementation depends on how fees are collected (could be ETH, USDC, etc.)
    }
    
    function _authorizeUpgrade(address newImplementation) internal override onlyOwner {}
    
    function version() external pure returns (string memory) {
        return "1.0.0";
    }
}