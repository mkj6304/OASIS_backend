import React, { useState, useRef, useEffect } from 'react';
import './HarborAIPage.css';
import { Send, Bot, User, Loader2, Download, Copy, Book, Fish, Dna, BarChart3, Waves, Filter } from 'lucide-react';

const HarborAI = () => {
  const [messages, setMessages] = useState([
    {
      id: 1,
      text: "Welcome to HarborAI! 🌊 I'm your expert assistant specializing in oceanography, taxonomy, morphology, otolith analysis, eDNA, abundance estimation, and marine research. How can I help you with your marine science questions today?",
      sender: 'bot',
      timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
    }
  ]);

  const [inputMessage, setInputMessage] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const messagesEndRef = useRef(null);
  const apiBase = (process.env.REACT_APP_API_BASE || 'http://127.0.0.1:8000').replace(/\/$/, '');

  const expertiseTopics = [
    { icon: <Waves size={16} />, name: 'Oceanography', desc: 'Currents, tides, water chemistry' },
    { icon: <Fish size={16} />, name: 'Taxonomy', desc: 'Species identification & classification' },
    { icon: <Book size={16} />, name: 'Morphology', desc: 'Physical structures & adaptations' },
    { icon: <Filter size={16} />, name: 'Otolith Analysis', desc: 'Fish age & growth patterns' },
    { icon: <Dna size={16} />, name: 'eDNA', desc: 'Environmental DNA sampling' },
    { icon: <BarChart3 size={16} />, name: 'Abundance', desc: 'Population estimation methods' }
  ];

  const exampleQuestions = [
    "Explain otolith microchemistry analysis",
    "How to estimate fish abundance using eDNA?",
    "Describe morphological adaptations in deep-sea fish",
    "What's the latest in marine taxonomy methods?",
    "How does ocean acidification affect otolith formation?"
  ];

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  const handleSend = async () => {
    if (!inputMessage.trim() || isLoading) return;

    const userMessage = {
      id: messages.length + 1,
      text: inputMessage,
      sender: 'user',
      timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
    };

    setMessages(prev => [...prev, userMessage]);
    setInputMessage('');
    setIsLoading(true);

    try {
      const response = await fetch(`${apiBase}/ai/chat`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json'
        },
        body: JSON.stringify({
          message: inputMessage,
          temperature: 0.4
        }),
      });

      if (!response.ok) {
        const errorData = await response.json();
        throw new Error(errorData.detail || 'HarborAI request failed');
      }

      const data = await response.json();
      const botResponse = data.answer;

      const botMessage = {
        id: messages.length + 2,
        text: botResponse,
        sender: 'bot',
        timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
      };

      setMessages(prev => [...prev, botMessage]);
    } catch (error) {
      console.error('Error:', error);
      const errorMessage = {
        id: messages.length + 2,
        text: `Sorry, I encountered an error: ${error.message}. Please try again shortly.`,
        sender: 'bot',
        timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
      };
      setMessages(prev => [...prev, errorMessage]);
    } finally {
      setIsLoading(false);
    }
  };

  const handleKeyPress = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  const handleExampleClick = (question) => {
    setInputMessage(question);
  };

  const handleCopy = (text) => {
    navigator.clipboard.writeText(text);
    // You could add a toast notification here
  };

  const handleDownloadChat = () => {
    const chatText = messages.map(m =>
      `${m.sender === 'user' ? 'You' : 'HarborAI'} (${m.timestamp}): ${m.text}`
    ).join('\n\n');

    const blob = new Blob([chatText], { type: 'text/plain' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `harborai-chat-${new Date().toISOString().split('T')[0]}.txt`;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
  };

  const clearChat = () => {
    setMessages([
      {
        id: 1,
        text: "Welcome to HarborAI! 🌊 I'm your expert assistant specializing in oceanography, taxonomy, morphology, otolith analysis, eDNA, abundance estimation, and marine research. How can I help you with your marine science questions today?",
        sender: 'bot',
        timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
      }
    ]);
  };

  return (
    <div className="harborai-container">
      <div className="harborai-header">
        <div className="header-left">
          <div className="logo">
            <Bot size={28} />
            <h1>HarborAI</h1>
          </div>
          <span className="subtitle">Marine Science Expert Assistant</span>
        </div>
        <div className="header-right">
          <button
            className="clear-btn"
            onClick={clearChat}
            title="Clear chat"
          >
            Clear
          </button>
          <button
            className="download-btn"
            onClick={handleDownloadChat}
            title="Download chat"
          >
            <Download size={20} />
          </button>
        </div>
      </div>


      <div className="expertise-section">
        <h3><Book size={18} /> My Expertise Areas</h3>
        <div className="topics-grid">
          {expertiseTopics.map((topic, index) => (
            <div key={index} className="topic-card">
              <div className="topic-icon">{topic.icon}</div>
              <div className="topic-info">
                <strong>{topic.name}</strong>
                <small>{topic.desc}</small>
              </div>
            </div>
          ))}
        </div>
      </div>

      <div className="chat-container">
        <div className="messages-container">
          {messages.map((message) => (
            <div
              key={message.id}
              className={`message ${message.sender}`}
            >
              <div className="message-header">
                <div className="message-sender">
                  {message.sender === 'bot' ? (
                    <>
                      <Bot size={16} />
                      <span>HarborAI</span>
                    </>
                  ) : (
                    <>
                      <User size={16} />
                      <span>You</span>
                    </>
                  )}
                </div>
                <span className="message-time">{message.timestamp}</span>
                <button
                  className="copy-btn"
                  onClick={() => handleCopy(message.text)}
                  title="Copy message"
                >
                  <Copy size={14} />
                </button>
              </div>
              <div className="message-content">
                {message.text.split('\n').map((line, i) => (
                  <p key={i}>{line}</p>
                ))}
              </div>
            </div>
          ))}
          {isLoading && (
            <div className="message bot">
              <div className="message-header">
                <Bot size={16} />
                <span>HarborAI</span>
              </div>
              <div className="message-content loading">
                <Loader2 className="spinner" size={20} />
                <span>Analyzing your marine science query...</span>
              </div>
            </div>
          )}
          <div ref={messagesEndRef} />
        </div>

        <div className="quick-questions">
          <h4>Try asking about:</h4>
          <div className="questions-grid">
            {exampleQuestions.map((question, index) => (
              <button
                key={index}
                className="question-chip"
                onClick={() => handleExampleClick(question)}
              >
                {question}
              </button>
            ))}
          </div>
        </div>

        <div className="input-container">
          <textarea
            value={inputMessage}
            onChange={(e) => setInputMessage(e.target.value)}
            onKeyPress={handleKeyPress}
            placeholder="Ask me about oceanography, taxonomy, otolith analysis, eDNA, or any marine science topic..."
            rows="3"
            disabled={isLoading}
          />
          <button
            onClick={handleSend}
            disabled={isLoading || !inputMessage.trim()}
            className="send-btn"
            title="Send message"
          >
            {isLoading ? (
              <Loader2 className="spinner" size={20} />
            ) : (
              <Send size={20} />
            )}
          </button>
        </div>
      </div>

      <div className="footer">
        <small>
          HarborAI v1.0 • Expert in Marine Sciences • Powered by OpenAI •
          Responses may contain inaccuracies - verify critical information
        </small>
      </div>
    </div>
  );
};

export default HarborAI;
