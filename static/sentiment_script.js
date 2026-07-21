// Sentiment Analysis Dashboard JavaScript

class SentimentDashboard {
    constructor() {
        this.currentQuery = '';
        this.isMonitoring = false;
        this.monitorInterval = null;
        this.initializeEventListeners();
    }

    initializeEventListeners() {
        // Analysis form submission
        const analysisForm = document.getElementById('analysisForm');
        if (analysisForm) {
            analysisForm.addEventListener('submit', (e) => this.handleAnalysisSubmit(e));
        }

        // Download report button
        const downloadBtn = document.getElementById('downloadReport');
        if (downloadBtn) {
            downloadBtn.addEventListener('click', () => this.downloadReport());
        }

        // Real-time monitoring
        const startMonitorBtn = document.getElementById('startMonitoring');
        if (startMonitorBtn) {
            startMonitorBtn.addEventListener('click', () => this.toggleMonitoring());
        }

        // Smooth scrolling for navigation
        document.querySelectorAll('a[href^="#"]').forEach(anchor => {
            anchor.addEventListener('click', function (e) {
                e.preventDefault();
                const target = document.querySelector(this.getAttribute('href'));
                if (target) {
                    target.scrollIntoView({
                        behavior: 'smooth',
                        block: 'start'
                    });
                }
            });
        });
    }

