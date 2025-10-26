import React, { useState, useEffect, useRef } from 'react';
import { useSearchParams } from 'react-router-dom';
import axios from 'axios';
import {
  Send,
  Bot,
  User,
  FileText,
  AlertCircle,
  CheckCircle,
  Loader,
  MessageSquare,
  Search,
  Filter,
} from 'lucide-react';

const ChatInterface = () => {
  const [searchParams] = useSearchParams();
  const [messages, setMessages] = useState([]);
  const [inputMessage, setInputMessage] = useState('');
  const [loading, setLoading] = useState(false);
  const [documents, setDocuments] = useState([]);
  const [selectedDocument, setSelectedDocument] = useState(
    searchParams.get('document') || ''
  );
  const [queryHistory, setQueryHistory] = useState([]);
  const [showHistory, setShowHistory] = useState(false);
  const messagesEndRef = useRef(null);

  useEffect(() => {
    fetchDocuments();
    fetchQueryHistory();
  }, []);

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  const fetchDocuments = async () => {
    try {
      const response = await axios.get('/api/documents/');
      setDocuments(response.data.documents.filter((doc) => doc.is_processed));
    } catch (error) {
      console.error('Failed to fetch documents:', error);
    }
  };

  const fetchQueryHistory = async () => {
    try {
      const response = await axios.get('/api/query/history');
      setQueryHistory(response.data.queries);
    } catch (error) {
      console.error('Failed to fetch query history:', error);
    }
  };

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  const sendMessage = async (e) => {
    e.preventDefault();
    if (!inputMessage.trim() || loading) return;

    const userMessage = {
      id: Date.now(),
      type: 'user',
      content: inputMessage,
      timestamp: new Date(),
    };

    setMessages((prev) => [...prev, userMessage]);
    setInputMessage('');
    setLoading(true);

    try {
      const response = await axios.post('/api/query/ask', {
        question: inputMessage,
        document_id: selectedDocument || null,
        query_type: 'question',
      });

      const botMessage = {
        id: Date.now() + 1,
        type: 'bot',
        content: response.data.answer,
        confidence: response.data.confidence_score,
        citations: response.data.citations,
        retrieved_chunks: response.data.retrieved_chunks,
        pii_detected: response.data.pii_detected,
        warnings: response.data.warnings,
        timestamp: new Date(),
      };

      setMessages((prev) => [...prev, botMessage]);
      fetchQueryHistory(); // Refresh history
    } catch (error) {
      console.error('Failed to send message:', error);
      const errorMessage = {
        id: Date.now() + 1,
        type: 'bot',
        content:
          'Sorry, I encountered an error processing your question. Please try again.',
        isError: true,
        timestamp: new Date(),
      };
      setMessages((prev) => [...prev, errorMessage]);
    } finally {
      setLoading(false);
    }
  };

  const getConfidenceClass = (confidence) => {
    if (confidence >= 0.8) return 'confidence-high';
    if (confidence >= 0.6) return 'confidence-medium';
    return 'confidence-low';
  };

  const formatTime = (timestamp) => {
    return new Date(timestamp).toLocaleTimeString('en-US', {
      hour: '2-digit',
      minute: '2-digit',
    });
  };

  const loadHistoryQuery = (query) => {
    setInputMessage(query.question);
    setShowHistory(false);
  };

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
      <div className="grid grid-cols-1 lg:grid-cols-4 gap-8">
        {/* Sidebar */}
        <div className="lg:col-span-1 space-y-6">
          {/* Document Selection */}
          <div className="card">
            <h3 className="text-lg font-semibold text-gray-900 mb-4">
              Select Document
            </h3>
            <div className="space-y-2">
              <button
                onClick={() => setSelectedDocument('')}
                className={`w-full text-left px-3 py-2 rounded-md text-sm ${
                  selectedDocument === ''
                    ? 'bg-blue-100 text-blue-700'
                    : 'text-gray-700 hover:bg-gray-100'
                }`}
              >
                All Documents
              </button>
              {documents.map((doc) => (
                <button
                  key={doc.id}
                  onClick={() => setSelectedDocument(doc.id)}
                  className={`w-full text-left px-3 py-2 rounded-md text-sm truncate ${
                    selectedDocument === doc.id
                      ? 'bg-blue-100 text-blue-700'
                      : 'text-gray-700 hover:bg-gray-100'
                  }`}
                >
                  {doc.title || doc.original_filename}
                </button>
              ))}
            </div>
          </div>

          {/* Query History */}
          <div className="card">
            <div className="flex items-center justify-between mb-4">
              <h3 className="text-lg font-semibold text-gray-900">
                Recent Queries
              </h3>
              <button
                onClick={() => setShowHistory(!showHistory)}
                className="text-sm text-blue-600 hover:text-blue-700"
              >
                {showHistory ? 'Hide' : 'Show'}
              </button>
            </div>
            {showHistory && (
              <div className="space-y-2 max-h-64 overflow-y-auto">
                {queryHistory.slice(0, 10).map((query) => (
                  <button
                    key={query.id}
                    onClick={() => loadHistoryQuery(query)}
                    className="w-full text-left px-3 py-2 rounded-md text-sm text-gray-700 hover:bg-gray-100 truncate"
                  >
                    {query.question}
                  </button>
                ))}
                {queryHistory.length === 0 && (
                  <p className="text-sm text-gray-500">No recent queries</p>
                )}
              </div>
            )}
          </div>
        </div>

        {/* Chat Area */}
        <div className="lg:col-span-3">
          <div className="card h-[600px] flex flex-col">
            {/* Chat Header */}
            <div className="border-b border-gray-200 pb-4 mb-4">
              <div className="flex items-center space-x-3">
                <MessageSquare className="h-6 w-6 text-blue-500" />
                <div>
                  <h2 className="text-xl font-semibold text-gray-900">
                    Document Q&A
                  </h2>
                  <p className="text-sm text-gray-600">
                    {selectedDocument
                      ? `Ask questions about: ${
                          documents.find((d) => d.id === selectedDocument)
                            ?.title || 'Selected Document'
                        }`
                      : 'Ask questions about any of your documents'}
                  </p>
                </div>
              </div>
            </div>

            {/* Messages */}
            <div className="flex-1 overflow-y-auto space-y-4 mb-4">
              {messages.length === 0 ? (
                <div className="text-center py-12">
                  <Bot className="mx-auto h-12 w-12 text-gray-400" />
                  <h3 className="mt-2 text-lg font-medium text-gray-900">
                    Start a conversation
                  </h3>
                  <p className="mt-1 text-sm text-gray-500">
                    Ask questions about your documents to get started
                  </p>
                </div>
              ) : (
                messages.map((message) => (
                  <div
                    key={message.id}
                    className={`flex ${
                      message.type === 'user' ? 'justify-end' : 'justify-start'
                    }`}
                  >
                    <div
                      className={`flex space-x-3 max-w-3xl ${
                        message.type === 'user'
                          ? 'flex-row-reverse space-x-reverse'
                          : ''
                      }`}
                    >
                      <div
                        className={`flex-shrink-0 h-8 w-8 rounded-full flex items-center justify-center ${
                          message.type === 'user'
                            ? 'bg-blue-500'
                            : message.isError
                            ? 'bg-red-500'
                            : 'bg-gray-500'
                        }`}
                      >
                        {message.type === 'user' ? (
                          <User className="h-4 w-4 text-white" />
                        ) : (
                          <Bot className="h-4 w-4 text-white" />
                        )}
                      </div>

                      <div
                        className={`rounded-lg px-4 py-2 ${
                          message.type === 'user'
                            ? 'bg-blue-500 text-white'
                            : message.isError
                            ? 'bg-red-50 text-red-800 border border-red-200'
                            : 'bg-gray-100 text-gray-900'
                        }`}
                      >
                        <p className="text-sm">{message.content}</p>

                        {message.type === 'bot' && !message.isError && (
                          <div className="mt-2 space-y-2">
                            {message.confidence !== undefined && (
                              <div className="flex items-center space-x-2">
                                <span className="text-xs text-gray-500">
                                  Confidence:
                                </span>
                                <span
                                  className={`text-xs font-medium ${getConfidenceClass(
                                    message.confidence
                                  )}`}
                                >
                                  {Math.round(message.confidence * 100)}%
                                </span>
                              </div>
                            )}

                            {message.pii_detected && (
                              <div className="flex items-center space-x-1 text-xs text-yellow-600">
                                <AlertCircle className="h-3 w-3" />
                                <span>PII detected and redacted</span>
                              </div>
                            )}

                            {message.warnings &&
                              message.warnings.length > 0 && (
                                <div className="text-xs text-yellow-600">
                                  {message.warnings.join(', ')}
                                </div>
                              )}

                            {message.citations &&
                              message.citations.length > 0 && (
                                <div className="mt-2">
                                  <p className="text-xs text-gray-500 mb-1">
                                    Sources:
                                  </p>
                                  <div className="space-y-1">
                                    {message.citations.map(
                                      (citation, index) => (
                                        <p
                                          key={index}
                                          className="citation text-xs"
                                        >
                                          {citation}
                                        </p>
                                      )
                                    )}
                                  </div>
                                </div>
                              )}
                          </div>
                        )}

                        <p className="text-xs opacity-70 mt-1">
                          {formatTime(message.timestamp)}
                        </p>
                      </div>
                    </div>
                  </div>
                ))
              )}

              {loading && (
                <div className="flex justify-start">
                  <div className="flex space-x-3">
                    <div className="flex-shrink-0 h-8 w-8 rounded-full bg-gray-500 flex items-center justify-center">
                      <Bot className="h-4 w-4 text-white" />
                    </div>
                    <div className="bg-gray-100 rounded-lg px-4 py-2">
                      <div className="flex items-center space-x-2">
                        <Loader className="h-4 w-4 animate-spin" />
                        <span className="text-sm text-gray-600">
                          Thinking...
                        </span>
                      </div>
                    </div>
                  </div>
                </div>
              )}

              <div ref={messagesEndRef} />
            </div>

            {/* Input Form */}
            <form
              onSubmit={sendMessage}
              className="border-t border-gray-200 pt-4"
            >
              <div className="flex space-x-4">
                <input
                  type="text"
                  value={inputMessage}
                  onChange={(e) => setInputMessage(e.target.value)}
                  placeholder="Ask a question about your documents..."
                  className="flex-1 input-field"
                  disabled={loading}
                />
                <button
                  type="submit"
                  disabled={!inputMessage.trim() || loading}
                  className="btn-primary disabled:opacity-50 disabled:cursor-not-allowed"
                >
                  <Send className="h-4 w-4" />
                </button>
              </div>
            </form>
          </div>
        </div>
      </div>
    </div>
  );
};

export default ChatInterface;
