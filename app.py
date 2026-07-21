import os
import requests
import pandas as pd
import numpy as np
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
from bs4 import BeautifulSoup
from nltk.sentiment.vader import SentimentIntensityAnalyzer
import nltk
import matplotlib
matplotlib.use('Agg')  # Use non-GUI backend
import matplotlib.pyplot as plt
import seaborn as sns
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Image
from reportlab.lib.styles import getSampleStyleSheet
import re
import time
import json
import datetime
from collections import Counter, defaultdict
from textblob import TextBlob
import plotly.graph_objs as go
import plotly.express as px
from plotly.utils import PlotlyJSONEncoder
from flask import Flask, render_template, request, send_file, jsonify
import praw
from youtube_comment_downloader import YoutubeCommentDownloader
import threading
from concurrent.futures import ThreadPoolExecutor
import asyncio
from fact_checker import FactChecker
# Initialize NLTK
nltk.download('vader_lexicon')
nltk.download('punkt')
nltk.download('stopwords')
sia = SentimentIntensityAnalyzer()

# API Configuration
GEMINI_API_KEY = ""
GEMINI_ENDPOINT = "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent"

# Social Media API Keys
REDDIT_CLIENT_ID = os.environ.get("REDDIT_CLIENT_ID", "")
REDDIT_CLIENT_SECRET = os.environ.get("REDDIT_CLIENT_SECRET", "")
REDDIT_USER_AGENT = os.environ.get("REDDIT_USER_AGENT", "")

# Enhanced Sentiment Analysis Class with Truthfulness & Originality Detection
class SentimentAnalyzer:
    def __init__(self):
        self.sia = SentimentIntensityAnalyzer()
        self.emotion_keywords = {
            'joy': ['happy', 'excited', 'thrilled', 'delighted', 'cheerful', 'elated', 'joyful', 'pleased'],
            'anger': ['angry', 'furious', 'mad', 'irritated', 'annoyed', 'outraged', 'enraged', 'livid'],
            'fear': ['scared', 'afraid', 'terrified', 'anxious', 'worried', 'nervous', 'frightened', 'panic'],
            'sadness': ['sad', 'depressed', 'heartbroken', 'devastated', 'grief', 'melancholy', 'sorrowful'],
            'surprise': ['surprised', 'shocked', 'amazed', 'astonished', 'stunned', 'bewildered'],
            'disgust': ['disgusted', 'revolted', 'repulsed', 'sickened', 'appalled', 'nauseated']
        }
        
        # Truthfulness indicators
        self.truthfulness_indicators = {
            'positive': ['verified', 'confirmed', 'official', 'source', 'evidence', 'fact', 'research', 'study', 'data', 'statistics'],
            'negative': ['rumor', 'allegedly', 'unconfirmed', 'speculation', 'gossip', 'fake', 'misleading', 'clickbait', 'sensational'],
            'uncertainty': ['maybe', 'possibly', 'might', 'could', 'perhaps', 'supposedly', 'claims', 'reports suggest']
        }
        
        # Originality patterns
        self.originality_patterns = {
            'original': ['breaking', 'exclusive', 'first', 'new', 'latest', 'just announced', 'update', 'developing'],
            'copied': ['repost', 'shared', 'via', 'credit', 'source:', 'from', 'originally posted'],
            'common': ['everyone knows', 'as always', 'typical', 'same old', 'again', 'another']
        }
    
    def analyze_text(self, text):
        if not text or len(text.strip()) < 3:
            return {
                'compound': 0,
                'positive': 0,
                'negative': 0,
                'neutral': 1,
                'emotions': {emotion: 0 for emotion in self.emotion_keywords.keys()},
                'subjectivity': 0,
                'polarity': 0,
                'truthfulness_score': 50,  # Neutral starting point
                'originality_score': 50,   # Neutral starting point
                'content_quality': {
                    'truthfulness_percentage': 50,
                    'originality_percentage': 50,
                    'authenticity_level': 'unknown',
                    'credibility_factors': []
                }
            }
            
        # Basic sentiment
        scores = self.sia.polarity_scores(text)
        
        # Emotion detection
        emotions = self.detect_emotions(text)
        
        # TextBlob for additional analysis
        blob = TextBlob(text)
        
        # NEW: Truthfulness and Originality Analysis
        truthfulness_analysis = self.analyze_truthfulness(text)
        originality_analysis = self.analyze_originality(text)
        
        # Debug logging for first few analyses
        if hasattr(self, 'debug_count'):
            self.debug_count += 1
        else:
            self.debug_count = 1
            
        if self.debug_count <= 3:
            print(f"🔍 Analyzing text: '{text[:50]}...'")
            print(f"📊 VADER scores: {scores}")
            print(f"😊 Emotions detected: {emotions}")
            print(f"🎭 TextBlob polarity: {blob.sentiment.polarity}")
            print(f"✅ Truthfulness: {truthfulness_analysis['percentage']:.1f}%")
            print(f"🎨 Originality: {originality_analysis['percentage']:.1f}%")
        
        return {
            'compound': scores['compound'],
            'positive': scores['pos'],
            'negative': scores['neg'],
            'neutral': scores['neu'],  # Keep as 'neutral' for consistency
            'emotions': emotions,
            'subjectivity': blob.sentiment.subjectivity,
            'polarity': blob.sentiment.polarity,
            'truthfulness_score': truthfulness_analysis['score'],
            'originality_score': originality_analysis['score'],
            'content_quality': {
                'truthfulness_percentage': truthfulness_analysis['percentage'],
                'originality_percentage': originality_analysis['percentage'],
                'authenticity_level': self.get_authenticity_level(truthfulness_analysis['percentage'], originality_analysis['percentage']),
                'credibility_factors': truthfulness_analysis['factors'] + originality_analysis['factors']
            }
        }
    
    def detect_emotions(self, text):
        text_lower = text.lower()
        words = text_lower.split()
        word_count = len(words)
        emotion_scores = {}
        
        for emotion, keywords in self.emotion_keywords.items():
            # Count keyword matches and normalize by text length
            matches = sum(1 for keyword in keywords if keyword in text_lower)
            # Calculate percentage-based score to normalize across different text lengths
            normalized_score = (matches / max(word_count, 1)) * 100 if word_count > 0 else 0
            emotion_scores[emotion] = normalized_score
        
        return emotion_scores
    
    def analyze_truthfulness(self, text):
        """Analyze truthfulness and credibility indicators in text"""
        text_lower = text.lower()
        words = text_lower.split()
        word_count = len(words)
        
        # Count truthfulness indicators
        positive_indicators = sum(1 for word in self.truthfulness_indicators['positive'] if word in text_lower)
        negative_indicators = sum(1 for word in self.truthfulness_indicators['negative'] if word in text_lower)
        uncertainty_indicators = sum(1 for word in self.truthfulness_indicators['uncertainty'] if word in text_lower)
        
        # Calculate base score
        positive_weight = positive_indicators * 15
        negative_weight = negative_indicators * -20
        uncertainty_weight = uncertainty_indicators * -5
        
        # Base score starts at 60 (slightly positive assumption)
        base_score = 60 + positive_weight + negative_weight + uncertainty_weight
        
        # Text quality factors
        quality_bonus = 0
        factors = []
        
        # Length factor (longer posts often more detailed)
        if word_count > 50:
            quality_bonus += 5
            factors.append("Detailed content")
        elif word_count < 10:
            quality_bonus -= 10
            factors.append("Very brief content")
        
        # Proper capitalization and grammar (basic check)
        sentences = text.split('.')
        capitalized_sentences = sum(1 for s in sentences if s.strip() and s.strip()[0].isupper())
        if len(sentences) > 1 and capitalized_sentences / len(sentences) > 0.7:
            quality_bonus += 5
            factors.append("Proper grammar structure")
        
        # Question marks might indicate speculation
        if text.count('?') > text.count('.'):
            quality_bonus -= 5
            factors.append("High speculation content")
        
        # Excessive exclamation might indicate sensationalism
        if text.count('!') > 3:
            quality_bonus -= 10
            factors.append("Sensational language")
        
        # All caps might indicate unreliability
        if text.isupper() and len(text) > 20:
            quality_bonus -= 15
            factors.append("Excessive capitalization")
        
        # Add identified indicators to factors
        if positive_indicators > 0:
            factors.append(f"Credibility indicators detected ({positive_indicators})")
        if negative_indicators > 0:
            factors.append(f"Potential misinformation signals ({negative_indicators})")
        if uncertainty_indicators > 0:
            factors.append(f"Uncertainty markers ({uncertainty_indicators})")
        
        final_score = max(0, min(100, base_score + quality_bonus))
        
        return {
            'score': final_score / 100,  # Normalize to 0-1 range
            'percentage': final_score,
            'factors': factors
        }
    
    def analyze_originality(self, text):
        """Analyze content originality and uniqueness"""
        text_lower = text.lower()
        words = text_lower.split()
        word_count = len(words)
        
        # Count originality indicators
        original_indicators = sum(1 for word in self.originality_patterns['original'] if word in text_lower)
        copied_indicators = sum(1 for word in self.originality_patterns['copied'] if word in text_lower)
        common_indicators = sum(1 for word in self.originality_patterns['common'] if word in text_lower)
        
        # Calculate base score
        original_weight = original_indicators * 20
        copied_weight = copied_indicators * -25
        common_weight = common_indicators * -10
        
        # Base score starts at 55
        base_score = 55 + original_weight + copied_weight + common_weight
        
        # Originality factors
        originality_bonus = 0
        factors = []
        
        # Unique word diversity
        unique_words = len(set(words))
        if word_count > 0:
            diversity_ratio = unique_words / word_count
            if diversity_ratio > 0.7:
                originality_bonus += 10
                factors.append("High vocabulary diversity")
            elif diversity_ratio < 0.4:
                originality_bonus -= 10
                factors.append("Repetitive language")
        
        # Personal experience indicators
        personal_indicators = ['my', 'i', 'me', 'personally', 'experience', 'witnessed', 'saw']
        personal_count = sum(1 for word in personal_indicators if word in text_lower)
        if personal_count > 2:
            originality_bonus += 8
            factors.append("Personal experience content")
        
        # Generic phrases that reduce originality
        generic_phrases = ['to be honest', 'in my opinion', 'i think', 'everyone knows', 'as we all know']
        generic_count = sum(1 for phrase in generic_phrases if phrase in text_lower)
        if generic_count > 1:
            originality_bonus -= 5
            factors.append("Generic expressions used")
        
        # Specific details and numbers increase originality
        import re
        numbers = re.findall(r'\d+', text)
        if len(numbers) > 2:
            originality_bonus += 5
            factors.append("Specific details and data")
        
        # URLs or references might indicate sourcing
        if 'http' in text_lower or 'www' in text_lower:
            originality_bonus -= 5
            factors.append("External references")
        
        # Add identified patterns to factors
        if original_indicators > 0:
            factors.append(f"Originality markers detected ({original_indicators})")
        if copied_indicators > 0:
            factors.append(f"Potential repost indicators ({copied_indicators})")
        if common_indicators > 0:
            factors.append(f"Common content patterns ({common_indicators})")
        
        final_score = max(0, min(100, base_score + originality_bonus))
        
        return {
            'score': final_score / 100,  # Normalize to 0-1 range
            'percentage': final_score,
            'factors': factors
        }
    
    def get_authenticity_level(self, truthfulness, originality):
        """Determine overall authenticity level"""
        avg_score = (truthfulness + originality) / 2
        
        if avg_score >= 80:
            return "highly_authentic"
        elif avg_score >= 65:
            return "authentic"
        elif avg_score >= 50:
            return "moderately_authentic"
        elif avg_score >= 35:
            return "questionable"
        else:
            return "potentially_inauthentic"
    
    def get_sentiment_label(self, compound_score):
        if compound_score >= 0.05:
            return 'positive'
        elif compound_score <= -0.05:
            return 'negative'
        else:
            return 'neutral'

