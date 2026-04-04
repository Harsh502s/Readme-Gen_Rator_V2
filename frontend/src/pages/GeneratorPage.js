import React, { useState, useEffect } from 'react';
import axios from 'axios';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import './GeneratorPage.css';

const REACT_APP_API_URL = process.env.REACT_APP_API_URL || 'http://127.0.0.1:5000';

export default function GeneratorPage() {
  const [repoUrl, setRepoUrl] = useState('');
  const [selectedModel, setSelectedModel] = useState('');
  const [availableModels, setAvailableModels] = useState([]);
  const [isGenerating, setIsGenerating] = useState(false);
  const [generatedReadme, setGeneratedReadme] = useState('');
  const [error, setError] = useState('');
  const [backendStatus, setBackendStatus] = useState('checking');

  useEffect(() => {
    checkBackendStatus();
    fetchAvailableModels();
  }, []);

  const checkBackendStatus = async () => {
    try {
      const response = await axios.get(`${REACT_APP_API_URL}/healthchecker`);
      if (response.data.status === 'Backend is running!') {
        setBackendStatus('connected');
      } else {
        setBackendStatus('disconnected');
      }
    } catch (err) {
      setBackendStatus('disconnected');
    }
  };

  const fetchAvailableModels = async () => {
    try {
      const response = await axios.get(`${REACT_APP_API_URL}/models`);
      setAvailableModels(response.data.available_models);
      if (response.data.available_models.length > 0) {
        setSelectedModel(response.data.available_models[0]);
      }
    } catch (err) {
      console.error('Error fetching models:', err);
    }
  };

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

  const generateReadme = async () => {
    if (!repoUrl.trim()) {
      setError('Please enter a GitHub repository URL');
      return;
    }
    if (!selectedModel) {
      setError('Please select an AI model');
      return;
    }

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

  const copyToClipboard = async () => {
    try {
      await navigator.clipboard.writeText(generatedReadme);
      alert('README copied to clipboard!');
    } catch (err) {
      console.error('Failed to copy to clipboard:', err);
    }
  };

  const downloadReadme = () => {
    const element = document.createElement('a');
    const file = new Blob([generatedReadme], { type: 'text/markdown' });
    element.href = URL.createObjectURL(file);
    element.download = 'README.md';
    document.body.appendChild(element);
    element.click();
    document.body.removeChild(element);
  };

  return (
    <div className="generator-page">
      <div className="container">
        <div className="dashboard-header">
          <div>
            <h1>Dashboard</h1>
            <div className={`status-badge ${backendStatus}`}>
              Backend: {backendStatus}
            </div>
          </div>
        </div>

        <div className="generator-grid">
          {/* Controls Column */}
          <div className="controls-column">
            <div className="glass-card control-card">
              <h3>Generate New</h3>
              
              <div className="input-group">
                <label>GitHub Repository URL</label>
                <input
                  type="url"
                  value={repoUrl}
                  onChange={(e) => setRepoUrl(e.target.value)}
                  placeholder="https://github.com/username/repo"
                  disabled={isGenerating}
                  className="glass-input"
                />
              </div>

              <div className="input-group">
                <label>AI Model</label>
                <div className="model-selector-wrapper">
                  <select
                    value={selectedModel}
                    onChange={(e) => setSelectedModel(e.target.value)}
                    disabled={isGenerating}
                    className="glass-input"
                  >
                    <option value="">Select a model...</option>
                    {availableModels.map((model) => (
                      <option key={model} value={model}>{model}</option>
                    ))}
                  </select>
                  <button onClick={refreshModels} className="icon-btn" title="Refresh Models">
                    🔄
                  </button>
                </div>
              </div>

              {error && <div className="error-toast">{error}</div>}

              <button 
                onClick={generateReadme} 
                className="btn-primary-glow w-full mt-4 flex items-center justify-center gap-2"
                disabled={isGenerating || !repoUrl || !selectedModel}
                style={{ width: '100%', marginTop: '1rem', height: '48px' }}
              >
                {isGenerating ? (
                  <>
                    <span className="spinner-small"></span> Generating...
                  </>
                ) : (
                  '✨ Generate README'
                )}
              </button>
            </div>
          </div>

          {/* Result Column */}
          <div className="result-column">
            <div className="glass-card result-card">
              <div className="result-header">
                <h3>{generatedReadme ? 'Preview' : 'Waiting for generation...'}</h3>
                {generatedReadme && (
                  <div className="result-actions">
                    <button onClick={copyToClipboard} className="btn-outline-glass btn-sm">Copy MD</button>
                    <button onClick={downloadReadme} className="btn-outline-glass btn-sm">Download MD</button>
                  </div>
                )}
              </div>
              
              <div className="result-content-container">
                {generatedReadme ? (
                  <div className="markdown-preview">
                    <ReactMarkdown remarkPlugins={[remarkGfm]}>
                      {generatedReadme}
                    </ReactMarkdown>
                  </div>
                ) : (
                  <div className="empty-state">
                    <span className="empty-icon">📝</span>
                    <p>Enter a repository URL and click generate to see your README here.</p>
                  </div>
                )}
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
