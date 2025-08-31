// Core Types for FinVoice Application

export interface User {
  id: string;
  email: string;
  username: string;
  firstName: string;
  lastName: string;
  role: 'user' | 'admin' | 'premium';
  walletAddress?: string;
  location?: string;
  isPremium: boolean;
  profileImage?: string;
  phoneNumber?: string;
  preferences: UserPreferences;
  createdAt: string;
  lastLoginAt?: string;
}

export interface UserPreferences {
  theme: 'light' | 'dark' | 'auto';
  language: string;
  currency: string;
  voiceSettings: VoiceSettings;
  notifications: NotificationSettings;
  privacy: PrivacySettings;
}

export interface VoiceSettings {
  voice: 'alloy' | 'echo' | 'fable' | 'onyx' | 'nova' | 'shimmer';
  speed: number;
  enabled: boolean;
  autoPlay: boolean;
}

export interface NotificationSettings {
  email: boolean;
  sms: boolean;
  push: boolean;
  marketing: boolean;
  security: boolean;
}

export interface PrivacySettings {
  dataSharing: boolean;
  analytics: boolean;
  personalization: boolean;
}

export interface AuthState {
  isAuthenticated: boolean;
  user: User | null;
  token: string | null;
  isLoading: boolean;
}

export interface LoginCredentials {
  email: string;
  password: string;
  rememberMe?: boolean;
}

export interface RegisterData {
  email: string;
  username: string;
  password: string;
  firstName: string;
  lastName: string;
  phoneNumber?: string;
  agreeToTerms: boolean;
}

export interface AuthResponse {
  success: boolean;
  user?: User;
  tokens?: {
    access_token: string;
    refresh_token: string;
    expires_in: number;
  };
  error?: string;
  message?: string;
}

// Voice & Multimodal Types
export interface VoiceMessage {
  id: string;
  text: string;
  type: 'user' | 'ai' | 'system';
  timestamp: Date;
  audioUrl?: string;
  transcription?: string;
  confidence?: number;
  actions?: MessageAction[];
  attachments?: MessageAttachment[];
  metadata?: Record<string, any>;
}

export interface MessageAction {
  id: string;
  type: 'order' | 'payment' | 'booking' | 'settlement' | 'query';
  label: string;
  data: Record<string, any>;
  requiresConfirmation: boolean;
  status: 'pending' | 'completed' | 'failed' | 'cancelled';
}

export interface MessageAttachment {
  id: string;
  type: 'image' | 'audio' | 'document' | 'link';
  url: string;
  name: string;
  size?: number;
  mimeType?: string;
}

// Commerce Types
export interface Product {
  id: string;
  name: string;
  description: string;
  price: number;
  imageUrl: string;
  rating: number;
  reviewCount: number;
  category: string;
  merchant: Merchant;
  inStock: boolean;
  discount?: Discount;
}

export interface Merchant {
  id: string;
  name: string;
  type: 'restaurant' | 'store' | 'service';
  rating: number;
  deliveryTime: string;
  minimumOrder?: number;
  deliveryFee?: number;
  location: Location;
}

export interface Location {
  address: string;
  city: string;
  state: string;
  pincode: string;
  coordinates?: {
    lat: number;
    lng: number;
  };
}

export interface Discount {
  type: 'percentage' | 'fixed';
  value: number;
  description: string;
  validUntil?: string;
}

export interface Order {
  id: string;
  userId: string;
  merchant: Merchant;
  items: OrderItem[];
  status: OrderStatus;
  totalAmount: number;
  discountAmount?: number;
  deliveryFee?: number;
  taxes?: number;
  paymentMethod: PaymentMethod;
  deliveryAddress: Location;
  estimatedDelivery: string;
  actualDelivery?: string;
  tracking?: TrackingInfo;
  createdAt: string;
  updatedAt: string;
}

export interface OrderItem {
  productId: string;
  name: string;
  quantity: number;
  price: number;
  customizations?: string[];
  notes?: string;
}

export type OrderStatus = 
  | 'pending' 
  | 'confirmed' 
  | 'preparing' 
  | 'ready' 
  | 'picked_up' 
  | 'delivered' 
  | 'cancelled';

export interface TrackingInfo {
  currentStatus: OrderStatus;
  statusHistory: StatusUpdate[];
  deliveryAgent?: DeliveryAgent;
  estimatedArrival?: string;
  liveLocation?: {
    lat: number;
    lng: number;
    lastUpdated: string;
  };
}

export interface StatusUpdate {
  status: OrderStatus;
  timestamp: string;
  message: string;
}

export interface DeliveryAgent {
  id: string;
  name: string;
  phone: string;
  rating: number;
  vehicleType: string;
}

