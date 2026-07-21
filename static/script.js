let currentMovie = '';

async function analyzeMovie() {
    const movieInput = document.getElementById('movieInput');
    const movieName = movieInput.value.trim();
    const resultsDiv = document.getElementById('results');
    
    if (!movieName) {
        alert('Please enter a movie name');
        return;
    }

    // Show loading state
    document.getElementById('loading').classList.remove('hidden');
    resultsDiv.classList.add('hidden');

    try {
        const response = await fetch('/analyze', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/x-www-form-urlencoded',
            },
            body: `movie_name=${encodeURIComponent(movieName)}`
        });

        const data = await response.json();
        
        if (data.error) {
            throw new Error(data.error);
        }

        // Update UI with results
        currentMovie = movieName;
        document.getElementById('movieTitle').textContent = data.title;
        document.getElementById('movieSummary').textContent = data.summary;
        
        // Force reload images with timestamp
        const timestamp = new Date().getTime();
        document.getElementById('sentimentChart').src = `sentiment_pie.png?t=${timestamp}`;
        document.getElementById('ratingsChart').src = `ratings_bar.png?t=${timestamp}`;

        // Hide loading and show results with animation
        document.getElementById('loading').classList.add('hidden');
        resultsDiv.classList.remove('hidden');
        
        // Smooth scroll to results
        resultsDiv.scrollIntoView({ behavior: 'smooth', block: 'start' });
        
        // Trigger show animation
        setTimeout(() => {
            resultsDiv.classList.add('show');
        }, 100);

    } catch (error) {
        document.getElementById('loading').classList.add('hidden');
        alert(`Error: ${error.message || 'Failed to analyze movie. Please try again.'}`);
        console.error(error);
    }
}

function downloadReport() {
    if (!currentMovie) {
        alert('Please analyze a movie first');
        return;
    }
    window.location.href = `/download/${encodeURIComponent(currentMovie)}`;
}

// Handle Enter key in search input
document.getElementById('movieInput').addEventListener('keypress', function(e) {
    if (e.key === 'Enter') {
        analyzeMovie();
    }
});