# Social Media Data Collectors
class SocialMediaCollector:
    def __init__(self):
        self.analyzer = SentimentAnalyzer()
        self.setup_apis()
    
    def setup_apis(self):
        # Reddit API setup
        try:
            if REDDIT_CLIENT_ID != "your_reddit_client_id":
                print(f"🔧 Setting up Reddit API with client ID: {REDDIT_CLIENT_ID[:10]}...")
                self.reddit = praw.Reddit(
                    client_id=REDDIT_CLIENT_ID,
                    client_secret=REDDIT_CLIENT_SECRET,
                    user_agent=REDDIT_USER_AGENT
                )
                # Test the connection
                print("🧪 Testing Reddit API connection...")
                test_subreddit = self.reddit.subreddit("test")
                test_name = test_subreddit.display_name  # This will raise an exception if auth fails
                print(f"✅ Reddit API connection successful - accessed r/{test_name}")
                
                # Test user access
                try:
                    user = self.reddit.user.me()
                    if user:
                        print(f"👤 Authenticated as: {user.name}")
                    else:
                        print("🔒 Anonymous access (read-only)")
                except:
                    print("🔒 Read-only access confirmed")
                    
            else:
                print("⚠️ Reddit API credentials not configured")
                self.reddit = None
        except Exception as e:
            print(f"❌ Reddit API setup failed: {str(e)}")
            self.reddit = None
    
    def scrape_reddit_data(self, subreddit_name, query, count=100):
        """Collect Reddit data"""
        if not self.reddit:
            return self.scrape_reddit_web(subreddit_name, query, count)
        
        # Check if query is a Reddit URL
        if 'reddit.com' in query and '/comments/' in query:
            return self.scrape_specific_reddit_post(query)
        
        try:
            print(f"🔍 Searching r/{subreddit_name} for '{query}'...")
            subreddit = self.reddit.subreddit(subreddit_name)
            
            # Clean the query for better search results
            clean_query = query.replace("bOPEN AI", "OpenAI").replace("GPT 5", "GPT-5")
            print(f"🔍 Cleaned query: '{clean_query}'")
            
            # Try multiple search strategies
            posts = []
            search_methods = [
                ("search with time filter", lambda: subreddit.search(clean_query, limit=count, sort='relevance', time_filter='month')),
                ("search without time filter", lambda: subreddit.search(clean_query, limit=count, sort='relevance')),
                ("search by new", lambda: subreddit.search(clean_query, limit=count, sort='new')),
            ]
            
            for method_name, search_func in search_methods:
                try:
                    print(f"🔄 Trying {method_name}...")
                    search_results = list(search_func())
                    if search_results:
                        posts = search_results
                        print(f"✅ Found {len(posts)} posts using {method_name}")
                        break
                    else:
                        print(f"⚠️ No results from {method_name}")
                except Exception as search_error:
                    print(f"❌ {method_name} failed: {str(search_error)}")
            
            # If no search results, try filtering hot posts
            if not posts:
                try:
                    print("🔄 Trying hot posts filtering...")
                    hot_posts = list(subreddit.hot(limit=min(count * 3, 300)))
                    query_words = clean_query.lower().split()
                    filtered_posts = []
                    
                    for post in hot_posts:
                        post_text = (post.title + " " + post.selftext).lower()
                        if any(word in post_text for word in query_words):
                            filtered_posts.append(post)
                            if len(filtered_posts) >= count:
                                break
                    
                    if filtered_posts:
                        posts = filtered_posts
                        print(f"✅ Found {len(posts)} relevant posts from hot posts")
                    else:
                        print("⚠️ No relevant posts found in hot posts")
                except Exception as hot_error:
                    print(f"❌ Hot posts filtering failed: {str(hot_error)}")
            
            if not posts:
                print(f"🚫 No posts found for '{clean_query}' in r/{subreddit_name}")
                return []
            
            data = []
            post_count = 0
            
            for post in posts:
                post_count += 1
                try:
                    # Analyze post
                    post_text = f"{post.title} {post.selftext}".strip()
                    if len(post_text) > 10:  # Only analyze posts with substantial content
                        sentiment = self.analyzer.analyze_text(post_text)
                        data.append({
                            'platform': 'reddit',
                            'text': post_text,
                            'title': post.title,
                            'summary': post.title[:150] + "..." if len(post.title) > 150 else post.title,
                            'created_at': datetime.datetime.fromtimestamp(post.created_utc),
                            'sentiment': sentiment,
                            'engagement': {
                                'upvotes': post.score,
                                'comments': post.num_comments
                            },
                            'url': f"https://reddit.com{post.permalink}",
                            'subreddit': post.subreddit.display_name,
                            'author': str(post.author) if post.author else 'deleted',
                            'type': 'post'
                        })
                
                except Exception as post_error:
                    print(f"⚠️ Error processing post {post_count}: {str(post_error)}")
                    continue
                
                # Break if we have enough data
                if len(data) >= count:
                    break
            
            print(f"✅ Collected {len(data)} posts from r/{subreddit_name}")
            return data
        except Exception as e:
            print(f"Reddit API error: {e}")
            return []
    
    def scrape_specific_reddit_post(self, post_url):
        """Scrape a specific Reddit post and its comments"""
        try:
            print(f"🔍 Analyzing specific Reddit post: {post_url}")
            
            # Extract post ID from URL
            post_id = post_url.split('/comments/')[1].split('/')[0]
            submission = self.reddit.submission(id=post_id)
            
            data = []
            
            # Analyze the main post
            post_text = f"{submission.title} {submission.selftext}".strip()
            if len(post_text) > 10:
                sentiment = self.analyzer.analyze_text(post_text)
                data.append({
                    'platform': 'reddit',
                    'text': post_text,
                    'title': submission.title,
                    'summary': submission.title[:150] + "..." if len(submission.title) > 150 else submission.title,
                    'created_at': datetime.datetime.fromtimestamp(submission.created_utc),
                    'sentiment': sentiment,
                    'engagement': {
                        'upvotes': submission.score,
                        'comments': submission.num_comments,
                        'subreddit': submission.subreddit.display_name
                    },
                    'url': post_url,
                    'subreddit': submission.subreddit.display_name,
                    'author': str(submission.author) if submission.author else 'deleted',
                    'type': 'post'
                })
            
            # Analyze comments
            submission.comments.replace_more(limit=None)  # Load all comments
            comment_count = 0
            
            for comment in submission.comments.list():
                if hasattr(comment, 'body') and len(comment.body) > 20:
                    try:
                        comment_sentiment = self.analyzer.analyze_text(comment.body)
                        data.append({
                            'platform': 'reddit',
                            'text': comment.body,
                            'title': f"Comment on: {submission.title[:50]}...",
                            'summary': comment.body[:100] + "..." if len(comment.body) > 100 else comment.body,
                            'created_at': datetime.datetime.fromtimestamp(comment.created_utc),
                            'sentiment': comment_sentiment,
                            'engagement': {
                                'upvotes': comment.score,
                                'subreddit': submission.subreddit.display_name
                            },
                            'url': f"https://reddit.com{comment.permalink}",
                            'subreddit': submission.subreddit.display_name,
                            'author': str(comment.author) if comment.author else 'deleted',
                            'type': 'comment'
                        })
                        comment_count += 1
                        
                        # Limit comments to avoid overwhelming data
                        if comment_count >= 100:
                            break
                    except Exception as comment_error:
                        continue
            
            print(f"✅ Collected {len(data)} items (1 post + {comment_count} comments)")
            return data
            
        except Exception as e:
            print(f"❌ Error analyzing specific Reddit post: {str(e)}")
            return []
    
    def scrape_reddit_web(self, subreddit_name, query, count=50):
        """Web scraping fallback for Reddit"""
        driver = setup_driver()
        data = []
        
        try:
            driver.get(f"https://www.reddit.com/r/{subreddit_name}/search/?q={query}")
            time.sleep(3)
            
            posts = driver.find_elements("css selector", "[data-testid='post-container']")[:count]
            
            for post in posts:
                try:
                    title_element = post.find_element("css selector", "h3")
                    title = title_element.text
                    
                    sentiment = self.analyzer.analyze_text(title)
                    data.append({
                        'platform': 'reddit',
                        'text': title,
                        'title': title,
                        'summary': title[:100] + "..." if len(title) > 100 else title,
                        'created_at': datetime.datetime.now(),
                        'sentiment': sentiment,
                        'engagement': {'scraped': True},
                        'url': f"https://www.reddit.com/r/{subreddit_name}/search/?q={query}",
                        'subreddit': subreddit_name,
                        'author': 'unknown',
                        'type': 'post'
                    })
                except:
                    continue
                    
        except Exception as e:
            print(f"Reddit scraping error: {e}")
        finally:
            driver.quit()
        
        return data
    
    def scrape_youtube_comments(self, video_url, count=100):
        """Collect YouTube comments"""
        try:
            downloader = YoutubeCommentDownloader()
            comments = downloader.get_comments_from_url(video_url, sort_by=1)
            
            data = []
            for i, comment in enumerate(comments):
                if i >= count:
                    break
                
                text = comment['text']
                sentiment = self.analyzer.analyze_text(text)
                
                data.append({
                    'platform': 'youtube',
                    'text': text,
                    'title': f"YouTube Comment",
                    'summary': text[:100] + "..." if len(text) > 100 else text,
                    'created_at': comment.get('time', datetime.datetime.now()),
                    'sentiment': sentiment,
                    'engagement': {
                        'likes': comment.get('votes', 0)
                    },
                    'url': video_url,
                    'author': comment.get('author', 'unknown'),
                    'type': 'comment'
                })
            
            return data
        except Exception as e:
            print(f"YouTube scraping error: {e}")
            return []

