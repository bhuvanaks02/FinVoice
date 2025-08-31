import React, { useState, useEffect } from 'react';
import { useAuthStore } from '../store/authStore';
import AuthModal from './AuthModal';

interface LandingPageProps {
  onLogin?: (userData: { user: unknown; access_token: string }) => void;
  onNavigate?: (tab: string) => void;
}

const LandingPage: React.FC<LandingPageProps> = ({ onLogin, onNavigate }) => {
  const { isAuthenticated, user } = useAuthStore();
  const [authModalOpen, setAuthModalOpen] = useState(false);

  // If already authenticated, don't show landing page
  if (isAuthenticated && user) {
    return null; // App.tsx will handle showing the main interface
  }

  const handleLogin = (userData: any) => {
    setAuthModalOpen(false);
    if (onLogin) {
      onLogin(userData);
    }
  };

  const handleGetStarted = () => {
    setAuthModalOpen(true);
  };

  return (
    <div className="landing-container">
      {/* Animated Background */}
      <div className="landing-background">
        <div className="cyber-grid"></div>
        <div className="floating-orbs">
          {Array.from({ length: 8 }).map((_, i) => (
            <div key={i} className={`floating-orb orb-${i % 4}`}></div>
          ))}
        </div>
        <div className="neural-connections"></div>
      </div>

      {/* Header */}
      <header className="landing-header">
        <nav className="landing-nav">
          <div className="brand-logo">
            <div className="brand-icon">⬢</div>
            <span className="brand-text">FinVoice</span>
            <div className="brand-pulse"></div>
          </div>
          <div className="nav-actions">
            <button className="btn btn-ghost btn-sm">Features</button>
            <button className="btn btn-ghost btn-sm">Pricing</button>
            <button className="btn btn-primary" onClick={handleGetStarted}>
              <span className="btn-icon">🚀</span>
              Get Started
            </button>
          </div>
        </nav>
      </header>

      {/* Hero Section */}
      <main className="landing-main">
        <section className="hero-section">
          <div className="hero-content">
            <div className="hero-badge">
              <span className="badge-icon">✨</span>
              <span>Powered by Advanced AI</span>
              <div className="badge-glow"></div>
            </div>
            
            <h1 className="hero-title">
              <span className="title-line">The Future of</span>
              <span className="title-gradient">Financial Intelligence</span>
              <span className="title-line">is Voice-Powered</span>
            </h1>
            
            <p className="hero-description">
              Transform how you manage money with our revolutionary AI-powered voice interface. 
              Split expenses, track budgets, and analyze spending patterns through natural conversation.
            </p>

            <div className="hero-actions">
              <button className="btn btn-primary btn-hero" onClick={handleGetStarted}>
                <span className="btn-icon">🎯</span>
                <span>Start Your Journey</span>
                <div className="btn-particles"></div>
              </button>
              <button className="btn btn-glass btn-hero">
                <span className="btn-icon">▶️</span>
                <span>Watch Demo</span>
              </button>
            </div>

            <div className="hero-stats">
              <div className="stat">
                <div className="stat-number">50K+</div>
                <div className="stat-label">Active Users</div>
              </div>
              <div className="stat-divider"></div>
              <div className="stat">
                <div className="stat-number">$2.5M+</div>
                <div className="stat-label">Expenses Managed</div>
              </div>
              <div className="stat-divider"></div>
              <div className="stat">
                <div className="stat-number">99.9%</div>
                <div className="stat-label">Uptime</div>
              </div>
            </div>
          </div>

          <div className="hero-visual">
            <div className="voice-wave-container">
              <div className="voice-wave">
                {Array.from({ length: 20 }).map((_, i) => (
                  <div key={i} className="wave-bar" style={{ animationDelay: `${i * 0.1}s` }}></div>
                ))}
              </div>
              <div className="voice-prompt">
                <span className="prompt-text">"Split dinner $120 with Sarah and Mike"</span>
                <div className="prompt-cursor"></div>
              </div>
            </div>
          </div>
        </section>

        {/* Features Section */}
        <section className="features-section">
          <div className="section-header">
            <h2 className="section-title">Revolutionary Features</h2>
            <p className="section-subtitle">Experience the next generation of financial management</p>
          </div>

          <div className="features-grid">
            <div className="feature-card premium">
              <div className="feature-header">
                <div className="feature-icon voice">🎙️</div>
                <h3 className="feature-title">Natural Voice Commands</h3>
                <div className="feature-badge">AI-Powered</div>
              </div>
              <p className="feature-description">
                Simply speak naturally: "Split the $85 grocery bill with roommates" and watch 
                the magic happen. Our AI understands context, amounts, and relationships.
              </p>
              <div className="feature-highlight">
                <span className="highlight-text">90% faster than manual entry</span>
              </div>
            </div>

            <div className="feature-card">
              <div className="feature-header">
                <div className="feature-icon crypto">💎</div>
                <h3 className="feature-title">Blockchain Settlements</h3>
                <div className="feature-badge">Web3 Ready</div>
              </div>
              <p className="feature-description">
                Settle debts instantly with cryptocurrency rewards. Earn SETC tokens 
                for quick settlements and build your digital wealth.
              </p>
              <div className="feature-metrics">
                <div className="metric">
                  <span className="metric-value">2x</span>
                  <span className="metric-label">Rewards</span>
                </div>
                <div className="metric">
                  <span className="metric-value">24h</span>
                  <span className="metric-label">Settlement</span>
                </div>
              </div>
            </div>

            <div className="feature-card">
              <div className="feature-header">
                <div className="feature-icon analytics">📊</div>
                <h3 className="feature-title">Smart Analytics</h3>
                <div className="feature-badge">Insights</div>
              </div>
              <p className="feature-description">
                Powerful visualizations and AI-driven insights help you understand 
                spending patterns and optimize your financial health.
              </p>
              <div className="feature-preview">
                <div className="mini-chart">
                  <div className="chart-bar" style={{ height: '60%' }}></div>
                  <div className="chart-bar" style={{ height: '80%' }}></div>
                  <div className="chart-bar" style={{ height: '45%' }}></div>
                  <div className="chart-bar" style={{ height: '90%' }}></div>
                  <div className="chart-bar" style={{ height: '70%' }}></div>
                </div>
              </div>
            </div>

            <div className="feature-card">
              <div className="feature-header">
                <div className="feature-icon social">👥</div>
                <h3 className="feature-title">Social Payments</h3>
                <div className="feature-badge">Connected</div>
              </div>
              <p className="feature-description">
                Seamlessly manage group expenses, split bills with friends, 
                and track shared budgets all in one intelligent platform.
              </p>
              <div className="social-preview">
                <div className="avatar-stack">
                  <div className="avatar">A</div>
                  <div className="avatar">B</div>
                  <div className="avatar">C</div>
                  <div className="avatar-more">+5</div>
                </div>
              </div>
            </div>
          </div>
        </section>

        {/* CTA Section */}
        <section className="cta-section">
          <div className="cta-content">
            <h2 className="cta-title">Ready to Transform Your Finances?</h2>
            <p className="cta-description">
              Join thousands of users who've revolutionized their financial management with FinVoice.
            </p>
            <div className="cta-actions">
              <button className="btn btn-primary btn-cta" onClick={handleGetStarted}>
                <span className="btn-icon">🎯</span>
                <span>Start Free Trial</span>
                <div className="btn-glow"></div>
              </button>
              <div className="cta-note">
                <span>✅ No credit card required</span>
                <span>✅ 14-day free trial</span>
                <span>✅ Cancel anytime</span>
              </div>
            </div>
          </div>
        </section>
      </main>

      {/* Authentication Modal */}
      <AuthModal
        isOpen={authModalOpen}
        onClose={() => setAuthModalOpen(false)}
        onLogin={handleLogin}
      />

      <style jsx>{`
        .landing-container {
          min-height: 100vh;
          position: relative;
          overflow-x: hidden;
          background: radial-gradient(ellipse at top, #1a1a2e 0%, #0a0a0f 50%, #000000 100%);
        }

        .landing-background {
          position: fixed;
          top: 0;
          left: 0;
          width: 100vw;
          height: 100vh;
          z-index: 0;
          pointer-events: none;
        }

        .cyber-grid {
          position: absolute;
          top: 0;
          left: 0;
          width: 100%;
          height: 100%;
          background-image: 
            linear-gradient(rgba(99, 102, 241, 0.05) 1px, transparent 1px),
            linear-gradient(90deg, rgba(99, 102, 241, 0.05) 1px, transparent 1px);
          background-size: 60px 60px;
          animation: gridFlow 20s linear infinite;
        }

        .floating-orbs {
          position: absolute;
          width: 100%;
          height: 100%;
        }

        .floating-orb {
          position: absolute;
          border-radius: 50%;
          filter: blur(40px);
          opacity: 0.4;
          animation: float 15s ease-in-out infinite;
        }

        .orb-0 {
          width: 200px;
          height: 200px;
          background: radial-gradient(circle, #6366f1, transparent 70%);
          top: 20%;
          left: 80%;
          animation-delay: 0s;
        }

        .orb-1 {
          width: 150px;
          height: 150px;
          background: radial-gradient(circle, #8b5cf6, transparent 70%);
          top: 60%;
          left: 10%;
          animation-delay: -5s;
        }

        .orb-2 {
          width: 180px;
          height: 180px;
          background: radial-gradient(circle, #06b6d4, transparent 70%);
          top: 30%;
          left: 20%;
          animation-delay: -10s;
        }

        .orb-3 {
          width: 120px;
          height: 120px;
          background: radial-gradient(circle, #10b981, transparent 70%);
          top: 70%;
          left: 70%;
          animation-delay: -15s;
        }

        .neural-connections {
          position: absolute;
          width: 100%;
          height: 100%;
          background-image: url("data:image/svg+xml,%3Csvg width='60' height='60' viewBox='0 0 60 60' xmlns='http://www.w3.org/2000/svg'%3E%3Cg fill='none' fill-rule='evenodd'%3E%3Cg fill='%236366f1' fill-opacity='0.03'%3E%3Cpath d='M30 30c0-11.046 8.954-20 20-20s20 8.954 20 20-8.954 20-20 20-20-8.954-20-20zm0 0c0 11.046-8.954 20-20 20s-20-8.954-20-20 8.954-20 20-20 20 8.954 20 20z'/%3E%3C/g%3E%3C/g%3E%3C/svg%3E");
        }

        .landing-header {
          position: relative;
          z-index: 100;
          padding: 20px 0;
        }

        .landing-nav {
          max-width: 1400px;
          margin: 0 auto;
          padding: 0 40px;
          display: flex;
          justify-content: space-between;
          align-items: center;
        }

        .brand-logo {
          display: flex;
          align-items: center;
          gap: 12px;
          position: relative;
        }

        .brand-icon {
          font-size: 2rem;
          color: var(--accent-primary);
          text-shadow: 0 0 20px rgba(99, 102, 241, 0.6);
        }

        .brand-text {
          font-size: 1.8rem;
          font-weight: 800;
          background: linear-gradient(135deg, var(--accent-primary), var(--accent-secondary));
          background-clip: text;
          -webkit-background-clip: text;
          -webkit-text-fill-color: transparent;
        }

        .brand-pulse {
          position: absolute;
          top: -5px;
          right: -10px;
          width: 8px;
          height: 8px;
          background: var(--accent-success);
          border-radius: 50%;
          animation: pulse 2s ease-in-out infinite;
          box-shadow: 0 0 10px var(--accent-success);
        }

        .nav-actions {
          display: flex;
          align-items: center;
          gap: 24px;
        }

        .landing-main {
          position: relative;
          z-index: 10;
        }

        .hero-section {
          max-width: 1400px;
          margin: 0 auto;
          padding: 120px 40px;
          display: grid;
          grid-template-columns: 1fr 1fr;
          gap: 80px;
          align-items: center;
        }

        .hero-content {
          animation: fadeInUp 1s var(--transition-bounce);
        }

        .hero-badge {
          display: inline-flex;
          align-items: center;
          gap: 8px;
          padding: 8px 16px;
          background: rgba(99, 102, 241, 0.1);
          border: 1px solid rgba(99, 102, 241, 0.3);
          border-radius: 50px;
          font-size: 0.85rem;
          font-weight: 600;
          color: var(--accent-primary);
          margin-bottom: 32px;
          position: relative;
          overflow: hidden;
        }

        .badge-icon {
          font-size: 1rem;
        }

        .badge-glow {
          position: absolute;
          top: 0;
          left: -100%;
          width: 100%;
          height: 100%;
          background: linear-gradient(90deg, transparent, rgba(99, 102, 241, 0.3), transparent);
          animation: slide 3s ease-in-out infinite;
        }

        .hero-title {
          font-size: 3.5rem;
          font-weight: 800;
          line-height: 1.1;
          margin-bottom: 32px;
          display: flex;
          flex-direction: column;
          gap: 8px;
        }

        .title-line {
          color: var(--text-primary);
        }

        .title-gradient {
          background: linear-gradient(135deg, var(--accent-primary), var(--accent-secondary), var(--accent-tertiary));
          background-clip: text;
          -webkit-background-clip: text;
          -webkit-text-fill-color: transparent;
          text-shadow: 0 0 50px rgba(99, 102, 241, 0.3);
        }

        .hero-description {
          font-size: 1.3rem;
          line-height: 1.6;
          color: var(--text-secondary);
          margin-bottom: 48px;
          max-width: 90%;
        }

        .hero-actions {
          display: flex;
          gap: 24px;
          margin-bottom: 64px;
          flex-wrap: wrap;
        }

        .btn-hero {
          padding: 18px 36px;
          font-size: 1.1rem;
          border-radius: 16px;
        }

        .btn-glass {
          background: rgba(255, 255, 255, 0.05);
          backdrop-filter: blur(20px);
          border: 1px solid rgba(255, 255, 255, 0.1);
          color: var(--text-primary);
        }

        .btn-glass:hover {
          background: rgba(255, 255, 255, 0.1);
          transform: translateY(-2px);
        }

        .btn-particles {
          position: absolute;
          top: 0;
          left: 0;
          width: 100%;
          height: 100%;
          pointer-events: none;
          overflow: hidden;
        }

        .hero-stats {
          display: flex;
          align-items: center;
          gap: 32px;
          padding-top: 32px;
          border-top: 1px solid rgba(255, 255, 255, 0.1);
        }

        .stat {
          text-align: center;
        }

        .stat-number {
          font-size: 1.8rem;
          font-weight: 800;
          color: var(--accent-primary);
          margin-bottom: 4px;
        }

        .stat-label {
          font-size: 0.9rem;
          color: var(--text-tertiary);
          font-weight: 500;
        }

        .stat-divider {
          width: 1px;
          height: 40px;
          background: rgba(255, 255, 255, 0.1);
        }

        .hero-visual {
          display: flex;
          justify-content: center;
          align-items: center;
          animation: fadeIn 1.5s ease-out 0.3s both;
        }

        .voice-wave-container {
          position: relative;
        }

        .voice-wave {
          display: flex;
          align-items: center;
          justify-content: center;
          gap: 4px;
          padding: 40px;
          background: var(--bg-glass);
          backdrop-filter: var(--glass-backdrop);
          border-radius: 30px;
          border: var(--glass-border);
          box-shadow: var(--shadow-xl);
        }

        .wave-bar {
          width: 4px;
          height: 20px;
          background: linear-gradient(45deg, var(--accent-primary), var(--accent-secondary));
          border-radius: 2px;
          animation: waveAnimation 1.5s ease-in-out infinite;
        }

        .voice-prompt {
          position: absolute;
          top: -60px;
          left: 50%;
          transform: translateX(-50%);
          background: var(--bg-secondary);
          padding: 12px 20px;
          border-radius: 20px;
          border: var(--glass-border);
          font-size: 0.9rem;
          color: var(--text-secondary);
          white-space: nowrap;
        }

        .prompt-cursor {
          display: inline-block;
          width: 2px;
          height: 16px;
          background: var(--accent-primary);
          margin-left: 4px;
          animation: blink 1s infinite;
        }

        .features-section {
          padding: 120px 40px;
          max-width: 1400px;
          margin: 0 auto;
        }

        .section-header {
          text-align: center;
          margin-bottom: 80px;
        }

        .section-title {
          font-size: 3rem;
          font-weight: 800;
          background: linear-gradient(135deg, var(--accent-primary), var(--accent-secondary));
          background-clip: text;
          -webkit-background-clip: text;
          -webkit-text-fill-color: transparent;
          margin-bottom: 16px;
        }

        .section-subtitle {
          font-size: 1.2rem;
          color: var(--text-secondary);
          max-width: 600px;
          margin: 0 auto;
        }

        .features-grid {
          display: grid;
          grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
          gap: 32px;
        }

        .feature-card {
          background: var(--bg-glass);
          backdrop-filter: var(--glass-backdrop);
          border-radius: 20px;
          padding: 40px;
          border: var(--glass-border);
          transition: all var(--transition-normal);
          position: relative;
          overflow: hidden;
        }

        .feature-card:hover {
          transform: translateY(-8px);
          box-shadow: var(--shadow-xl);
        }

        .feature-card.premium {
          border: 1px solid rgba(99, 102, 241, 0.3);
          box-shadow: 0 0 30px rgba(99, 102, 241, 0.1);
        }

        .feature-header {
          display: flex;
          flex-direction: column;
          gap: 16px;
          margin-bottom: 24px;
          position: relative;
        }

        .feature-icon {
          width: 60px;
          height: 60px;
          border-radius: 16px;
          display: flex;
          align-items: center;
          justify-content: center;
          font-size: 1.8rem;
          position: relative;
        }

        .feature-icon.voice {
          background: linear-gradient(135deg, var(--accent-primary), var(--accent-secondary));
          box-shadow: 0 0 20px rgba(99, 102, 241, 0.3);
        }

        .feature-icon.crypto {
          background: linear-gradient(135deg, var(--accent-tertiary), var(--accent-success));
          box-shadow: 0 0 20px rgba(6, 182, 212, 0.3);
        }

        .feature-icon.analytics {
          background: linear-gradient(135deg, var(--accent-warning), var(--accent-danger));
          box-shadow: 0 0 20px rgba(245, 158, 11, 0.3);
        }

        .feature-icon.social {
          background: linear-gradient(135deg, var(--accent-secondary), var(--accent-primary));
          box-shadow: 0 0 20px rgba(139, 92, 246, 0.3);
        }

        .feature-title {
          font-size: 1.5rem;
          font-weight: 700;
          color: var(--text-primary);
          margin: 0;
        }

        .feature-badge {
          position: absolute;
          top: 0;
          right: 0;
          background: var(--accent-primary);
          color: white;
          padding: 4px 12px;
          border-radius: 12px;
          font-size: 0.75rem;
          font-weight: 600;
          text-transform: uppercase;
        }

        .feature-description {
          color: var(--text-secondary);
          line-height: 1.6;
          margin-bottom: 24px;
          font-size: 1rem;
        }

        .feature-highlight {
          background: rgba(16, 185, 129, 0.1);
          border: 1px solid rgba(16, 185, 129, 0.3);
          border-radius: 12px;
          padding: 12px 16px;
          text-align: center;
        }

        .highlight-text {
          color: var(--accent-success);
          font-weight: 600;
          font-size: 0.9rem;
        }

        .feature-metrics {
          display: flex;
          gap: 24px;
        }

        .metric {
          text-align: center;
        }

        .metric-value {
          display: block;
          font-size: 1.5rem;
          font-weight: 800;
          color: var(--accent-tertiary);
        }

        .metric-label {
          font-size: 0.8rem;
          color: var(--text-tertiary);
          text-transform: uppercase;
          letter-spacing: 0.05em;
        }

        .feature-preview {
          display: flex;
          justify-content: center;
          margin-top: 16px;
        }

        .mini-chart {
          display: flex;
          align-items: end;
          gap: 6px;
          height: 40px;
        }

        .chart-bar {
          width: 8px;
          background: linear-gradient(45deg, var(--accent-warning), var(--accent-danger));
          border-radius: 2px;
          animation: chartPulse 2s ease-in-out infinite;
        }

        .social-preview {
          display: flex;
          justify-content: center;
          margin-top: 16px;
        }

        .avatar-stack {
          display: flex;
          align-items: center;
        }

        .avatar {
          width: 32px;
          height: 32px;
          border-radius: 50%;
          background: linear-gradient(135deg, var(--accent-primary), var(--accent-secondary));
          display: flex;
          align-items: center;
          justify-content: center;
          font-weight: 700;
          font-size: 0.8rem;
          color: white;
          margin-left: -8px;
          border: 2px solid var(--bg-secondary);
        }

        .avatar-more {
          width: 32px;
          height: 32px;
          border-radius: 50%;
          background: var(--bg-tertiary);
          display: flex;
          align-items: center;
          justify-content: center;
          font-size: 0.7rem;
          color: var(--text-tertiary);
          margin-left: -8px;
          border: 2px solid var(--bg-secondary);
        }

        .cta-section {
          padding: 120px 40px;
          text-align: center;
          background: var(--bg-glass);
          backdrop-filter: var(--glass-backdrop);
          margin: 80px 40px;
          border-radius: 32px;
          border: var(--glass-border);
          position: relative;
          overflow: hidden;
        }

        .cta-content {
          max-width: 800px;
          margin: 0 auto;
          position: relative;
          z-index: 10;
        }

        .cta-title {
          font-size: 2.5rem;
          font-weight: 800;
          color: var(--text-primary);
          margin-bottom: 24px;
        }

        .cta-description {
          font-size: 1.2rem;
          color: var(--text-secondary);
          margin-bottom: 48px;
          line-height: 1.6;
        }

        .cta-actions {
          display: flex;
          flex-direction: column;
          align-items: center;
          gap: 32px;
        }

        .btn-cta {
          padding: 20px 48px;
          font-size: 1.2rem;
          border-radius: 16px;
          position: relative;
          overflow: hidden;
        }

        .btn-glow {
          position: absolute;
          top: 0;
          left: 0;
          width: 100%;
          height: 100%;
          background: linear-gradient(45deg, transparent, rgba(255, 255, 255, 0.1), transparent);
          transform: translateX(-100%);
          animation: btnGlow 2s ease-in-out infinite;
        }

        .cta-note {
          display: flex;
          flex-direction: column;
          gap: 8px;
          font-size: 0.9rem;
          color: var(--accent-success);
        }

        @keyframes gridFlow {
          from { transform: translate(0, 0); }
          to { transform: translate(60px, 60px); }
        }

        @keyframes waveAnimation {
          0%, 100% { height: 20px; }
          50% { height: 60px; }
        }

        @keyframes blink {
          0%, 50% { opacity: 1; }
          51%, 100% { opacity: 0; }
        }

        @keyframes chartPulse {
          0%, 100% { opacity: 0.7; }
          50% { opacity: 1; }
        }

        @keyframes btnGlow {
          0% { transform: translateX(-100%); }
          100% { transform: translateX(100%); }
        }

        @keyframes fadeIn {
          from { opacity: 0; }
          to { opacity: 1; }
        }

        @media (max-width: 1024px) {
          .hero-section {
            grid-template-columns: 1fr;
            gap: 60px;
            text-align: center;
          }

          .hero-title {
            font-size: 2.8rem;
          }

          .features-grid {
            grid-template-columns: 1fr;
          }
        }

        @media (max-width: 768px) {
          .landing-nav {
            padding: 0 20px;
          }

          .nav-actions {
            gap: 12px;
          }

          .nav-actions .btn-ghost {
            display: none;
          }

          .hero-section {
            padding: 80px 20px;
          }

          .hero-title {
            font-size: 2.2rem;
          }

          .hero-description {
            font-size: 1.1rem;
            max-width: 100%;
          }

          .hero-actions {
            flex-direction: column;
            align-items: center;
          }

          .hero-stats {
            flex-direction: column;
            gap: 20px;
          }

          .stat-divider {
            width: 40px;
            height: 1px;
          }

          .features-section {
            padding: 80px 20px;
          }

          .section-title {
            font-size: 2.2rem;
          }

          .feature-card {
            padding: 24px;
          }

          .cta-section {
            margin: 40px 20px;
            padding: 80px 20px;
          }

          .cta-title {
            font-size: 2rem;
          }

          .cta-actions {
            flex-direction: column;
          }
        }
      `}</style>
    </div>
  );
};

export default LandingPage;