import { useState, useCallback } from 'react'
import axios from 'axios'

interface PaymentRequest {
  amount: number
  currency?: string
  description: string
  order_type: string
  metadata?: Record<string, any>
}

interface RazorpayOptions {
  key: string
  amount: number
  currency: string
  name: string
  description: string
  order_id: string
  handler: (response: any) => void
  theme: {
    color: string
  }
  modal: {
    ondismiss: () => void
  }
  prefill?: {
    name?: string
    email?: string
    contact?: string
  }
}

declare global {
  interface Window {
    Razorpay: any
  }
}

export const usePayments = () => {
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:5000'

  const createPaymentOrder = useCallback(async (paymentRequest: PaymentRequest) => {
    try {
      setLoading(true)
      setError(null)

      const token = localStorage.getItem('access_token')
      const response = await axios.post(
        `${API_BASE_URL}/api/payment/create-order`,
        paymentRequest,
        {
          headers: {
            'Authorization': `Bearer ${token}`,
            'Content-Type': 'application/json'
          }
        }
      )

      return response.data
    } catch (err: any) {
      const errorMessage = err.response?.data?.error || 'Failed to create payment order'
      setError(errorMessage)
      throw new Error(errorMessage)
    } finally {
      setLoading(false)
    }
  }, [API_BASE_URL])

  const verifyPayment = useCallback(async (verificationData: {
    razorpay_order_id: string
    razorpay_payment_id: string
    razorpay_signature: string
  }) => {
    try {
      setLoading(true)
      setError(null)

      const token = localStorage.getItem('access_token')
      const response = await axios.post(
        `${API_BASE_URL}/api/payment/verify`,
        verificationData,
        {
          headers: {
            'Authorization': `Bearer ${token}`,
            'Content-Type': 'application/json'
          }
        }
      )

      return response.data
    } catch (err: any) {
      const errorMessage = err.response?.data?.error || 'Payment verification failed'
      setError(errorMessage)
      throw new Error(errorMessage)
    } finally {
      setLoading(false)
    }
  }, [API_BASE_URL])

  const processRazorpayPayment = useCallback(async (
    paymentRequest: PaymentRequest,
    onSuccess?: (result: any) => void,
    onFailure?: (error: any) => void
  ) => {
    try {
      // Load Razorpay script if not already loaded
      if (!window.Razorpay) {
        await loadRazorpayScript()
      }

      // Create payment order
      const orderData = await createPaymentOrder(paymentRequest)

      if (!orderData.success) {
        throw new Error(orderData.error || 'Failed to create payment order')
      }

      // Configure Razorpay options
      const options: RazorpayOptions = {
        key: orderData.key_id,
        amount: orderData.amount * 100, // Convert to paisa
        currency: orderData.currency,
        name: 'FinVoice',
        description: paymentRequest.description,
        order_id: orderData.order_id,
        handler: async (response: any) => {
          try {
            // Verify payment
            const verificationResult = await verifyPayment({
              razorpay_order_id: response.razorpay_order_id,
              razorpay_payment_id: response.razorpay_payment_id,
              razorpay_signature: response.razorpay_signature
            })

            if (verificationResult.success && verificationResult.verified) {
              onSuccess?.(verificationResult)
            } else {
              throw new Error('Payment verification failed')
            }
          } catch (err) {
            console.error('Payment verification error:', err)
            onFailure?.(err)
          }
        },
        theme: {
          color: '#e94560'
        },
        modal: {
          ondismiss: () => {
            onFailure?.(new Error('Payment cancelled by user'))
          }
        }
      }

      // Add customer details if available
      if (orderData.customer) {
        options.prefill = {
          name: orderData.customer.name,
          email: orderData.customer.email,
          contact: orderData.customer.contact
        }
      }

      // Open Razorpay payment modal
      const razorpay = new window.Razorpay(options)
      razorpay.open()

    } catch (err: any) {
      console.error('Payment processing error:', err)
      onFailure?.(err)
    }
  }, [createPaymentOrder, verifyPayment])

  const createUPIPaymentLink = useCallback(async (paymentRequest: PaymentRequest) => {
    try {
      setLoading(true)
      setError(null)

      const token = localStorage.getItem('access_token')
      const response = await axios.post(
        `${API_BASE_URL}/api/payment/upi-link`,
        paymentRequest,
        {
          headers: {
            'Authorization': `Bearer ${token}`,
            'Content-Type': 'application/json'
          }
        }
      )

      return response.data
    } catch (err: any) {
      const errorMessage = err.response?.data?.error || 'Failed to create UPI payment link'
      setError(errorMessage)
      throw new Error(errorMessage)
    } finally {
      setLoading(false)
    }
  }, [API_BASE_URL])

  const getPaymentStatus = useCallback(async (paymentId: string) => {
    try {
      setLoading(true)
      setError(null)

      const token = localStorage.getItem('access_token')
      const response = await axios.get(
        `${API_BASE_URL}/api/payment/status/${paymentId}`,
        {
          headers: {
            'Authorization': `Bearer ${token}`
          }
        }
      )

      return response.data
    } catch (err: any) {
      const errorMessage = err.response?.data?.error || 'Failed to get payment status'
      setError(errorMessage)
      throw new Error(errorMessage)
    } finally {
      setLoading(false)
    }
  }, [API_BASE_URL])

  const processRefund = useCallback(async (paymentId: string, amount?: number, reason?: string) => {
    try {
      setLoading(true)
      setError(null)

      const token = localStorage.getItem('access_token')
      const response = await axios.post(
        `${API_BASE_URL}/api/payment/refund`,
        {
          payment_id: paymentId,
          amount,
          reason
        },
        {
          headers: {
            'Authorization': `Bearer ${token}`,
            'Content-Type': 'application/json'
          }
        }
      )

      return response.data
    } catch (err: any) {
      const errorMessage = err.response?.data?.error || 'Refund processing failed'
      setError(errorMessage)
      throw new Error(errorMessage)
    } finally {
      setLoading(false)
    }
  }, [API_BASE_URL])

  // Helper function to load Razorpay script
  const loadRazorpayScript = useCallback((): Promise<void> => {
    return new Promise((resolve, reject) => {
      if (window.Razorpay) {
        resolve()
        return
      }

      const script = document.createElement('script')
      script.src = 'https://checkout.razorpay.com/v1/checkout.js'
      script.onload = () => resolve()
      script.onerror = () => reject(new Error('Failed to load Razorpay script'))
      document.head.appendChild(script)
    })
  }, [])

  // Utility functions for different payment types
  const payForFood = useCallback((
    amount: number, 
    restaurantName: string, 
    orderDetails: any,
    onSuccess?: (result: any) => void,
    onFailure?: (error: any) => void
  ) => {
    return processRazorpayPayment({
      amount,
      description: `Food order from ${restaurantName}`,
      order_type: 'food',
      metadata: {
        restaurant: restaurantName,
        ...orderDetails
      }
    }, onSuccess, onFailure)
  }, [processRazorpayPayment])

  const payForCab = useCallback((
    amount: number, 
    destination: string, 
    cabDetails: any,
    onSuccess?: (result: any) => void,
    onFailure?: (error: any) => void
  ) => {
    return processRazorpayPayment({
      amount,
      description: `Cab booking to ${destination}`,
      order_type: 'cab',
      metadata: {
        destination,
        ...cabDetails
      }
    }, onSuccess, onFailure)
  }, [processRazorpayPayment])

  const payForShopping = useCallback((
    amount: number, 
    itemName: string, 
    itemDetails: any,
    onSuccess?: (result: any) => void,
    onFailure?: (error: any) => void
  ) => {
    return processRazorpayPayment({
      amount,
      description: `Purchase: ${itemName}`,
      order_type: 'shopping',
      metadata: {
        item: itemName,
        ...itemDetails
      }
    }, onSuccess, onFailure)
  }, [processRazorpayPayment])

  const settleExpense = useCallback((
    amount: number, 
    description: string, 
    expenseDetails: any,
    onSuccess?: (result: any) => void,
    onFailure?: (error: any) => void
  ) => {
    return processRazorpayPayment({
      amount,
      description: `Settlement: ${description}`,
      order_type: 'settlement',
      metadata: {
        settlement_type: 'group_expense',
        ...expenseDetails
      }
    }, onSuccess, onFailure)
  }, [processRazorpayPayment])

  return {
    // Core payment functions
    createPaymentOrder,
    verifyPayment,
    processRazorpayPayment,
    createUPIPaymentLink,
    getPaymentStatus,
    processRefund,
    
    // Utility functions for specific use cases
    payForFood,
    payForCab,
    payForShopping,
    settleExpense,
    
    // State
    loading,
    error,
    setError
  }
}

export default usePayments