def setup_driver():
    options = webdriver.ChromeOptions()
    options.add_argument("--headless")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    service = Service(ChromeDriverManager().install())
    return webdriver.Chrome(service=service, options=options)

# Analytics and Insights Generator
class SentimentAnalytics:
    def __init__(self):
        self.analyzer = SentimentAnalyzer()
    
    def analyze_dataset(self, data):
        """Comprehensive analysis of collected data with truthfulness and originality metrics"""
        if not data:
            return {}
        
        df = pd.DataFrame(data)
        
        # Basic sentiment distribution
        sentiment_counts = defaultdict(int)
        emotion_counts = defaultdict(int)
        platform_sentiment = defaultdict(lambda: defaultdict(int))
        hourly_sentiment = defaultdict(lambda: defaultdict(int))
        
        # NEW: Truthfulness and Originality tracking
        truthfulness_scores = []
        originality_scores = []
        authenticity_levels = defaultdict(int)
        content_quality_factors = defaultdict(int)
        
        total_engagement = 0
        sentiment_scores = []
        
        for item in data:
            sentiment = item['sentiment']
            platform = item['platform']
            created_at = item['created_at']
            
            # Sentiment classification
            label = self.analyzer.get_sentiment_label(sentiment['compound'])
            sentiment_counts[label] += 1
            platform_sentiment[platform][label] += 1
            
            # Time-based analysis
            if isinstance(created_at, datetime.datetime):
                hour = created_at.hour
                hourly_sentiment[hour][label] += 1
            
            # Emotion analysis
            for emotion, score in sentiment.get('emotions', {}).items():
                emotion_counts[emotion] += score
            
            # NEW: Content quality analysis
            content_quality = sentiment.get('content_quality', {})
            if content_quality:
                truthfulness_scores.append(content_quality.get('truthfulness_percentage', 50))
                originality_scores.append(content_quality.get('originality_percentage', 50))
                authenticity_level = content_quality.get('authenticity_level', 'unknown')
                authenticity_levels[authenticity_level] += 1
                
                # Count credibility factors
                for factor in content_quality.get('credibility_factors', []):
                    content_quality_factors[factor] += 1
            
            # Engagement metrics
            engagement = item.get('engagement', {})
            if 'likes' in engagement:
                total_engagement += engagement['likes']
            if 'upvotes' in engagement:
                total_engagement += engagement['upvotes']
            
            sentiment_scores.append(sentiment['compound'])
        
        # Calculate insights
        total_posts = len(data)
        avg_sentiment = np.mean(sentiment_scores) if sentiment_scores else 0
        sentiment_volatility = np.std(sentiment_scores) if sentiment_scores else 0
        
        # NEW: Content quality metrics
        avg_truthfulness = np.mean(truthfulness_scores) if truthfulness_scores else 50
        avg_originality = np.mean(originality_scores) if originality_scores else 50
        
        # Debug logging
        print(f"📈 Analysis Summary:")
        print(f"   Total posts analyzed: {total_posts}")
        print(f"   Average sentiment: {avg_sentiment:.3f}")
        print(f"   Sentiment distribution: {dict(sentiment_counts)}")
        print(f"   Top emotions: {dict(sorted(emotion_counts.items(), key=lambda x: x[1], reverse=True)[:3])}")
        print(f"   Average truthfulness: {avg_truthfulness:.1f}%")
        print(f"   Average originality: {avg_originality:.1f}%")
        print(f"   Authenticity levels: {dict(authenticity_levels)}")
        
        # Trend analysis
        positive_ratio = sentiment_counts.get('positive', 0) / total_posts if total_posts > 0 else 0
        negative_ratio = sentiment_counts.get('negative', 0) / total_posts if total_posts > 0 else 0
        
        print(f"   Positive ratio: {positive_ratio:.2f}, Negative ratio: {negative_ratio:.2f}")
        
        # Enhanced crisis detection with content quality
        crisis_score = self.calculate_enhanced_crisis_score(sentiment_counts, emotion_counts, total_posts, avg_truthfulness, avg_originality)
        print(f"   Enhanced crisis score: {crisis_score:.1f}%")
        
        return {
            'summary': {
                'total_posts': total_posts,
                'avg_sentiment': avg_sentiment,
                'sentiment_volatility': sentiment_volatility,
                'total_engagement': total_engagement,
                'crisis_score': crisis_score,
                'avg_truthfulness': avg_truthfulness,
                'avg_originality': avg_originality,
                'content_authenticity_score': (avg_truthfulness + avg_originality) / 2
            },
            'sentiment_distribution': dict(sentiment_counts),
            'emotion_distribution': dict(emotion_counts),
            'platform_breakdown': dict(platform_sentiment),
            'hourly_trends': dict(hourly_sentiment),
            'content_quality': {
                'truthfulness_distribution': {
                    'high': sum(1 for score in truthfulness_scores if score >= 75),
                    'medium': sum(1 for score in truthfulness_scores if 50 <= score < 75),
                    'low': sum(1 for score in truthfulness_scores if score < 50)
                },
                'originality_distribution': {
                    'high': sum(1 for score in originality_scores if score >= 75),
                    'medium': sum(1 for score in originality_scores if 50 <= score < 75),
                    'low': sum(1 for score in originality_scores if score < 50)
                },
                'authenticity_levels': dict(authenticity_levels),
                'credibility_factors': dict(sorted(content_quality_factors.items(), key=lambda x: x[1], reverse=True)[:10])
            },
            'insights': self.generate_enhanced_insights(sentiment_counts, emotion_counts, positive_ratio, negative_ratio, crisis_score, avg_truthfulness, avg_originality, authenticity_levels)
        }
    
    def calculate_enhanced_crisis_score(self, sentiment_counts, emotion_counts, total_posts, avg_truthfulness, avg_originality):
        """Calculate enhanced crisis detection score with content quality factors (0-100)"""
        if total_posts == 0:
            return 0.0
        
        negative_ratio = sentiment_counts.get('negative', 0) / total_posts
        anger_score = emotion_counts.get('anger', 0) / 100  # Normalize since it's now percentage-based
        fear_score = emotion_counts.get('fear', 0) / 100   # Normalize since it's now percentage-based
        
        print(f"   🔍 Crisis calculation debug:")
        print(f"      Negative ratio: {negative_ratio:.3f} ({sentiment_counts.get('negative', 0)}/{total_posts})")
        print(f"      Anger score: {anger_score:.3f} ({emotion_counts.get('anger', 0)}%)")
        print(f"      Fear score: {fear_score:.3f} ({emotion_counts.get('fear', 0)}%)")
        
        # Base crisis score calculation (0-1 scale)
        base_crisis_score = (negative_ratio * 0.30) + (anger_score * 0.25) + (fear_score * 0.20)
        
        # Add volume factor - more posts = potentially higher crisis impact (but moderate)
        volume_factor = min(total_posts / 200, 0.15)  # Max 15% bonus for very high volume (200+ posts)
        base_crisis_score += volume_factor
        
        print(f"      Base crisis score: {base_crisis_score:.3f}")
        print(f"      Volume factor: {volume_factor:.3f}")
        
        # Content quality impact on crisis score
        truthfulness_factor = 0
        originality_factor = 0
        
        # Low truthfulness increases crisis risk
        if avg_truthfulness < 40:
            truthfulness_factor = 0.10  # Add 10% to crisis score
        elif avg_truthfulness < 60:
            truthfulness_factor = 0.05  # Add 5% to crisis score
        
        # Very low originality (potential spam/bots) increases crisis risk
        if avg_originality < 30:
            originality_factor = 0.08  # Add 8% to crisis score
        elif avg_originality < 50:
            originality_factor = 0.03  # Add 3% to crisis score
        
        print(f"      Truthfulness factor: {truthfulness_factor:.3f} (avg truthfulness: {avg_truthfulness:.1f}%)")
        print(f"      Originality factor: {originality_factor:.3f} (avg originality: {avg_originality:.1f}%)")
        
        # Calculate enhanced crisis score (0-1 scale)
        enhanced_crisis_score = base_crisis_score + truthfulness_factor + originality_factor
        
        # Apply positive sentiment mitigation - reduce crisis if sentiment is mostly positive
        positive_ratio = sentiment_counts.get('positive', 0) / total_posts
        if positive_ratio > 0.6:  # If 60%+ positive sentiment
            mitigation_factor = (positive_ratio - 0.6) * 0.3  # Reduce crisis score by up to 30%
            enhanced_crisis_score = max(0, enhanced_crisis_score - mitigation_factor)
            print(f"      Positive mitigation: -{mitigation_factor:.3f} (positive ratio: {positive_ratio:.3f})")
        
        # Ensure minimum threshold - only show crisis if there's real concern
        if enhanced_crisis_score < 0.15:  # Less than 15% crisis
            enhanced_crisis_score = enhanced_crisis_score * 0.5  # Further reduce low scores
        
        # Convert to percentage and cap at 100%
        final_score = min(enhanced_crisis_score * 100, 100.0)
        
        print(f"      Final crisis score: {final_score:.1f}%")
        
        return final_score
    
    def calculate_crisis_score(self, sentiment_counts, emotion_counts, total_posts):
        """Calculate crisis detection score (0-100) - keeping for backward compatibility"""
        return self.calculate_enhanced_crisis_score(sentiment_counts, emotion_counts, total_posts, 50, 50)
    
    def generate_enhanced_insights(self, sentiment_counts, emotion_counts, positive_ratio, negative_ratio, crisis_score, avg_truthfulness, avg_originality, authenticity_levels):
        """Generate enhanced AI-powered insights with content quality analysis"""
        insights = []
        
        # Sentiment insights
        if positive_ratio > 0.6:
            insights.append("🟢 Overall sentiment is highly positive - great brand perception!")
        elif negative_ratio > 0.4:
            insights.append("🔴 High negative sentiment detected - consider immediate response")
        else:
            insights.append("🟡 Mixed sentiment - monitor closely for trends")
        
        # Crisis management with enhanced factors
        if crisis_score > 60:
            insights.append("🚨 HIGH CRISIS RISK: Immediate action recommended")
        elif crisis_score > 35:
            insights.append("⚡ MODERATE RISK: Monitor situation closely")
        elif crisis_score > 15:
            insights.append("📊 LOW RISK: Normal discussion levels with some concerns")
        else:
            insights.append("✅ MINIMAL RISK: Healthy discussion environment")
        
        # NEW: Content Quality Insights
        if avg_truthfulness >= 75:
            insights.append("✅ HIGH TRUTHFULNESS: Content shows strong credibility indicators")
        elif avg_truthfulness >= 60:
            insights.append("📊 MODERATE TRUTHFULNESS: Generally reliable content with some verification needed")
        elif avg_truthfulness < 40:
            insights.append("⚠️ LOW TRUTHFULNESS: High potential for misinformation - verify sources")
        
        if avg_originality >= 75:
            insights.append("🎨 HIGH ORIGINALITY: Content shows strong creativity and uniqueness")
        elif avg_originality >= 60:
            insights.append("🔄 MODERATE ORIGINALITY: Mix of original and common content patterns")
        elif avg_originality < 40:
            insights.append("🔁 LOW ORIGINALITY: High repetition or potential bot activity detected")
        
        # Combined authenticity assessment
        combined_authenticity = (avg_truthfulness + avg_originality) / 2
        if combined_authenticity >= 75:
            insights.append("🏆 HIGHLY AUTHENTIC CONTENT: Strong credibility and originality")
        elif combined_authenticity < 50:
            insights.append("🚨 CONTENT AUTHENTICITY CONCERNS: Review sources and verification")
        
        # Authenticity level distribution insights
        if authenticity_levels.get('highly_authentic', 0) > authenticity_levels.get('questionable', 0) + authenticity_levels.get('potentially_inauthentic', 0):
            insights.append("💎 Majority of content shows high authenticity levels")
        elif authenticity_levels.get('questionable', 0) + authenticity_levels.get('potentially_inauthentic', 0) > len(authenticity_levels) * 0.3:
            insights.append("⚠️ Significant portion of content may be unreliable")
        
        # Emotion insights
        top_emotion = None
        if emotion_counts:
            # Only consider emotions with significant presence
            significant_emotions = {k: v for k, v in emotion_counts.items() if v > 0.1}
            if significant_emotions:
                top_emotion = max(significant_emotions.items(), key=lambda x: x[1])[0]
                emotion_percentage = (significant_emotions[top_emotion] / sum(significant_emotions.values())) * 100
                insights.append(f"💭 Dominant emotion: {top_emotion.capitalize()} ({emotion_percentage:.1f}%)")
            else:
                insights.append("😐 No strong emotional signals detected")
        
        # Engagement insights
        total_sentiment_posts = sum(sentiment_counts.values())
        if total_sentiment_posts > 100:
            insights.append("📈 High engagement volume - trending topic")
        
        return insights
    
    def generate_insights(self, sentiment_counts, emotion_counts, positive_ratio, negative_ratio, crisis_score):
        """Generate AI-powered insights - keeping for backward compatibility"""
        return self.generate_enhanced_insights(sentiment_counts, emotion_counts, positive_ratio, negative_ratio, crisis_score, 50, 50, {})

