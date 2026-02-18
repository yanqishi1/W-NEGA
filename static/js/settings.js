/**
 * W-NEGA - Settings Page Script
 * Handles user settings and preferences
 */

document.addEventListener('DOMContentLoaded', () => {
    // Initialize settings handlers
    initializeSettings();

    // Load user profile
    loadUserProfile();
});

/**
 * Initialize settings handlers
 */
function initializeSettings() {
    // Profile section
    const profileCard = document.querySelector('.settings-card');
    if (profileCard) {
        profileCard.addEventListener('click', handleSettingsCardClick);
    }

    // Logout button
    const logoutBtn = document.querySelector('.logout-btn');
    if (logoutBtn) {
        logoutBtn.addEventListener('click', handleLogout);
    }
}

/**
 * Load user profile data
 */
async function loadUserProfile() {
    try {
        const response = await fetch('/api/user/summary/');

        if (response.ok) {
            const data = await response.json();
            updateProfileDisplay(data);
        } else {
            // Use mock data
            updateProfileDisplay(getMockProfile());
        }
    } catch (error) {
        console.error('Error loading profile:', error);
        updateProfileDisplay(getMockProfile());
    }
}

/**
 * Update profile display
 */
function updateProfileDisplay(profile) {
    const userNameElement = document.querySelector('.settings-card .settings-label[style*="font-weight"]');
    const userEmailElement = document.querySelector('.settings-card .settings-label[style*="color: var(--color-text-secondary)"]');

    if (userNameElement && profile.username) {
        userNameElement.textContent = profile.username;
    }

    if (userEmailElement && profile.email) {
        userEmailElement.textContent = profile.email;
    }

    // Update voice setting if available
    const voiceValueElement = document.querySelector('.settings-value');
    if (voiceValueElement && profile.preferred_voice) {
        voiceValueElement.textContent = formatVoiceName(profile.preferred_voice);
    }
}

/**
 * Format voice name for display
 */
function formatVoiceName(voice) {
    const voiceNames = {
        'west_coast_male': 'West Coast Male',
        'west_coast_female': 'West Coast Female',
        'california_surfer': 'California Surfer',
        'la_rapper': 'LA Rapper',
    };
    return voiceNames[voice] || voice;
}

/**
 * Get mock profile for development
 */
function getMockProfile() {
    return {
        username: 'Username',
        email: 'user@example.com',
        preferred_voice: 'west_coast_male',
        speech_speed: 'normal',
        speaking_level: 'B1',
        total_conversations: 3,
        total_practice_time: 55,
    };
}

/**
 * Handle settings card click (for navigation)
 */
function handleSettingsCardClick(event) {
    // Find if clicked element is an arrow or has click action
    const target = event.target;

    if (target.classList.contains('settings-arrow')) {
        const parent = target.closest('.settings-row');
        const label = parent.querySelector('.settings-label')?.textContent;

        // Handle different settings
        if (label === 'Export Data') {
            handleExportData();
        } else if (label === 'Clear History') {
            handleClearHistory();
        } else if (label === 'Terms & Privacy') {
            window.open('/terms/', '_blank');
        }
    }
}

/**
 * Handle data export
 */
function handleExportData() {
    // In production, this would trigger API to export user data
    alert('Export feature coming soon!');

    // Mock export
    const data = {
        conversations: [],
        profile: getMockProfile(),
        exportedAt: new Date().toISOString(),
    };

    const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `wnega-export-${Date.now()}.json`;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
}

/**
 * Handle history clear
 */
async function handleClearHistory() {
    if (!confirm('Are you sure you want to clear all conversation history? This cannot be undone.')) {
        return;
    }

    try {
        // In production, call API to clear history
        // await fetch('/api/user/history/', { method: 'DELETE' });

        // Mock clear
        localStorage.clear();

        alert('History cleared successfully!');
    } catch (error) {
        console.error('Error clearing history:', error);
        alert('Failed to clear history. Please try again.');
    }
}

/**
 * Handle logout
 */
function handleLogout() {
    if (!confirm('Are you sure you want to logout?')) {
        return;
    }

    // Clear session data
    localStorage.clear();

    // In production, call logout API
    // await fetch('/api/auth/logout/', { method: 'POST' });

    // Redirect to welcome page
    window.location.href = '/';
}

/**
 * Voice setting change handler (for future implementation)
 */
function handleVoiceChange(voiceId) {
    const voices = ['west_coast_male', 'west_coast_female', 'california_surfer', 'la_rapper'];

    if (!voices.includes(voiceId)) {
        console.error('Invalid voice selection');
        return;
    }

    // Update preference
    localStorage.setItem('preferredVoice', voiceId);

    // In production, send to API
    // await fetch('/api/user/voice/', {
    //     method: 'POST',
    //     body: JSON.stringify({ preferred_voice: voiceId }),
    // });
}

/**
 * Speech speed change handler (for future implementation)
 */
function handleSpeedChange(speed) {
    const speeds = ['slow', 'normal', 'fast'];

    if (!speeds.includes(speed)) {
        console.error('Invalid speed selection');
        return;
    }

    // Update preference
    localStorage.setItem('speechSpeed', speed);

    // In production, send to API
    // await fetch('/api/user/speed/', {
    //     method: 'POST',
    //     body: JSON.stringify({ speech_speed: speed }),
    // });
}
