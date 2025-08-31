/**
 * Utility function to get auth token from storage
 * Handles both old and new token storage formats
 */
export const getAuthToken = (): string | null => {
  // Primary method - should work for all accounts now
  let accessToken = localStorage.getItem('access_token');
  
  if (accessToken) {
    return accessToken;
  }
  
  // Fallback methods for edge cases
  const alternatives = ['finvoice_auth_token', 'token', 'authToken'];
  for (const alt of alternatives) {
    const token = localStorage.getItem(alt);
    if (token) {
      // Store it in the standard location for consistency
      localStorage.setItem('access_token', token);
      return token;
    }
  }
  
  // Final fallback - try auth store format
  try {
    const authStorage = localStorage.getItem('finvoice-auth-storage');
    if (authStorage) {
      const authData = JSON.parse(authStorage);
      const token = authData.state?.tokens?.accessToken;
      if (token) {
        // Store it in the standard location for consistency
        localStorage.setItem('access_token', token);
        return token;
      }
    }
  } catch (error) {
    console.error('Error parsing auth storage:', error);
  }
  
  console.error('❌ No authentication token found');
  return null;
};