def create_advanced_visualizations(analytics_data, query):
    """Create comprehensive visualizations including truthfulness and originality analysis"""
    
    try:
        # 1. Sentiment Distribution Pie Chart
        plt.figure(figsize=(12, 8))
        sentiment_dist = analytics_data.get('sentiment_distribution', {})
        if sentiment_dist and sum(sentiment_dist.values()) > 0:
            colors = {'positive': '#4CAF50', 'negative': '#F44336', 'neutral': '#FFC107'}
            plt.pie(
                sentiment_dist.values(), 
                labels=sentiment_dist.keys(),
                colors=[colors.get(k, '#CCCCCC') for k in sentiment_dist.keys()],
                autopct='%1.1f%%',
                startangle=90
            )
            plt.title(f'Sentiment Distribution for "{query}"', fontsize=16, fontweight='bold')
        else:
            plt.pie([1], labels=['No Data'], colors=['#CCCCCC'])
            plt.title('No sentiment data available')
        
        plt.savefig('sentiment_pie.png', dpi=300, bbox_inches='tight')
        plt.close()
        print("✅ Created sentiment_pie.png")
    except Exception as e:
        print(f"❌ Error creating sentiment pie chart: {e}")
        # Create a simple fallback chart
        plt.figure(figsize=(8, 6))
        plt.text(0.5, 0.5, 'Error creating sentiment chart', ha='center', va='center', fontsize=14)
        plt.savefig('sentiment_pie.png', dpi=300, bbox_inches='tight')
        plt.close()
    
    try:
        # 2. Emotion Analysis Bar Chart
        plt.figure(figsize=(12, 6))
        emotion_dist = analytics_data.get('emotion_distribution', {})
        if emotion_dist and sum(emotion_dist.values()) > 0:
            emotions = list(emotion_dist.keys())
            scores = list(emotion_dist.values())
            colors = plt.cm.Set3(np.linspace(0, 1, len(emotions)))
            
            bars = plt.bar(emotions, scores, color=colors)
            plt.title(f'Emotion Analysis for "{query}"', fontsize=16, fontweight='bold')
            plt.xlabel('Emotions')
            plt.ylabel('Frequency')
            plt.xticks(rotation=45)
            
            # Add value labels on bars
            for bar, score in zip(bars, scores):
                plt.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.1, 
                        f'{score:.1f}', ha='center', va='bottom')
        else:
            plt.text(0.5, 0.5, 'No emotion data available', ha='center', va='center', 
                    transform=plt.gca().transAxes, fontsize=14)
        
        plt.tight_layout()
        plt.savefig('emotions_bar.png', dpi=300, bbox_inches='tight')
        plt.close()
        print("✅ Created emotions_bar.png")
    except Exception as e:
        print(f"❌ Error creating emotion bar chart: {e}")
        # Create a simple fallback chart
        plt.figure(figsize=(8, 6))
        plt.text(0.5, 0.5, 'Error creating emotion chart', ha='center', va='center', fontsize=14)
        plt.savefig('emotions_bar.png', dpi=300, bbox_inches='tight')
        plt.close()
    
    try:
        # 3. NEW: Content Quality Analysis (Truthfulness & Originality)
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(16, 6))
        
        # Truthfulness gauge
        summary = analytics_data.get('summary', {})
        truthfulness = summary.get('avg_truthfulness', 50)
        originality = summary.get('avg_originality', 50)
        
        # Create gauge charts
        def create_gauge(ax, value, title, color_map):
            theta = np.linspace(0, np.pi, 100)
            r = np.ones_like(theta)
            
            # Determine color based on value
            if value >= 75:
                color = color_map['high']
            elif value >= 50:
                color = color_map['medium']
            else:
                color = color_map['low']
            
            ax.fill_between(theta, 0, r, color=color, alpha=0.3)
            
            # Value indicator
            value_angle = np.pi * (1 - value/100)
            ax.plot([value_angle, value_angle], [0, 1], 'k-', linewidth=4)
            ax.plot(value_angle, 1, 'ko', markersize=10)
            
            ax.set_ylim(0, 1.2)
            ax.set_xlim(0, np.pi)
            ax.set_title(f'{title}: {value:.1f}%', fontsize=14, fontweight='bold')
            ax.set_xticks([0, np.pi/2, np.pi])
            ax.set_xticklabels(['Low', 'Medium', 'High'])
            ax.set_yticks([])
        
        create_gauge(ax1, truthfulness, 'Truthfulness Score', 
                    {'high': '#4CAF50', 'medium': '#FFC107', 'low': '#F44336'})
        create_gauge(ax2, originality, 'Originality Score', 
                    {'high': '#2196F3', 'medium': '#FF9800', 'low': '#9C27B0'})
        
        plt.suptitle(f'Content Quality Analysis for "{query}"', fontsize=16, fontweight='bold')
        plt.tight_layout()
        plt.savefig('content_quality.png', dpi=300, bbox_inches='tight')
        plt.close()
        print("✅ Created content_quality.png")
    except Exception as e:
        print(f"❌ Error creating content quality chart: {e}")
        # Create a simple fallback chart
        plt.figure(figsize=(12, 6))
        plt.text(0.5, 0.5, 'Error creating content quality chart', ha='center', va='center', fontsize=14)
        plt.savefig('content_quality.png', dpi=300, bbox_inches='tight')
        plt.close()
    
    try:
        # 4. NEW: Authenticity Level Distribution
        plt.figure(figsize=(10, 6))
        content_quality = analytics_data.get('content_quality', {})
        authenticity_levels = content_quality.get('authenticity_levels', {})
        
        if authenticity_levels and sum(authenticity_levels.values()) > 0:
            # Map authenticity levels to readable labels
            level_labels = {
                'highly_authentic': 'Highly Authentic',
                'authentic': 'Authentic',
                'moderately_authentic': 'Moderately Authentic',
                'questionable': 'Questionable',
                'potentially_inauthentic': 'Potentially Inauthentic'
            }
            
            labels = [level_labels.get(k, k.title()) for k in authenticity_levels.keys()]
            values = list(authenticity_levels.values())
            colors = ['#4CAF50', '#8BC34A', '#FFC107', '#FF9800', '#F44336'][:len(values)]
            
            bars = plt.bar(labels, values, color=colors)
            plt.title(f'Content Authenticity Distribution for "{query}"', fontsize=16, fontweight='bold')
            plt.xlabel('Authenticity Level')
            plt.ylabel('Number of Posts')
            plt.xticks(rotation=45, ha='right')
            
            # Add value labels on bars
            for bar, value in zip(bars, values):
                plt.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.1, 
                        str(value), ha='center', va='bottom')
        else:
            plt.text(0.5, 0.5, 'No authenticity data available', ha='center', va='center', 
                    transform=plt.gca().transAxes, fontsize=14)
        
        plt.tight_layout()
        plt.savefig('authenticity_distribution.png', dpi=300, bbox_inches='tight')
        plt.close()
        print("✅ Created authenticity_distribution.png")
    except Exception as e:
        print(f"❌ Error creating authenticity distribution chart: {e}")
        # Create a simple fallback chart
        plt.figure(figsize=(8, 6))
        plt.text(0.5, 0.5, 'Error creating authenticity chart', ha='center', va='center', fontsize=14)
        plt.savefig('authenticity_distribution.png', dpi=300, bbox_inches='tight')
        plt.close()
    
    try:
        # 5. Platform Comparison (Enhanced)
        plt.figure(figsize=(12, 6))
        platform_data = analytics_data.get('platform_breakdown', {})
        if platform_data:
            platforms = list(platform_data.keys())
            sentiment_types = ['positive', 'negative', 'neutral']
            
            x = np.arange(len(platforms))
            width = 0.25
            
            for i, sentiment in enumerate(sentiment_types):
                values = [platform_data[platform].get(sentiment, 0) for platform in platforms]
                color = {'positive': '#4CAF50', 'negative': '#F44336', 'neutral': '#FFC107'}[sentiment]
                bars = plt.bar(x + i*width, values, width, label=sentiment.capitalize(), color=color)
                
                # Add value labels on bars
                for bar, value in zip(bars, values):
                    if value > 0:
                        plt.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.1, 
                                str(value), ha='center', va='bottom', fontsize=9)
            
            plt.xlabel('Platforms')
            plt.ylabel('Number of Posts')
            plt.title(f'Sentiment by Platform for "{query}"')
            plt.xticks(x + width, platforms)
            plt.legend()
        else:
            plt.text(0.5, 0.5, 'No platform data available', ha='center', va='center', 
                    transform=plt.gca().transAxes, fontsize=14)
        
        plt.tight_layout()
        plt.savefig('platform_comparison.png', dpi=300, bbox_inches='tight')
        plt.close()
        print("✅ Created platform_comparison.png")
    except Exception as e:
        print(f"❌ Error creating platform comparison chart: {e}")
        # Create a simple fallback chart
        plt.figure(figsize=(8, 6))
        plt.text(0.5, 0.5, 'Error creating platform chart', ha='center', va='center', fontsize=14)
        plt.savefig('platform_comparison.png', dpi=300, bbox_inches='tight')
        plt.close()
    
    try:
        # 6. Enhanced Crisis Score Gauge with Content Quality
        fig, ax = plt.subplots(figsize=(10, 6))
        crisis_score = analytics_data.get('summary', {}).get('crisis_score', 0)
        
        # Create enhanced gauge chart
        theta = np.linspace(0, np.pi, 100)
        r = np.ones_like(theta)
        
        # Color zones based on crisis level
        if crisis_score < 30:
            gauge_color = '#4CAF50'  # Green - low risk
            risk_level = 'LOW RISK'
        elif crisis_score < 70:
            gauge_color = '#FFC107'  # Orange - medium risk
            risk_level = 'MEDIUM RISK'
        else:
            gauge_color = '#F44336'  # Red - high risk
            risk_level = 'HIGH RISK'
        
        ax.fill_between(theta, 0, r, color=gauge_color, alpha=0.3)
        
        # Crisis score indicator
        crisis_angle = np.pi * (1 - crisis_score/100)
        ax.plot([crisis_angle, crisis_angle], [0, 1], 'k-', linewidth=4)
        ax.plot(crisis_angle, 1, 'ko', markersize=10)
        
        # Add content quality info
        authenticity_score = analytics_data.get('summary', {}).get('content_authenticity_score', 50)
        
        ax.set_ylim(0, 1.4)
        ax.set_xlim(0, np.pi)
        ax.set_title(f'Enhanced Crisis Detection\nCrisis Score: {crisis_score:.1f}/100 ({risk_level})\nContent Authenticity: {authenticity_score:.1f}%', 
                    fontsize=14, fontweight='bold')
        ax.set_xticks([0, np.pi/2, np.pi])
        ax.set_xticklabels(['High Risk', 'Medium', 'Low Risk'])
        ax.set_yticks([])
        
        plt.savefig('crisis_gauge.png', dpi=300, bbox_inches='tight')
        plt.close()
        print("✅ Created enhanced crisis_gauge.png")
    except Exception as e:
        print(f"❌ Error creating crisis gauge: {e}")
        # Create a simple fallback chart
        plt.figure(figsize=(8, 6))
        plt.text(0.5, 0.5, 'Error creating crisis gauge', ha='center', va='center', fontsize=14)
        plt.savefig('crisis_gauge.png', dpi=300, bbox_inches='tight')
        plt.close()
    
    print("🎨 All enhanced visualizations created successfully")

