// Simple notification service
class NotificationService {
  showSuccess(message: string) {
    console.log('✅', message);
  }

  showError(message: string) {
    console.error('❌', message);
  }

  showWarning(message: string) {
    console.warn('⚠️', message);
  }

  showInfo(message: string) {
    console.info('ℹ️', message);
  }

  showApiError(error: any, context?: string) {
    let message = 'An error occurred';
    if (error.response?.data?.message) {
      message = error.response.data.message;
    } else if (error.message) {
      message = error.message;
    }
    if (context) {
      message = `${context}: ${message}`;
    }
    console.error('❌ API Error:', message);
  }
}

export const notificationService = new NotificationService();