// Group & Expense Management Types
export interface Group {
  id: string;
  name: string;
  description?: string;
  createdBy: string;
  members: GroupMember[];
  totalExpenses: number;
  settledAmount: number;
  pendingAmount: number;
  currency: string;
  settings: GroupSettings;
  createdAt: string;
  updatedAt: string;
}

export interface GroupMember {
  userId: string;
  user: User;
  role: 'admin' | 'member';
  balance: number; // positive means owed to them, negative means they owe
  joinedAt: string;
  status: 'active' | 'inactive' | 'pending';
  wallet_address?: string; // Optional wallet address for blockchain features
}

export interface GroupSettings {
  autoSettle: boolean;
  settlementThreshold: number;
  allowNonMembers: boolean;
  requireApproval: boolean;
  currency: string;
}

export interface Expense {
  id: string;
  groupId: string;
  title: string;
  description?: string;
  amount: number;
  currency: string;
  category: ExpenseCategory;
  paidBy: string;
  splitMethod: SplitMethod;
  splitDetails: ExpenseSplit[];
  receipts: string[];
  status: ExpenseStatus;
  settlementId?: string;
  createdAt: string;
  updatedAt: string;
}

export type ExpenseCategory = 
  | 'food' 
  | 'transport' 
  | 'shopping' 
  | 'entertainment' 
  | 'utilities' 
  | 'travel' 
  | 'healthcare' 
  | 'other';

export type SplitMethod = 'equal' | 'exact' | 'percentage' | 'shares';

export interface ExpenseSplit {
  userId: string;
  amount: number;
  percentage?: number;
  shares?: number;
  paid: boolean;
  paidAt?: string;
}

export type ExpenseStatus = 'pending' | 'partially_settled' | 'settled' | 'cancelled';

// Payment & Blockchain Types
export interface PaymentMethod {
  id: string;
  type: 'upi' | 'card' | 'wallet' | 'crypto' | 'bank_transfer';
  name: string;
  details: Record<string, any>;
  isDefault: boolean;
  isVerified: boolean;
}

export interface Transaction {
  id: string;
  userId: string;
  type: 'payment' | 'receipt' | 'settlement' | 'reward';
  amount: number;
  currency: string;
  status: TransactionStatus;
  description: string;
  category: ExpenseCategory;
  paymentMethod: PaymentMethod;
  merchant?: Merchant;
  orderId?: string;
  expenseId?: string;
  settlementId?: string;
  blockchainTxHash?: string;
  settlRewards?: number;
  metadata?: Record<string, any>;
  createdAt: string;
  updatedAt: string;
}

export type TransactionStatus = 
  | 'pending' 
  | 'processing' 
  | 'completed' 
  | 'failed' 
  | 'cancelled' 
  | 'refunded';

export interface BlockchainAccount {
  address: string;
  balance: string;
  settlBalance: string;
  stakingBalance: string;
  rewardsClaimed: string;
  totalVolume: string;
  transactionCount: number;
  reputationScore: number;
  tier: BlockchainTier;
  trustLevel: number;
}

export type BlockchainTier = 'bronze' | 'silver' | 'gold' | 'platinum' | 'diamond';

export interface SettlementProof {
  id: string;
  userId: string;
  transactionId: string;
  proofData: Record<string, any>;
  validatorSignatures: string[];
  blockchainTxHash?: string;
  settlReward: number;
  status: 'pending' | 'verified' | 'rejected';
  createdAt: string;
  verifiedAt?: string;
}

// Analytics Types
export interface SpendingAnalytics {
  totalSpent: number;
  monthlySpending: MonthlySpending[];
  categoryBreakdown: CategorySpending[];
  dailySpending: DailySpending[];
  budgetStatus: BudgetStatus[];
  trends: SpendingTrends;
  insights: AIInsight[];
  goals: FinancialGoal[];
}

export interface MonthlySpending {
  month: string;
  amount: number;
  categories: Record<string, number>;
}

export interface CategorySpending {
  category: ExpenseCategory;
  amount: number;
  percentage: number;
  transactions: number;
  avgAmount: number;
}

export interface DailySpending {
  date: string;
  amount: number;
  transactions: number;
  categories: Record<string, number>;
}

export interface BudgetStatus {
  category: ExpenseCategory;
  budgetAmount: number;
  spentAmount: number;
  remainingAmount: number;
  percentage: number;
  status: 'on_track' | 'warning' | 'exceeded';
}

export interface SpendingTrends {
  totalTrend: number; // percentage change
  categoryTrends: Record<string, number>;
  monthlyGrowth: number;
  averageDaily: number;
}

