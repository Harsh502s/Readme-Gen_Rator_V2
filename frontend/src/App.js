import React, { useState, useEffect } from 'react';
import axios from 'axios';
import './App.css';
// Importing environment variables
const REACT_APP_API_URL = process.env.REACT_APP_API_URL || 'http://127.0.0.1:5000';

function App() {
  // State management for the component
  const [repoUrl, setRepoUrl] = useState('');
  const [selectedModel, setSelectedModel] = useState('');
  const [availableModels, setAvailableModels] = useState([]);
  const [isGenerating, setIsGenerating] = useState(false);
  const [generatedReadme, setGeneratedReadme] = useState('');
  const [error, setError] = useState('');
  const [backendStatus, setBackendStatus] = useState('checking');

  // Check if backend is running when component mounts
  useEffect(() => {
    checkBackendStatus();
    fetchAvailableModels();
  }, []);

  // Function to check if Flask backend is running
  const checkBackendStatus = async () => {
    try {
      const response = await axios.get(`${REACT_APP_API_URL}/healthchecker`);
      if (response.data === 'Backend is running!') {
        setBackendStatus('connected');
      }
    } catch (err) {
      setBackendStatus('disconnected');
      setError('Cannot connect to backend. Make sure Flask server is running.');
    }
  };

  // Function to fetch available AI models from backend
  const fetchAvailableModels = async () => {
    try {
      const response = await axios.get(`${REACT_APP_API_URL}/models`);
      setAvailableModels(response.data.available_models);
      // Set default model to first available model
      if (response.data.available_models.length > 0) {
        setSelectedModel(response.data.available_models[0]);
      }
    } catch (err) {
      console.error('Error fetching models:', err);
    }
  };

  // Function to refresh available models
  const refreshModels = async () => {
    try {
      setError('');
      const response = await axios.post(`${REACT_APP_API_URL}/refresh-models`);
      if (response.data.success) {
        setAvailableModels(response.data.available_models);
        if (response.data.available_models.length > 0) {
          setSelectedModel(response.data.available_models[0]);
        }
      }
    } catch (err) {
      setError('Error refreshing models: ' + (err.response?.data?.error || err.message));
    }
  };

  // Function to generate README
  const generateReadme = async () => {
    // Validate input
    if (!repoUrl.trim()) {
      setError('Please enter a GitHub repository URL');
      return;
    }

    if (!selectedModel) {
      setError('Please select an AI model');
      return;
    }

    // Validate GitHub URL format
    const githubUrlPattern = /^https:\/\/github\.com\/[^\/]+\/[^\/]+\/?$/;
    if (!githubUrlPattern.test(repoUrl.trim())) {
      setError('Please enter a valid GitHub repository URL (e.g., https://github.com/username/repository)');
      return;
    }

    setIsGenerating(true);
    setError('');
    setGeneratedReadme('');

    try {
      const response = await axios.post(`${REACT_APP_API_URL}/generate-readme`, {
        repo_url: repoUrl.trim(),
        model: selectedModel
      });

      if (response.data.readme) {
        setGeneratedReadme(response.data.readme);
      }
    } catch (err) {
      setError('Error generating README: ' + (err.response?.data?.error || err.message));
    } finally {
      setIsGenerating(false);
    }
  };

  // Function to copy README to clipboard
  const copyToClipboard = async () => {
    try {
      await navigator.clipboard.writeText(generatedReadme);
      alert('README copied to clipboard!');
    } catch (err) {
      console.error('Failed to copy to clipboard:', err);
    }
  };

  // Function to download README as HTML file
  const downloadReadme = () => {
    const element = document.createElement('a');
    const file = new Blob([generatedReadme], { type: 'text/html' });
    element.href = URL.createObjectURL(file);
    element.download = 'README.html';
    document.body.appendChild(element);
    element.click();
    document.body.removeChild(element);
  };

  return (
    <div className="App">
      <header className="App-header">
        <div style={{ textAlign: 'center', width: '100%' }}>
          <h1>🚀 AI README Generator</h1>
          <p>Generate professional README files for your GitHub repositories using AI</p>
        </div>
        
        {/* Backend Status Indicator */}
        <div className={`status-indicator ${backendStatus}`}>
          <span className="status-dot"></span>
          Backend Status: {backendStatus === 'connected' ? 'Connected' : 
                          backendStatus === 'disconnected' ? 'Disconnected' : 'Checking...'}
        </div>
      </header>

      <main className="main-content">
        {/* Input Form */}
        <div className="form-container">
          <div className="input-group">
            <label htmlFor="repo-url">GitHub Repository URL:</label>
            <input
              id="repo-url"
              type="url"
              value={repoUrl}
              onChange={(e) => setRepoUrl(e.target.value)}
              placeholder="https://github.com/username/repository"
              className="url-input"
              disabled={isGenerating}
            />
          </div>

          <div className="input-group">
            <label htmlFor="model-select">AI Model:</label>
            <div className="model-selector">
              <select
                id="model-select"
                value={selectedModel}
                onChange={(e) => setSelectedModel(e.target.value)}
                disabled={isGenerating}
                className="model-select"
              >
                <option value="">Select a model...</option>
                {availableModels.map((model) => (
                  <option key={model} value={model}>
                    {model}
                  </option>
                ))}
              </select>
              <button
                onClick={refreshModels}
                className="refresh-button"
                disabled={isGenerating}
                title="Refresh available models"
              >
                🔄
              </button>
            </div>
          </div>

          <button
            onClick={generateReadme}
            className="generate-button"
            disabled={isGenerating || !repoUrl || !selectedModel}
          >
            {isGenerating ? (
              <>
                <span className="spinner"></span>
                Generating README...
              </>
            ) : (
              '✨ Generate README'
            )}
          </button>
        </div>

        {/* Error Display */}
        {error && (
          <div className="error-message">
            <strong>Error:</strong> {error}
          </div>
        )}

        {/* Generated README Display */}
        {generatedReadme && (
          <div className="readme-container">
            <div className="readme-header">
              <h2>Generated README</h2>
              <div className="readme-actions">
                <button onClick={copyToClipboard} className="action-button copy-button">
                  📋 Copy HTML
                </button>
                <button onClick={downloadReadme} className="action-button download-button">
                  💾 Download
                </button>
              </div>
            </div>
            
            {/* Preview of generated README */}
            <div className="readme-preview">
              <h3>Preview:</h3>
              <div 
                className="readme-content"
                dangerouslySetInnerHTML={{ __html: generatedReadme }}
              />
            </div>
            
            {/* Raw HTML Code */}
            <div className="readme-raw">
              <h3>Raw HTML:</h3>
              <pre>
                <code>{generatedReadme}</code>
              </pre>
            </div>
          </div>
        )}
      </main>

      {/* Separate Information Section */}
      <main className="info-content">
        <div className="limitations-container">
          <div className="guide-section">
            <h3>📋 Step-by-step guide:</h3>
            <div className="guide-steps">
              <div className="guide-step">
                <span className="step-number">1️⃣</span>
                <div>
                  <strong>Enter Repository URL</strong>
                  <p>Paste the GitHub repository URL</p>
                </div>
              </div>
              <div className="guide-step">
                <span className="step-number">2️⃣</span>
                <div>
                  <strong>Choose Gemini Model</strong>
                  <p>Select a specific model or use auto-selection</p>
                </div>
              </div>
              <div className="guide-step">
                <span className="step-number">3️⃣</span>
                <div>
                  <strong>Generate</strong>
                  <p>Click the generate button and wait for AI processing</p>
                </div>
              </div>
              <div className="guide-step">
                <span className="step-number">4️⃣</span>
                <div>
                  <strong>Download/Copy</strong>
                  <p>Get your professionally generated README</p>
                </div>
              </div>
            </div>
          </div>

          <div className="features-limitations">
            <div className="features-section">
              <h3>✨ Features:</h3>
              <div className="features-grid">
                <div className="feature-item">
                  <span className="feature-icon">✨</span>
                  <span>Powered by Google Gemini AI</span>
                </div>
                <div className="feature-item">
                  <span className="feature-icon">🔍</span>
                  <span>Advanced code analysis</span>
                </div>
                <div className="feature-item">
                  <span className="feature-icon">📝</span>
                  <span>Professional documentation generation</span>
                </div>
                <div className="feature-item">
                  <span className="feature-icon">📊</span>
                  <span>Multiple output formats</span>
                </div>
                <div className="feature-item">
                  <span className="feature-icon">🎯</span>
                  <span>Smart content optimization</span>
                </div>
              </div>
            </div>

            <div className="limitations-section">
              <h3>⚠️ Technical Limitations:</h3>
              <div className="limitations-grid">
                <div className="limitation-item">
                  <strong>Max files:</strong>
                  <span>20 per repository</span>
                </div>
                <div className="limitation-item">
                  <strong>Max file size:</strong>
                  <span>10 MB per file</span>
                </div>
                <div className="limitation-item">
                  <strong>Max total size:</strong>
                  <span>50 MB per repository</span>
                </div>
                <div className="limitation-item">
                  <strong>Timeout:</strong>
                  <span>2 minutes per request</span>
                </div>
              </div>
            </div>
          </div>
        </div>
      </main>

      <footer className="App-footer">
        <p>Built with React and powered by Google's Gemini AI 🤖</p>
      </footer>
    </div>
  );
}

export default App;