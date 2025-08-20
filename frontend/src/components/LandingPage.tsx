import React, { useState, useEffect } from 'react'
import {
  Box,
  Container,
  Typography,
  Button,
  Grid,
  Card,
  CardContent,
  Chip,
  Avatar,
  Fab,
  useTheme,
  alpha,
  Backdrop,
  Fade,
  Modal,
  Rating,
  Stepper,
  Step,
  StepLabel,
  StepContent
} from '@mui/material'
import {
  Restaurant,
  Groups,
  AccountBalanceWallet,
  Token,
  Star,
  Mic,
  MicOff,
  PlayArrow,
  CheckCircle,
  Security,
  AutoAwesome,
  Psychology,
  Chat,
  Splitscreen,
  TrendingUp,
  MonetizationOn,
  SyncAlt,
  ArrowForward,
  VoiceChat
} from '@mui/icons-material'
import { useNavigate } from 'react-router-dom'
import { useAuthStore } from '../store/authStore'
import AuthModal from './AuthModal'
import { keyframes } from '@mui/system'

// Animations
const float = keyframes`
  0% { transform: translateY(0px) rotate(0deg); }
  50% { transform: translateY(-20px) rotate(2deg); }
  100% { transform: translateY(0px) rotate(0deg); }
`

const pulse = keyframes`
  0% { transform: scale(1); }
  50% { transform: scale(1.05); }
  100% { transform: scale(1); }
`

const slideUp = keyframes`
  0% { transform: translateY(30px); opacity: 0; }
  100% { transform: translateY(0); opacity: 1; }
`

const gradientShift = keyframes`
  0% { background-position: 0% 50%; }
  50% { background-position: 100% 50%; }
  100% { background-position: 0% 50%; }
`

interface StatCardProps {
  number: string
  label: string
  icon: React.ReactNode
  color: string
}

const StatCard: React.FC<StatCardProps> = ({ number, label, icon, color }) => {
  const [count, setCount] = useState(0)
  const finalNumber = parseInt(number.replace(/[^\d]/g, ''))

  useEffect(() => {
    const timer = setTimeout(() => {
      const increment = finalNumber / 50
      const counter = setInterval(() => {
        setCount(prev => {
          if (prev < finalNumber) {
            return Math.min(prev + increment, finalNumber)
          }
          clearInterval(counter)
          return finalNumber
        })
      }, 30)
    }, 500)

    return () => clearTimeout(timer)
  }, [finalNumber])

  return (
    <Card
      sx={{
        background: `linear-gradient(135deg, ${alpha(color, 0.1)} 0%, ${alpha(color, 0.05)} 100%)`,
        border: `1px solid ${alpha(color, 0.3)}`,
        transition: 'all 0.3s ease',
        '&:hover': {
          transform: 'scale(1.05)',
          boxShadow: `0 8px 30px ${alpha(color, 0.3)}`
        }
      }}
    >
      <CardContent sx={{ textAlign: 'center', p: 3 }}>
        <Box sx={{ color: color, mb: 1 }}>
          {icon}
        </Box>
        <Typography variant="h4" fontWeight="bold" color={color}>
          {Math.floor(count)}{number.includes('+') ? '+' : ''}
          {number.includes('M') ? 'M' : ''}
          {number.includes('K') ? 'K' : ''}
        </Typography>
        <Typography variant="body2" color="text.secondary">
          {label}
        </Typography>
      </CardContent>
    </Card>
  )
}

interface TestimonialProps {
  name: string
  role: string
  content: string
  rating: number
  avatar: string
  delay: number
}

