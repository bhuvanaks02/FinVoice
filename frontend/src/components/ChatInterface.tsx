import React, { useState, useEffect, useRef } from 'react';
import { API_ENDPOINTS, apiCall } from '../config/api';
import { getAuthToken } from '../utils/auth';

interface Message {
  id: string;
  sender: 'user' | 'assistant';
  message: string;
  timestamp: string;
  suggestions?: string[];
  intent?: string;
  entities?: Record<string, any>;
  actions?: string[];
  contextUsed?: number;
  conversationId?: string;
}

interface ChatInterfaceProps {
  user: any;
}

const ChatInterface: React.FC<ChatInterfaceProps> = ({ user }) => {
  const [messages, setMessages] = useState<Message[]>([
    {
      id: '1',
      sender: 'assistant',
      message: `Welcome back, ${user.username}! 🎯





 What would you like to do?`,
      timestamp: new Date().toISOString(),
      suggestions: [
        'Add an expense for ₹500',
        'Create a new group',
        'Check my spending this week',
        'Split a bill with friends',
        'Order dinner for the team'
      ]
    }
  ]);

  const [inputValue, setInputValue] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [conversationId, setConversationId] = useState<string>(Date.now().toString());
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const textareaRef = useRef<HTMLTextAreaElement>(null);
  const [recognition, setRecognition] = useState<SpeechRecognition | null>(null);
  const [isRecording, setIsRecording] = useState(false);
  const [isListening, setIsListening] = useState(false);

  // Auto-resize textarea
  const adjustTextareaHeight = () => {
    if (textareaRef.current) {
      textareaRef.current.style.height = '24px';
      textareaRef.current.style.height = `${Math.min(textareaRef.current.scrollHeight, 120)}px`;
    }
  };

  useEffect(() => {
    adjustTextareaHeight();
  }, [inputValue]);

  // Scroll to bottom of messages
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  // Initialize speech recognition
  useEffect(() => {
    if (typeof window !== 'undefined' && 'webkitSpeechRecognition' in window) {
      const recognition = new (window as any).webkitSpeechRecognition();
      recognition.continuous = true;
      recognition.interimResults = false;

      recognition.onstart = () => {
        setIsRecording(true);
        setIsListening(true);
      };

      recognition.onresult = (event: any) => {
        const last = event.results.length - 1;
        const transcript = event.results[last][0].transcript;
        setInputValue(transcript);
        setIsRecording(false);
        setIsListening(false);
        sendMessage(transcript);
      };

      recognition.onerror = (event: any) => {
        console.error('Speech recognition error:', event.error);
        setIsRecording(false);
        setIsListening(false);
      };

      recognition.onend = () => {
        setIsRecording(false);
        setIsListening(false);
      };

      setRecognition(recognition);
    }
  }, []);

  const handleKeyPress = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      if (inputValue.trim()) {
        handleSubmit(e as any);
      }
    }
  };

  const sendMessage = async (message: string) => {
    if (!message.trim()) return;

    setIsLoading(true);
    const userMessage: Message = {
      id: Date.now().toString(),
      sender: 'user',
      message: message.trim(),
      timestamp: new Date().toISOString()
    };

    setMessages(prev => [...prev, userMessage]);
    setInputValue('');

    try {
      const response = await apiCall(API_ENDPOINTS.CONVERSATION, 'POST', {
        message: message.trim(),
        conversation_id: conversationId
      });

      const data = response;
      const assistantMessage: Message = {
        id: (Date.now() + 1).toString(),
        sender: 'assistant',
        message: data.response || 'I understand. Let me help you with that.',
        timestamp: new Date().toISOString(),
        suggestions: data.suggestions || [
          'Add ₹500 expense for lunch',
          'Create a new group',
          'Check my balance',
          'Split my last expense'
        ],
        intent: data.intent,
        entities: data.entities,
        actions: data.actions_performed,
        contextUsed: data.context_used,
        conversationId: data.conversation_id || conversationId
      };

      setMessages(prev => [...prev, assistantMessage]);

      if (data.actions_performed && data.actions_performed.length > 0) {
        console.log('Actions performed:', data.actions_performed);
      }

    } catch (error) {
      const errorMessage: Message = {
        id: (Date.now() + 1).toString(),
        sender: 'assistant',
        message: 'Sorry, I encountered an error processing your request. Please try again or rephrase your message.',
        timestamp: new Date().toISOString(),
        suggestions: [
          'Try rephrasing your request',
          'Add an expense manually',
          'Check my groups',
          'Check my balance'
        ]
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

  const startVoiceRecording = () => {
    if (recognition && !isRecording) {
      recognition.start();
    }
  };

  const stopVoiceRecording = () => {
    if (recognition && isRecording) {
      recognition.stop();
    }
  };

  const toggleVoiceRecording = () => {
    if (isRecording) {
      stopVoiceRecording();
    } else {
      startVoiceRecording();
    }
  };

  const speakText = (text: string) => {
    if ('speechSynthesis' in window) {
      const utterance = new SpeechSynthesisUtterance(text);
      utterance.rate = 0.9;
      utterance.pitch = 1;
      utterance.volume = 0.8;
      window.speechSynthesis.speak(utterance);
    }
  };

  return (
    <div className="chat-interface">
      {/* Messages Area */}
      <div className="chat-messages">
        {messages.map((message, index) => (
          <div key={message.id} className={`message-wrapper fade-in`} style={{ animationDelay: `${index * 0.1}s` }}>
            <div className={`message-bubble ${message.sender}`}>
              {/* Avatar */}
              <div className={`message-avatar ${message.sender}`}>
                {message.sender === 'user' ? (
                  <span className="avatar-text">{user.username.charAt(0).toUpperCase()}</span>
                ) : (
                  <div className="ai-avatar">
                    <div className="ai-core"></div>
                    <div className="ai-ring"></div>
                  </div>
                )}
              </div>

              {/* Message Content */}
              <div className={`message-content ${message.sender}`}>
                <div className="message-text">
                  {message.message.split('\n').map((line, i) => (
                    <div key={i} className="message-line">
                      {line.includes('**') ? (
                        <span dangerouslySetInnerHTML={{
                          __html: line
                            .replace(/\*\*(.*?)\*\*/g, '<strong class="text-highlight">$1</strong>')
                            .replace(/## (.*?)$/gm, '<h3 class="section-header">$1</h3>')
                            .replace(/• \*(.*?)\*/g, '• <em class="text-emphasis">$1</em>')
                        }} />
                      ) : (
                        line
                      )}
                    </div>
                  ))}
                </div>

                {/* Enhanced metadata for assistant messages */}
                {message.sender === 'assistant' && (message.actions || message.intent || message.contextUsed) && (
                  <div className="message-metadata">
                    <div className="metadata-grid">
                      {message.intent && (
                        <div className="metadata-item">
                          <span className="metadata-icon">🎯</span>
                          <span className="metadata-label">Intent:</span>
                          <span className="metadata-value">{message.intent}</span>
                        </div>
                      )}
                      {message.actions && message.actions.length > 0 && (
                        <div className="metadata-item">
                          <span className="metadata-icon">⚡</span>
                          <span className="metadata-label">Actions:</span>
                          <span className="metadata-value">{message.actions.join(', ')}</span>
                        </div>
                      )}
                      {message.contextUsed && (
                        <div className="metadata-item">
                          <span className="metadata-icon">🧠</span>
                          <span className="metadata-label">Context:</span>
                          <span className="metadata-value">{message.contextUsed} messages</span>
                        </div>
                      )}
                    </div>
                  </div>
                )}

                {/* Suggestions */}
                {message.suggestions && message.suggestions.length > 0 && (
                  <div className="message-suggestions">
                    <div className="suggestions-header">💡 Quick Actions</div>
                    <div className="suggestions-grid">
                      {message.suggestions.map((suggestion, index) => (
                        <button
                          key={index}
                          onClick={() => handleSuggestionClick(suggestion)}
                          className="suggestion-chip"
                          disabled={isLoading}
                        >
                          <span className="suggestion-text">{suggestion}</span>
                          <div className="suggestion-glow"></div>
                        </button>
                      ))}
                    </div>
                  </div>
                )}

                {/* Timestamp */}
                <div className="message-timestamp">
                  {new Date(message.timestamp).toLocaleTimeString([], { 
                    hour: '2-digit', 
                    minute: '2-digit' 
                  })}
                </div>
              </div>
            </div>
          </div>
        ))}

        {/* Loading indicator */}
        {isLoading && (
          <div className="message-wrapper fade-in">
            <div className="message-bubble assistant">
              <div className="message-avatar assistant">
                <div className="ai-avatar loading">
                  <div className="ai-core pulsing"></div>
                  <div className="ai-ring spinning"></div>
                </div>
              </div>
              <div className="message-content assistant">
                <div className="typing-indicator">
                  <span className="typing-dot"></span>
                  <span className="typing-dot"></span>
                  <span className="typing-dot"></span>
                </div>
                <div className="loading-text">AI is thinking...</div>
              </div>
            </div>
          </div>
        )}
        <div ref={messagesEndRef} />
      </div>

      {/* Input Area */}
      <div className="chat-input-area">
        <div className="input-container">
          <form onSubmit={handleSubmit} className="input-form">
            <div className="input-wrapper">
              <textarea
                ref={textareaRef}
                value={inputValue}
                onChange={(e) => setInputValue(e.target.value)}
                onKeyDown={handleKeyPress}
                placeholder="Ask me anything about your finances..."
                className="chat-input"
                disabled={isLoading}
                rows={1}
              />
              
              <div className="input-actions">
                <button
                  type="button"
                  onClick={toggleVoiceRecording}
                  className={`voice-button ${isRecording ? 'recording' : ''}`}
                  disabled={isLoading}
                  title={isRecording ? 'Stop Recording' : 'Start Voice Input'}
                >
                  <div className="voice-icon">
                    {isRecording ? '⏹️' : '🎤'}
                  </div>
                  {isRecording && <div className="recording-pulse"></div>}
                </button>
                
                <button
                  type="submit"
                  className="send-button"
                  disabled={isLoading || !inputValue.trim()}
                >
                  <div className="send-icon">
                    {isLoading ? (
                      <div className="loading-spinner-small"></div>
                    ) : (
                      '⚡'
                    )}
                  </div>
                </button>
              </div>
            </div>
          </form>
          
          {/* Voice Recording Indicator */}
          {isRecording && (
            <div className="voice-recording-indicator">
              <div className="recording-animation">
                <div className="recording-wave"></div>
                <div className="recording-wave"></div>
                <div className="recording-wave"></div>
              </div>
              <span className="recording-text">Listening...</span>
            </div>
          )}
        </div>
      </div>

      <style jsx>{`
        .chat-interface {
          display: flex;
          flex-direction: column;
          height: 100%;
          position: relative;
          background: transparent;
        }

        .chat-messages {
          flex: 1;
          padding: 32px;
          overflow-y: auto;
          display: flex;
          flex-direction: column;
          gap: 24px;
          scroll-behavior: smooth;
        }

        .chat-messages::-webkit-scrollbar {
          width: 8px;
        }

        .chat-messages::-webkit-scrollbar-track {
          background: transparent;
        }

        .chat-messages::-webkit-scrollbar-thumb {
          background: var(--accent-primary);
          border-radius: 4px;
          opacity: 0.6;
        }

        .message-wrapper {
          animation: fadeInUp 0.4s var(--transition-bounce);
        }

        .message-bubble {
          display: flex;
          align-items: flex-start;
          gap: 16px;
          max-width: 85%;
        }

        .message-bubble.user {
          align-self: flex-end;
          flex-direction: row-reverse;
        }

        .message-bubble.assistant {
          align-self: flex-start;
        }

        .message-avatar {
          width: 48px;
          height: 48px;
          border-radius: 50%;
          display: flex;
          align-items: center;
          justify-content: center;
          flex-shrink: 0;
          position: relative;
          overflow: hidden;
        }

        .message-avatar.user {
          background: linear-gradient(135deg, var(--accent-primary), var(--accent-secondary));
          box-shadow: 0 4px 12px rgba(99, 102, 241, 0.3);
        }

        .message-avatar.assistant {
          background: linear-gradient(135deg, var(--bg-tertiary), var(--bg-secondary));
          border: 2px solid var(--accent-tertiary);
          box-shadow: 0 4px 12px rgba(6, 182, 212, 0.2);
        }

        .avatar-text {
          font-weight: 700;
          font-size: 1.2rem;
          color: white;
        }

        .ai-avatar {
          position: relative;
          width: 100%;
          height: 100%;
          display: flex;
          align-items: center;
          justify-content: center;
        }

        .ai-core {
          width: 12px;
          height: 12px;
          background: var(--accent-tertiary);
          border-radius: 50%;
          box-shadow: 0 0 15px var(--accent-tertiary);
          z-index: 2;
        }

        .ai-ring {
          position: absolute;
          width: 24px;
          height: 24px;
          border: 2px solid var(--accent-tertiary);
          border-radius: 50%;
          opacity: 0.5;
          animation: pulse 2s ease-in-out infinite;
        }

        .ai-core.pulsing {
          animation: pulse 1.5s ease-in-out infinite;
        }

        .ai-ring.spinning {
          animation: spin 2s linear infinite;
          border-style: dashed;
        }

        .message-content {
          background: var(--bg-glass);
          backdrop-filter: var(--glass-backdrop);
          border-radius: 20px;
          padding: 20px 24px;
          position: relative;
          border: var(--glass-border);
          box-shadow: var(--shadow-md);
          transition: all var(--transition-normal);
        }

        .message-content:hover {
          box-shadow: var(--shadow-lg);
          transform: translateY(-2px);
        }

        .message-content.user {
          background: linear-gradient(135deg, 
            rgba(99, 102, 241, 0.15), 
            rgba(139, 92, 246, 0.1)
          );
          border: 1px solid rgba(99, 102, 241, 0.3);
        }

        .message-content.assistant {
          background: var(--bg-card);
          border: 1px solid rgba(6, 182, 212, 0.2);
        }

        .message-content.user::before {
          content: '';
          position: absolute;
          top: 20px;
          right: -8px;
          width: 0;
          height: 0;
          border-left: 8px solid rgba(99, 102, 241, 0.15);
          border-top: 8px solid transparent;
          border-bottom: 8px solid transparent;
        }

        .message-content.assistant::before {
          content: '';
          position: absolute;
          top: 20px;
          left: -8px;
          width: 0;
          height: 0;
          border-right: 8px solid var(--bg-card);
          border-top: 8px solid transparent;
          border-bottom: 8px solid transparent;
        }

        .message-text {
          color: var(--text-primary);
          font-size: 1rem;
          line-height: 1.6;
          margin-bottom: 8px;
        }

        .message-line {
          margin-bottom: 8px;
        }

        .message-line:last-child {
          margin-bottom: 0;
        }

        .text-highlight {
          color: var(--accent-primary);
          font-weight: 700;
        }

        .section-header {
          color: var(--accent-secondary);
          font-size: 1.1rem;
          font-weight: 700;
          margin: 16px 0 12px 0;
          padding-bottom: 8px;
          border-bottom: 1px solid rgba(139, 92, 246, 0.3);
        }

        .text-emphasis {
          color: var(--accent-tertiary);
          font-style: normal;
          font-weight: 600;
        }

        .message-metadata {
          margin-top: 16px;
          padding: 16px;
          background: rgba(0, 0, 0, 0.3);
          border-radius: 12px;
          border: 1px solid rgba(255, 255, 255, 0.1);
        }

        .metadata-grid {
          display: flex;
          flex-direction: column;
          gap: 8px;
        }

        .metadata-item {
          display: flex;
          align-items: center;
          gap: 8px;
          font-size: 0.85rem;
        }

        .metadata-icon {
          font-size: 1rem;
        }

        .metadata-label {
          color: var(--text-tertiary);
          font-weight: 500;
        }

        .metadata-value {
          color: var(--text-secondary);
          font-weight: 600;
        }

        .message-suggestions {
          margin-top: 20px;
          padding: 16px 0;
          border-top: 1px solid rgba(255, 255, 255, 0.1);
        }

        .suggestions-header {
          color: var(--accent-warning);
          font-size: 0.9rem;
          font-weight: 600;
          margin-bottom: 12px;
          display: flex;
          align-items: center;
          gap: 8px;
        }

        .suggestions-grid {
          display: flex;
          flex-wrap: wrap;
          gap: 8px;
        }

        .suggestion-chip {
          background: var(--bg-tertiary);
          border: 1px solid var(--border-primary);
          border-radius: 20px;
          padding: 8px 16px;
          font-size: 0.85rem;
          color: var(--text-secondary);
          cursor: pointer;
          transition: all var(--transition-normal);
          position: relative;
          overflow: hidden;
        }

        .suggestion-chip:hover:not(:disabled) {
          background: var(--accent-primary);
          color: white;
          transform: translateY(-2px);
          box-shadow: var(--shadow-md);
        }

        .suggestion-chip:disabled {
          opacity: 0.5;
          cursor: not-allowed;
        }

        .suggestion-text {
          position: relative;
          z-index: 2;
        }

        .suggestion-glow {
          position: absolute;
          top: 0;
          left: -100%;
          width: 100%;
          height: 100%;
          background: linear-gradient(90deg, transparent, rgba(255, 255, 255, 0.2), transparent);
          transition: left var(--transition-normal);
        }

        .suggestion-chip:hover .suggestion-glow {
          left: 100%;
        }

        .message-timestamp {
          text-align: right;
          font-size: 0.75rem;
          color: var(--text-muted);
          margin-top: 8px;
          font-weight: 500;
        }

        .typing-indicator {
          display: flex;
          align-items: center;
          gap: 4px;
          margin-bottom: 8px;
        }

        .typing-dot {
          width: 8px;
          height: 8px;
          background: var(--accent-tertiary);
          border-radius: 50%;
          animation: typingBounce 1.4s ease-in-out infinite both;
        }

        .typing-dot:nth-child(1) { animation-delay: -0.32s; }
        .typing-dot:nth-child(2) { animation-delay: -0.16s; }
        .typing-dot:nth-child(3) { animation-delay: 0; }

        .loading-text {
          color: var(--text-tertiary);
          font-size: 0.9rem;
          font-style: italic;
        }

        .chat-input-area {
          padding: 24px 32px 32px;
          border-top: 1px solid rgba(255, 255, 255, 0.1);
          background: var(--bg-glass);
          backdrop-filter: var(--glass-backdrop);
        }

        .input-container {
          max-width: 100%;
          margin: 0 auto;
        }

        .input-form {
          width: 100%;
        }

        .input-wrapper {
          display: flex;
          align-items: flex-end;
          gap: 12px;
          background: var(--bg-card);
          border-radius: 24px;
          padding: 8px;
          border: var(--glass-border);
          box-shadow: var(--shadow-lg);
          transition: all var(--transition-normal);
        }

        .input-wrapper:focus-within {
          border-color: var(--accent-primary);
          box-shadow: 0 0 20px rgba(99, 102, 241, 0.2);
        }

        .chat-input {
          flex: 1;
          background: transparent;
          border: none;
          color: var(--text-primary);
          font-size: 1rem;
          line-height: 1.5;
          padding: 12px 16px;
          resize: none;
          outline: none;
          font-family: inherit;
          min-height: 24px;
          max-height: 120px;
          overflow-y: auto;
        }

        .chat-input::placeholder {
          color: var(--text-muted);
        }

        .chat-input::-webkit-scrollbar {
          width: 4px;
        }

        .chat-input::-webkit-scrollbar-thumb {
          background: var(--accent-primary);
          border-radius: 2px;
        }

        .input-actions {
          display: flex;
          align-items: center;
          gap: 8px;
        }

        .voice-button {
          width: 44px;
          height: 44px;
          border-radius: 50%;
          border: none;
          background: linear-gradient(135deg, var(--accent-warning), var(--accent-danger));
          color: white;
          cursor: pointer;
          transition: all var(--transition-normal);
          position: relative;
          overflow: hidden;
          display: flex;
          align-items: center;
          justify-content: center;
        }

        .voice-button:hover:not(:disabled) {
          transform: scale(1.1);
          box-shadow: 0 4px 16px rgba(245, 158, 11, 0.4);
        }

        .voice-button:disabled {
          opacity: 0.5;
          cursor: not-allowed;
        }

        .voice-button.recording {
          background: linear-gradient(135deg, var(--accent-danger), #dc2626);
          animation: pulse 1s ease-in-out infinite;
        }

        .voice-icon {
          font-size: 1.2rem;
          z-index: 2;
        }

        .recording-pulse {
          position: absolute;
          top: 0;
          left: 0;
          width: 100%;
          height: 100%;
          border-radius: 50%;
          background: rgba(245, 158, 11, 0.3);
          animation: recordingPulse 1.5s ease-in-out infinite;
        }

        .send-button {
          width: 44px;
          height: 44px;
          border-radius: 50%;
          border: none;
          background: linear-gradient(135deg, var(--accent-primary), var(--accent-secondary));
          color: white;
          cursor: pointer;
          transition: all var(--transition-normal);
          display: flex;
          align-items: center;
          justify-content: center;
          position: relative;
          overflow: hidden;
        }

        .send-button:hover:not(:disabled) {
          transform: scale(1.1);
          box-shadow: var(--shadow-glow);
        }

        .send-button:disabled {
          opacity: 0.5;
          cursor: not-allowed;
        }

        .send-icon {
          font-size: 1.2rem;
          z-index: 2;
        }

        .loading-spinner-small {
          width: 16px;
          height: 16px;
          border: 2px solid rgba(255, 255, 255, 0.3);
          border-top: 2px solid white;
          border-radius: 50%;
          animation: spin 1s linear infinite;
        }

        .voice-recording-indicator {
          display: flex;
          align-items: center;
          justify-content: center;
          gap: 12px;
          margin-top: 16px;
          padding: 12px 20px;
          background: rgba(245, 158, 11, 0.1);
          border: 1px solid rgba(245, 158, 11, 0.3);
          border-radius: 20px;
          animation: fadeIn 0.3s ease-out;
        }

        .recording-animation {
          display: flex;
          align-items: center;
          gap: 4px;
        }

        .recording-wave {
          width: 4px;
          height: 20px;
          background: var(--accent-warning);
          border-radius: 2px;
          animation: recordingWave 1.2s ease-in-out infinite;
        }

        .recording-wave:nth-child(1) { animation-delay: 0s; }
        .recording-wave:nth-child(2) { animation-delay: 0.1s; }
        .recording-wave:nth-child(3) { animation-delay: 0.2s; }

        .recording-text {
          color: var(--accent-warning);
          font-weight: 600;
          font-size: 0.9rem;
        }

        @keyframes typingBounce {
          0%, 80%, 100% {
            transform: scale(0);
            opacity: 0.5;
          }
          40% {
            transform: scale(1);
            opacity: 1;
          }
        }

        @keyframes recordingPulse {
          0% { transform: scale(1); opacity: 0.8; }
          50% { transform: scale(1.2); opacity: 0.4; }
          100% { transform: scale(1); opacity: 0.8; }
        }

        @keyframes recordingWave {
          0%, 100% { height: 20px; opacity: 0.7; }
          50% { height: 32px; opacity: 1; }
        }

        @media (max-width: 768px) {
          .chat-messages {
            padding: 16px;
            gap: 16px;
          }

          .message-bubble {
            max-width: 95%;
          }

          .message-avatar {
            width: 40px;
            height: 40px;
          }

          .message-content {
            padding: 16px 20px;
          }

          .suggestions-grid {
            flex-direction: column;
          }

          .suggestion-chip {
            width: 100%;
            text-align: center;
          }

          .chat-input-area {
            padding: 16px 20px 20px;
          }

          .input-wrapper {
            gap: 8px;
            padding: 6px;
          }

          .chat-input {
            padding: 10px 12px;
            font-size: 0.9rem;
          }

          .voice-button,
          .send-button {
            width: 40px;
            height: 40px;
          }

          .voice-icon,
          .send-icon {
            font-size: 1.1rem;
          }
        }
      `}</style>
    </div>
  );
};

export default ChatInterface;