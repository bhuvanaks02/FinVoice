import React, { useState, useEffect } from 'react';
import { getAuthToken } from '../utils/auth';
import {
  AppBar,
  Toolbar,
  Typography,
  IconButton,
  Avatar,
  Menu,
  MenuItem,
  Box,
  Badge,
  Tooltip,
  Divider,
  Chip,
} from '@mui/material';
import {
  Menu as MenuIcon,
  Notifications,
  AccountCircle,
  Settings,
  ExitToApp,
  Person,
  Security,
} from '@mui/icons-material';
import { User } from '../types';

interface NavbarProps {
  user: User | null;
  onMenuClick: () => void;
  onLogout: () => void;
}

interface BalanceData {
  total_balance: number;
  loading: boolean;
}

const Navbar: React.FC<NavbarProps> = ({ user, onMenuClick, onLogout }) => {
  const [profileMenuAnchor, setProfileMenuAnchor] = useState<null | HTMLElement>(null);
  const [notificationMenuAnchor, setNotificationMenuAnchor] = useState<null | HTMLElement>(null);
  const [balanceData, setBalanceData] = useState<BalanceData>({
    total_balance: 0,
    loading: true
  });

  // Fetch balance data
  useEffect(() => {
    if (user) {
      fetchBalanceData();
    }
  }, [user]);

  const fetchBalanceData = async () => {
    try {
      const token = getAuthToken();
      if (!token) return;

      const response = await fetch('/api/groups', {
        headers: {
          'Authorization': `Bearer ${token}`,
        },
      });

      if (response.ok) {
        const data = await response.json();
        setBalanceData({
          total_balance: data.total_balance || 0,
          loading: false
        });
      }
    } catch (error) {
      console.error('Failed to fetch balance data:', error);
      setBalanceData(prev => ({ ...prev, loading: false }));
    }
  };

  const getBalanceColor = (balance: number) => {
    if (balance > 0) return 'success'; // You are owed money
    if (balance < 0) return 'error';   // You owe money
    return 'default'; // Settled up
  };

  const getBalanceText = (balance: number) => {
    if (balance > 0) return `+₹${balance.toFixed(2)} owed`;
    if (balance < 0) return `₹${Math.abs(balance).toFixed(2)} owe`;
    return 'Settled up';
  };

  const handleProfileMenuOpen = (event: React.MouseEvent<HTMLElement>) => {
    setProfileMenuAnchor(event.currentTarget);
  };

  const handleProfileMenuClose = () => {
    setProfileMenuAnchor(null);
  };

  const handleNotificationMenuOpen = (event: React.MouseEvent<HTMLElement>) => {
    setNotificationMenuAnchor(event.currentTarget);
  };

  const handleNotificationMenuClose = () => {
    setNotificationMenuAnchor(null);
  };

  const handleProfileClick = () => {
    handleProfileMenuClose();
    window.location.href = '/profile';
  };

  const handleSettingsClick = () => {
    handleProfileMenuClose();
    window.location.href = '/settings';
  };

  const handleSecurityClick = () => {
    handleProfileMenuClose();
    window.location.href = '/security';
  };

  const handleLogoutClick = () => {
    handleProfileMenuClose();
    onLogout();
  };

  return (
    <AppBar
      position="static"
      color="transparent"
      elevation={0}
      sx={{
        borderBottom: '1px solid',
        borderColor: 'divider',
        bgcolor: 'background.paper',
      }}
    >
      <Toolbar>
        <IconButton
          edge="start"
          color="inherit"
          aria-label="menu"
          onClick={onMenuClick}
          sx={{ mr: 2, display: { sm: 'none' } }}
        >
          <MenuIcon />
        </IconButton>

        <Typography variant="h6" component="div" sx={{ flexGrow: 1, fontWeight: 600 }}>
          Welcome back, {user?.firstName || user?.username || 'User'}!
        </Typography>

        {/* Balance Display */}
        {user && !balanceData.loading && (
          <Tooltip title="Overall balance across all groups">
            <Chip
              label={getBalanceText(balanceData.total_balance)}
              color={getBalanceColor(balanceData.total_balance)}
              variant="outlined"
              size="small"
              sx={{ 
                mr: 2,
                fontWeight: 600,
                minWidth: '100px',
              }}
            />
          </Tooltip>
        )}

        <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
          {/* Notifications */}
          <Tooltip title="Notifications">
            <IconButton
              color="inherit"
              onClick={handleNotificationMenuOpen}
              aria-label="notifications"
            >
              <Badge badgeContent={3} color="error">
                <Notifications />
              </Badge>
            </IconButton>
          </Tooltip>

          {/* Profile */}
          <Tooltip title="Profile">
            <IconButton
              onClick={handleProfileMenuOpen}
              aria-label="profile"
              sx={{ ml: 1 }}
            >
              {user?.profileImage ? (
                <Avatar
                  src={user.profileImage}
                  alt={user.firstName || user.username}
                  sx={{ width: 32, height: 32 }}
                />
              ) : (
                <Avatar sx={{ width: 32, height: 32, bgcolor: 'primary.main' }}>
                  {(user?.firstName?.[0] || user?.username?.[0] || 'U').toUpperCase()}
                </Avatar>
              )}
            </IconButton>
          </Tooltip>
        </Box>
      </Toolbar>

      {/* Notifications Menu */}
      <Menu
        anchorEl={notificationMenuAnchor}
        open={Boolean(notificationMenuAnchor)}
        onClose={handleNotificationMenuClose}
        onClick={handleNotificationMenuClose}
        PaperProps={{
          elevation: 0,
          sx: {
            overflow: 'visible',
            filter: 'drop-shadow(0px 2px 8px rgba(0,0,0,0.32))',
            mt: 1.5,
            minWidth: 300,
            '& .MuiAvatar-root': {
              width: 32,
              height: 32,
              ml: -0.5,
              mr: 1,
            },
            '&:before': {
              content: '""',
              display: 'block',
              position: 'absolute',
              top: 0,
              right: 14,
              width: 10,
              height: 10,
              bgcolor: 'background.paper',
              transform: 'translateY(-50%) rotate(45deg)',
              zIndex: 0,
            },
          },
        }}
        transformOrigin={{ horizontal: 'right', vertical: 'top' }}
        anchorOrigin={{ horizontal: 'right', vertical: 'bottom' }}
      >
        <Box sx={{ px: 2, py: 1 }}>
          <Typography variant="h6" sx={{ fontWeight: 600 }}>
            Notifications
          </Typography>
        </Box>
        <Divider />
        <MenuItem>
          <Box>
            <Typography variant="body2" sx={{ fontWeight: 600 }}>
              Payment Successful
            </Typography>
            <Typography variant="caption" color="text.secondary">
              Your food order payment of ₹450 was successful
            </Typography>
          </Box>
        </MenuItem>
        <MenuItem>
          <Box>
            <Typography variant="body2" sx={{ fontWeight: 600 }}>
              SETL Tokens Earned
            </Typography>
            <Typography variant="caption" color="text.secondary">
              You earned 45 SETL tokens from your recent transactions
            </Typography>
          </Box>
        </MenuItem>
        <MenuItem>
          <Box>
            <Typography variant="body2" sx={{ fontWeight: 600 }}>
              Budget Alert
            </Typography>
            <Typography variant="caption" color="text.secondary">
              You've spent 80% of your monthly food budget
            </Typography>
          </Box>
        </MenuItem>
        <Divider />
        <MenuItem sx={{ justifyContent: 'center' }}>
          <Typography variant="body2" color="primary" sx={{ fontWeight: 600 }}>
            View All Notifications
          </Typography>
        </MenuItem>
      </Menu>

      {/* Profile Menu */}
      <Menu
        anchorEl={profileMenuAnchor}
        open={Boolean(profileMenuAnchor)}
        onClose={handleProfileMenuClose}
        onClick={handleProfileMenuClose}
        PaperProps={{
          elevation: 0,
          sx: {
            overflow: 'visible',
            filter: 'drop-shadow(0px 2px 8px rgba(0,0,0,0.32))',
            mt: 1.5,
            minWidth: 200,
            '& .MuiAvatar-root': {
              width: 32,
              height: 32,
              ml: -0.5,
              mr: 1,
            },
            '&:before': {
              content: '""',
              display: 'block',
              position: 'absolute',
              top: 0,
              right: 14,
              width: 10,
              height: 10,
              bgcolor: 'background.paper',
              transform: 'translateY(-50%) rotate(45deg)',
              zIndex: 0,
            },
          },
        }}
        transformOrigin={{ horizontal: 'right', vertical: 'top' }}
        anchorOrigin={{ horizontal: 'right', vertical: 'bottom' }}
      >
        <Box sx={{ px: 2, py: 1, borderBottom: 1, borderColor: 'divider' }}>
          <Typography variant="subtitle1" sx={{ fontWeight: 600 }}>
            {user?.firstName && user?.lastName
              ? `${user.firstName} ${user.lastName}`
              : user?.username}
          </Typography>
          <Typography variant="body2" color="text.secondary">
            {user?.email}
          </Typography>
          {user?.isPremium && (
            <Typography variant="caption" color="primary" sx={{ fontWeight: 600 }}>
              Premium Member
            </Typography>
          )}
        </Box>
        <MenuItem onClick={handleProfileClick}>
          <Person sx={{ mr: 2 }} />
          Profile
        </MenuItem>
        <MenuItem onClick={handleSettingsClick}>
          <Settings sx={{ mr: 2 }} />
          Settings
        </MenuItem>
        <MenuItem onClick={handleSecurityClick}>
          <Security sx={{ mr: 2 }} />
          Security
        </MenuItem>
        <Divider />
        <MenuItem onClick={handleLogoutClick}>
          <ExitToApp sx={{ mr: 2 }} />
          Logout
        </MenuItem>
      </Menu>
    </AppBar>
  );
};

export default Navbar;