const TestimonialCard: React.FC<TestimonialProps> = ({ name, role, content, rating, avatar, delay }) => {
  return (
    <Card
      sx={{
        background: 'linear-gradient(135deg, rgba(255,255,255,0.1) 0%, rgba(255,255,255,0.05) 100%)',
        backdropFilter: 'blur(10px)',
        border: '1px solid rgba(255,255,255,0.2)',
        animation: `${slideUp} 0.6s ease-out ${delay}s both`,
        '&:hover': {
          transform: 'translateY(-4px)',
          boxShadow: '0 12px 40px rgba(0,0,0,0.3)'
        }
      }}
    >
      <CardContent sx={{ p: 3 }}>
        <Box sx={{ display: 'flex', alignItems: 'center', mb: 2 }}>
          <Avatar 
            src={avatar} 
            sx={{ 
              width: 50, 
              height: 50, 
              mr: 2,
              border: '2px solid',
              borderColor: 'secondary.main'
            }}
          >
            {name[0]}
          </Avatar>
          <Box sx={{ flexGrow: 1 }}>
            <Typography variant="subtitle1" fontWeight="600">
              {name}
            </Typography>
            <Typography variant="body2" color="text.secondary">
              {role}
            </Typography>
            <Rating value={rating} readOnly size="small" />
          </Box>
        </Box>
        <Typography variant="body2" color="text.primary" sx={{ fontStyle: 'italic' }}>
          "{content}"
        </Typography>
      </CardContent>
    </Card>
  )
}