export interface AIInsight {
  id: string;
  type: 'tip' | 'warning' | 'opportunity' | 'achievement';
  severity: 'low' | 'medium' | 'high';
  title: string;
  message: string;
  category?: ExpenseCategory;
  amountImpact?: number;
  confidence: number;
  actionable: boolean;
  actions?: string[];
  createdAt: string;
}

export interface FinancialGoal {
  id: string;
  userId: string;
  title: string;
  description?: string;
  targetAmount: number;
  currentAmount: number;
  category: ExpenseCategory;
  deadline: string;
  status: 'active' | 'completed' | 'paused' | 'cancelled';
  priority: 'low' | 'medium' | 'high';
  createdAt: string;
  updatedAt: string;
}

// Security Types
export interface SecurityStatus {
  score: number;
  threats: SecurityThreat[];
  recommendations: SecurityRecommendation[];
  activeSessions: SecuritySession[];
  recentEvents: SecurityEvent[];
}

export interface SecurityThreat {
  id: string;
  type: 'suspicious_login' | 'unusual_spending' | 'data_breach' | 'malware';
  severity: 'low' | 'medium' | 'high' | 'critical';
  description: string;
  detectedAt: string;
  status: 'active' | 'resolved' | 'investigating';
  actions: string[];
}

export interface SecurityRecommendation {
  id: string;
  type: 'password' | 'two_factor' | 'device' | 'privacy';
  title: string;
  description: string;
  priority: 'low' | 'medium' | 'high';
  implemented: boolean;
}

export interface SecuritySession {
  id: string;
  deviceInfo: DeviceInfo;
  location: string;
  ipAddress: string;
  createdAt: string;
  lastAccessedAt: string;
  status: 'active' | 'expired';
  trusted: boolean;
}

export interface DeviceInfo {
  type: 'desktop' | 'mobile' | 'tablet';
  os: string;
  browser: string;
  fingerprint: string;
}

export interface SecurityEvent {
  id: string;
  type: 'login' | 'logout' | 'password_change' | 'payment' | 'suspicious_activity';
  description: string;
  metadata: Record<string, any>;
  timestamp: string;
  severity: 'info' | 'warning' | 'error';
}

// Notification Types
export interface NotificationMessage {
  id: string;
  type: 'success' | 'error' | 'warning' | 'info';
  title?: string;
  message: string;
  duration?: number;
  actions?: NotificationAction[];
  persistent?: boolean;
  createdAt: string;
}

export interface NotificationAction {
  label: string;
  action: () => void;
  style?: 'primary' | 'secondary';
}

// API Response Types
export interface ApiResponse<T = any> {
  success: boolean;
  data?: T;
  error?: string;
  message?: string;
  code?: string;
  timestamp?: string;
}

export interface PaginatedResponse<T> {
  data: T[];
  pagination: {
    page: number;
    limit: number;
    total: number;
    totalPages: number;
    hasNext: boolean;
    hasPrev: boolean;
  };
}

// Form Types
export interface FormValidation {
  isValid: boolean;
  errors: Record<string, string>;
  touched: Record<string, boolean>;
}

export interface FormState<T> {
  data: T;
  validation: FormValidation;
  isSubmitting: boolean;
  isDirty: boolean;
}

// UI Component Types
export interface TabPanel {
  value: any;
  index: any;
  children: React.ReactNode;
}

export interface DataTableColumn<T> {
  key: keyof T;
  label: string;
  sortable?: boolean;
  filterable?: boolean;
  render?: (value: any, row: T) => React.ReactNode;
  width?: string | number;
}

export interface DataTableProps<T> {
  data: T[];
  columns: DataTableColumn<T>[];
  loading?: boolean;
  pagination?: boolean;
  searchable?: boolean;
  selectable?: boolean;
  onRowClick?: (row: T) => void;
  onSelectionChange?: (selected: T[]) => void;
}

// Settings Types
export interface AppSettings {
  appearance: AppearanceSettings;
  notifications: NotificationSettings;
  privacy: PrivacySettings;
  payment: PaymentSettings;
  voice: VoiceSettings;
  advanced: AdvancedSettings;
}

export interface AppearanceSettings {
  theme: 'light' | 'dark' | 'auto';
  language: string;
  fontSize: 'small' | 'medium' | 'large';
  currency: string;
  dateFormat: string;
  timezone: string;
}

export interface PaymentSettings {
  defaultMethod: string;
  autoConfirm: boolean;
  spendingLimits: Record<string, number>;
  budgetAlerts: boolean;
  cryptoEnabled: boolean;
}

export interface AdvancedSettings {
  developerMode: boolean;
  debugLogs: boolean;
  experimentalFeatures: boolean;
  dataSync: boolean;
  offline: boolean;
}

export default {};