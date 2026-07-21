// Fact Checker JavaScript
let currentAnalysis = null;

// DOM Elements
const urlInput = document.getElementById('urlInput');
const analyzeBtn = document.getElementById('analyzeBtn');
const loadingSection = document.getElementById('loadingSection');
const resultsSection = document.getElementById('resultsSection');
const errorSection = document.getElementById('errorSection');
const loadingStatus = document.getElementById('loadingStatus');

// Initialize
document.addEventListener('DOMContentLoaded', function() {
    urlInput.addEventListener('keypress', function(e) {
        if (e.key === 'Enter') {
            analyzeUrl();
        }
    });

    // Add sample URLs for testing
    addSampleUrls();
});

function addSampleUrls() {
    const sampleContainer = document.createElement('div');
    sampleContainer.className = 'mt-4 text-sm';
    sampleContainer.innerHTML = `
        <p class="text-gray-400 mb-2">Quick test with sample URLs:</p>
        <div class="flex flex-wrap gap-2">
            <button onclick="setUrl('https://www.reuters.com/fact-check/')" class="px-3 py-1 bg-blue-600/50 rounded-full hover:bg-blue-600/70 transition text-xs">Reuters Fact Check</button>
            <button onclick="setUrl('https://www.snopes.com/')" class="px-3 py-1 bg-green-600/50 rounded-full hover:bg-green-600/70 transition text-xs">Snopes</button>
            <button onclick="setUrl('https://www.bbc.com/news')" class="px-3 py-1 bg-purple-600/50 rounded-full hover:bg-purple-600/70 transition text-xs">BBC News</button>
        </div>
    `;
    
    const inputContainer = document.querySelector('#analyze .glass-effect');
    inputContainer.appendChild(sampleContainer);
}

function setUrl(url) {
    urlInput.value = url;
    urlInput.focus();
}

async function analyzeUrl() {
    const url = urlInput.value.trim();
    
    if (!url) {
        showError('Please enter a valid URL');
        return;
    }

    if (!isValidUrl(url)) {
        showError('Please enter a valid URL (must start with http:// or https://)');
        return;
    }

    // Show loading
    showLoading();
    
    try {
        // Simulate analysis steps
        updateLoadingStatus('Extracting content from URL...');
        await sleep(1000);
        
        updateLoadingStatus('Analyzing domain credibility...');
        await sleep(1000);
        
        updateLoadingStatus('Running AI fact-check analysis...');
        await sleep(1500);
        
        updateLoadingStatus('Cross-referencing with fact-check databases...');
        await sleep(1000);
        
        updateLoadingStatus('Generating comprehensive report...');
        await sleep(500);

        // Make API call
        const response = await fetch('/analyze_fact_check', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({ url: url })
        });

        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }

        const data = await response.json();
        
        if (data.error) {
            throw new Error(data.error);
        }

        currentAnalysis = data;
        showResults(data);

    } catch (error) {
        console.error('Analysis failed:', error);
        showError(error.message || 'Failed to analyze URL. Please try again.');
    }
}

function showLoading() {
    hideAllSections();
    loadingSection.classList.remove('hidden');
    analyzeBtn.disabled = true;
    analyzeBtn.innerHTML = '<i class="fas fa-spinner fa-spin mr-2"></i>Analyzing...';
}

function hideLoading() {
    loadingSection.classList.add('hidden');
    analyzeBtn.disabled = false;
    analyzeBtn.innerHTML = '<i class="fas fa-search mr-2"></i>Analyze Content';
}

function updateLoadingStatus(status) {
    loadingStatus.textContent = status;
}

