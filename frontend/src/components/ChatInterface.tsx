import React, { useState, useEffect, useRef } from 'react';
import { API_ENDPOINTS, apiCall } from '../config/api';

interface Message {
  id: string;
  sender: 'user' | 'assistant';
  message: string;
  timestamp: string;
  suggestions?: string[];
}

interface ChatInterfaceProps {
  user: any;
}

const ChatInterface: React.FC<ChatInterfaceProps> = ({ user }) => {
  const [messages, setMessages] = useState<Message[]>([
    {
      id: '1',
      sender: 'assistant',
      message: `👋 Hi ${user.username}! I'm your AI-powered voice commerce assistant with comprehensive capabilities.

🎯 **What I can do for you:**
• 🍽️ **Food Ordering**: Order food for yourself or friends, detect friend mentions, create payment links
• 🚗 **Cab Booking**: Book rides on Uber, Ola with real-time tracking using browser automation
• 🛒 **E-commerce**: Shop on Amazon, Flipkart with price comparison and auto-checkout
• ✈️ **Travel Booking**: Book flights, hotels, trains with best deals using Selenium automation
• 💰 **Expense Splitting**: Auto-split bills, create groups, send split requests, handle settlements
• 👥 **Social Finance**: Manage friend groups, track shared expenses, settle payments
• 📊 **Budget Analytics**: Track spending, analyze patterns, get financial insights
• 🎙️ **Voice Control**: Complete voice-based interactions with speech-to-text and text-to-speech

🤖 **Smart Workflows**: Just say things like "order cake for me, ram and sai" and I'll handle the complete flow - from ordering to payment to bill splitting!

What would you like to do today?`,
      timestamp: new Date().toISOString(),
      suggestions: [
        'Order biryani for me and my friends',
        'Book a cab to the airport',
        'Find deals on Amazon',
        'Book a flight to Mumbai',
        'Check my monthly spending',
        'Split my last bill with friends'
      ]
    }
  ]);
  const [inputValue, setInputValue] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const messagesEndRef = useRef<HTMLDivElement>(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  const sendMessage = async (messageText: string) => {
    if (!messageText.trim()) return;

    const userMessage: Message = {
      id: Date.now().toString(),
      sender: 'user',
      message: messageText,
      timestamp: new Date().toISOString()
    };

    setMessages(prev => [...prev, userMessage]);
    setIsLoading(true);
    setInputValue('');

    try {
      const data = await apiCall(API_ENDPOINTS.CONVERSATION_TEXT, {
        method: 'POST',
        body: JSON.stringify({
          message: messageText
        })
      });

      const assistantMessage: Message = {
        id: (Date.now() + 1).toString(),
        sender: 'assistant',
        message: data.response || 'I\'m here to help! Try asking me to order food, check your budget, or manage groups.',
        timestamp: new Date().toISOString(),
        suggestions: data.suggestions || [
          'Order biryani from Zomato',
          'Show my spending this month', 
          'Create a new group',
          'Track my orders'
        ]
      };

      setMessages(prev => [...prev, assistantMessage]);
    } catch (error) {
      const errorMessage: Message = {
        id: (Date.now() + 1).toString(),
        sender: 'assistant',
        message: 'Sorry, I encountered an error. Please try again.',
        timestamp: new Date().toISOString()
      };
      setMessages(prev => [...prev, errorMessage]);
    } finally {
      setIsLoading(false);
    }
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    sendMessage(inputValue);
  };

  const handleSuggestionClick = (suggestion: string) => {
    sendMessage(suggestion);
  };

  return (
    <div style={{
      display: 'flex',
      flexDirection: 'column',
      height: 'calc(100vh - 120px)', // Adjust for header and nav
      backgroundColor: '#0a0a0a'
    }}>
      {/* Messages Area */}
      <div style={{
        flex: 1,
        padding: '20px',
        overflowY: 'auto',
        backgroundColor: '#0a0a0a'
      }}>
        {messages.map((message) => (
          <div
            key={message.id}
            style={{
              marginBottom: '20px',
              display: 'flex',
              flexDirection: message.sender === 'user' ? 'row-reverse' : 'row',
              alignItems: 'flex-start'
            }}
          >
            {/* Avatar */}
            <div style={{
              width: '40px',
              height: '40px',
              borderRadius: '50%',
              backgroundColor: message.sender === 'user' ? '#e94560' : '#00d4aa',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              marginLeft: message.sender === 'user' ? '10px' : '0',
              marginRight: message.sender === 'assistant' ? '10px' : '0',
              fontSize: '18px'
            }}>
              {message.sender === 'user' ? '👤' : '🤖'}
            </div>

            {/* Message Content */}
            <div style={{
              maxWidth: '70%',
              backgroundColor: message.sender === 'user' ? '#1a1a1a' : '#333',
              padding: '12px 16px',
              borderRadius: '12px',
              color: '#fff'
            }}>
              <div style={{ marginBottom: '5px' }}>{message.message}</div>
              <div style={{
                fontSize: '12px',
                color: '#888',
                textAlign: message.sender === 'user' ? 'right' : 'left'
              }}>
                {new Date(message.timestamp).toLocaleTimeString()}
              </div>

              {/* Suggestions */}
              {message.suggestions && (
                <div style={{ marginTop: '10px' }}>
                  {message.suggestions.map((suggestion, index) => (
                    <button
                      key={index}
                      onClick={() => handleSuggestionClick(suggestion)}
                      style={{
                        backgroundColor: '#00d4aa',
                        color: '#0a0a0a',
                        border: 'none',
                        padding: '6px 12px',
                        borderRadius: '16px',
                        margin: '2px',
                        fontSize: '12px',
                        cursor: 'pointer'
                      }}
                    >
                      {suggestion}
                    </button>
                  ))}
                </div>
              )}
            </div>
          </div>
        ))}

        {isLoading && (
          <div style={{
            display: 'flex',
            alignItems: 'center',
            marginBottom: '20px'
          }}>
            <div style={{
              width: '40px',
              height: '40px',
              borderRadius: '50%',
              backgroundColor: '#00d4aa',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              marginRight: '10px',
              fontSize: '18px'
            }}>
              🤖
            </div>
            <div style={{
              backgroundColor: '#333',
              padding: '12px 16px',
              borderRadius: '12px',
              color: '#fff'
            }}>
              <div style={{ display: 'flex', alignItems: 'center' }}>
                <div style={{ marginRight: '10px' }}>Thinking...</div>
                <div style={{
                  width: '20px',
                  height: '20px',
                  border: '2px solid #00d4aa',
                  borderTop: '2px solid transparent',
                  borderRadius: '50%',
                  animation: 'spin 1s linear infinite'
                }}></div>
              </div>
            </div>
          </div>
        )}

        <div ref={messagesEndRef} />
      </div>

      {/* Input Area */}
      <div style={{
        padding: '20px',
        backgroundColor: '#1a1a1a',
        borderTop: '1px solid #333'
      }}>
        <form onSubmit={handleSubmit} style={{ display: 'flex', gap: '10px' }}>
          <input
            type="text"
            value={inputValue}
            onChange={(e) => setInputValue(e.target.value)}
            placeholder="Type your message... (e.g., 'Order biryani' or 'Check my spending')"
            disabled={isLoading}
            style={{
              flex: 1,
              padding: '12px 16px',
              backgroundColor: '#0a0a0a',
              border: '1px solid #333',
              borderRadius: '8px',
              color: '#fff',
              fontSize: '14px'
            }}
          />
          <button
            type="submit"
            disabled={isLoading || !inputValue.trim()}
            style={{
              padding: '12px 20px',
              backgroundColor: isLoading || !inputValue.trim() ? '#666' : '#e94560',
              color: '#fff',
              border: 'none',
              borderRadius: '8px',
              cursor: isLoading || !inputValue.trim() ? 'not-allowed' : 'pointer',
              fontSize: '14px'
            }}
          >
            {isLoading ? '...' : 'Send'}
          </button>
        </form>

        {/* Quick Actions */}
        <div style={{
          marginTop: '15px',
          display: 'flex',
          gap: '8px',
          flexWrap: 'wrap'
        }}>
          {[
            '🍕 Order pizza for my group',
            '🚗 Book a cab',
            '🛒 Shop on Amazon', 
            '✈️ Book flight',
            '💰 Check budget',
            '👥 My groups',
            '📦 Track orders',
            '💸 Split last bill'
          ].map((action, index) => (
            <button
              key={index}
              onClick={() => setInputValue(action.split(' ').slice(1).join(' '))}
              style={{
                backgroundColor: '#333',
                color: '#fff',
                border: 'none',
                padding: '6px 10px',
                borderRadius: '14px',
                fontSize: '11px',
                cursor: 'pointer',
                transition: 'background-color 0.2s'
              }}
              onMouseEnter={(e) => e.currentTarget.style.backgroundColor = '#00d4aa'}
              onMouseLeave={(e) => e.currentTarget.style.backgroundColor = '#333'}
            >
              {action}
            </button>
          ))}
        </div>
      </div>

      <style>{`
        @keyframes spin {
          0% { transform: rotate(0deg); }
          100% { transform: rotate(360deg); }
        }
      `}</style>
    </div>
  );
};

export default ChatInterface;