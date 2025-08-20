import React, { useState, useEffect } from 'react'
import {
  Card,
  CardContent,
  Typography,
  FormGroup,
  FormLabel,
  FormControlLabel,
  Checkbox,
  Button,
  Box,
  Chip,
  Alert,
  CircularProgress,
  Divider,
  Grid,
  useTheme,
  alpha
} from '@mui/material'
import {
  Restaurant,
  DirectionsCar,
  ShoppingCart,
  Save,
  Settings,
  CheckCircle
} from '@mui/icons-material'
import { useAuthStore } from '../store/authStore'
import axios from 'axios'

interface AppPreferences {
  food: string[]
  ride: string[]
  shopping: string[]
}

const AVAILABLE_APPS = {
  food: [
    { id: 'zomato', name: 'Zomato', icon: '🍽️' },
    { id: 'swiggy', name: 'Swiggy', icon: '🚀' },
    { id: 'dunzo', name: 'Dunzo', icon: '📦' },
    { id: 'ubereats', name: 'Uber Eats', icon: '🍔' }
  ],
  ride: [
    { id: 'uber', name: 'Uber', icon: '🚗' },
    { id: 'ola', name: 'Ola', icon: '🚕' },
    { id: 'rapido', name: 'Rapido', icon: '🏍️' },
    { id: 'auto', name: 'Auto Rickshaw', icon: '🛺' }
  ],
  shopping: [
    { id: 'amazon', name: 'Amazon', icon: '📦' },
    { id: 'flipkart', name: 'Flipkart', icon: '🛒' },
    { id: 'myntra', name: 'Myntra', icon: '👗' },
    { id: 'nykaa', name: 'Nykaa', icon: '💄' }
  ]
}

