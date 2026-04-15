let riskChartInstance = null;

// Chatbot functionality
function toggleChat() {
    const widget = document.getElementById('chatbotWidget');
    const icon = document.getElementById('chatToggleIcon');
    widget.classList.toggle('collapsed');
    if (widget.classList.contains('collapsed')) {
        icon.classList.remove('fa-chevron-down');
        icon.classList.add('fa-chevron-up');
    } else {
        icon.classList.remove('fa-chevron-up');
        icon.classList.add('fa-chevron-down');
    }
}

function handleChatKey(event) {
    if (event.key === "Enter") {
        sendChatMessage();
    }
}

async function sendChatMessage() {
    const input = document.getElementById('chatInput');
    const message = input.value.trim();
    if (!message) return;
    
    addMessageToChat('user', message);
    input.value = '';
    
    try {
        const res = await fetch('/api/chatbot', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({message})
        });
        const data = await res.json();
        if (data.response) {
            addMessageToChat('bot', data.response);
        }
    } catch(e) {
        addMessageToChat('bot', 'Sorry, I am having trouble connecting right now.');
    }
}

function addMessageToChat(sender, text) {
    const body = document.getElementById('chatBody');
    const div = document.createElement('div');
    div.className = sender === 'bot' ? 'msg-bot' : 'msg-user';
    div.innerText = text;
    body.appendChild(div);
    body.scrollTop = body.scrollHeight;
}

// Profile Modal
function toggleProfileDetails() {
    const modal = document.getElementById('profileModal');
    if(modal.style.display === 'none' || modal.style.display === '') {
        modal.style.display = 'block';
    } else {
        modal.style.display = 'none';
    }
}

// Prediction Logic
async function checkResult(manual = false) {
    const loader = document.getElementById('predictLoader');
    const resultBox = document.getElementById('resultBox');
    const weatherBox = document.getElementById('weatherStatsBox');
    const alertBanner = document.getElementById('alertBanner');
    const manualLocInput = document.getElementById('manualLocation');
    
    let location = null;
    if(manual) {
        location = manualLocInput.value.trim();
        if(!location) { alert('Please enter a city name.'); return; }
    }
    
    loader.style.display = 'block';
    resultBox.style.display = 'none';
    alertBanner.style.display = 'none';
    
    try {
        const res = await fetch('/api/predict', { 
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({ location: location })
        });
        const data = await res.json();
        
        loader.style.display = 'none';
        
        if (data.error) {
            alertBanner.innerHTML = '<strong><i class="fas fa-exclamation-circle"></i> Error:</strong> ' + data.error + (data.message ? ' - ' + data.message : '');
            alertBanner.style.background = 'rgba(255,90,95,0.1)';
            alertBanner.style.borderLeft = '4px solid var(--danger)';
            alertBanner.style.display = 'block';
            return;
        }
        
        // Update display with resolved city name
        document.getElementById('currentLocDisplay').innerText = data.weather.city;
        if(manual) manualLocInput.value = ''; // Clear input after search

        // Update weather stats
        const w = data.weather;
        weatherBox.innerHTML = `
            <div class="w-stat"><span>Temperature</span><strong>${w.temp.toFixed(1)} &deg;C</strong></div>
            <div class="w-stat"><span>Humidity</span><strong>${w.humidity}%</strong></div>
            <div class="w-stat"><span>Pressure</span><strong>${w.pressure} hPa</strong></div>
            <div class="w-stat"><span>Wind</span><strong>${w.wind_speed} m/s</strong></div>
            <div class="w-stat"><span>Visibility</span><strong>${w.visibility.toFixed(1)} km</strong></div>
            <div class="w-stat" style="min-width:150px;"><span>Status</span><strong>${w.description}</strong></div>
        `;
        
        // Update Prediction
        const p = data.prediction;
        document.getElementById('rLevel').innerText = p.risk_level;
        document.getElementById('rPercent').innerText = p.risk_percentage + '%';
        document.getElementById('rSuggestion').innerText = p.suggestion;
        
        // Handle Alerts
        if(p.alerts && p.alerts.length > 0) {
            alertBanner.innerHTML = '<strong><i class="fas fa-exclamation-triangle"></i> Proactive Alerts:</strong><ul style="margin:5px 0 0 20px; padding:0;">' + p.alerts.map(a => `<li>${a}</li>`).join('') + '</ul>';
            alertBanner.style.display = 'block';
        }

        // Update styling
        resultBox.className = `col-12 glass-card result-box risk-${p.risk_level}`;
        resultBox.style.display = 'block';
        
        // Refresh History
        loadHistory();
        
    } catch(e) {
        loader.style.display = 'none';
        alert('An error occurred while fetching the prediction.');
        console.error(e);
    }
}

function downloadReport() {
    window.location.href = '/api/download_report';
}

function resetLocation() {
    document.getElementById('manualLocation').value = '';
    checkResult(false);
}

// History and Charts
async function loadHistory() {
    const tbody = document.getElementById('historyTableBody');
    if (!tbody) return; // not on dashboard
    
    try {
        const res = await fetch('/api/history');
        const data = await res.json();
        
        if(data.error) return;
        
        tbody.innerHTML = '';
        if (data.length === 0) {
            tbody.innerHTML = '<tr><td colspan="3" style="text-align:center; padding:10px;">No history available</td></tr>';
            return;
        }
        
        data.forEach(item => {
            const riskColor = getRiskColor(item.risk_level);
            tbody.innerHTML += `
                <tr style="border-bottom: 1px solid #eee;">
                    <td style="padding:10px 5px; font-size:0.9rem;">${item.timestamp_str}</td>
                    <td style="padding:10px 5px; font-weight:bold; color:${riskColor}">${item.risk_level}</td>
                    <td style="padding:10px 5px;">${item.temp} &deg;C</td>
                </tr>
            `;
        });
        
        updateChart(data);
        
    } catch(e) {
        console.error("Failed to load history", e);
    }
}

function getRiskColor(level) {
    if(level === 'Low') return 'var(--success)';
    if(level === 'Medium') return 'var(--warning)';
    if(level === 'High') return 'var(--danger)';
    if(level === 'Critical') return '#D0021B';
    return '#333';
}

function updateChart(historyData) {
    const ctx = document.getElementById('riskChart');
    if(!ctx) return;
    
    // We want to show a trend line of Risk Percentage. Map over historyData (newest first, so reverse it)
    const reversed = [...historyData].reverse();
    const labels = reversed.map(d => d.timestamp_str.split(' ')[1]); // Just time
    const dataPoints = reversed.map(d => d.risk_percentage);
    
    if (riskChartInstance) {
        riskChartInstance.destroy();
    }
    
    riskChartInstance = new Chart(ctx, {
        type: 'line',
        data: {
            labels: labels,
            datasets: [{
                label: 'Risk Percentage (%)',
                data: dataPoints,
                borderColor: '#27AE60',
                backgroundColor: 'rgba(39, 174, 96, 0.2)',
                borderWidth: 2,
                fill: true,
                tension: 0.4
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            scales: {
                y: { min: 0, max: 100 }
            }
        }
    });
}

// Close modal when clicking outside
window.addEventListener('click', function(e) {
    const modal = document.getElementById('profileModal');
    const profileBtn = document.querySelector('.profile-btn');
    if (modal && modal.style.display === 'block') {
        if (!modal.contains(e.target) && !profileBtn.contains(e.target)) {
            modal.style.display = 'none';
        }
    }
});

// Load history on page load if on dashboard
document.addEventListener('DOMContentLoaded', () => {
    if(document.getElementById('historyTableBody')) {
        loadHistory();
    }
});