function showResults(data) {
    hideLoading();
    hideAllSections();
    resultsSection.classList.remove('hidden');
    
    // Update truth score and meter
    const truthScore = Math.round(data.overall_truth_score);
    document.getElementById('truthScore').textContent = truthScore;
    
    // Update authenticity level with color
    const authenticityElement = document.getElementById('authenticityLevel');
    authenticityElement.textContent = data.authenticity_level;
    authenticityElement.style.color = data.authenticity_color || '#ffffff';
    
    // Update recommendation
    document.getElementById('recommendation').textContent = data.summary.recommendation;
    
    // Update individual scores
    document.getElementById('domainScore').textContent = Math.round(data.domain_analysis.score);
    document.getElementById('contentScore').textContent = Math.round(data.content_analysis.credibility_score);
    document.getElementById('aiScore').textContent = Math.round(data.ai_analysis.truth_score);
    
    // Update content analysis
    document.getElementById('articleTitle').textContent = data.title || 'No title found';
    document.getElementById('articleDomain').innerHTML = `
        <span class="inline-flex items-center">
            <i class="fas fa-globe mr-2"></i>
            ${data.domain}
            <span class="ml-2 px-2 py-1 text-xs rounded-full ${getDomainBadgeClass(data.domain_analysis.category)}">
                ${data.domain_analysis.category.replace('_', ' ').toUpperCase()}
            </span>
        </span>
    `;
    
    // Update credibility indicators
    const credibilityHTML = `
        <div class="grid grid-cols-3 gap-4 text-sm">
            <div class="bg-green-600/20 p-3 rounded-lg text-center">
                <div class="font-bold text-green-400">${data.content_analysis.high_credibility_indicators}</div>
                <div class="text-gray-400">High Credibility</div>
            </div>
            <div class="bg-red-600/20 p-3 rounded-lg text-center">
                <div class="font-bold text-red-400">${data.content_analysis.low_credibility_indicators}</div>
                <div class="text-gray-400">Low Credibility</div>
            </div>
            <div class="bg-yellow-600/20 p-3 rounded-lg text-center">
                <div class="font-bold text-yellow-400">${data.content_analysis.uncertainty_indicators}</div>
                <div class="text-gray-400">Uncertain</div>
            </div>
        </div>
        ${data.content_analysis.misinformation_patterns > 0 ? 
            `<div class="mt-3 p-3 bg-red-600/20 rounded-lg">
                <i class="fas fa-exclamation-triangle text-red-400 mr-2"></i>
                <strong>${data.content_analysis.misinformation_patterns}</strong> potential misinformation patterns detected
            </div>` : ''
        }
    `;
    document.getElementById('credibilityIndicators').innerHTML = credibilityHTML;
    
    // Update AI analysis
    document.getElementById('aiAssessment').textContent = data.ai_analysis.assessment || 'No assessment available';
    
    // Update red flags
    const redFlagsHTML = data.summary.main_concerns.length > 0 ? 
        data.summary.main_concerns.map(flag => 
            `<div class="flex items-start">
                <i class="fas fa-exclamation-triangle text-red-400 mr-2 mt-1 flex-shrink-0"></i>
                <span>${flag}</span>
            </div>`
        ).join('') : 
        '<div class="text-gray-400 italic">No major concerns identified</div>';
    document.getElementById('redFlags').innerHTML = redFlagsHTML;
    
    // Update key claims
    const keyClaimsHTML = data.summary.key_claims.length > 0 ? 
        data.summary.key_claims.map(claim => 
            `<div class="flex items-start">
                <i class="fas fa-search text-blue-400 mr-2 mt-1 flex-shrink-0"></i>
                <span>${claim}</span>
            </div>`
        ).join('') : 
        '<div class="text-gray-400 italic">No specific claims to verify</div>';
    document.getElementById('keyClaims').innerHTML = keyClaimsHTML;
    
    // Scroll to results
    resultsSection.scrollIntoView({ behavior: 'smooth' });
}

function showError(message) {
    hideLoading();
    hideAllSections();
    errorSection.classList.remove('hidden');
    document.getElementById('errorMessage').textContent = message;
    errorSection.scrollIntoView({ behavior: 'smooth' });
}

function hideAllSections() {
    resultsSection.classList.add('hidden');
    errorSection.classList.add('hidden');
}

function getDomainBadgeClass(category) {
    const classes = {
        'high_reliability': 'bg-green-600 text-green-100',
        'institutional': 'bg-blue-600 text-blue-100',
        'organization': 'bg-purple-600 text-purple-100',
        'questionable': 'bg-red-600 text-red-100',
        'unknown': 'bg-gray-600 text-gray-100'
    };
    return classes[category] || classes['unknown'];
}

function analyzeAnother() {
    hideAllSections();
    urlInput.value = '';
    urlInput.focus();
    document.querySelector('#analyze').scrollIntoView({ behavior: 'smooth' });
}

function shareResults() {
    if (!currentAnalysis) return;
    
    const shareText = `Fact-Check Results for ${currentAnalysis.domain}:\n` +
                     `Truth Score: ${Math.round(currentAnalysis.overall_truth_score)}/100\n` +
                     `Assessment: ${currentAnalysis.authenticity_level}\n` +
                     `${currentAnalysis.summary.recommendation}`;
    
    if (navigator.share) {
        navigator.share({
            title: 'AI Fact-Check Results',
            text: shareText,
            url: window.location.href
        });
    } else {
        // Fallback: copy to clipboard
        navigator.clipboard.writeText(shareText).then(() => {
            showNotification('Results copied to clipboard!');
        });
    }
}

function showNotification(message) {
    const notification = document.createElement('div');
    notification.className = 'fixed top-4 right-4 bg-green-600 text-white px-6 py-3 rounded-lg shadow-lg z-50';
    notification.textContent = message;
    document.body.appendChild(notification);
    
    setTimeout(() => {
        notification.remove();
    }, 3000);
}

function isValidUrl(string) {
    try {
        new URL(string);
        return string.startsWith('http://') || string.startsWith('https://');
    } catch (_) {
        return false;
    }
}

function sleep(ms) {
    return new Promise(resolve => setTimeout(resolve, ms));
}

// Add some visual enhancements
document.addEventListener('DOMContentLoaded', function() {
    // Add hover effects to cards
    const cards = document.querySelectorAll('.glass-effect');
    cards.forEach(card => {
        card.addEventListener('mouseenter', function() {
            this.style.transform = 'translateY(-2px)';
            this.style.transition = 'transform 0.3s ease';
        });
        
        card.addEventListener('mouseleave', function() {
            this.style.transform = 'translateY(0)';
        });
    });
    
    // Add pulse animation to truth meter when results are shown
    const observer = new MutationObserver(function(mutations) {
        mutations.forEach(function(mutation) {
            if (mutation.target.id === 'resultsSection' && !mutation.target.classList.contains('hidden')) {
                const truthMeter = document.querySelector('.truth-meter');
                if (truthMeter) {
                    truthMeter.classList.add('pulse-animation');
                    setTimeout(() => {
                        truthMeter.classList.remove('pulse-animation');
                    }, 2000);
                }
            }
        });
    });
    
    observer.observe(resultsSection, { attributes: true, attributeFilter: ['class'] });
});