const UserPreferences: React.FC = () => {
  const theme = useTheme()
  const { user } = useAuthStore()
  const [preferences, setPreferences] = useState<AppPreferences>({
    food: [],
    ride: [],
    shopping: []
  })
  const [isLoading, setIsLoading] = useState(false)
  const [isSaving, setIsSaving] = useState(false)
  const [message, setMessage] = useState('')
  const [error, setError] = useState('')

  useEffect(() => {
    if (user) {
      loadPreferences()
    }
  }, [user])

  const loadPreferences = async () => {
    setIsLoading(true)
    try {
      const response = await axios.get('/api/user/preferences')
      if (response.data.success) {
        const userPrefs = response.data.preferences
        setPreferences({
          food: userPrefs.food?.preferred || [],
          ride: userPrefs.ride?.preferred || [],
          shopping: userPrefs.shopping?.preferred || []
        })
      }
    } catch (err) {
      console.error('Failed to load preferences:', err)
      // Set some defaults
      setPreferences({
        food: ['zomato'],
        ride: ['uber'],
        shopping: ['amazon']
      })
    } finally {
      setIsLoading(false)
    }
  }

  const handleAppToggle = (serviceType: keyof AppPreferences, appId: string) => {
    setPreferences(prev => ({
      ...prev,
      [serviceType]: prev[serviceType].includes(appId)
        ? prev[serviceType].filter(id => id !== appId)
        : [...prev[serviceType], appId]
    }))
    setMessage('')
    setError('')
  }

  const savePreferences = async () => {
    setIsSaving(true)
    setMessage('')
    setError('')

    try {
      const promises = Object.entries(preferences).map(([serviceType, apps]) =>
        axios.post('/api/user/preferences', {
          service_type: serviceType,
          preferred_apps: apps,
          fallback_apps: []
        })
      )

      await Promise.all(promises)
      setMessage('Preferences saved successfully!')
      
      setTimeout(() => setMessage(''), 3000)
    } catch (err) {
      console.error('Failed to save preferences:', err)
      setError('Failed to save preferences. Please try again.')
    } finally {
      setIsSaving(false)
    }
  }

  const getServiceTypeIcon = (serviceType: string) => {
    switch (serviceType) {
      case 'food': return <Restaurant />
      case 'ride': return <DirectionsCar />
      case 'shopping': return <ShoppingCart />
      default: return <Settings />
    }
  }

  const getServiceTypeColor = (serviceType: string) => {
    switch (serviceType) {
      case 'food': return theme.palette.success.main
      case 'ride': return theme.palette.info.main
      case 'shopping': return theme.palette.warning.main
      default: return theme.palette.primary.main
    }
  }

  if (isLoading) {
    return (
      <Card sx={{ p: 4, textAlign: 'center' }}>
        <CircularProgress />
        <Typography sx={{ mt: 2 }}>Loading your preferences...</Typography>
      </Card>
    )
  }

  return (
    <Card>
      <CardContent sx={{ p: 3 }}>
        <Box sx={{ display: 'flex', alignItems: 'center', mb: 3 }}>
          <Settings sx={{ mr: 2, color: 'primary.main' }} />
          <Typography variant="h5" fontWeight="600">
            App Preferences
          </Typography>
        </Box>

        <Typography variant="body2" color="text.secondary" sx={{ mb: 3 }}>
          Choose your preferred apps for different services. FinVoice will use these when you make requests.
        </Typography>

        {message && (
          <Alert 
            severity="success" 
            sx={{ mb: 2 }}
            icon={<CheckCircle />}
          >
            {message}
          </Alert>
        )}

        {error && (
          <Alert severity="error" sx={{ mb: 2 }}>
            {error}
          </Alert>
        )}

        <Grid container spacing={3}>
          {Object.entries(AVAILABLE_APPS).map(([serviceType, apps]) => (
            <Grid item xs={12} md={4} key={serviceType}>
              <Card
                variant="outlined"
                sx={{
                  border: `2px solid ${alpha(getServiceTypeColor(serviceType), 0.3)}`,
                  transition: 'all 0.3s ease',
                  '&:hover': {
                    border: `2px solid ${alpha(getServiceTypeColor(serviceType), 0.6)}`,
                    boxShadow: `0 8px 25px ${alpha(getServiceTypeColor(serviceType), 0.2)}`
                  }
                }}
              >
                <CardContent>
                  <Box sx={{ display: 'flex', alignItems: 'center', mb: 2 }}>
                    {getServiceTypeIcon(serviceType)}
                    <Typography 
                      variant="h6" 
                      sx={{ 
                        ml: 1, 
                        textTransform: 'capitalize',
                        color: getServiceTypeColor(serviceType),
                        fontWeight: 600
                      }}
                    >
                      {serviceType}
                    </Typography>
                  </Box>

                  <FormGroup>
                    {apps.map((app) => (
                      <FormControlLabel
                        key={app.id}
                        control={
                          <Checkbox
                            checked={preferences[serviceType as keyof AppPreferences].includes(app.id)}
                            onChange={() => handleAppToggle(serviceType as keyof AppPreferences, app.id)}
                            sx={{
                              color: getServiceTypeColor(serviceType),
                              '&.Mui-checked': {
                                color: getServiceTypeColor(serviceType)
                              }
                            }}
                          />
                        }
                        label={
                          <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                            <span style={{ fontSize: '1.2rem' }}>{app.icon}</span>
                            <Typography variant="body2">{app.name}</Typography>
                          </Box>
                        }
                      />
                    ))}
                  </FormGroup>

                  {preferences[serviceType as keyof AppPreferences].length > 0 && (
                    <Box sx={{ mt: 2 }}>
                      <Typography variant="caption" color="text.secondary">
                        Selected ({preferences[serviceType as keyof AppPreferences].length}):
                      </Typography>
                      <Box sx={{ display: 'flex', flexWrap: 'wrap', gap: 0.5, mt: 1 }}>
                        {preferences[serviceType as keyof AppPreferences].map(appId => {
                          const app = apps.find(a => a.id === appId)
                          return app ? (
                            <Chip
                              key={appId}
                              label={app.icon + ' ' + app.name}
                              size="small"
                              sx={{
                                backgroundColor: alpha(getServiceTypeColor(serviceType), 0.1),
                                color: getServiceTypeColor(serviceType),
                                border: `1px solid ${alpha(getServiceTypeColor(serviceType), 0.3)}`
                              }}
                            />
                          ) : null
                        })}
                      </Box>
                    </Box>
                  )}
                </CardContent>
              </Card>
            </Grid>
          ))}
        </Grid>

        <Divider sx={{ my: 3 }} />

        <Box sx={{ textAlign: 'center' }}>
          <Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>
            💡 Tip: Select multiple apps for each service. FinVoice will ask you to choose when placing orders.
          </Typography>
          
          <Button
            variant="contained"
            onClick={savePreferences}
            disabled={isSaving}
            startIcon={isSaving ? <CircularProgress size={20} /> : <Save />}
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
            {isSaving ? 'Saving...' : 'Save Preferences'}
          </Button>
        </Box>
      </CardContent>
    </Card>
  )
}

export default UserPreferences