def generate_ai_summary(prompt):
    """Enhanced AI summary generation"""
    headers = {"Content-Type": "application/json"}
    params = {"key": GEMINI_API_KEY}
    data = {
        "contents": [{
            "parts": [{"text": prompt}]
        }]
    }
    try:
        response = requests.post(GEMINI_ENDPOINT, json=data, headers=headers, params=params)
        return response.json()['candidates'][0]['content']['parts'][0]['text']
    except Exception as e:
        print(f"AI summary error: {e}")
        return "AI summary temporarily unavailable."

def generate_comprehensive_insights(analytics_data, raw_data, query):
    """Generate detailed AI insights for screen display with enhanced error handling"""
    try:
        summary = analytics_data.get('summary', {})
        sentiment_dist = analytics_data.get('sentiment_distribution', {})
        emotion_dist = analytics_data.get('emotion_distribution', {})
        platform_breakdown = analytics_data.get('platform_breakdown', {})
        content_quality = analytics_data.get('content_quality', {})
        
        total_posts = summary.get('total_posts', 0)
        avg_sentiment = summary.get('avg_sentiment', 0)
        crisis_score = summary.get('crisis_score', 0)
        avg_truthfulness = summary.get('avg_truthfulness', 50)
        avg_originality = summary.get('avg_originality', 50)
        
        print(f"🧠 Generating comprehensive insights for {total_posts} posts about '{query}'")
        
        # Calculate percentages
        positive_pct = (sentiment_dist.get('positive', 0) / total_posts * 100) if total_posts > 0 else 0
        negative_pct = (sentiment_dist.get('negative', 0) / total_posts * 100) if total_posts > 0 else 0
        neutral_pct = (sentiment_dist.get('neutral', 0) / total_posts * 100) if total_posts > 0 else 0
        
        # Find dominant emotions (top 3)
        sorted_emotions = sorted(emotion_dist.items(), key=lambda x: x[1], reverse=True)
        top_emotions = sorted_emotions[:3] if sorted_emotions else []
        dominant_emotions_text = ", ".join([f"{emotion.title()}" for emotion, _ in top_emotions]) if top_emotions else "neutral emotional tone"
        
        # Determine sentiment trend direction
        trend_direction = "↗ Improving" if avg_sentiment > 0.1 else "↘ Declining" if avg_sentiment < -0.1 else "→ Stable"
        
        # Extract key themes from posts
        key_themes = extract_key_themes(raw_data)
        
        # Get top influential sources/authors
        top_sources = get_top_sources(raw_data)
        
        # Create comprehensive professional analysis with content quality
        ai_prompt = f"""
Generate a comprehensive professional sentiment analysis report for "{query}" with complete content quality assessment.

ANALYSIS DATA:
- Total posts analyzed: {total_posts}
- Average sentiment score: {avg_sentiment:.3f} (scale -1 to +1)
- Sentiment breakdown: {positive_pct:.1f}% Positive, {negative_pct:.1f}% Negative, {neutral_pct:.1f}% Neutral
- Crisis risk level: {crisis_score:.1f}% out of 100%
- Content truthfulness: {avg_truthfulness:.1f}% average
- Content originality: {avg_originality:.1f}% average
- Top emotions detected: {', '.join([f"{emotion.title()} ({score:.1f}%)" for emotion, score in top_emotions])}
- Key discussion themes: {', '.join(key_themes)}
- Primary sources: {', '.join(top_sources)}
- Trend direction: {trend_direction}

Generate a complete structured report with these EXACT 6 sections (use **bold headers**):

**1. EXECUTIVE SUMMARY**
Write a comprehensive 4-5 sentence executive summary covering: overall sentiment classification, public reception, content authenticity assessment, and primary factors driving the current sentiment.

**2. SENTIMENT & CONTENT QUALITY BREAKDOWN**
Present detailed numerical analysis including:
- Total Posts Analyzed: {total_posts}
- Overall Sentiment Score: {avg_sentiment:+.3f}
- Distribution: Positive {positive_pct:.1f}%, Negative {negative_pct:.1f}%, Neutral {neutral_pct:.1f}%
- Crisis Risk: {crisis_score:.1f}% ({"High" if crisis_score > 60 else "Moderate" if crisis_score > 35 else "Low"} risk level)
- Truthfulness Score: {avg_truthfulness:.1f}% ({"High" if avg_truthfulness >= 70 else "Medium" if avg_truthfulness >= 50 else "Low"} credibility)
- Originality Score: {avg_originality:.1f}% ({"High" if avg_originality >= 70 else "Medium" if avg_originality >= 50 else "Low"} uniqueness)
- Trend Direction: {trend_direction}

**3. PUBLIC OPINIONS & AUTHENTICITY**
Analyze the top 3 common public opinions based on the data, assess content credibility patterns, and explain the dominant emotions ({dominant_emotions_text if top_emotions else "neutral emotional tone"}). Include analysis of content authenticity levels and what they indicate about the reliability of public opinion data.

**4. PLATFORM & SOURCE INSIGHTS**
Examine platform breakdown focusing on Reddit community patterns, source credibility from {', '.join(top_sources)}, and identify notable authenticity patterns. Assess whether content sources are reliable and what this means for sentiment analysis accuracy.

**5. KEY THEMES & TOPICS**
List and analyze the top 5 discussion themes: {', '.join(key_themes)}. Evaluate the quality and originality of content around each theme, noting any patterns in authenticity or potential coordinated messaging.

**6. ENHANCED ANALYST INTERPRETATION**
Provide expert analysis including:
- What's driving the current sentiment (content quality factors)
- Expected outcomes based on trend analysis
- Potential risks and opportunities
- Strategic recommendations for stakeholders
- Impact of content authenticity on sentiment reliability

Write in professional business language suitable for executive stakeholders. Ensure ALL 6 sections are complete and well-developed.
        """
        
        try:
            print("🤖 Generating AI insights...")
            ai_insights = generate_ai_summary(ai_prompt)
            
            # If AI fails, generate a structured professional fallback
            if "temporarily unavailable" in ai_insights or not ai_insights.strip():
                print("⚠️ AI service unavailable, generating fallback insights...")
                ai_insights = generate_professional_fallback_insights(
                    query, total_posts, positive_pct, negative_pct, neutral_pct, 
                    avg_sentiment, crisis_score, top_emotions, trend_direction, 
                    key_themes, top_sources, avg_truthfulness, avg_originality
                )
            
            print("✅ Comprehensive insights generated successfully")
            return ai_insights
        except Exception as e:
            print(f"❌ Error calling AI service: {e}")
            return generate_professional_fallback_insights(
                query, total_posts, positive_pct, negative_pct, neutral_pct, 
                avg_sentiment, crisis_score, top_emotions, trend_direction, 
                key_themes, top_sources, avg_truthfulness, avg_originality
            )
    except Exception as e:
        print(f"🚫 Critical error in comprehensive insights generation: {e}")
        return f"Comprehensive analysis temporarily unavailable due to processing error: {str(e)}"