    async handleAnalysisSubmit(e) {
        e.preventDefault();
        
        const formData = new FormData(e.target);
        const platforms = [];
        
        // Get selected platforms
        document.querySelectorAll('input[name="platforms"]:checked').forEach(checkbox => {
            platforms.push(checkbox.value);
        });

        if (platforms.length === 0) {
            this.showAlert('Please select at least one platform (Reddit or YouTube)', 'error');
            return;
        }

        const requestData = {
            query: formData.get('query'),
            analysis_type: formData.get('analysis_type'),
            platforms: platforms,
            count: parseInt(formData.get('count'))
        };

        console.log('Starting analysis with data:', requestData);
        this.currentQuery = requestData.query;
        this.showLoading();
        
        try {
            console.log('Sending request to /analyze_sentiment');
            const response = await fetch('/analyze_sentiment', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify(requestData)
            });

            console.log('Response status:', response.status);

            if (!response.ok) {
                const errorText = await response.text();
                console.error('Server error response:', errorText);
                throw new Error(`Server error: ${response.status} - ${errorText}`);
            }

            const data = await response.json();
            console.log('Analysis response received:', data);
            
            // Validate response data
            if (!data || typeof data !== 'object') {
                throw new Error('Invalid response data received');
            }
            
            this.displayResults(data);
        } catch (error) {
            console.error('Analysis error details:', error);
            this.showAlert(`Analysis failed: ${error.message}. Please try again with a different query.`, 'error');
            this.hideLoading();
        }
    }

    showLoading() {
        document.getElementById('loadingSection').classList.remove('hidden');
        document.getElementById('resultsSection').classList.add('hidden');
        
        // Animate loading text
        const loadingTexts = [
            'Collecting data from Reddit communities...',
            'Analyzing sentiment patterns...',
            'Processing emotional indicators...',
            'Generating AI insights...',
            'Creating visualizations...'
        ];
        
        let textIndex = 0;
        const loadingTextElement = document.getElementById('loadingText');
        
        const textInterval = setInterval(() => {
            loadingTextElement.textContent = loadingTexts[textIndex];
            textIndex = (textIndex + 1) % loadingTexts.length;
        }, 2000);

        // Store interval to clear later
        this.loadingTextInterval = textInterval;
    }

    hideLoading() {
        document.getElementById('loadingSection').classList.add('hidden');
        if (this.loadingTextInterval) {
            clearInterval(this.loadingTextInterval);
        }
    }

    displayResults(data) {
        console.log('Displaying results with data:', data);
        
        this.hideLoading();
        document.getElementById('resultsSection').classList.remove('hidden');

        // Update summary cards with better error handling
        try {
            document.getElementById('totalPosts').textContent = data.total_posts || 0;
            document.getElementById('sentimentScore').textContent = (data.avg_sentiment || 0).toFixed(3);
            document.getElementById('crisisScore').textContent = `${(data.crisis_score || 0).toFixed(1)}%`;
            
            // NEW: Update content quality cards with validation
            const contentQuality = data.content_quality || {};
            const truthfulnessScore = contentQuality.avg_truthfulness || 0;
            const originalityScore = contentQuality.avg_originality || 0;
            
            document.getElementById('truthfulnessScore').textContent = `${truthfulnessScore.toFixed(1)}%`;
            document.getElementById('originalityScore').textContent = `${originalityScore.toFixed(1)}%`;
            
            console.log('Updated quality scores:', { truthfulness: truthfulnessScore, originality: originalityScore });
            
            // Find dominant emotion with better error handling
            const emotions = data.emotion_distribution || {};
            if (Object.keys(emotions).length > 0) {
                const dominantEmotion = Object.keys(emotions).reduce((a, b) => emotions[a] > emotions[b] ? a : b, 'neutral');
                document.getElementById('dominantEmotion').textContent = dominantEmotion.charAt(0).toUpperCase() + dominantEmotion.slice(1);
            } else {
                document.getElementById('dominantEmotion').textContent = 'Neutral';
            }
        } catch (error) {
            console.error('Error updating summary cards:', error);
        }

        // Update visualizations
        try {
            this.updateVisualizations(data);
            console.log('Visualizations update initiated');
        } catch (error) {
            console.error('Error updating visualizations:', error);
        }

        // NEW: Display content quality analysis
        try {
            if (data.content_quality) {
                this.displayContentQuality(data.content_quality);
                console.log('Content quality analysis displayed');
            }
        } catch (error) {
            console.error('Error displaying content quality:', error);
        }

        // Display insights
        try {
            this.displayInsights(data.insights || []);
            console.log('Basic insights displayed');
        } catch (error) {
            console.error('Error displaying insights:', error);
        }
        
        // Display comprehensive AI insights
        try {
            const comprehensiveInsights = data.ai_comprehensive_insights || '';
            console.log('Comprehensive insights received:', comprehensiveInsights ? 'Yes' : 'No');
            this.displayComprehensiveInsights(comprehensiveInsights);
        } catch (error) {
            console.error('Error displaying comprehensive insights:', error);
        }

        // NEW: Display sample posts with quality analysis
        try {
            if (data.sample_posts && data.sample_posts.length > 0) {
                this.displaySamplePosts(data.sample_posts);
                console.log('Sample posts displayed:', data.sample_posts.length);
            }
        } catch (error) {
            console.error('Error displaying sample posts:', error);
        }

        // Scroll to results
        setTimeout(() => {
            document.getElementById('resultsSection').scrollIntoView({
                behavior: 'smooth',
                block: 'start'
            });
        }, 500);
        
        console.log('Results display completed');
    }

    updateVisualizations(data) {
        const visualizations = data.visualizations || {};
        
        // Update chart images with cache busting and error handling
        const timestamp = new Date().getTime();
        
        console.log('Updating visualizations:', visualizations);
        
        // Helper function to load image with error handling
        const loadImage = (elementId, imagePath, altText) => {
            if (!imagePath) {
                console.warn(`No image path provided for ${elementId}`);
                return;
            }
            
            const imgElement = document.getElementById(elementId);
            if (!imgElement) {
                console.warn(`Image element ${elementId} not found`);
                return;
            }
            
            const imageUrl = `/get_image/${imagePath}?t=${timestamp}`;
            console.log(`Loading image for ${elementId}: ${imageUrl}`);
            
            // Create a new image to test loading
            const testImg = new Image();
            testImg.onload = function() {
                imgElement.src = imageUrl;
                imgElement.alt = altText;
                imgElement.style.display = 'block';
                console.log(`Successfully loaded ${elementId}`);
            };
            testImg.onerror = function() {
                console.error(`Failed to load image: ${imageUrl}`);
                imgElement.alt = `${altText} (Loading failed)`;
                imgElement.style.display = 'none';
                
                // Show error message in parent container
                const container = imgElement.parentElement;
                if (container) {
                    const errorDiv = document.createElement('div');
                    errorDiv.className = 'text-center py-8 text-gray-400';
                    errorDiv.innerHTML = `
                        <i class="fas fa-exclamation-triangle text-yellow-400 text-2xl mb-2"></i>
                        <p>Chart temporarily unavailable</p>
                        <p class="text-sm">Please try refreshing the analysis</p>
                    `;
                    container.appendChild(errorDiv);
                }
            };
            testImg.src = imageUrl;
        };
        
        // Load all visualizations
        if (visualizations.sentiment_pie) {
            loadImage('sentimentChart', visualizations.sentiment_pie, 'Sentiment Distribution');
        }
        
        if (visualizations.emotions_bar) {
            loadImage('emotionChart', visualizations.emotions_bar, 'Emotion Analysis');
        }
        
        // NEW: Content quality visualizations
        if (visualizations.content_quality) {
            loadImage('contentQualityChart', visualizations.content_quality, 'Content Quality Analysis');
        }
        
        if (visualizations.authenticity_distribution) {
            loadImage('authenticityChart', visualizations.authenticity_distribution, 'Authenticity Distribution');
        }
        
        if (visualizations.platform_comparison) {
            loadImage('platformChart', visualizations.platform_comparison, 'Platform Comparison');
        }
        
        if (visualizations.crisis_gauge) {
            loadImage('crisisChart', visualizations.crisis_gauge, 'Crisis Detection');
        }
        
        console.log('All visualization updates initiated');
    }

    // NEW: Display content quality analysis
    displayContentQuality(contentQuality) {
        console.log('Displaying content quality data:', contentQuality);
        
        // Update main quality scores
        const authenticityScore = contentQuality.content_authenticity_score || 0;
        const avgTruthfulness = contentQuality.avg_truthfulness || 0;
        const avgOriginality = contentQuality.avg_originality || 0;
        
        document.getElementById('authenticity-score').textContent = `${authenticityScore.toFixed(1)}%`;
        document.getElementById('avg-truthfulness').textContent = `${avgTruthfulness.toFixed(1)}%`;
        document.getElementById('avg-originality').textContent = `${avgOriginality.toFixed(1)}%`;
        
        // Calculate high quality posts (above 70% combined score)
        const authenticityLevels = contentQuality.authenticity_levels || {};
        const highQualityPosts = (authenticityLevels.highly_authentic || 0) + (authenticityLevels.authentic || 0);
        document.getElementById('quality-posts').textContent = highQualityPosts;
        
        // Display truthfulness factors
        const truthfulnessFactors = document.getElementById('truthfulness-factors');
        truthfulnessFactors.innerHTML = '';
        
        const credibilityFactors = contentQuality.credibility_factors || {};
        const topTruthfulnessFactors = Object.entries(credibilityFactors)
            .filter(([factor, count]) => count > 0)
            .sort(([,a], [,b]) => b - a)
            .slice(0, 5);
        
        if (topTruthfulnessFactors.length > 0) {
            topTruthfulnessFactors.forEach(([factor, count]) => {
                const factorElement = document.createElement('div');
                factorElement.className = 'flex justify-between items-center p-3 bg-gray-800/50 rounded-lg';
                factorElement.innerHTML = `
                    <span class="text-gray-300">${factor.replace(/_/g, ' ')}</span>
                    <span class="highlight-metric text-yellow-400">${count}</span>
                `;
                truthfulnessFactors.appendChild(factorElement);
            });
        } else {
            truthfulnessFactors.innerHTML = `
                <div class="text-gray-500 text-center py-4">
                    <i class="fas fa-info-circle mb-2"></i>
                    <p>No specific credibility factors detected</p>
                </div>
            `;
        }
        
        // Display originality insights
        const originalityInsights = document.getElementById('originality-insights');
        originalityInsights.innerHTML = '';
        
        const originalityDist = contentQuality.originality_distribution || {};
        const totalPosts = (originalityDist.high || 0) + (originalityDist.medium || 0) + (originalityDist.low || 0);
        
        const originalityData = [
            { 
                label: 'High Originality', 
                value: originalityDist.high || 0, 
                percentage: totalPosts > 0 ? ((originalityDist.high || 0) / totalPosts * 100).toFixed(1) : 0,
                color: 'text-green-400',
                bgColor: 'bg-green-500/20'
            },
            { 
                label: 'Medium Originality', 
                value: originalityDist.medium || 0, 
                percentage: totalPosts > 0 ? ((originalityDist.medium || 0) / totalPosts * 100).toFixed(1) : 0,
                color: 'text-yellow-400',
                bgColor: 'bg-yellow-500/20'
            },
            { 
                label: 'Low Originality', 
                value: originalityDist.low || 0, 
                percentage: totalPosts > 0 ? ((originalityDist.low || 0) / totalPosts * 100).toFixed(1) : 0,
                color: 'text-red-400',
                bgColor: 'bg-red-500/20'
            }
        ];
        
        originalityData.forEach(item => {
            const insightElement = document.createElement('div');
            insightElement.className = `flex justify-between items-center p-3 ${item.bgColor} rounded-lg`;
            insightElement.innerHTML = `
                <span class="text-gray-300">${item.label}</span>
                <div class="text-right">
                    <div class="${item.color} font-semibold">${item.value}</div>
                    <div class="text-xs text-gray-400">${item.percentage}%</div>
                </div>
            `;
            originalityInsights.appendChild(insightElement);
        });
    }

    // Enhanced sample posts display with quality indicators
    displaySamplePosts(samplePosts) {
        const samplePostsList = document.getElementById('samplePostsList');
        samplePostsList.innerHTML = '';
        
        if (!samplePosts || samplePosts.length === 0) {
            samplePostsList.innerHTML = `
                <div class="text-gray-500 text-center py-8">
                    <i class="fas fa-list-alt text-3xl mb-4"></i>
                    <p>No posts available for analysis.</p>
                </div>
            `;
            return;
        }
        
        samplePosts.slice(0, 10).forEach((post, index) => {
            const postElement = document.createElement('div');
            
            // Determine quality level based on combined scores
            const truthfulness = post.truthfulness_percentage || 0;
            const originality = post.originality_percentage || 0;
            const combinedScore = (truthfulness + originality) / 2;
            
            let qualityClass = 'border-red-400';
            let qualityBadge = 'Low Quality';
            let qualityIcon = 'fas fa-exclamation-triangle';
            let qualityColor = 'text-red-400';
            
            if (combinedScore >= 70) {
                qualityClass = 'border-green-400';
                qualityBadge = 'High Quality';
                qualityIcon = 'fas fa-check-circle';
                qualityColor = 'text-green-400';
            } else if (combinedScore >= 40) {
                qualityClass = 'border-yellow-400';
                qualityBadge = 'Medium Quality';
                qualityIcon = 'fas fa-info-circle';
                qualityColor = 'text-yellow-400';
            }
            
            // Determine sentiment color
            const sentimentColor = post.sentiment_label === 'positive' ? 'text-green-400' : 
                                 post.sentiment_label === 'negative' ? 'text-red-400' : 'text-yellow-400';
            
            // Determine authenticity color
            const authenticityLevel = post.authenticity_level || 'unknown';
            const authenticityColor = authenticityLevel === 'highly_authentic' ? 'text-green-400' :
                                    authenticityLevel === 'authentic' ? 'text-blue-400' :
                                    authenticityLevel === 'moderately_authentic' ? 'text-yellow-400' :
                                    authenticityLevel === 'questionable' ? 'text-orange-400' : 'text-red-400';
            
            postElement.className = `quality-indicator border-l-4 ${qualityClass} bg-gray-800/30 rounded-lg p-6 fade-in`;
            
            postElement.innerHTML = `
                <div class="flex justify-between items-start mb-4">
                    <div class="flex-1">
                        <div class="flex items-center gap-3 mb-3">
                            <h4 class="font-semibold text-lg text-white">${post.title}</h4>
                            <span class="${qualityColor} text-sm flex items-center">
                                <i class="${qualityIcon} mr-1"></i>${qualityBadge}
                            </span>
                        </div>
                        <p class="text-gray-300 text-sm mb-4 leading-relaxed">${post.summary}</p>
                        <div class="flex flex-wrap gap-2 text-xs">
                            <span class="bg-blue-600/30 px-3 py-1 rounded-full">${post.platform.toUpperCase()}</span>
                            <span class="bg-gray-600/30 px-3 py-1 rounded-full">r/${post.subreddit}</span>
                            <span class="bg-purple-600/30 px-3 py-1 rounded-full">${post.type.toUpperCase()}</span>
                            <span class="bg-gray-600/30 px-3 py-1 rounded-full">${post.created_at}</span>
                        </div>
                    </div>
                    <div class="ml-4 text-right">
                        <div class="mb-2">
                            <span class="text-xs text-gray-400">Upvotes</span>
                            <div class="font-bold text-blue-400">${post.upvotes}</div>
                        </div>
                        <div class="text-xs text-gray-400">
                            Combined Score
                        </div>
                        <div class="${qualityColor} font-bold">${combinedScore.toFixed(1)}%</div>
                    </div>
                </div>
                
                <div class="grid md:grid-cols-4 gap-4 mb-4">
                    <div class="bg-gray-700/50 p-4 rounded-lg text-center">
                        <div class="text-xs text-gray-400 mb-1">Sentiment</div>
                        <div class="${sentimentColor} font-semibold text-lg">${post.sentiment_label.toUpperCase()}</div>
                        <div class="text-xs text-gray-400">${post.sentiment_score.toFixed(3)}</div>
                    </div>
                    <div class="bg-gray-700/50 p-4 rounded-lg text-center">
                        <div class="text-xs text-gray-400 mb-1">Truthfulness</div>
                        <div class="text-yellow-400 font-semibold text-lg">${truthfulness.toFixed(1)}%</div>
                        <div class="text-xs text-gray-400">Credibility</div>
                    </div>
                    <div class="bg-gray-700/50 p-4 rounded-lg text-center">
                        <div class="text-xs text-gray-400 mb-1">Originality</div>
                        <div class="text-blue-400 font-semibold text-lg">${originality.toFixed(1)}%</div>
                        <div class="text-xs text-gray-400">Uniqueness</div>
                    </div>
                    <div class="bg-gray-700/50 p-4 rounded-lg text-center">
                        <div class="text-xs text-gray-400 mb-1">Authenticity</div>
                        <div class="${authenticityColor} font-semibold text-sm">
                            ${authenticityLevel.replace(/_/g, ' ').toUpperCase()}
                        </div>
                    </div>
                </div>
                
                <div class="flex justify-between items-center">
                    <div class="flex items-center space-x-4">
                        <span class="text-xs text-gray-400">Author:</span>
                        <span class="text-gray-300 text-sm">${post.author}</span>
                    </div>
                    <a href="${post.url}" target="_blank" 
                       class="text-blue-400 hover:text-blue-300 text-sm transition flex items-center">
                        <i class="fas fa-external-link-alt mr-1"></i>View Original
                    </a>
                </div>
                
                ${post.credibility_factors && post.credibility_factors.length > 0 ? `
                <div class="mt-4 pt-4 border-t border-gray-600">
                    <div class="text-xs text-gray-400 mb-2">Quality Factors:</div>
                    <div class="flex flex-wrap gap-2">
                        ${post.credibility_factors.slice(0, 4).map(factor => 
                            `<span class="bg-purple-600/20 text-purple-300 px-3 py-1 rounded-full text-xs border border-purple-500/30">${factor}</span>`
                        ).join('')}
                    </div>
                </div>
                ` : ''}
            `;
            
            samplePostsList.appendChild(postElement);
        });
    }

    displayInsights(insights) {
        const insightsList = document.getElementById('insightsList');
        insightsList.innerHTML = '';

        insights.forEach(insight => {
            const insightElement = document.createElement('div');
            insightElement.className = 'flex items-start space-x-3 p-4 bg-gray-700/30 rounded-lg';
            
            // Determine icon based on insight type
            let iconClass = 'fas fa-info-circle text-blue-400';
            if (insight.includes('🟢') || insight.includes('positive')) {
                iconClass = 'fas fa-check-circle text-green-400';
            } else if (insight.includes('🔴') || insight.includes('negative') || insight.includes('CRISIS')) {
                iconClass = 'fas fa-exclamation-triangle text-red-400';
            } else if (insight.includes('🟡') || insight.includes('⚡')) {
                iconClass = 'fas fa-warning text-yellow-400';
            }

            insightElement.innerHTML = `
                <i class="${iconClass} mt-1"></i>
                <p class="text-gray-200">${insight}</p>
            `;
            
            insightsList.appendChild(insightElement);
        });
    }

    displayComprehensiveInsights(comprehensiveInsights) {
        const comprehensiveContainer = document.getElementById('comprehensiveInsights');
        
        if (!comprehensiveContainer) {
            console.warn('Comprehensive insights container not found');
            return;
        }
        
        if (!comprehensiveInsights || comprehensiveInsights.trim() === '') {
            comprehensiveContainer.innerHTML = `
                <div class="text-gray-300 text-center py-8">
                    <i class="fas fa-exclamation-circle text-3xl mb-4 text-yellow-400"></i>
                    <p>Comprehensive AI insights are currently being generated...</p>
                    <p class="text-sm text-gray-400 mt-2">Please wait a moment for the AI analysis to complete.</p>
                </div>
            `;
            return;
        }

        console.log('Displaying comprehensive insights:', comprehensiveInsights.substring(0, 100) + '...');

        // Format the comprehensive insights for better display
        const formattedInsights = this.formatComprehensiveInsights(comprehensiveInsights);
        comprehensiveContainer.innerHTML = formattedInsights;
        
        // Add a subtle animation
        comprehensiveContainer.style.opacity = '0';
        setTimeout(() => {
            comprehensiveContainer.style.transition = 'opacity 0.5s ease-in-out';
            comprehensiveContainer.style.opacity = '1';
        }, 100);
    }

    formatComprehensiveInsights(insights) {
        // Enhanced formatting for better structure and readability
        console.log('Formatting comprehensive insights...');
        
        // Split by common section headers and numbered lists
        const sections = insights.split(/(?=\*\*\d+\.?\s*[A-Z])|(?=#{1,3}\s)|(?=\*\*[A-Z][^*]*\*\*)/);
        let formattedHtml = '';

        sections.forEach((section, index) => {
            if (section.trim() === '') return;

            // Handle markdown headers (## or ###)
            if (section.includes('##')) {
                const headerMatch = section.match(/#+\s*(.+)/);
                if (headerMatch) {
                    const headerText = headerMatch[1].replace(/\*\*/g, '');
                    const content = section.replace(/#+\s*.+/, '').trim();
                    
                    formattedHtml += `
                        <div class="bg-gradient-to-r from-gray-800/50 to-gray-900/50 border-l-4 border-blue-400 rounded-lg p-6 mb-6">
                            <h3 class="text-2xl font-bold mb-4 text-white flex items-center">
                                <i class="fas fa-chart-line mr-3 text-blue-400"></i>
                                ${headerText}
                            </h3>
                            <div class="text-gray-200 leading-relaxed">
                                ${this.formatSectionContent(content)}
                            </div>
                        </div>
                    `;
                    return;
                }
            }

            // Handle numbered sections with ** formatting
            const numberMatch = section.match(/\*\*(\d+)\.?\s*([^*]+)\*\*/);
            if (numberMatch) {
                const sectionNumber = numberMatch[1];
                const sectionTitle = numberMatch[2].trim();
                const content = section.replace(/\*\*\d+\.?\s*[^*]+\*\*/, '').trim();
                
                // Determine section styling based on content
                let iconClass = 'fas fa-chart-bar';
                let borderColor = 'border-purple-400';
                let bgGradient = 'from-purple-500/10 to-blue-500/10';
                
                if (sectionTitle.toLowerCase().includes('executive') || sectionTitle.toLowerCase().includes('summary')) {
                    iconClass = 'fas fa-clipboard-check';
                    borderColor = 'border-purple-400';
                    bgGradient = 'from-purple-500/10 to-pink-500/10';
                } else if (sectionTitle.toLowerCase().includes('sentiment') || sectionTitle.toLowerCase().includes('breakdown')) {
                    iconClass = 'fas fa-chart-pie';
                    borderColor = 'border-green-400';
                    bgGradient = 'from-green-500/10 to-blue-500/10';
                } else if (sectionTitle.toLowerCase().includes('public') || sectionTitle.toLowerCase().includes('authenticity')) {
                    iconClass = 'fas fa-users';
                    borderColor = 'border-yellow-400';
                    bgGradient = 'from-yellow-500/10 to-orange-500/10';
                } else if (sectionTitle.toLowerCase().includes('platform') || sectionTitle.toLowerCase().includes('source')) {
                    iconClass = 'fas fa-globe';
                    borderColor = 'border-blue-400';
                    bgGradient = 'from-blue-500/10 to-indigo-500/10';
                } else if (sectionTitle.toLowerCase().includes('themes') || sectionTitle.toLowerCase().includes('topics')) {
                    iconClass = 'fas fa-tags';
                    borderColor = 'border-indigo-400';
                    bgGradient = 'from-indigo-500/10 to-purple-500/10';
                } else if (sectionTitle.toLowerCase().includes('enhanced') || sectionTitle.toLowerCase().includes('interpretation')) {
                    iconClass = 'fas fa-brain';
                    borderColor = 'border-pink-400';
                    bgGradient = 'from-pink-500/10 to-purple-500/10';
                }
                
                formattedHtml += `
                    <div class="bg-gradient-to-r ${bgGradient} border-l-4 ${borderColor} rounded-lg p-6 mb-6 backdrop-blur-sm">
                        <h4 class="text-xl font-bold mb-4 text-white flex items-center">
                            <span class="flex-shrink-0 w-8 h-8 bg-gradient-to-r from-purple-500 to-blue-500 text-white rounded-full flex items-center justify-center text-sm font-bold mr-3">
                                ${sectionNumber}
                            </span>
                            <i class="${iconClass} mr-2"></i>
                            ${sectionTitle}
                        </h4>
                        <div class="text-gray-200 leading-relaxed pl-11">
                            ${this.formatSectionContent(content)}
                        </div>
                    </div>
                `;
            } else if (section.includes('**') && section.includes('Date:')) {
                // Handle report header with date and subject
                const cleanedSection = section.replace(/\*\*/g, '');
                formattedHtml += `
                    <div class="bg-gradient-to-r from-blue-600/20 to-purple-600/20 border border-blue-500/30 rounded-lg p-6 mb-6">
                        <div class="text-center">
                            <h2 class="text-3xl font-bold bg-gradient-to-r from-blue-400 to-purple-400 bg-clip-text text-transparent mb-4">
                                ${cleanedSection.split('\n')[0]}
                            </h2>
                            <div class="text-gray-300 space-y-1">
                                ${cleanedSection.split('\n').slice(1).map(line => line.trim()).filter(line => line).map(line => `<p>${line}</p>`).join('')}
                            </div>
                        </div>
                    </div>
                `;
            } else if (index === 0 && !section.includes('**')) {
                // Handle any introductory content
                formattedHtml += `
                    <div class="text-gray-200 leading-relaxed mb-6 bg-gray-800/30 rounded-lg p-4">
                        ${this.formatSectionContent(section)}
                    </div>
                `;
            }
        });

        return formattedHtml || `
            <div class="text-center py-8">
                <i class="fas fa-info-circle text-3xl mb-4 text-blue-400"></i>
                <p class="text-gray-300">Comprehensive analysis is being processed...</p>
            </div>
        `;
    }

    formatSectionContent(content) {
        // Enhanced content formatting with better structure handling
        let formatted = content;
        
        // Handle bold markers (**text**)
        formatted = formatted.replace(/\*\*([^*]+)\*\*/g, '<strong class="text-white font-semibold">$1</strong>');
        
        // Handle bullet points (both * and -)
        formatted = formatted.replace(/^[\*\-]\s+(.+)$/gm, '<div class="flex items-start mb-2 ml-4"><span class="text-purple-400 mr-2">•</span><span>$1</span></div>');
        
        // Handle numbered lists
        formatted = formatted.replace(/^(\d+)\.?\s+(.+)$/gm, '<div class="flex items-start mb-2 ml-4"><span class="text-blue-400 mr-2 font-semibold">$1.</span><span>$2</span></div>');
        
        // Handle key-value pairs with colons
        formatted = formatted.replace(/^([^:]+):\s*(.+)$/gm, '<div class="mb-3 flex flex-wrap"><span class="font-semibold text-yellow-300 mr-2">$1:</span><span class="text-gray-200">$2</span></div>');
        
        // Handle percentage and score highlighting
        formatted = formatted.replace(/(\d+\.?\d*%)/g, '<span class="highlight-metric text-green-400">$1</span>');
        formatted = formatted.replace(/(score:?\s*[\d\.\-]+)/gi, '<span class="highlight-metric text-blue-400">$1</span>');
        
        // Handle risk indicators
        formatted = formatted.replace(/(high risk|crisis|alert|warning)/gi, '<span class="bg-red-500/20 text-red-300 px-2 py-1 rounded font-semibold">$1</span>');
        formatted = formatted.replace(/(low risk|positive|good)/gi, '<span class="bg-green-500/20 text-green-300 px-2 py-1 rounded font-semibold">$1</span>');
        
        // Handle sub-headers (lines that end with colon and are in caps or title case)
        formatted = formatted.replace(/^([A-Z][^:]*):$/gm, '<h5 class="font-bold text-gray-300 mt-4 mb-2 text-lg">$1:</h5>');
        
        // Convert line breaks to paragraphs for better spacing
        const lines = formatted.split('\n');
        let result = '';
        let inList = false;
        
        for (let line of lines) {
            line = line.trim();
            if (!line) continue;
            
            if (line.includes('<div class="flex items-start mb-2')) {
                if (!inList) {
                    result += '<div class="space-y-1 mb-4">';
                    inList = true;
                }
                result += line + '\n';
            } else {
                if (inList) {
                    result += '</div>';
                    inList = false;
                }
                if (!line.includes('<div') && !line.includes('<h5') && !line.includes('<strong')) {
                    result += `<p class="mb-3 text-gray-200">${line}</p>`;
                } else {
                    result += line + '\n';
                }
            }
        }
        
        if (inList) {
            result += '</div>';
        }
        
        return result;
    }

    async downloadReport() {
        if (!this.currentQuery) {
            this.showAlert('No report available to download', 'error');
            return;
        }

        try {
            const response = await fetch(`/download_report/${encodeURIComponent(this.currentQuery)}`);
            
            if (response.ok) {
                const blob = await response.blob();
                const url = window.URL.createObjectURL(blob);
                const a = document.createElement('a');
                a.style.display = 'none';
                a.href = url;
                a.download = `${this.currentQuery}_sentiment_report.pdf`;
                document.body.appendChild(a);
                a.click();
                window.URL.revokeObjectURL(url);
                this.showAlert('Report downloaded successfully!', 'success');
            } else {
                throw new Error('Download failed');
            }
        } catch (error) {
            console.error('Download error:', error);
            this.showAlert('Failed to download report', 'error');
        }
    }

    async toggleMonitoring() {
        const query = document.getElementById('monitorQuery').value.trim();
        const button = document.getElementById('startMonitoring');
        
        if (!this.isMonitoring) {
            if (!query) {
                this.showAlert('Please enter a brand/topic to monitor', 'error');
                return;
            }
            
            // Start monitoring
            this.isMonitoring = true;
            button.innerHTML = '<i class="fas fa-stop mr-2"></i>Stop Monitor';
            button.className = 'bg-gradient-to-r from-red-600 to-orange-600 px-6 py-2 rounded-lg font-semibold hover:opacity-90 transition';
            
            document.getElementById('monitorStats').classList.remove('hidden');
            document.getElementById('monitorStatus').textContent = 'Active';
            
            // Start monitoring interval
            this.monitorInterval = setInterval(() => {
                this.performMonitoringCheck(query);
            }, 30000); // Check every 30 seconds
            
            // Initial check
            this.performMonitoringCheck(query);
            
        } else {
            // Stop monitoring
            this.stopMonitoring();
        }
    }

    stopMonitoring() {
        this.isMonitoring = false;
        const button = document.getElementById('startMonitoring');
        button.innerHTML = '<i class="fas fa-play mr-2"></i>Start Monitor';
        button.className = 'bg-gradient-to-r from-green-600 to-blue-600 px-6 py-2 rounded-lg font-semibold hover:opacity-90 transition';
        
        document.getElementById('monitorStatus').textContent = 'Inactive';
        document.getElementById('alertSection').classList.add('hidden');
        
        if (this.monitorInterval) {
            clearInterval(this.monitorInterval);
            this.monitorInterval = null;
        }
    }

    async performMonitoringCheck(query) {
        try {
            const response = await fetch('/real_time_monitor', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({ query: query })
            });

            if (response.ok) {
                const data = await response.json();
                
                // Update monitor stats
                document.getElementById('livePosts').textContent = data.total_recent_posts || 0;
                document.getElementById('currentSentiment').textContent = (data.recent_sentiment || 0).toFixed(3);
                document.getElementById('liveCrisisScore').textContent = `${(data.crisis_score || 0).toFixed(1)}%`;
                
                // Handle alerts
                if (data.alerts && data.alerts.length > 0) {
                    const alert = data.alerts[0]; // Show first alert
                    document.getElementById('alertMessage').textContent = alert.message;
                    document.getElementById('alertSection').classList.remove('hidden');
                    
                    // Play alert sound (optional)
                    this.playAlertSound();
                } else {
                    document.getElementById('alertSection').classList.add('hidden');
                }
            }
        } catch (error) {
            console.error('Monitoring error:', error);
        }
    }

    playAlertSound() {
        // Create a simple beep sound
        const audioContext = new (window.AudioContext || window.webkitAudioContext)();
        const oscillator = audioContext.createOscillator();
        const gainNode = audioContext.createGain();
        
        oscillator.connect(gainNode);
        gainNode.connect(audioContext.destination);
        
        oscillator.frequency.value = 800;
        oscillator.type = 'sine';
        
        gainNode.gain.setValueAtTime(0.3, audioContext.currentTime);
        gainNode.gain.exponentialRampToValueAtTime(0.01, audioContext.currentTime + 0.5);
        
        oscillator.start(audioContext.currentTime);
        oscillator.stop(audioContext.currentTime + 0.5);
    }

    showAlert(message, type = 'info') {
        // Create alert element
        const alert = document.createElement('div');
        alert.className = `fixed top-4 right-4 z-50 p-4 rounded-lg shadow-lg transition-all duration-300 ${
            type === 'error' ? 'bg-red-500' : 
            type === 'success' ? 'bg-green-500' : 
            'bg-blue-500'
        } text-white`;
        
        alert.innerHTML = `
            <div class="flex items-center space-x-2">
                <i class="fas ${type === 'error' ? 'fa-exclamation-circle' : type === 'success' ? 'fa-check-circle' : 'fa-info-circle'}"></i>
                <span>${message}</span>
                <button onclick="this.parentElement.parentElement.remove()" class="ml-2 text-white hover:text-gray-200">
                    <i class="fas fa-times"></i>
                </button>
            </div>
        `;
        
        document.body.appendChild(alert);
        
        // Auto remove after 5 seconds
        setTimeout(() => {
            if (alert.parentElement) {
                alert.remove();
            }
        }, 5000);
    }
}

// Initialize dashboard when DOM is loaded
document.addEventListener('DOMContentLoaded', () => {
    new SentimentDashboard();
});

// Add some interactive animations
document.addEventListener('DOMContentLoaded', () => {
    // Animate cards on scroll
    const observerOptions = {
        threshold: 0.1,
        rootMargin: '0px 0px -50px 0px'
    };

    const observer = new IntersectionObserver((entries) => {
        entries.forEach(entry => {
            if (entry.isIntersecting) {
                entry.target.style.opacity = '1';
                entry.target.style.transform = 'translateY(0)';
            }
        });
    }, observerOptions);

    // Observe feature cards
    document.querySelectorAll('.grid > div').forEach(card => {
        card.style.opacity = '0';
        card.style.transform = 'translateY(20px)';
        card.style.transition = 'all 0.6s ease';
        observer.observe(card);
    });
});
