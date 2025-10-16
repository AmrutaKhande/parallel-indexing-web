// Global JavaScript for Parallel Indexing System

// Socket.io connection
const socket = io();

socket.on('connected', (data) => {
    console.log('Connected to server:', data.message);
});

socket.on('disconnect', () => {
    console.log('Disconnected from server');
});

// Utility functions
function formatTime(seconds) {
    if (seconds < 0.001) {
        return (seconds * 1000).toFixed(2) + 'ms';
    } else if (seconds < 1) {
        return (seconds * 1000).toFixed(0) + 'ms';
    } else {
        return seconds.toFixed(4) + 's';
    }
}

function formatNumber(num) {
    if (num >= 1000000) {
        return (num / 1000000).toFixed(1) + 'M';
    } else if (num >= 1000) {
        return (num / 1000).toFixed(1) + 'K';
    } else {
        return num.toString();
    }
}

// Error handling
window.addEventListener('error', function(e) {
    console.error('Global error:', e.error);
});

// Initialize tooltips
document.addEventListener('DOMContentLoaded', function() {
    const tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
    const tooltipList = tooltipTriggerList.map(function(tooltipTriggerEl) {
        return new bootstrap.Tooltip(tooltipTriggerEl);
    });
});

// Auto-refresh functionality
let autoRefreshInterval = null;

function startAutoRefresh(callback, interval = 5000) {
    if (autoRefreshInterval) {
        clearInterval(autoRefreshInterval);
    }
    autoRefreshInterval = setInterval(callback, interval);
}

function stopAutoRefresh() {
    if (autoRefreshInterval) {
        clearInterval(autoRefreshInterval);
        autoRefreshInterval = null;
    }
}

// Export functionality
function exportData(data, filename, type = 'application/json') {
    const blob = new Blob([JSON.stringify(data, null, 2)], { type: type });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
}

// Notification system
function showNotification(message, type = 'info') {
    const notification = document.createElement('div');
    notification.className = `alert alert-${type} alert-dismissible fade show position-fixed`;
    notification.style.cssText = `
        top: 20px;
        right: 20px;
        z-index: 9999;
        min-width: 300px;
    `;
    notification.innerHTML = `
        ${message}
        <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
    `;
    
    document.body.appendChild(notification);
    
    // Auto-remove after 5 seconds
    setTimeout(() => {
        if (notification.parentNode) {
            notification.parentNode.removeChild(notification);
        }
    }, 5000);
}

// Performance monitoring
class PerformanceMonitor {
    constructor() {
        this.metrics = new Map();
    }
    
    startTimer(name) {
        this.metrics.set(name, {
            startTime: performance.now(),
            endTime: null,
            duration: null
        });
    }
    
    endTimer(name) {
        const metric = this.metrics.get(name);
        if (metric) {
            metric.endTime = performance.now();
            metric.duration = metric.endTime - metric.startTime;
            return metric.duration;
        }
        return null;
    }
    
    getDuration(name) {
        const metric = this.metrics.get(name);
        return metric ? metric.duration : null;
    }
    
    logAllMetrics() {
        console.log('Performance Metrics:');
        this.metrics.forEach((metric, name) => {
            if (metric.duration) {
                console.log(`  ${name}: ${metric.duration.toFixed(2)}ms`);
            }
        });
    }
}

// Global performance monitor
window.performanceMonitor = new PerformanceMonitor();

// Keyboard shortcuts
document.addEventListener('keydown', function(e) {
    // Ctrl + S to save current state
    if (e.ctrlKey && e.key === 's') {
        e.preventDefault();
        const indexes = document.querySelector('[data-current-indexes]');
        if (indexes) {
            const data = JSON.parse(indexes.dataset.currentIndexes);
            exportData(data, 'indexes_backup.json');
            showNotification('Indexes data exported successfully!', 'success');
        }
    }
    
    // F1 for help
    if (e.key === 'F1') {
        e.preventDefault();
        showNotification(`
            <strong>Keyboard Shortcuts:</strong><br>
            Ctrl+S: Export indexes data<br>
            F1: Show this help
        `, 'info');
    }
});

// Theme switcher (optional)
function toggleTheme() {
    const body = document.body;
    const currentTheme = body.getAttribute('data-bs-theme') || 'light';
    const newTheme = currentTheme === 'light' ? 'dark' : 'light';
    
    body.setAttribute('data-bs-theme', newTheme);
    localStorage.setItem('theme', newTheme);
    showNotification(`Switched to ${newTheme} theme`, 'info');
}

// Load saved theme
document.addEventListener('DOMContentLoaded', function() {
    const savedTheme = localStorage.getItem('theme') || 'light';
    document.body.setAttribute('data-bs-theme', savedTheme);
});

console.log('Parallel Indexing System JavaScript loaded successfully!');