import React, { useState, useEffect, useRef } from 'react';
import { X, Send, MessageSquare, AlertCircle } from 'lucide-react';

const ChatbotWidget = () => {
  const [isChatOpen, setIsChatOpen] = useState(false);
  const [inputMessage, setInputMessage] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [currentSessionId, setCurrentSessionId] = useState(null);
  const [isInitialized, setIsInitialized] = useState(false);
  const [error, setError] = useState(null);
  const [chatHistory, setChatHistory] = useState([
    {
      sender: 'model',
      text: 'Hello! I am your AI Data Assistant. To get started, please upload and analyze a bank statement. Once your data is ready, I can help you with insights and queries about your transactions.',
    },
  ]);
  const messagesEndRef = useRef(null);

  // Scroll to bottom on new message
  useEffect(() => {
    if (messagesEndRef.current) {
      messagesEndRef.current.scrollIntoView({ behavior: 'smooth' });
    }
  }, [chatHistory, isChatOpen]);

  // Listen for session changes (when user uploads/selects a statement)
  useEffect(() => {
    const handleSessionChange = (event) => {
      const { session_id } = event.detail;
      if (session_id) {
        initializeChatbot(session_id);
      }
    };

    window.addEventListener('statement-selected', handleSessionChange);
    return () =>
      window.removeEventListener('statement-selected', handleSessionChange);
  }, []);

  const initializeChatbot = async (sessionId) => {
    try {
      const token = localStorage.getItem('access_token');

      const response = await fetch(
        `http://localhost:5003/api/v1/chat/${sessionId}/initialize`,
        {
          method: 'POST',
          headers: {
            Authorization: `Bearer ${token}`,
            'Content-Type': 'application/json',
          },
        }
      );

      if (response.ok) {
        const data = await response.json();
        setCurrentSessionId(sessionId);
        setIsInitialized(true);
        setError(null);

        setChatHistory([
          {
            sender: 'model',
            text: `Great! I've loaded your bank statement with ${data.transaction_count} transactions. You can now ask me questions like:\n\n• "What's my total spending on food?"\n• "Show me my largest expenses"\n• "What are my income sources?"\n• "Analyze my spending pattern"`,
          },
        ]);
      } else {
        throw new Error('Failed to initialize chatbot');
      }
    } catch (err) {
      console.error('Error initializing chatbot:', err);
      setError('Failed to initialize chat. Please try again.');
    }
  };

  const handleSendMessage = async (e) => {
    if (e) e.preventDefault();
    if (inputMessage.trim() === '' || isLoading) return;

    if (!isInitialized || !currentSessionId) {
      setChatHistory((prev) => [
        ...prev,
        { sender: 'user', text: inputMessage.trim() },
        {
          sender: 'model',
          text: 'Please upload and analyze a bank statement first. I need data to work with!',
        },
      ]);
      setInputMessage('');
      return;
    }

    const userMessage = { sender: 'user', text: inputMessage.trim() };
    setChatHistory((prev) => [...prev, userMessage]);
    setInputMessage('');
    setIsLoading(true);
    setError(null);

    try {
      const token = localStorage.getItem('access_token');

      const response = await fetch(
        `http://localhost:5003/api/v1/chat/${currentSessionId}/message`,
        {
          method: 'POST',
          headers: {
            Authorization: `Bearer ${token}`,
            'Content-Type': 'application/json',
          },
          body: JSON.stringify({
            message: userMessage.text,
          }),
        }
      );

      if (!response.ok) {
        throw new Error('Failed to get response');
      }

      const data = await response.json();

      const aiMessage = {
        sender: 'model',
        text:
          data.response || 'I apologize, but I could not process your request.',
        data: data.data,
        sqlQuery: data.sql_query,
      };

      setChatHistory((prev) => [...prev, aiMessage]);
    } catch (err) {
      console.error('Error sending message:', err);
      const errorMessage = {
        sender: 'model',
        text: 'Sorry, I encountered an error processing your request. Please try again.',
      };
      setChatHistory((prev) => [...prev, errorMessage]);
      setError(err.message);
    } finally {
      setIsLoading(false);
    }
  };

  const handleKeyPress = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSendMessage();
    }
  };

  const handleClearHistory = async () => {
    if (!currentSessionId) return;

    try {
      const token = localStorage.getItem('access_token');

      await fetch(
        `http://localhost:5003/api/v1/chat/${currentSessionId}/clear`,
        {
          method: 'DELETE',
          headers: {
            Authorization: `Bearer ${token}`,
          },
        }
      );

      setChatHistory([
        {
          sender: 'model',
          text: 'Chat history cleared. How can I help you today?',
        },
      ]);
    } catch (err) {
      console.error('Error clearing history:', err);
    }
  };

  return (
    <>
      {isChatOpen && (
        <div className="fixed bottom-24 right-6 z-50 w-80 sm:w-96 h-[500px] bg-white rounded-2xl shadow-2xl border border-gray-200 flex flex-col">
          {/* Header */}
          <div className="flex justify-between items-center p-4 bg-gradient-to-r from-blue-600 to-blue-500 text-white rounded-t-2xl shadow-md">
            <div className="flex items-center">
              <MessageSquare className="w-5 h-5 mr-2" />
              <h3 className="font-semibold text-lg">AI Data Assistant</h3>
            </div>
            <div className="flex items-center gap-2">
              {isInitialized && (
                <button
                  onClick={handleClearHistory}
                  className="text-xs px-2 py-1 bg-blue-700 hover:bg-blue-800 rounded transition-colors"
                  title="Clear history"
                >
                  Clear
                </button>
              )}
              <button
                onClick={() => setIsChatOpen(false)}
                className="p-1.5 rounded-full hover:bg-blue-700 transition-colors"
              >
                <X className="w-5 h-5" />
              </button>
            </div>
          </div>

          {/* Status Indicator */}
          {isInitialized && (
            <div className="px-4 py-2 bg-green-50 border-b border-green-200">
              <p className="text-xs text-green-700 flex items-center gap-2">
                <span className="w-2 h-2 bg-green-500 rounded-full animate-pulse"></span>
                Connected to your data
              </p>
            </div>
          )}

          {error && (
            <div className="px-4 py-2 bg-red-50 border-b border-red-200 flex items-center gap-2">
              <AlertCircle className="w-4 h-4 text-red-600" />
              <p className="text-xs text-red-700">{error}</p>
            </div>
          )}

          {/* Message Area */}
          <div className="flex-1 overflow-y-auto p-4 space-y-3 bg-gray-50">
            {chatHistory.map((message, index) => (
              <div
                key={index}
                className={`flex ${message.sender === 'user' ? 'justify-end' : 'justify-start'}`}
              >
                <div
                  className={`max-w-[80%] px-4 py-2.5 rounded-2xl text-sm shadow-sm ${
                    message.sender === 'user'
                      ? 'bg-blue-500 text-white rounded-br-sm'
                      : 'bg-white text-gray-800 rounded-tl-sm border border-gray-100'
                  }`}
                >
                  <p className="whitespace-pre-wrap">{message.text}</p>
                  {message.data && message.data.length > 0 && (
                    <div className="mt-2 p-2 bg-gray-50 rounded text-xs">
                      <p className="font-semibold mb-1">Data Summary:</p>
                      <p>{message.data.length} records found</p>
                    </div>
                  )}
                </div>
              </div>
            ))}
            {isLoading && (
              <div className="flex justify-start">
                <div className="bg-white border border-gray-100 text-gray-600 px-4 py-3 rounded-2xl rounded-tl-sm text-sm shadow-sm">
                  <div className="flex space-x-1">
                    <span className="inline-block w-2 h-2 bg-gray-400 rounded-full animate-bounce"></span>
                    <span
                      className="inline-block w-2 h-2 bg-gray-400 rounded-full animate-bounce"
                      style={{ animationDelay: '0.2s' }}
                    ></span>
                    <span
                      className="inline-block w-2 h-2 bg-gray-400 rounded-full animate-bounce"
                      style={{ animationDelay: '0.4s' }}
                    ></span>
                  </div>
                </div>
              </div>
            )}
            <div ref={messagesEndRef} />
          </div>

          {/* Input Field */}
          <div className="p-4 border-t border-gray-200 bg-white rounded-b-2xl">
            <div className="flex items-center space-x-2">
              <input
                type="text"
                value={inputMessage}
                onChange={(e) => setInputMessage(e.target.value)}
                onKeyPress={handleKeyPress}
                placeholder={
                  isInitialized ? 'Ask a question...' : 'Upload data first...'
                }
                disabled={isLoading}
                className="flex-1 px-4 py-2.5 border border-gray-300 rounded-full focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent text-sm disabled:bg-gray-50"
              />
              <button
                onClick={handleSendMessage}
                disabled={isLoading || !inputMessage.trim()}
                className="bg-blue-600 text-white p-2.5 rounded-full hover:bg-blue-700 transition-colors disabled:bg-blue-300 disabled:cursor-not-allowed shadow-md"
              >
                <Send className="w-5 h-5" />
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Floating Chat Button */}
      <button
        onClick={() => setIsChatOpen(!isChatOpen)}
        className="fixed bottom-6 right-6 z-50 w-16 h-16 rounded-full bg-gradient-to-r from-blue-600 to-blue-500 flex items-center justify-center text-white shadow-2xl hover:shadow-xl transition-all duration-300 hover:scale-110 group"
        aria-label="Toggle chat"
      >
        {isChatOpen ? (
          <X className="w-7 h-7 transition-transform duration-300 group-hover:rotate-90" />
        ) : (
          <MessageSquare className="w-7 h-7 transition-transform duration-300 group-hover:scale-110" />
        )}
        {!isChatOpen && (
          <span className="absolute -top-1 -right-1 w-4 h-4 bg-red-500 rounded-full border-2 border-white animate-pulse"></span>
        )}
      </button>
    </>
  );
};

export default ChatbotWidget;
