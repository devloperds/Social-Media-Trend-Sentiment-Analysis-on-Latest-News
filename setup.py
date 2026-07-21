#!/usr/bin/env python3
"""
Setup script for AI-Powered Social Media Sentiment Analysis Tool
"""

import subprocess
import sys
import os

def install_requirements():
    """Install Python packages from requirements.txt"""
    print("🔧 Installing Python dependencies...")
    try:
        subprocess.check_call([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"])
        print("✅ Python dependencies installed successfully!")
    except subprocess.CalledProcessError as e:
        print(f"❌ Error installing dependencies: {e}")
        return False
    return True

def download_nltk_data():
    """Download required NLTK data"""
    print("📥 Downloading NLTK data...")
    try:
        import nltk
        nltk.download('vader_lexicon', quiet=True)
        nltk.download('punkt', quiet=True)
        nltk.download('stopwords', quiet=True)
        print("✅ NLTK data downloaded successfully!")
    except Exception as e:
        print(f"❌ Error downloading NLTK data: {e}")
        return False
    return True

def create_config():
    """Create configuration file for API keys"""
    config_content = '''# Configuration for Social Media Sentiment Analysis
# Add your API keys here for enhanced functionality

# Twitter/X API
TWITTER_BEARER_TOKEN = "your_twitter_bearer_token_here"

# Reddit API
REDDIT_CLIENT_ID = "your_reddit_client_id_here"
REDDIT_CLIENT_SECRET = "your_reddit_client_secret_here"

# Gemini API (Already configured)
<<<<<<< HEAD
=======
GEMINI_API_KEY = "
>>>>>>> 2b71461b8d79c2358cab396c952323fe57ff1e7d

# Instructions:
# 1. For Twitter API: Visit https://developer.twitter.com/
# 2. For Reddit API: Visit https://www.reddit.com/prefs/apps
# 3. Replace the placeholder values with your actual API keys
# 4. The tool will work with web scraping even without API keys
'''
    
    try:
        with open('config.py', 'w') as f:
            f.write(config_content)
        print("✅ Configuration file created: config.py")
        print("📝 Please edit config.py to add your API keys for enhanced functionality")
    except Exception as e:
        print(f"❌ Error creating config file: {e}")
        return False
    return True

def main():
    """Main setup function"""
    print("🚀 Setting up AI-Powered Social Media Sentiment Analysis Tool")
    print("=" * 60)
    
    # Check Python version
    if sys.version_info < (3, 7):
        print("❌ Python 3.7 or higher is required!")
        sys.exit(1)
    
    print(f"✅ Python {sys.version_info.major}.{sys.version_info.minor} detected")
    
    # Install requirements
    if not install_requirements():
        print("❌ Setup failed during dependency installation")
        sys.exit(1)
    
    # Download NLTK data
    if not download_nltk_data():
        print("❌ Setup failed during NLTK data download")
        sys.exit(1)
    
    # Create config file
    if not create_config():
        print("❌ Setup failed during config file creation")
        sys.exit(1)
    
    print("\n🎉 Setup completed successfully!")
    print("\n📋 Next steps:")
    print("1. Edit config.py to add your social media API keys (optional)")
    print("2. Run the application with: python app.py")
    print("3. Open your browser to: http://localhost:5000")
    print("\n🔧 Features available:")
    print("✅ Brand Monitoring")
    print("✅ Crisis Management") 
    print("✅ Market Research")
    print("✅ Campaign Tracking")
    print("✅ Public Opinion Analysis")
    print("✅ Real-time Monitoring")
    print("✅ AI-Powered Insights")
    print("✅ Comprehensive Reports")
    
    print("\n📊 Supported Platforms:")
    print("• Twitter/X (API + Web Scraping)")
    print("• Reddit (API + Web Scraping)")
    print("• YouTube Comments")
    print("• General Web Scraping")

if __name__ == "__main__":
    main()

