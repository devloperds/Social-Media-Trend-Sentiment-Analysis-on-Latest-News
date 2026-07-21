import requests
import json
import time
from bs4 import BeautifulSoup
from urllib.parse import urlparse, urljoin
import re
from textblob import TextBlob
import nltk
from datetime import datetime
import hashlib
import difflib

class FactChecker:
    def __init__(self):
        self.gemini_api_key = ""
        self.gemini_endpoint = "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent"
        
        # Known fact-checking websites
        self.fact_check_sites = [
            'snopes.com',
            'factcheck.org',
            'politifact.com',
            'reuters.com/fact-check',
            'afp.com/en/news/849',
            'fullfact.org',
            'checkyourfact.com'
        ]
        
        # Credibility indicators
        self.credibility_keywords = {
            'high_credibility': [
                'peer-reviewed', 'study shows', 'research indicates', 'according to experts',
                'scientific evidence', 'data analysis', 'official statement', 'verified source',
                'documented', 'evidence-based', 'academic research', 'clinical trial'
            ],
            'low_credibility': [
                'shocking truth', 'they don\'t want you to know', 'secret revealed',
                'doctors hate this', 'miracle cure', 'conspiracy', 'cover-up',
                'insider reveals', 'breaking exclusive', 'unbelievable discovery'
            ],
            'uncertain': [
                'allegedly', 'reportedly', 'sources claim', 'unconfirmed reports',
                'rumored', 'speculation', 'it is said', 'word on the street'
            ]
        }
        
        # Misinformation patterns
        self.misinformation_patterns = [
            r'\b(fake|hoax|scam|lie|false|untrue|debunked)\b',
            r'\bmainstream media (lies|coverup|conspiracy)\b',
            r'\bwake up (people|sheeple)\b',
            r'\bdo your (own )?research\b',
            r'\bthey don\'t want you to know\b'
        ]

    def extract_content_from_url(self, url):
        """Extract text content from a web page"""
        try:
            # More comprehensive headers to mimic a real browser
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7',
                'Accept-Language': 'en-US,en;q=0.9',
                'Accept-Encoding': 'gzip, deflate, br',
                'DNT': '1',
                'Connection': 'keep-alive',
                'Upgrade-Insecure-Requests': '1',
                'Sec-Fetch-Dest': 'document',
                'Sec-Fetch-Mode': 'navigate',
                'Sec-Fetch-Site': 'none',
                'Sec-Fetch-User': '?1',
                'Cache-Control': 'max-age=0'
            }
            
            # Try with session to handle cookies
            session = requests.Session()
            session.headers.update(headers)
            
            print(f"Attempting to fetch: {url}")
            response = session.get(url, timeout=15, allow_redirects=True)
            
            print(f"Response status: {response.status_code}")
            
            if response.status_code == 403:
                # Try alternative approach with different user agent
                alternative_headers = {
                    'User-Agent': 'Mozilla/5.0 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)'
                }
                response = requests.get(url, headers=alternative_headers, timeout=15)
                print(f"Alternative attempt status: {response.status_code}")
            
            if response.status_code == 403:
                # If still blocked, try to analyze based on URL and domain
                print("Content blocked, analyzing based on URL and domain")
                domain = urlparse(url).netloc
                return {
                    'title': f"Content from {domain}",
                    'content': f"Content analysis based on URL from {domain}. Unable to extract full content due to access restrictions, but can analyze domain credibility.",
                    'domain': domain,
                    'url': url,
                    'extraction_time': datetime.now().isoformat(),
                    'limited_analysis': True
                }
            
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Remove script and style elements
            for script in soup(["script", "style", "nav", "footer", "aside", "header"]):
                script.decompose()
            
            # Extract title
            title = soup.find('title')
            title_text = title.get_text().strip() if title else ""
            
            # Try multiple selectors for content extraction
            content_selectors = [
                'article', '[role="main"]', '.main-content', '.content',
                '.post-content', '.entry-content', '.article-body',
                '.story-content', '.news-content', '.article-text',
                '.content-body', '.story-body', 'main'
            ]
            
            content = ""
            for selector in content_selectors:
                elements = soup.select(selector)
                if elements:
                    content = ' '.join([elem.get_text().strip() for elem in elements])
                    break
            
            # Fallback: extract from body but filter out navigation and ads
            if not content:
                body = soup.find('body')
                if body:
                    # Remove common unwanted elements
                    for unwanted in body.find_all(['nav', 'aside', 'footer', 'header', 'menu']):
                        unwanted.decompose()
                    content = body.get_text()
            
            # Clean up content
            content = re.sub(r'\s+', ' ', content).strip()
            
            # If content is very short, it might be blocked content
            if len(content) < 100:
                print("Very short content detected, might be blocked")
                domain = urlparse(url).netloc
                return {
                    'title': title_text or f"Content from {domain}",
                    'content': f"Limited content analysis for {domain}. Content appears to be access-restricted.",
                    'domain': domain,
                    'url': url,
                    'extraction_time': datetime.now().isoformat(),
                    'limited_analysis': True
                }
            
            # Extract metadata
            domain = urlparse(url).netloc
            
            print(f"Successfully extracted {len(content)} characters from {domain}")
            
            return {
                'title': title_text,
                'content': content[:5000],  # Limit to first 5000 characters
                'domain': domain,
                'url': url,
                'extraction_time': datetime.now().isoformat(),
                'limited_analysis': False
            }
            
        except requests.exceptions.RequestException as e:
            print(f"Request error: {e}")
            # For network errors, still try to provide domain-based analysis
            domain = urlparse(url).netloc
            return {
                'title': f"Content from {domain}",
                'content': f"Network error prevented content extraction from {domain}. Analysis based on domain credibility only.",
                'domain': domain,
                'url': url,
                'extraction_time': datetime.now().isoformat(),
                'limited_analysis': True,
                'error_details': str(e)
            }
        except Exception as e:
            print(f"General error: {e}")
            return {
                'error': f"Failed to extract content: {str(e)}",
                'url': url
            }

    def analyze_credibility_indicators(self, text):
        """Analyze text for credibility indicators"""
        text_lower = text.lower()
        
        high_cred_count = sum(1 for keyword in self.credibility_keywords['high_credibility'] 
                             if keyword in text_lower)
        low_cred_count = sum(1 for keyword in self.credibility_keywords['low_credibility'] 
                            if keyword in text_lower)
        uncertain_count = sum(1 for keyword in self.credibility_keywords['uncertain'] 
                             if keyword in text_lower)
        
        # Check for misinformation patterns
        misinfo_matches = []
        for pattern in self.misinformation_patterns:
            matches = re.findall(pattern, text_lower, re.IGNORECASE)
            misinfo_matches.extend(matches)
        
        # Check for news/journalism indicators
        news_indicators = [
            'reported', 'according to', 'sources said', 'statement', 'announced',
            'confirmed', 'revealed', 'disclosed', 'investigation', 'interview'
        ]
        news_count = sum(1 for indicator in news_indicators if indicator in text_lower)
        
        total_indicators = high_cred_count + low_cred_count + uncertain_count
        
        if total_indicators == 0:
            # If no specific indicators, check for news language
            if news_count > 0:
                credibility_score = 70  # Default good score for news content
            else:
                credibility_score = 50  # Neutral
        else:
            # Calculate base score
            base_score = (high_cred_count * 100 - low_cred_count * 80 - uncertain_count * 30) / total_indicators
            
            # Boost score if it looks like legitimate news
            if news_count > 2:
                base_score += 20
            
            # Apply misinformation penalty more moderately
            misinfo_penalty = min(30, len(misinfo_matches) * 10)
            
            credibility_score = max(20, min(100, base_score + 50 - misinfo_penalty))
        
        return {
            'credibility_score': credibility_score,
            'high_credibility_indicators': high_cred_count,
            'low_credibility_indicators': low_cred_count,
            'uncertainty_indicators': uncertain_count,
            'news_indicators': news_count,
            'misinformation_patterns': len(misinfo_matches),
            'detected_patterns': misinfo_matches[:5]  # First 5 patterns
        }

    def check_domain_credibility(self, domain):
        """Check domain credibility based on known reliable/unreliable sources"""
        reliable_domains = [
            'bbc.com', 'reuters.com', 'ap.org', 'npr.org', 'pbs.org',
            'guardian.com', 'nytimes.com', 'washingtonpost.com', 'cnn.com',
            'nature.com', 'science.org', 'nejm.org', 'who.int', 'cdc.gov',
            'gov.in', 'nih.gov', 'harvard.edu', 'stanford.edu', 'mit.edu',
            # Indian reliable news sources
            'indiatoday.in', 'thehindu.com', 'indianexpress.com', 'ndtv.com',
            'hindustantimes.com', 'firstpost.com', 'outlookindia.com',
            # International reliable sources
            'aljazeera.com', 'dw.com', 'france24.com', 'abc.net.au',
            'independent.co.uk', 'telegraph.co.uk', 'economist.com',
            'wsj.com', 'ft.com', 'usatoday.com', 'cbsnews.com', 'nbcnews.com'
        ]
        
        moderately_reliable_domains = [
            'timesofindia.indiatimes.com', 'news18.com', 'republicworld.com',
            'zee5.com', 'aajtak.in', 'abpnews.com', 'newsx.com'
        ]
        
        questionable_domains = [
            'beforeitsnews.com', 'naturalnews.com', 'infowars.com',
            'zerohedge.com', 'breitbart.com', 'dailymail.co.uk',
            'opindia.com', 'postcard.news', 'swarajyamag.com'
        ]
        
        domain_lower = domain.lower()
        
        if any(reliable in domain_lower for reliable in reliable_domains):
            return {'score': 85, 'category': 'high_reliability'}
        elif any(moderate in domain_lower for moderate in moderately_reliable_domains):
            return {'score': 70, 'category': 'moderate_reliability'}
        elif any(questionable in domain_lower for questionable in questionable_domains):
            return {'score': 25, 'category': 'questionable'}
        elif domain_lower.endswith('.gov') or domain_lower.endswith('.edu'):
            return {'score': 90, 'category': 'institutional'}
        elif domain_lower.endswith('.org'):
            return {'score': 65, 'category': 'organization'}
        else:
            return {'score': 50, 'category': 'unknown'}

    def fact_check_with_ai(self, content, title=""):
        """Use AI to fact-check content"""
        try:
            prompt = f"""
            You are an expert fact-checker analyzing news content. Please analyze the following article objectively and professionally:

            Title: {title}
            Content: {content[:2000]}

            Evaluate this content based on these criteria:
            1. Does it appear to be from a legitimate news source?
            2. Does it contain proper journalism elements (sources, context, balanced reporting)?
            3. Are there any obvious signs of misinformation or fabrication?
            4. Does the content seem plausible and well-structured?
            5. Are claims backed by evidence or proper attribution?

            Be generous with mainstream news sources and only flag content as low-credibility if there are clear red flags.

            For a typical news article from established media, scores should be 70-90 unless there are serious issues.

            Respond in JSON format:
            {{
                "truth_score": number (50-100 for legitimate news sources, 1-49 for clearly problematic content),
                "accuracy_score": number (similar range),
                "assessment": "True/Mostly True/Mixed/Mostly False/False",
                "red_flags": ["list any concerning elements"],
                "key_claims": ["main factual claims to verify"],
                "confidence": number (1-100),
                "reasoning": "brief explanation of your assessment"
            }}

            Remember: Established news outlets should get benefit of the doubt unless there are clear misinformation indicators.
            """

            headers = {
                'Content-Type': 'application/json'
            }
            
            data = {
                "contents": [{
                    "parts": [{
                        "text": prompt
                    }]
                }]
            }
            
            response = requests.post(
                f"{self.gemini_endpoint}?key={self.gemini_api_key}",
                headers=headers,
                json=data,
                timeout=30
            )
            
            if response.status_code == 200:
                result = response.json()
                ai_response = result['candidates'][0]['content']['parts'][0]['text']
                
                # Extract JSON from response
                try:
                    json_match = re.search(r'\{.*\}', ai_response, re.DOTALL)
                    if json_match:
                        ai_analysis = json.loads(json_match.group())
                        
                        # Ensure scores are reasonable for news content
                        if ai_analysis.get('truth_score', 0) < 30 and 'news' in title.lower():
                            ai_analysis['truth_score'] = max(60, ai_analysis.get('truth_score', 60))
                        
                        return ai_analysis
                except Exception as parse_error:
                    print(f"JSON parsing error: {parse_error}")
                    pass
            
            # Fallback with more reasonable defaults for news content
            return {
                "truth_score": 70,  # More generous default for news content
                "accuracy_score": 70,
                "assessment": "Mostly True",
                "red_flags": [],
                "key_claims": [],
                "confidence": 50,
                "reasoning": "AI analysis was inconclusive, using moderate credibility score"
            }
            
        except Exception as e:
            print(f"AI analysis error: {e}")
            return {
                "truth_score": 70,  # More generous fallback
                "accuracy_score": 70,
                "assessment": "Unable to analyze",
                "red_flags": [f"Analysis error: {str(e)}"],
                "key_claims": [],
                "confidence": 30,
                "reasoning": f"Error during analysis: {str(e)}"
            }

    def search_fact_check_sites(self, query):
        """Search fact-checking sites for related debunks"""
        fact_check_results = []
        
        # Simple search on Snopes (example)
        try:
            search_url = f"https://www.snopes.com/search/{query.replace(' ', '%20')}"
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
            }
            
            response = requests.get(search_url, headers=headers, timeout=10)
            if response.status_code == 200:
                soup = BeautifulSoup(response.content, 'html.parser')
                # This is a simplified example - actual implementation would need site-specific parsing
                fact_check_results.append({
                    'source': 'Snopes',
                    'found': 'searched',
                    'url': search_url
                })
        except:
            pass
        
        return fact_check_results

    def analyze_url(self, url):
        """Main function to analyze a URL for truthfulness and originality"""
        print(f"🔍 Starting analysis of: {url}")
        
        # Extract content
        content_data = self.extract_content_from_url(url)
        
        if 'error' in content_data:
            return {
                'url': url,
                'error': content_data['error'],
                'analysis_complete': False
            }
        
        # Check if we have limited analysis due to blocked content
        limited_analysis = content_data.get('limited_analysis', False)
        
        # Analyze domain credibility
        domain_analysis = self.check_domain_credibility(content_data['domain'])
        
        if limited_analysis:
            print("⚠️ Limited analysis mode - content extraction was restricted")
            # For limited analysis, rely more heavily on domain credibility
            credibility_analysis = {
                'credibility_score': domain_analysis['score'],  # Use domain score as content score
                'high_credibility_indicators': 0,
                'low_credibility_indicators': 0,
                'uncertainty_indicators': 0,
                'news_indicators': 1,  # Assume it's news content
                'misinformation_patterns': 0,
                'detected_patterns': []
            }
            
            # Simplified AI analysis for limited content
            ai_analysis = {
                "truth_score": max(60, domain_analysis['score']),  # Use domain score with minimum
                "accuracy_score": max(60, domain_analysis['score']),
                "assessment": "Limited Analysis - Domain Based",
                "red_flags": ["Content extraction was limited due to access restrictions"],
                "key_claims": ["Unable to extract specific claims due to access restrictions"],
                "confidence": 50,
                "reasoning": f"Analysis based primarily on domain credibility for {content_data['domain']}"
            }
        else:
            # Full analysis when content is available
            credibility_analysis = self.analyze_credibility_indicators(
                f"{content_data['title']} {content_data['content']}"
            )
            
            # AI fact-checking
            ai_analysis = self.fact_check_with_ai(content_data['content'], content_data['title'])
        
        # Search fact-checking sites
        fact_check_results = self.search_fact_check_sites(content_data['title'][:100])
        
        # Calculate overall scores with improved logic
        domain_score = domain_analysis['score']
        content_score = credibility_analysis['credibility_score']
        ai_score = ai_analysis['truth_score']
        
        print(f"Debug scores - Domain: {domain_score}, Content: {content_score}, AI: {ai_score}")
        
        # More balanced weighted average - give more weight to domain credibility for established sources
        if domain_score >= 80:  # High credibility domain
            overall_truth_score = (domain_score * 0.4 + content_score * 0.3 + ai_score * 0.3)
        elif domain_score >= 60:  # Moderate credibility domain
            overall_truth_score = (domain_score * 0.3 + content_score * 0.35 + ai_score * 0.35)
        else:  # Unknown or questionable domain
            overall_truth_score = (domain_score * 0.2 + content_score * 0.3 + ai_score * 0.5)
        
        # Ensure minimum score for established news sources
        if domain_score >= 80 and overall_truth_score < 60:
            overall_truth_score = 60
        
        print(f"Final truth score: {overall_truth_score}")
        
        # Determine authenticity level
        if overall_truth_score >= 80:
            authenticity_level = "Highly Credible"
            authenticity_color = "#4CAF50"
        elif overall_truth_score >= 65:
            authenticity_level = "Mostly Credible"
            authenticity_color = "#8BC34A"
        elif overall_truth_score >= 50:
            authenticity_level = "Mixed/Uncertain"
            authenticity_color = "#FF9800"
        elif overall_truth_score >= 30:
            authenticity_level = "Questionable"
            authenticity_color = "#FF5722"
        else:
            authenticity_level = "Likely False"
            authenticity_color = "#F44336"
        
        return {
            'url': url,
            'title': content_data['title'],
            'domain': content_data['domain'],
            'analysis_complete': True,
            'overall_truth_score': round(overall_truth_score, 1),
            'authenticity_level': authenticity_level,
            'authenticity_color': authenticity_color,
            'domain_analysis': domain_analysis,
            'content_analysis': credibility_analysis,
            'ai_analysis': ai_analysis,
            'fact_check_results': fact_check_results,
            'summary': {
                'main_concerns': ai_analysis.get('red_flags', []),
                'key_claims': ai_analysis.get('key_claims', []),
                'recommendation': self._get_recommendation(overall_truth_score),
                'confidence_level': ai_analysis.get('confidence', 50)
            },
            'timestamp': datetime.now().isoformat()
        }

    def _get_recommendation(self, score):
        """Get recommendation based on truth score"""
        if score >= 80:
            return "✅ This content appears to be credible and trustworthy."
        elif score >= 65:
            return "✅ This content is mostly credible from a reliable source."
        elif score >= 50:
            return "⚠️ Mixed credibility - cross-check with multiple sources."
        elif score >= 30:
            return "⚠️ Questionable content - verify before sharing."
        else:
            return "❌ High risk of misinformation - avoid sharing."

# Example usage
if __name__ == "__main__":
    checker = FactChecker()
    
    # Test with a sample URL
    test_url = "https://example.com/news-article"
    result = checker.analyze_url(test_url)
    print(json.dumps(result, indent=2))
