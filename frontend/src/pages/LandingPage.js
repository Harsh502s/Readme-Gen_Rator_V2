import React from 'react';
import { Link } from 'react-router-dom';
import { useAuth } from '../contexts/AuthContext';
import './LandingPage.css';

export default function LandingPage() {
  const { currentUser } = useAuth();
  const ctaLink = currentUser ? "/generator" : "/login";

  return (
    <div className="landing-page">
      {/* Hero Section */}
      <section className="hero-section">
        <div className="hero-glow"></div>
        <div className="container hero-container">
          <div className="hero-badge">
            <span className="badge-icon">⚡</span>
            <span>AI-Powered Documentation</span>
          </div>
          
          <h1 className="hero-title">
            Elevate Your Repositories Using <br />
            <span className="text-gradient">AI-Driven READMEs</span>
          </h1>
          
          <p className="hero-subtitle">
            An innovative software platform that simplifies your documentation, enhances 
            readability, and helps your projects stand out seamlessly.
          </p>

          <div className="hero-cta">
            <Link to={ctaLink} className="btn-primary-glow">
              {currentUser ? 'Go to Dashboard →' : 'Start Free Trial →'}
            </Link>
            <a href="#how-it-works" className="btn-outline-glass">
              Learn How It Works
            </a>
          </div>

          <div className="hero-mockup">
            <div className="mockup-header">
              <div className="mockup-dots">
                <span></span><span></span><span></span>
              </div>
              <div className="mockup-url">github.com/your-repo</div>
            </div>
            <div className="mockup-body">
              <div className="mockup-sidebar">
                <div className="skeleton line-short"></div>
                <div className="skeleton line-long"></div>
                <div className="skeleton line-medium"></div>
                <div className="skeleton line-short"></div>
                <div className="skeleton box"></div>
              </div>
              <div className="mockup-content">
                <div className="readme-preview-fake">
                  <h1 className="skelly-heading">Project Title</h1>
                  <div className="badges">
                    <span className="skelly-badge"></span>
                    <span className="skelly-badge"></span>
                    <span className="skelly-badge"></span>
                  </div>
                  <div className="skelly-text long"></div>
                  <div className="skelly-text medium"></div>
                  <div className="skelly-text full"></div>
                  <br/>
                  <h2 className="skelly-subheading">Getting Started</h2>
                  <div className="skelly-codeblock"></div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Features Section */}
      <section className="features-section" id="features">
        <div className="container">
          <div className="section-header">
            <h2 className="section-title">
              Accelerate your setup using <br/> streamlined low-code processes.
            </h2>
            <p className="section-subtitle">
              All the tools you need to optimize documentation, enhance presentation, and grow confidently. Fueled by AI for intelligent expansion.
            </p>
          </div>

          <div className="features-grid">
            <div className="feature-card">
              <div className="feature-icon-wrapper">🤖</div>
              <h3>Intelligent Automation</h3>
              <p>Harnessing AI to create workflows that simplify tasks and boost productivity by reading your codebase.</p>
            </div>
            
            <div className="feature-card">
              <div className="feature-icon-wrapper">⚡</div>
              <h3>Lightning Fast Custom Solutions</h3>
              <p>Generate comprehensive documentation in seconds, not hours. Save time for actual development.</p>
            </div>
            
            <div className="feature-card">
              <div className="feature-icon-wrapper">📝</div>
              <h3>Professional Markdown</h3>
              <p>Perfectly formatted markdown with emojis, badges, and code structure ready for GitHub.</p>
            </div>
            
            <div className="feature-card">
              <div className="feature-icon-wrapper">🔍</div>
              <h3>Deep Code Analysis</h3>
              <p>Our backend parses your repository contents to understand architecture and dependencies.</p>
            </div>
            
            <div className="feature-card">
              <div className="feature-icon-wrapper">🎯</div>
              <h3>Smart Content Optimization</h3>
              <p>Automatically structure headers, installation instructions, and usage examples logically.</p>
            </div>
            
            <div className="feature-card">
              <div className="feature-icon-wrapper">🔄</div>
              <h3>Multiple AI Models</h3>
              <p>Choose between Gemini 1.5 Pro, Flash, and other models tailored for code understanding.</p>
            </div>
          </div>
        </div>
      </section>

      {/* How It Works Section */}
      <section className="how-it-works-section" id="how-it-works">
        <div className="container">
          <div className="section-header text-center">
            <h2 className="section-title">Seamless Workflow</h2>
            <p className="section-subtitle">Three simple steps to professional documentation.</p>
          </div>

          <div className="steps-container">
            <div className="step-item">
              <div className="step-number">01</div>
              <div className="step-content">
                <h3>Enter Repo URL</h3>
                <p>Paste the link to your public GitHub repository.</p>
              </div>
            </div>
            <div className="step-connector"></div>
            <div className="step-item">
              <div className="step-number">02</div>
              <div className="step-content">
                <h3>Select AI Model</h3>
                <p>Choose the Gemini model that fits your needs.</p>
              </div>
            </div>
            <div className="step-connector"></div>
            <div className="step-item">
              <div className="step-number">03</div>
              <div className="step-content">
                <h3>Generate & Download</h3>
                <p>Preview your README and download the raw markdown.</p>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* CTA Section */}
      <section className="cta-section">
        <div className="container">
          <div className="cta-card">
            <h2>Ready to transform your repository?</h2>
            <p>Join developers who automate their documentation process.</p>
            <Link to={ctaLink} className="btn-primary-glow cta-btn">
              {currentUser ? 'Go to Dashboard' : 'Get Started Now'}
            </Link>
          </div>
        </div>
      </section>

      {/* Footer */}
      <footer className="footer">
        <div className="container">
          <div className="footer-content">
            <div className="footer-logo">
              <span className="logo-icon">🚀</span> Quantix-style Gen-Rator
            </div>
            <div className="footer-links">
              <a href="#features">Features</a>
              <a href="#how-it-works">Workflow</a>
              <a href="https://github.com">GitHub</a>
            </div>
          </div>
          <div className="footer-bottom">
            <p>&copy; {new Date().getFullYear()} README Gen-Rator. Built with React & Google Gemini AI.</p>
          </div>
        </div>
      </footer>
    </div>
  );
}