def extract_key_themes(raw_data):
    """Extract key themes from the analyzed posts"""
    all_text = ' '.join([item.get('text', '') for item in raw_data[:50]])  # Use first 50 posts
    words = all_text.lower().split()
    
    # Common words to exclude
    stop_words = {'the', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for', 'of', 'with', 'by', 'is', 'are', 'was', 'were', 'be', 'been', 'have', 'has', 'had', 'do', 'does', 'did', 'will', 'would', 'could', 'should', 'may', 'might', 'can', 'this', 'that', 'these', 'those', 'i', 'you', 'he', 'she', 'it', 'we', 'they', 'me', 'him', 'her', 'us', 'them', 'my', 'your', 'his', 'her', 'its', 'our', 'their'}
    
    # Filter and count words
    word_freq = {}
    for word in words:
        clean_word = ''.join(c for c in word if c.isalnum())
        if len(clean_word) > 3 and clean_word not in stop_words:
            word_freq[clean_word] = word_freq.get(clean_word, 0) + 1
    
    # Get top themes
    top_themes = sorted(word_freq.items(), key=lambda x: x[1], reverse=True)[:5]
    return [f"#{theme[0].title()}" for theme in top_themes]

def get_top_sources(raw_data):
    """Get top sources/authors from the data"""
    sources = {}
    for item in raw_data[:20]:  # Check first 20 posts
        author = item.get('author', 'unknown')
        subreddit = item.get('subreddit', 'unknown')
        if author != 'unknown' and author != 'deleted':
            sources[author] = sources.get(author, 0) + 1
        if subreddit != 'unknown':
            sources[f"r/{subreddit}"] = sources.get(f"r/{subreddit}", 0) + 1
    
    top_sources = sorted(sources.items(), key=lambda x: x[1], reverse=True)[:3]
    return [source[0] for source in top_sources] if top_sources else ['Reddit Communities', 'Social Media Users']

def generate_professional_fallback_insights(query, total_posts, positive_pct, negative_pct, neutral_pct, avg_sentiment, crisis_score, top_emotions, trend_direction, key_themes, top_sources, avg_truthfulness=50, avg_originality=50):
    """Generate structured professional insights when AI is unavailable"""
    
    # Calculate actual counts for display
    positive_count = int(positive_pct * total_posts / 100) if total_posts > 0 else 0
    negative_count = int(negative_pct * total_posts / 100) if total_posts > 0 else 0
    neutral_count = total_posts - positive_count - negative_count
    
    # Determine overall sentiment classification
    if avg_sentiment > 0.2:
        sentiment_classification = "predominantly positive"
        public_tone = "optimistic and supportive"
        sentiment_driver = "positive reception and favorable community engagement"
    elif avg_sentiment < -0.2:
        sentiment_classification = "predominantly negative"
        public_tone = "critical and concerned"
        sentiment_driver = "public concerns and critical feedback"
    elif avg_sentiment > 0.05:
        sentiment_classification = "moderately positive"
        public_tone = "cautiously optimistic"
        sentiment_driver = "mixed reception with slight positive lean"
    elif avg_sentiment < -0.05:
        sentiment_classification = "moderately negative"
        public_tone = "skeptical and cautious"
        sentiment_driver = "mixed reception with negative concerns"
    else:
        sentiment_classification = "balanced neutral"
        public_tone = "mixed and divided"
        sentiment_driver = "polarized opinions with no clear consensus"
    
    # Crisis assessment
    if crisis_score > 70:
        crisis_level = "HIGH RISK"
        crisis_implication = "Immediate strategic intervention required to address negative sentiment."
    elif crisis_score > 40:
        crisis_level = "MODERATE RISK"
        crisis_implication = "Enhanced monitoring and proactive engagement recommended."
    else:
        crisis_level = "LOW RISK"
        crisis_implication = "Current sentiment levels are manageable with standard monitoring protocols."
    
    # Emotion analysis
    dominant_emotions_text = ", ".join([f"{emotion.title()}" for emotion, _ in top_emotions]) if top_emotions else "Neutral emotional tone"
    
    # Platform insights
    platform_insight = "Reddit communities show varied engagement patterns" if "reddit" in str(top_sources).lower() else "Cross-platform analysis indicates diverse source perspectives"
    
    insights = f"""**## GPT-5 Sentiment Analysis Report**
**Date:** {datetime.datetime.now().strftime('%B %d, %Y')}
**Subject:** Analysis of Public Sentiment and Content Quality Surrounding {query}

**1. EXECUTIVE SUMMARY**

Public sentiment regarding "{query}" is {sentiment_classification}, with {positive_pct:.0f}% favorable coverage across {total_posts} analyzed posts and comments. The overall public tone is {public_tone}, driven primarily by {sentiment_driver}. Content authenticity analysis reveals {avg_truthfulness:.1f}% truthfulness and {avg_originality:.1f}% originality scores, indicating {"high content reliability" if (avg_truthfulness + avg_originality) / 2 >= 70 else "moderate content quality" if (avg_truthfulness + avg_originality) / 2 >= 50 else "content quality concerns"}. Current sentiment trajectory shows {trend_direction.lower()} patterns with {"strong community engagement" if total_posts > 80 else "moderate discussion levels"}.

**2. SENTIMENT & CONTENT QUALITY BREAKDOWN**

* **Total Posts Analyzed:** {total_posts}
* **Average Sentiment:** {avg_sentiment:+.3f} (Slightly {"Positive" if avg_sentiment > 0 else "Negative" if avg_sentiment < 0 else "Neutral"})
* **Sentiment Distribution:**
  * Positive: {positive_pct:.1f}% ({positive_count} posts)
  * Negative: {negative_pct:.1f}% ({negative_count} posts)  
  * Neutral: {neutral_pct:.1f}% ({neutral_count} posts)
* **Crisis Risk:** {crisis_score:.1f}% ({crisis_level})
* **Truthfulness Score:** {avg_truthfulness:.1f}% ({("High" if avg_truthfulness >= 75 else "Moderate" if avg_truthfulness >= 60 else "Low")} Credibility)
* **Originality Score:** {avg_originality:.1f}% ({("High" if avg_originality >= 75 else "Moderate" if avg_originality >= 60 else "Low")} Uniqueness)

**Trend Direction:** {trend_direction} due to {"positive community reception" if avg_sentiment > 0.1 else "mixed community reactions" if avg_sentiment > -0.1 else "concerning feedback patterns"}.

**3. PUBLIC OPINIONS & AUTHENTICITY**

* **Top 3 Common Opinions:**
  1. {"Excitement and anticipation for the model's advanced capabilities and potential applications" if avg_sentiment > 0.1 else "Cautious optimism about new features and improvements" if avg_sentiment > 0 else "Concerns regarding the ethical implications and potential misuse" if avg_sentiment > -0.1 else "Disappointment and criticism about perceived shortcomings"}
  2. {"Positive comparisons to previous models like ChatGPT, focusing on expected improvements" if positive_pct > 50 else "Mixed comparisons highlighting both improvements and disappointments" if positive_pct > 30 else "Critical assessments questioning the value proposition and advancement claims"}
  3. {"Community discussions about practical applications and use cases" if neutral_pct > 30 else "Debates about impact on existing workflows and industry standards"}

* **Content Credibility Patterns:** The truthfulness score of {avg_truthfulness:.1f}% indicates {"strong content reliability with verified information and credible sources" if avg_truthfulness >= 75 else "moderate content quality requiring some verification" if avg_truthfulness >= 60 else "significant concerns about misinformation and unverified claims"}.

* **Dominant Emotions:** {dominant_emotions_text} reflecting {"high engagement and passionate community interest" if any(score > 5 for _, score in top_emotions) else "measured and rational discourse patterns"}.

**4. PLATFORM & SOURCE INSIGHTS**

* **Platform Breakdown:** {"Reddit communities dominate the discussion" if "reddit" in str(top_sources).lower() else "Cross-platform analysis shows diverse engagement"} with concentration in {", ".join(top_sources[:3])}.

* **Source Credibility:** {"High credibility sources with established community presence" if avg_truthfulness >= 65 and total_posts > 50 else "Mixed source reliability requiring verification" if avg_truthfulness >= 50 else "Low source credibility with potential bias concerns"}.

* **Content Authenticity Patterns:** 
  * {"High authenticity levels suggest genuine user-generated content" if avg_originality >= 70 else "Moderate authenticity with some repetitive content" if avg_originality >= 50 else "Low authenticity indicating potential coordinated messaging"}
  * {"Strong originality patterns support authentic community discussions" if avg_originality >= 65 else "Standard content patterns with normal community engagement"}

**5. KEY THEMES & TOPICS**

{chr(10).join([f"* **{theme}:** {'High-quality discussion with original insights' if avg_originality >= 70 else 'Standard community engagement' if avg_originality >= 50 else 'Basic coverage with limited depth'}" for theme in key_themes[:5]])}

**Quality Assessment:** {"Content shows strong originality and thoughtful analysis" if avg_originality >= 70 and avg_truthfulness >= 65 else "Content quality is moderate with mixed analysis depth" if avg_originality >= 50 and avg_truthfulness >= 50 else "Content quality concerns with potential misinformation impact"}.

**6. ENHANCED ANALYST INTERPRETATION**

**Driving Factors:** Current sentiment is driven by {"positive market anticipation and community excitement about technological advancement" if avg_sentiment > 0.1 else "balanced assessment with mixed expectations and concerns" if avg_sentiment > -0.1 else "significant community concerns about implementation and impact"}.

**Content Quality Impact:** {"High content authenticity strengthens the reliability of sentiment analysis, indicating genuine community opinions" if (avg_truthfulness + avg_originality) / 2 >= 70 else "Moderate content quality suggests mixed information sources requiring additional verification" if (avg_truthfulness + avg_originality) / 2 >= 50 else "Low content authenticity raises questions about the reliability of sentiment data and potential manipulation"}.

**Expected Outcomes:** {"Continued positive momentum with sustained community engagement and growing adoption" if positive_pct > 60 and crisis_score < 30 else "Stabilization expected with ongoing community evaluation and gradual acceptance" if crisis_score < 60 else "Potential volatility requiring active community management and transparent communication"}.

**Potential Risks/Opportunities:**
* **Risk:** {"Minimal risk with strong positive trajectory and high content authenticity" if crisis_score < 30 and avg_truthfulness >= 65 else "Moderate risk requiring monitoring for sentiment shifts and content quality" if crisis_score < 60 else "High risk with negative sentiment concentration requiring immediate strategic response"}
* **Opportunity:** {"Leverage positive momentum and authentic community engagement for broader market penetration" if positive_pct > 50 and avg_truthfulness >= 60 else "Address community concerns through targeted communication and improved transparency"}

**Strategic Implications:** {crisis_implication} {"Focus on maintaining current positive trajectory while expanding community engagement" if crisis_score < 40 and positive_pct > 50 else "Implement balanced communication strategy addressing identified concerns while building on positive aspects"}.

**Continuous Monitoring Recommended:** {"Standard monitoring protocols sufficient given positive sentiment and authentic content" if crisis_score < 40 and avg_truthfulness >= 60 else "Enhanced monitoring recommended due to content quality concerns or sentiment volatility"}.
"""
    
    return insights.strip()

def create_comprehensive_report(analytics_data, raw_data, query, analysis_type):
    """Create detailed PDF report"""
    doc = SimpleDocTemplate(f"{query}_sentiment_report.pdf", pagesize=letter)
    styles = getSampleStyleSheet()
    story = []
    
    # Title
    title_style = styles['Title']
    title_style.spaceAfter = 30
    story.append(Paragraph(f"<b>Social Media Sentiment Analysis Report</b>", title_style))
    story.append(Paragraph(f"<b>Query: {query}</b>", styles['Heading2']))
    story.append(Paragraph(f"<b>Analysis Type: {analysis_type}</b>", styles['Heading2']))
    story.append(Paragraph(f"<b>Generated: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</b>", styles['Normal']))
    story.append(Spacer(1, 20))
    
    # Executive Summary
    summary = analytics_data.get('summary', {})
    story.append(Paragraph("<b>Executive Summary</b>", styles['Heading2']))
    story.append(Paragraph(f"Total Posts Analyzed: {summary.get('total_posts', 0)}", styles['Normal']))
    story.append(Paragraph(f"Average Sentiment Score: {summary.get('avg_sentiment', 0):.3f}", styles['Normal']))
    story.append(Paragraph(f"Crisis Risk Score: {summary.get('crisis_score', 0):.1f}/100", styles['Normal']))
    story.append(Spacer(1, 20))
    
    # Visualizations
    if os.path.exists('sentiment_pie.png'):
        story.append(Paragraph("<b>Sentiment Distribution</b>", styles['Heading2']))
        story.append(Image('sentiment_pie.png', width=400, height=300))
        story.append(Spacer(1, 20))
    
    if os.path.exists('emotions_bar.png'):
        story.append(Paragraph("<b>Emotion Analysis</b>", styles['Heading2']))
        story.append(Image('emotions_bar.png', width=400, height=200))
        story.append(Spacer(1, 20))
    
    if os.path.exists('platform_comparison.png'):
        story.append(Paragraph("<b>Platform Comparison</b>", styles['Heading2']))
        story.append(Image('platform_comparison.png', width=400, height=200))
        story.append(Spacer(1, 20))
    
    if os.path.exists('crisis_gauge.png'):
        story.append(Paragraph("<b>Crisis Detection</b>", styles['Heading2']))
        story.append(Image('crisis_gauge.png', width=300, height=200))
        story.append(Spacer(1, 20))
    
    # Key Insights
    insights = analytics_data.get('insights', [])
    if insights:
        story.append(Paragraph("<b>Key Insights</b>", styles['Heading2']))
        for insight in insights:
            story.append(Paragraph(f"• {insight}", styles['Normal']))
        story.append(Spacer(1, 20))
    
    # AI-Generated Analysis
    ai_prompt = f"""
    Analyze this social media sentiment data for "{query}":
    - Total posts: {summary.get('total_posts', 0)}
    - Average sentiment: {summary.get('avg_sentiment', 0):.3f}
    - Crisis score: {summary.get('crisis_score', 0):.1f}
    - Sentiment distribution: {analytics_data.get('sentiment_distribution', {})}
    
    Provide strategic recommendations for brand management, crisis response, and engagement strategies.
    """
    
    ai_analysis = generate_ai_summary(ai_prompt)
    story.append(Paragraph("<b>AI-Powered Strategic Analysis</b>", styles['Heading2']))
    story.append(Paragraph(ai_analysis, styles['Normal']))
    story.append(Spacer(1, 20))
    
    # Sample Posts Analysis with Links and Details
    story.append(Paragraph("<b>Analyzed Posts & Comments</b>", styles['Heading2']))
    sample_posts = raw_data[:10] if len(raw_data) > 10 else raw_data
    
    for i, post in enumerate(sample_posts, 1):
        sentiment = post['sentiment']
        label = SentimentAnalyzer().get_sentiment_label(sentiment['compound'])
        
        # Post header with type and platform
        post_type = post.get('type', 'post').upper()
        platform = post['platform'].upper()
        story.append(Paragraph(f"<b>{i}. {post_type} - {platform} ({label.upper()}):</b>", styles['Heading3']))
        
        # Title and summary
        title = post.get('title', 'No title')
        story.append(Paragraph(f"<b>Title:</b> {title}", styles['Normal']))
        
        summary = post.get('summary', post['text'][:150] + "...")
        story.append(Paragraph(f"<b>Summary:</b> {summary}", styles['Normal']))
        
        # URL (clickable link)
        url = post.get('url', '#')
        if url != '#':
            story.append(Paragraph(f"<b>Link:</b> <link href='{url}'>{url}</link>", styles['Normal']))
        
        # Author and community info
        author = post.get('author', 'unknown')
        subreddit = post.get('subreddit', 'unknown')
        story.append(Paragraph(f"<b>Author:</b> {author} | <b>Community:</b> r/{subreddit}", styles['Normal']))
        
        # Sentiment details
        story.append(Paragraph(f"<b>Sentiment Analysis:</b>", styles['Normal']))
        story.append(Paragraph(f"  • Overall Score: {sentiment['compound']:.3f} ({label})", styles['Normal']))
        story.append(Paragraph(f"  • Positive: {sentiment['positive']:.3f} | Negative: {sentiment['negative']:.3f} | Neutral: {sentiment['neutral']:.3f}", styles['Normal']))
        
        # Engagement metrics
        engagement = post.get('engagement', {})
        if 'upvotes' in engagement:
            story.append(Paragraph(f"  • Upvotes: {engagement['upvotes']}", styles['Normal']))
        if 'comments' in engagement:
            story.append(Paragraph(f"  • Comments: {engagement['comments']}", styles['Normal']))
        
        # Creation date
        created_at = post['created_at']
        if isinstance(created_at, datetime.datetime):
            story.append(Paragraph(f"  • Posted: {created_at.strftime('%Y-%m-%d %H:%M')}", styles['Normal']))
        
        story.append(Spacer(1, 15))
    
    try:
        doc.build(story)
        print(f"✅ Report generated: {query}_sentiment_report.pdf")
        return True
    except Exception as e:
        print(f"❌ Error generating report: {e}")
        return False

app = Flask(__name__)

# Enable CORS for local development
@app.after_request
def after_request(response):
    response.headers.add('Access-Control-Allow-Origin', '*')
    response.headers.add('Access-Control-Allow-Headers', 'Content-Type,Authorization')
    response.headers.add('Access-Control-Allow-Methods', 'GET,PUT,POST,DELETE,OPTIONS')
    return response

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/sentiment')
def sentiment_analysis():
    return render_template('sentiment_analysis.html')

@app.route('/analyze_sentiment', methods=['POST'])
def analyze_sentiment():
    try:
        print("📥 Received sentiment analysis request")
        
        # Get and validate request data
        if not request.is_json:
            return jsonify({'error': 'Request must be JSON'}), 400
            
        data = request.get_json()
        if not data:
            return jsonify({'error': 'No data provided'}), 400
            
        query = data.get('query', '').strip()
        analysis_type = data.get('analysis_type', 'brand_monitoring')
        platforms = data.get('platforms', ['reddit'])
        count = data.get('count', 100)
        
        if not query:
            return jsonify({'error': 'Query is required and cannot be empty'}), 400
        
        if len(query) < 2:
            return jsonify({'error': 'Query must be at least 2 characters long'}), 400
            
        if not platforms or len(platforms) == 0:
            return jsonify({'error': 'At least one platform must be selected'}), 400
        
        print(f"\n🔍 Starting sentiment analysis for: '{query}'")
        print(f"📊 Analysis type: {analysis_type}")
        print(f"🌐 Platforms: {platforms}")
        print(f"📈 Post count: {count}")
        
        # Initialize collector with error handling
        try:
            collector = SocialMediaCollector()
            print("✅ Social media collector initialized")
        except Exception as e:
            print(f"❌ Error initializing collector: {e}")
            return jsonify({'error': 'Failed to initialize data collector'}), 500
        
        all_data = []
        
        # Collect data from selected platforms with timeout
        print("🚀 Starting data collection...")
        with ThreadPoolExecutor(max_workers=3) as executor:
            futures = []
            
            if 'reddit' in platforms:
                try:
                    # Check if query is a Reddit URL
                    if 'reddit.com' in query and '/comments/' in query:
                        print("🔗 Detected Reddit URL - analyzing specific post")
                        futures.append(executor.submit(collector.scrape_reddit_data, 'specific', query, count))
                    else:
                        # For general search, use multiple subreddits
                        subreddits = ['all', 'news', 'technology'] if analysis_type == 'brand_monitoring' else ['all']
                        print(f"🔍 Searching Reddit subreddits: {subreddits}")
                        for subreddit in subreddits:
                            futures.append(executor.submit(collector.scrape_reddit_data, subreddit, query, count//len(subreddits)))
                except Exception as e:
                    print(f"⚠️ Error setting up Reddit collection: {e}")
            
            if 'youtube' in platforms:
                print("⚠️ YouTube analysis requires specific video URLs - skipping general search")
            
            # Collect results with timeout
            successful_collections = 0
            for i, future in enumerate(futures):
                try:
                    print(f"⏳ Waiting for collection task {i+1}/{len(futures)}...")
                    platform_data = future.result(timeout=90)  # Increased timeout
                    if platform_data and len(platform_data) > 0:
                        all_data.extend(platform_data)
                        successful_collections += 1
                        print(f"✅ Collection task {i+1} completed: {len(platform_data)} posts")
                    else:
                        print(f"⚠️ Collection task {i+1} returned no data")
                except TimeoutError:
                    print(f"⏰ Collection task {i+1} timed out")
                except Exception as e:
                    print(f"❌ Collection task {i+1} failed: {str(e)[:100]}...")
            
            print(f"📊 Data collection summary: {successful_collections}/{len(futures)} tasks successful")
        
        if not all_data or len(all_data) == 0:
            # Try a broader search as fallback
            print("🔄 No data found - trying broader search...")
            try:
                collector = SocialMediaCollector()
                # Try searching in popular subreddits with simplified query
                simple_query = query.replace("bOPEN AI", "OpenAI").replace("GPT 5", "GPT")
                fallback_data = collector.scrape_reddit_data('MachineLearning', simple_query, 20)
                if fallback_data and len(fallback_data) > 0:
                    all_data.extend(fallback_data)
                    print(f"✅ Fallback search found {len(fallback_data)} posts")
                else:
                    print("❌ Fallback search also returned no results")
            except Exception as fallback_error:
                print(f"❌ Fallback search failed: {str(fallback_error)}")
                
            if not all_data or len(all_data) == 0:
                return jsonify({
                    'error': 'No relevant data found for this query',
                    'message': 'Try using different keywords or check if the topic has recent discussions',
                    'suggestions': [
                        'Use more general keywords',
                        'Try popular brand names or trending topics',
                        'Check spelling and try variations'
                    ]
                }), 404
        
        print(f"📈 Successfully collected {len(all_data)} posts for analysis")
        
        # Analyze the data
        print("🧠 Starting sentiment analysis...")
        try:
            analytics = SentimentAnalytics()
            results = analytics.analyze_dataset(all_data)
            print("✅ Sentiment analysis completed")
        except Exception as e:
            print(f"❌ Error in sentiment analysis: {e}")
            return jsonify({'error': 'Failed to analyze sentiment data'}), 500
        
        # Create visualizations
        print("🎨 Creating visualizations...")
        try:
            create_advanced_visualizations(results, query)
            print("✅ Visualizations created")
        except Exception as e:
            print(f"⚠️ Warning: Visualization creation had issues: {e}")
        
        # Generate report
        print("📄 Generating PDF report...")
        try:
            create_comprehensive_report(results, all_data, query, analysis_type)
            print("✅ PDF report generated")
        except Exception as e:
            print(f"⚠️ Warning: PDF report generation had issues: {e}")
        
        # Generate comprehensive AI insights
        print("🤖 Generating AI insights...")
        try:
            ai_insights = generate_comprehensive_insights(results, all_data, query)
            print("✅ AI insights generated")
        except Exception as e:
            print(f"⚠️ Warning: AI insights generation had issues: {e}")
            ai_insights = "AI insights temporarily unavailable due to processing limitations."
        
        # Prepare response data
        print("📦 Preparing response...")
        response_data = {
            'query': query,
            'analysis_type': analysis_type,
            'total_posts': results['summary']['total_posts'],
            'sentiment_distribution': results['sentiment_distribution'],
            'emotion_distribution': results['emotion_distribution'],
            'platform_breakdown': results['platform_breakdown'],
            'crisis_score': results['summary']['crisis_score'],
            'avg_sentiment': results['summary']['avg_sentiment'],
            'insights': results['insights'],
            'ai_comprehensive_insights': ai_insights,  # Comprehensive AI insights
            # NEW: Content Quality Data
            'content_quality': {
                'avg_truthfulness': results['summary']['avg_truthfulness'],
                'avg_originality': results['summary']['avg_originality'],
                'content_authenticity_score': results['summary']['content_authenticity_score'],
                'truthfulness_distribution': results['content_quality']['truthfulness_distribution'],
                'originality_distribution': results['content_quality']['originality_distribution'],
                'authenticity_levels': results['content_quality']['authenticity_levels'],
                'credibility_factors': results['content_quality']['credibility_factors']
            },
            'report_available': True,
            'visualizations': {
                'sentiment_pie': 'sentiment_pie.png',
                'emotions_bar': 'emotions_bar.png',
                'platform_comparison': 'platform_comparison.png',
                'crisis_gauge': 'crisis_gauge.png',
                'content_quality': 'content_quality.png',  # NEW
                'authenticity_distribution': 'authenticity_distribution.png'  # NEW
            },
            'sample_posts': [
                {
                    'title': item.get('title', 'No title'),
                    'summary': item.get('summary', 'No summary'),
                    'url': item.get('url', '#'),
                    'sentiment_label': SentimentAnalyzer().get_sentiment_label(item['sentiment']['compound']),
                    'sentiment_score': item['sentiment']['compound'],
                    'platform': item['platform'],
                    'author': item.get('author', 'unknown'),
                    'subreddit': item.get('subreddit', 'unknown'),
                    'type': item.get('type', 'post'),
                    'upvotes': item.get('engagement', {}).get('upvotes', 0),
                    'created_at': item['created_at'].strftime('%Y-%m-%d %H:%M') if isinstance(item['created_at'], datetime.datetime) else 'unknown',
                    # NEW: Content Quality for each post
                    'truthfulness_percentage': item['sentiment'].get('content_quality', {}).get('truthfulness_percentage', 50),
                    'originality_percentage': item['sentiment'].get('content_quality', {}).get('originality_percentage', 50),
                    'authenticity_level': item['sentiment'].get('content_quality', {}).get('authenticity_level', 'unknown'),
                    'credibility_factors': item['sentiment'].get('content_quality', {}).get('credibility_factors', [])
                }
                for item in all_data[:20]  # Show first 20 posts
            ]
        }
        
        print("✅ Response prepared successfully")
        return jsonify(response_data)
        
    except Exception as e:
        print(f"Error in sentiment analysis: {str(e)}")
        return jsonify({'error': 'Failed to analyze sentiment. Please try again.'}), 500

@app.route('/download_report/<query>')
def download_report(query):
    try:
        filename = f"{query}_sentiment_report.pdf"
        if os.path.exists(filename):
            return send_file(filename, as_attachment=True)
        else:
            return jsonify({'error': 'Report not found'}), 404
    except Exception as e:
        return jsonify({'error': 'Failed to download report'}), 500

@app.route('/get_detailed_posts/<query>')
def get_detailed_posts(query):
    """Get detailed information about all analyzed posts"""
    try:
        # This is a simplified version - in a real app, you'd store the data
        # For now, return a message that detailed posts are included in the analysis response
        return jsonify({
            'message': 'Detailed posts are included in the analysis response under sample_posts',
            'info': 'Each post includes title, summary, URL, sentiment, author, and engagement metrics'
        })
    except Exception as e:
        return jsonify({'error': 'Failed to get detailed posts'}), 500

@app.route('/get_image/<image_name>')
def get_image(image_name):
    try:
        # Security check - only allow specific image files (updated with new images)
        allowed_images = ['sentiment_pie.png', 'emotions_bar.png', 'platform_comparison.png', 
                         'crisis_gauge.png', 'content_quality.png', 'authenticity_distribution.png']
        if image_name not in allowed_images:
            return jsonify({'error': 'Image not allowed'}), 403
        
        if os.path.exists(image_name):
            print(f"✅ Serving image: {image_name}")
            return send_file(image_name)
        else:
            print(f"❌ Image not found: {image_name}")
            # Create a fallback image if it doesn't exist
            plt.figure(figsize=(8, 6))
            plt.text(0.5, 0.5, f'Image {image_name} not available\nPlease run analysis again', 
                    ha='center', va='center', fontsize=14)
            plt.title('Image Not Available')
            plt.axis('off')
            plt.savefig(image_name, dpi=300, bbox_inches='tight')
            plt.close()
            return send_file(image_name)
    except Exception as e:
        print(f"❌ Error serving image {image_name}: {e}")
        return jsonify({'error': 'Failed to load image'}), 500

@app.route('/real_time_monitor', methods=['POST'])
def real_time_monitor():
    """Real-time sentiment monitoring endpoint"""
    try:
        data = request.get_json()
        query = data.get('query')
        threshold = data.get('threshold', 0.5)
        
        collector = SocialMediaCollector()
        recent_data = collector.scrape_reddit_data('all', query, 20)  # Get recent 20 posts from Reddit
        
        analytics = SentimentAnalytics()
        results = analytics.analyze_dataset(recent_data)
        
        # Check for alerts
        alerts = []
        crisis_score = results['summary']['crisis_score']
        
        if crisis_score > 70:
            alerts.append({
                'type': 'crisis',
                'message': 'HIGH CRISIS RISK DETECTED!',
                'severity': 'critical'
            })
        elif crisis_score > 40:
            alerts.append({
                'type': 'warning',
                'message': 'Moderate negative sentiment detected',
                'severity': 'warning'
            })
        
        return jsonify({
            'alerts': alerts,
            'crisis_score': crisis_score,
            'recent_sentiment': results['summary']['avg_sentiment'],
            'total_recent_posts': len(recent_data)
        })
        
    except Exception as e:
        return jsonify({'error': 'Real-time monitoring failed'}), 500

@app.route('/fact_checker')
def fact_checker():
    """Fact checker page"""
    return render_template('fact_checker.html')

@app.route('/analyze_fact_check', methods=['POST'])
def analyze_fact_check():
    """Analyze URL for fact-checking"""
    try:
        print("📥 Received fact-check analysis request")
        
        # Get and validate request data
        if not request.is_json:
            return jsonify({'error': 'Request must be JSON'}), 400
        
        data = request.get_json()
        url = data.get('url', '').strip()
        
        if not url:
            return jsonify({'error': 'URL is required'}), 400
        
        # Validate URL format
        if not (url.startswith('http://') or url.startswith('https://')):
            return jsonify({'error': 'URL must start with http:// or https://'}), 400
        
        print(f"🔍 Analyzing URL: {url}")
        
        # Initialize fact checker
        fact_checker = FactChecker()
        
        # Analyze the URL
        analysis_result = fact_checker.analyze_url(url)
        
        if not analysis_result.get('analysis_complete'):
            error_msg = analysis_result.get('error', 'Failed to analyze URL')
            print(f"❌ Analysis failed: {error_msg}")
            return jsonify({'error': error_msg}), 400
        
        print(f"✅ Analysis completed. Truth score: {analysis_result['overall_truth_score']}")
        
        # Return the analysis results
        return jsonify(analysis_result)
        
    except Exception as e:
        print(f"❌ Fact-check analysis error: {e}")
        return jsonify({'error': f'Analysis failed: {str(e)}'}), 500

if __name__ == "__main__":
    app.run(debug=True)