const LandingPage: React.FC = () => {
  const theme = useTheme()
  const navigate = useNavigate()
  const { isAuthenticated, user } = useAuthStore()
  const isConnected = false // Temporarily disabled for landing page

  const [activeStep, setActiveStep] = useState(0)
  const [demoModalOpen, setDemoModalOpen] = useState(false)
  const [isRecording, setIsRecording] = useState(false)
  const [authModalOpen, setAuthModalOpen] = useState(false)

  const testimonials = [
    {
      name: "Priya Sharma",
      role: "Product Manager, Bangalore",
      content: "FinVoice has revolutionized how I manage daily expenses. The voice interface is incredibly intuitive and the blockchain settlements are a game-changer!",
      rating: 5,
      avatar: "/api/placeholder/50/50",
      delay: 0.2
    },
    {
      name: "Arjun Patel", 
      role: "Software Engineer, Mumbai",
      content: "The AI remembers my food preferences and always suggests the perfect restaurants within my budget. Plus earning SETL tokens is a nice bonus!",
      rating: 5,
      avatar: "/api/placeholder/50/50", 
      delay: 0.4
    },
    {
      name: "Sneha Reddy",
      role: "Marketing Executive, Hyderabad", 
      content: "Group expense splitting was never this easy. The blockchain settlements ensure everyone pays on time, and the trust scores add transparency.",
      rating: 5,
      avatar: "/api/placeholder/50/50",
      delay: 0.6
    }
  ]

  const demoSteps = [
    {
      label: 'Voice Command',
      description: 'Say "Order biryani under ₹300"',
      icon: <Mic />
    },
    {
      label: 'AI Processing',
      description: 'FinVoice analyzes your request and context',
      icon: <Psychology />
    },
    {
      label: 'Smart Results',
      description: 'Get personalized restaurant recommendations',
      icon: <Restaurant />
    },
    {
      label: 'One-Click Order',
      description: 'Confirm and earn SETL tokens',
      icon: <Token />
    }
  ]

  const requireAuth = (action: () => void) => {
    if (isAuthenticated) {
      action()
    } else {
      setAuthModalOpen(true)
    }
  }

  const handleGetStarted = () => {
    requireAuth(() => navigate('/chat'))
  }

  const handleGroupsAccess = () => {
    requireAuth(() => navigate('/groups'))
  }

  const handleChatAccess = () => {
    requireAuth(() => navigate('/chat'))
  }

  const handleDemoVoice = () => {
    setIsRecording(!isRecording)
    // Mock demo recording
    setTimeout(() => {
      setIsRecording(false)
      setActiveStep(1)
      setTimeout(() => setActiveStep(2), 1500)
      setTimeout(() => setActiveStep(3), 3000)
    }, 2000)
  }

  return (
    <Box sx={{ 
      background: `
        linear-gradient(135deg, 
          ${theme.palette.background.default} 0%, 
          ${alpha(theme.palette.primary.dark, 0.1)} 25%,
          ${alpha(theme.palette.secondary.dark, 0.1)} 75%,
          ${theme.palette.background.default} 100%
        )`,
      minHeight: '100vh'
    }}>
      {/* Hero Section */}
      <Container maxWidth="lg">
        <Box sx={{ 
          py: { xs: 8, md: 12 },
          textAlign: 'center',
          position: 'relative'
        }}>
          {/* Floating Elements */}
          <Box
            sx={{
              position: 'absolute',
              top: 20,
              right: 20,
              width: 100,
              height: 100,
              borderRadius: '50%',
              background: `linear-gradient(135deg, ${theme.palette.primary.main}, ${theme.palette.secondary.main})`,
              opacity: 0.1,
              animation: `${float} 6s ease-in-out infinite`
            }}
          />
          <Box
            sx={{
              position: 'absolute',
              bottom: 20,
              left: 20,
              width: 80,
              height: 80,
              borderRadius: '30%',
              background: `linear-gradient(135deg, ${theme.palette.secondary.main}, ${theme.palette.success.main})`,
              opacity: 0.1,
              animation: `${float} 4s ease-in-out infinite 2s`
            }}
          />

          {/* Main Hero Content */}
          <Box sx={{ animation: `${slideUp} 1s ease-out` }}>
            <Chip
              icon={<AutoAwesome />}
              label="AI-Powered Voice Commerce"
              sx={{
                mb: 3,
                px: 2,
                py: 1,
                background: `linear-gradient(135deg, ${theme.palette.primary.main}, ${theme.palette.secondary.main})`,
                color: 'white',
                fontWeight: 600,
                fontSize: '0.9rem'
              }}
            />
            
            <Typography
              variant="h1"
              sx={{
                fontSize: { xs: '2.5rem', sm: '3.5rem', md: '4.5rem' },
                fontWeight: 800,
                mb: 2,
                background: `linear-gradient(135deg, ${theme.palette.primary.main}, ${theme.palette.secondary.main}, ${theme.palette.success.main})`,
                backgroundSize: '200% 200%',
                backgroundClip: 'text',
                WebkitBackgroundClip: 'text',
                color: 'transparent',
                animation: `${gradientShift} 4s ease infinite`
              }}
            >
              Voice Commerce
              <br />
              <Box component="span" sx={{ color: 'text.primary' }}>
                Reimagined
              </Box>
            </Typography>

            <Typography
              variant="h5"
              color="text.secondary"
              sx={{
                mb: 4,
                maxWidth: 600,
                mx: 'auto',
                lineHeight: 1.4,
                animation: `${slideUp} 1s ease-out 0.2s both`
              }}
            >
              Order food, book cabs, split expenses, and earn crypto tokens - all through natural voice commands powered by advanced AI.
            </Typography>

            <Box sx={{ 
              display: 'flex', 
              gap: 2, 
              justifyContent: 'center',
              flexWrap: 'wrap',
              mb: 4,
              animation: `${slideUp} 1s ease-out 0.4s both`
            }}>
              <Button
                variant="contained"
                size="large"
                onClick={handleGetStarted}
                sx={{
                  px: 4,
                  py: 1.5,
                  borderRadius: 3,
                  background: `linear-gradient(135deg, ${theme.palette.primary.main}, ${theme.palette.secondary.main})`,
                  fontSize: '1.1rem',
                  fontWeight: 600,
                  textTransform: 'none',
                  boxShadow: `0 8px 30px ${alpha(theme.palette.primary.main, 0.3)}`,
                  '&:hover': {
                    transform: 'translateY(-2px)',
                    boxShadow: `0 12px 40px ${alpha(theme.palette.primary.main, 0.4)}`
                  }
                }}
              >
                {isAuthenticated ? 'Open FinVoice' : 'Get Started Free'}
              </Button>
              
              <Button
                variant="outlined"
                size="large"
                onClick={() => setDemoModalOpen(true)}
                startIcon={<PlayArrow />}
                sx={{
                  px: 4,
                  py: 1.5,
                  borderRadius: 3,
                  fontSize: '1.1rem',
                  fontWeight: 600,
                  textTransform: 'none',
                  borderColor: alpha(theme.palette.primary.main, 0.5),
                  color: 'text.primary',
                  '&:hover': {
                    borderColor: theme.palette.primary.main,
                    background: alpha(theme.palette.primary.main, 0.1)
                  }
                }}
              >
                Watch Demo
              </Button>
            </Box>

            {/* Status Indicators */}
            <Box sx={{ 
              display: 'flex', 
              justifyContent: 'center', 
              gap: 4,
              flexWrap: 'wrap',
              animation: `${slideUp} 1s ease-out 0.6s both`
            }}>
              {isAuthenticated && (
                <Chip
                  icon={<CheckCircle />}
                  label={`Welcome back, ${user?.username}!`}
                  color="success"
                  variant="outlined"
                />
              )}
              {isConnected && (
                <Chip
                  icon={<AccountBalanceWallet />}
                  label="Wallet Connected"
                  color="primary"
                  variant="outlined"
                />
              )}
              <Chip
                icon={<Security />}
                label="Blockchain Secured"
                variant="outlined"
              />
            </Box>
          </Box>
        </Box>

        {/* Stats Section */}
        <Box sx={{ py: { xs: 6, md: 8 } }}>
          <Grid container spacing={3}>
            <Grid size={{ xs: 6, sm: 3 }}>
              <StatCard
                number="10K+"
                label="Active Users"
                icon={<Groups sx={{ fontSize: 32 }} />}
                color={theme.palette.primary.main}
              />
            </Grid>
            <Grid size={{ xs: 6, sm: 3 }}>
              <StatCard
                number="50K+"
                label="Orders Completed"
                icon={<Restaurant sx={{ fontSize: 32 }} />}
                color={theme.palette.secondary.main}
              />
            </Grid>
            <Grid size={{ xs: 6, sm: 3 }}>
              <StatCard
                number="2.5M"
                label="SETL Tokens Earned"
                icon={<Token sx={{ fontSize: 32 }} />}
                color={theme.palette.success.main}
              />
            </Grid>
            <Grid size={{ xs: 6, sm: 3 }}>
              <StatCard
                number="95"
                label="Trust Score Avg"
                icon={<Star sx={{ fontSize: 32 }} />}
                color={theme.palette.warning.main}
              />
            </Grid>
          </Grid>
        </Box>

        {/* Main Features - Group Split & Master Chat */}
        <Box sx={{ py: { xs: 6, md: 8 } }}>
          <Typography
            variant="h2"
            textAlign="center"
            sx={{
              fontSize: { xs: '2rem', md: '3rem' },
              fontWeight: 700,
              mb: 2,
              background: `linear-gradient(135deg, ${theme.palette.text.primary}, ${theme.palette.primary.main})`,
              backgroundClip: 'text',
              WebkitBackgroundClip: 'text',
              color: 'transparent'
            }}
          >
            Two Powerful Experiences
          </Typography>
          <Typography
            variant="h6"
            textAlign="center"
            color="text.secondary"
            sx={{ mb: 6, maxWidth: 800, mx: 'auto' }}
          >
            Choose your preferred way to manage expenses and commerce - through intelligent conversations or collaborative group management
          </Typography>
          
          <Grid container spacing={4} sx={{ mb: 8 }}>
            {/* Master Chat Interface */}
            <Grid size={{ xs: 12, md: 6 }}>
              <Card
                sx={{
                  height: '100%',
                  background: `linear-gradient(135deg, ${alpha(theme.palette.primary.main, 0.1)} 0%, ${alpha(theme.palette.secondary.main, 0.1)} 100%)`,
                  border: `2px solid ${alpha(theme.palette.primary.main, 0.3)}`,
                  backdropFilter: 'blur(10px)',
                  transition: 'all 0.3s cubic-bezier(0.4, 0, 0.2, 1)',
                  animation: `${slideUp} 0.6s ease-out both`,
                  cursor: 'pointer',
                  '&:hover': {
                    transform: 'translateY(-8px) scale(1.02)',
                    boxShadow: `0 20px 60px ${alpha(theme.palette.primary.main, 0.4)}`,
                    border: `2px solid ${alpha(theme.palette.primary.main, 0.6)}`,
                  }
                }}
                onClick={handleChatAccess}
              >
                <CardContent sx={{ p: 4, height: '100%', display: 'flex', flexDirection: 'column' }}>
                  <Box sx={{ display: 'flex', alignItems: 'center', mb: 3 }}>
                    <Box
                      sx={{
                        width: 80,
                        height: 80,
                        borderRadius: '20px',
                        background: `linear-gradient(135deg, ${theme.palette.primary.main}, ${theme.palette.secondary.main})`,
                        display: 'flex',
                        alignItems: 'center',
                        justifyContent: 'center',
                        mr: 3,
                        animation: `${pulse} 2s infinite ease-in-out`
                      }}
                    >
                      <Chat sx={{ color: 'white', fontSize: 40 }} />
                    </Box>
                    <Box>
                      <Typography variant="h4" fontWeight="700" gutterBottom sx={{ color: 'text.primary' }}>
                        💬 Master Chat
                      </Typography>
                      <Typography variant="subtitle1" color="text.secondary">
                        Your AI Commerce Assistant
                      </Typography>
                    </Box>
                  </Box>
                  
                  <Typography variant="body1" color="text.secondary" sx={{ mb: 3, flexGrow: 1, lineHeight: 1.6 }}>
                    Talk to FinVoice like a friend. Order food, book cabs, shop online, check your balance, and split expenses - all through natural conversation with AI that remembers your preferences and keeps you within budget.
                  </Typography>
                  
                  <Box sx={{ mb: 3 }}>
                    <Typography variant="subtitle2" sx={{ mb: 2, fontWeight: 600 }}>✨ Powered by:</Typography>
                    <Grid container spacing={1}>
                      <Grid size={{ xs: 6 }}>
                        <Chip 
                          icon={<VoiceChat />} 
                          label="Voice AI" 
                          size="small" 
                          color="primary" 
                          variant="outlined"
                        />
                      </Grid>
                      <Grid size={{ xs: 6 }}>
                        <Chip 
                          icon={<Psychology />} 
                          label="GPT-4" 
                          size="small" 
                          color="secondary" 
                          variant="outlined"
                        />
                      </Grid>
                      <Grid size={{ xs: 6 }}>
                        <Chip 
                          icon={<Token />} 
                          label="SETL Tokens" 
                          size="small" 
                          color="success" 
                          variant="outlined"
                        />
                      </Grid>
                      <Grid size={{ xs: 6 }}>
                        <Chip 
                          icon={<MonetizationOn />} 
                          label="UPI Pay" 
                          size="small" 
                          color="warning" 
                          variant="outlined"
                        />
                      </Grid>
                    </Grid>
                  </Box>
                  
                  <Button
                    variant="contained"
                    size="large"
                    endIcon={<ArrowForward />}
                    fullWidth
                    sx={{
                      py: 1.5,
                      borderRadius: 3,
                      background: `linear-gradient(135deg, ${theme.palette.primary.main}, ${theme.palette.secondary.main})`,
                      fontSize: '1.1rem',
                      fontWeight: 600,
                      textTransform: 'none',
                      '&:hover': {
                        transform: 'translateY(-2px)',
                        boxShadow: `0 8px 25px ${alpha(theme.palette.primary.main, 0.4)}`
                      }
                    }}
                  >
                    Start Chatting
                  </Button>
                </CardContent>
              </Card>
            </Grid>

            {/* Group Expense Management */}
            <Grid size={{ xs: 12, md: 6 }}>
              <Card
                sx={{
                  height: '100%',
                  background: `linear-gradient(135deg, ${alpha(theme.palette.success.main, 0.1)} 0%, ${alpha(theme.palette.warning.main, 0.1)} 100%)`,
                  border: `2px solid ${alpha(theme.palette.success.main, 0.3)}`,
                  backdropFilter: 'blur(10px)',
                  transition: 'all 0.3s cubic-bezier(0.4, 0, 0.2, 1)',
                  animation: `${slideUp} 0.6s ease-out 0.2s both`,
                  cursor: 'pointer',
                  '&:hover': {
                    transform: 'translateY(-8px) scale(1.02)',
                    boxShadow: `0 20px 60px ${alpha(theme.palette.success.main, 0.4)}`,
                    border: `2px solid ${alpha(theme.palette.success.main, 0.6)}`,
                  }
                }}
                onClick={handleGroupsAccess}
              >
                <CardContent sx={{ p: 4, height: '100%', display: 'flex', flexDirection: 'column' }}>
                  <Box sx={{ display: 'flex', alignItems: 'center', mb: 3 }}>
                    <Box
                      sx={{
                        width: 80,
                        height: 80,
                        borderRadius: '20px',
                        background: `linear-gradient(135deg, ${theme.palette.success.main}, ${theme.palette.warning.main})`,
                        display: 'flex',
                        alignItems: 'center',
                        justifyContent: 'center',
                        mr: 3,
                        animation: `${pulse} 2s infinite ease-in-out 0.5s`
                      }}
                    >
                      <Groups sx={{ color: 'white', fontSize: 40 }} />
                    </Box>
                    <Box>
                      <Typography variant="h4" fontWeight="700" gutterBottom sx={{ color: 'text.primary' }}>
                        👥 Group Split
                      </Typography>
                      <Typography variant="subtitle1" color="text.secondary">
                        Smart Expense Management
                      </Typography>
                    </Box>
                  </Box>
                  
                  <Typography variant="body1" color="text.secondary" sx={{ mb: 3, flexGrow: 1, lineHeight: 1.6 }}>
                    Create groups with friends, track shared expenses, and settle bills automatically. Earn SETL tokens for reliable payments and build trust scores that unlock premium group features for larger expenses.
                  </Typography>
                  
                  <Box sx={{ mb: 3 }}>
                    <Typography variant="subtitle2" sx={{ mb: 2, fontWeight: 600 }}>🚀 Features:</Typography>
                    <Grid container spacing={1}>
                      <Grid size={{ xs: 6 }}>
                        <Chip 
                          icon={<Splitscreen />} 
                          label="Smart Split" 
                          size="small" 
                          color="success" 
                          variant="outlined"
                        />
                      </Grid>
                      <Grid size={{ xs: 6 }}>
                        <Chip 
                          icon={<SyncAlt />} 
                          label="Auto Settle" 
                          size="small" 
                          color="info" 
                          variant="outlined"
                        />
                      </Grid>
                      <Grid size={{ xs: 6 }}>
                        <Chip 
                          icon={<TrendingUp />} 
                          label="Trust Score" 
                          size="small" 
                          color="warning" 
                          variant="outlined"
                        />
                      </Grid>
                      <Grid size={{ xs: 6 }}>
                        <Chip 
                          icon={<Security />} 
                          label="Blockchain" 
                          size="small" 
                          color="error" 
                          variant="outlined"
                        />
                      </Grid>
                    </Grid>
                  </Box>
                  
                  <Button
                    variant="contained"
                    size="large"
                    endIcon={<ArrowForward />}
                    fullWidth
                    sx={{
                      py: 1.5,
                      borderRadius: 3,
                      background: `linear-gradient(135deg, ${theme.palette.success.main}, ${theme.palette.warning.main})`,
                      fontSize: '1.1rem',
                      fontWeight: 600,
                      textTransform: 'none',
                      '&:hover': {
                        transform: 'translateY(-2px)',
                        boxShadow: `0 8px 25px ${alpha(theme.palette.success.main, 0.4)}`
                      }
                    }}
                  >
                    Manage Groups
                  </Button>
                </CardContent>
              </Card>
            </Grid>
          </Grid>
          
          {/* Quick Demo Section */}
          <Box sx={{ textAlign: 'center', mt: 6 }}>
            <Typography variant="h5" sx={{ mb: 3, fontWeight: 600 }}>See FinVoice in Action</Typography>
            <Box sx={{ display: 'flex', gap: 2, justifyContent: 'center', flexWrap: 'wrap' }}>
              <Button
                variant="outlined"
                size="large"
                onClick={() => setDemoModalOpen(true)}
                startIcon={<PlayArrow />}
                sx={{
                  px: 4,
                  py: 1.5,
                  borderRadius: 3,
                  fontSize: '1rem',
                  fontWeight: 600,
                  textTransform: 'none',
                  borderColor: alpha(theme.palette.primary.main, 0.5),
                  color: 'text.primary',
                  '&:hover': {
                    borderColor: theme.palette.primary.main,
                    background: alpha(theme.palette.primary.main, 0.1)
                  }
                }}
              >
                🎤 Voice Demo
              </Button>
              <Button
                variant="contained"
                size="large"
                onClick={handleGetStarted}
                sx={{
                  px: 4,
                  py: 1.5,
                  borderRadius: 3,
                  background: `linear-gradient(135deg, ${theme.palette.primary.main}, ${theme.palette.secondary.main})`,
                  fontSize: '1rem',
                  fontWeight: 600,
                  textTransform: 'none',
                  '&:hover': {
                    transform: 'translateY(-2px)',
                    boxShadow: `0 8px 25px ${alpha(theme.palette.primary.main, 0.4)}`
                  }
                }}
              >
                🚀 Get Started Free
              </Button>
            </Box>
          </Box>
        </Box>

        {/* Testimonials */}
        <Box sx={{ py: { xs: 6, md: 8 } }}>
          <Typography
            variant="h2"
            textAlign="center"
            sx={{
              fontSize: { xs: '2rem', md: '3rem' },
              fontWeight: 700,
              mb: 2
            }}
          >
            Loved by Users
          </Typography>
          <Typography
            variant="h6"
            textAlign="center"
            color="text.secondary"
            sx={{ mb: 6 }}
          >
            See what our community is saying about FinVoice
          </Typography>

          <Grid container spacing={3}>
            {testimonials.map((testimonial) => (
              <Grid size={{ xs: 12, md: 4 }} key={testimonial.name}>
                <TestimonialCard {...testimonial} />
              </Grid>
            ))}
          </Grid>
        </Box>

        {/* CTA Section */}
        <Box sx={{ 
          py: { xs: 8, md: 12 },
          textAlign: 'center',
          background: `linear-gradient(135deg, ${alpha(theme.palette.primary.main, 0.1)}, ${alpha(theme.palette.secondary.main, 0.1)})`,
          borderRadius: 4,
          border: `1px solid ${alpha(theme.palette.primary.main, 0.3)}`,
          backdropFilter: 'blur(10px)'
        }}>
          <Typography
            variant="h3"
            sx={{
              fontSize: { xs: '1.8rem', md: '2.5rem' },
              fontWeight: 700,
              mb: 2
            }}
          >
            Ready to Experience the Future?
          </Typography>
          <Typography
            variant="h6"
            color="text.secondary"
            sx={{ mb: 4, maxWidth: 600, mx: 'auto' }}
          >
            Join thousands of users who are already using voice commerce to simplify their daily lives
          </Typography>
          
          <Button
            variant="contained"
            size="large"
            onClick={handleGetStarted}
            sx={{
              px: 6,
              py: 2,
              borderRadius: 3,
              background: `linear-gradient(135deg, ${theme.palette.primary.main}, ${theme.palette.secondary.main})`,
              fontSize: '1.2rem',
              fontWeight: 600,
              textTransform: 'none',
              boxShadow: `0 8px 30px ${alpha(theme.palette.primary.main, 0.3)}`,
              '&:hover': {
                transform: 'translateY(-3px)',
                boxShadow: `0 12px 40px ${alpha(theme.palette.primary.main, 0.4)}`
              }
            }}
          >
            Start Your Journey Now
          </Button>
        </Box>
      </Container>

      {/* Demo Modal */}
      <Modal
        open={demoModalOpen}
        onClose={() => setDemoModalOpen(false)}
        closeAfterTransition
        BackdropComponent={Backdrop}
        BackdropProps={{
          timeout: 500,
        }}
      >
        <Fade in={demoModalOpen}>
          <Box sx={{
            position: 'absolute',
            top: '50%',
            left: '50%',
            transform: 'translate(-50%, -50%)',
            width: { xs: '90%', sm: 600 },
            maxHeight: '90vh',
            overflow: 'auto',
            bgcolor: 'background.paper',
            borderRadius: 3,
            boxShadow: 24,
            p: 4,
          }}>
            <Typography variant="h4" gutterBottom textAlign="center" fontWeight="700">
              🎤 Voice Commerce Demo
            </Typography>
            <Typography variant="body1" color="text.secondary" textAlign="center" sx={{ mb: 4 }}>
              Experience how FinVoice understands and processes voice commands
            </Typography>

            <Stepper activeStep={activeStep} orientation="vertical">
              {demoSteps.map((step, index) => (
                <Step key={step.label}>
                  <StepLabel
                    icon={
                      <Box
                        sx={{
                          width: 40,
                          height: 40,
                          borderRadius: '50%',
                          background: activeStep >= index 
                            ? `linear-gradient(135deg, ${theme.palette.primary.main}, ${theme.palette.secondary.main})`
                            : 'rgba(255,255,255,0.1)',
                          display: 'flex',
                          alignItems: 'center',
                          justifyContent: 'center',
                          color: 'white'
                        }}
                      >
                        {step.icon}
                      </Box>
                    }
                  >
                    <Typography fontWeight="600">{step.label}</Typography>
                  </StepLabel>
                  <StepContent>
                    <Typography color="text.secondary">{step.description}</Typography>
                    {index === 0 && (
                      <Box sx={{ mt: 2, textAlign: 'center' }}>
                        <Fab
                          color={isRecording ? "error" : "primary"}
                          onClick={handleDemoVoice}
                          sx={{
                            animation: isRecording ? `${pulse} 1s infinite` : 'none'
                          }}
                        >
                          {isRecording ? <MicOff /> : <Mic />}
                        </Fab>
                        <Typography variant="body2" color="text.secondary" sx={{ mt: 1 }}>
                          {isRecording ? "Listening..." : "Click to try voice command"}
                        </Typography>
                      </Box>
                    )}
                  </StepContent>
                </Step>
              ))}
            </Stepper>

            <Box sx={{ textAlign: 'center', mt: 4 }}>
              <Button
                variant="contained"
                onClick={() => {
                  setDemoModalOpen(false)
                  handleGetStarted()
                }}
                sx={{
                  background: `linear-gradient(135deg, ${theme.palette.primary.main}, ${theme.palette.secondary.main})`,
                  px: 4
                }}
              >
                Try It Live
              </Button>
            </Box>
          </Box>
        </Fade>
      </Modal>

      {/* Authentication Modal */}
      <AuthModal 
        open={authModalOpen} 
        onClose={() => setAuthModalOpen(false)} 
      />
    </Box>
  )
}

export default LandingPage