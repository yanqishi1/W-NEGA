/**
 * W-NEGA - Main Application JavaScript
 */

// Global configuration
const CONFIG = {
    API_BASE: '/api',
    MAX_AUDIO_DURATION: 60, // seconds
    RECording_FORMAT: 'audio/webm',
};

// Current session state
let currentSessionId = null;
let isRecording = false;
let mediaRecorder = null;
let audioChunks = [];

// DOM Elements
const elements = {};

// Initialize on DOM ready
document.addEventListener('DOMContentLoaded', () => {
    initializeElements();
    initializeEventListeners();
    checkActiveSession();
});

/**
 * Initialize DOM element references
 */
function initializeElements() {
    // Record buttons
    elements.recordBtn = document.getElementById('recordBtn');
    elements.recordBtnMobile = document.getElementById('recordBtnMobile');

    // Chat elements
    elements.chatArea = document.getElementById('chatArea');
    elements.chatContent = document.getElementById('chatContent');

    // Modal elements
    elements.summaryModal = document.getElementById('summaryModal');
    elements.modalOverlay = document.getElementById('modalOverlay');
    elements.closeModal = document.getElementById('closeModal');
    elements.summaryContent = document.getElementById('summaryContent');

    // End chat buttons
    elements.endChatBtn = document.getElementById('endChatBtn');
    elements.endChatBtnMobile = document.getElementById('endChatBtnMobile');

    // Waveform container
    elements.waveformContainer = document.getElementById('waveformContainer');
}

/**
 * Initialize event listeners
 */
function initializeEventListeners() {
    // Record buttons
    if (elements.recordBtn) {
        elements.recordBtn.addEventListener('click', toggleRecording);
    }
    if (elements.recordBtnMobile) {
        elements.recordBtnMobile.addEventListener('click', toggleRecording);
    }

    // End chat buttons
    if (elements.endChatBtn) {
        elements.endChatBtn.addEventListener('click', endSession);
    }
    if (elements.endChatBtnMobile) {
        elements.endChatBtnMobile.addEventListener('click', endSession);
    }

    // Modal
    if (elements.closeModal) {
        elements.closeModal.addEventListener('click', hideModal);
    }
    if (elements.modalOverlay) {
        elements.modalOverlay.addEventListener('click', hideModal);
    }

    // Keyboard shortcuts
    document.addEventListener('keydown', (e) => {
        if (e.code === 'Space' && e.target.tagName !== 'INPUT' && e.target.tagName !== 'TEXTAREA') {
            e.preventDefault();
            toggleRecording();
        }
    });
}

/**
 * Check for active session or create new one
 */
async function checkActiveSession() {
    const storedSessionId = localStorage.getItem('currentSessionId');

    if (storedSessionId) {
        currentSessionId = storedSessionId;
        await loadSessionMessages(storedSessionId);
    } else {
        await createNewSession();
    }
}

/**
 * Create a new session
 */
async function createNewSession() {
    try {
        const response = await fetch(`${CONFIG.API_BASE}/sessions/`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
        });

        if (response.ok) {
            const data = await response.json();
            currentSessionId = data.session.session_id;
            localStorage.setItem('currentSessionId', currentSessionId);

            // Play greeting if available
            if (data.greeting && data.greeting.audio_url) {
                playGreeting(data.greeting);
            }
        }
    } catch (error) {
        console.error('Error creating session:', error);
        // Fallback for development without backend
        currentSessionId = 'mock-session-' + Date.now();
        localStorage.setItem('currentSessionId', currentSessionId);
        addMockGreeting();
    }
}

/**
 * Add mock greeting for development
 */
function addMockGreeting() {
    addMessage({
        role: 'assistant',
        content: "Hello~, I'm W-NEGA~~~",
        translation: "你好，我是 W-NEGA~~~",
    });
}

/**
 * Play greeting audio
 */
function playGreeting(greeting) {
    // In production, this would play the audio file
    console.log('Playing greeting:', greeting);

    // Also display as message
    addMessage({
        role: 'assistant',
        content: greeting.text,
        translation: "你好，我是 W-NEGA~~~",
    });
}

/**
 * Load session messages
 */
async function loadSessionMessages(sessionId) {
    try {
        const response = await fetch(`${CONFIG.API_BASE}/sessions/${sessionId}/messages/`);

        if (response.ok) {
            const data = await response.json();
            data.forEach(msg => addMessage(msg));
        }
    } catch (error) {
        console.error('Error loading messages:', error);
    }
}

/**
 * Toggle recording state
 */
function toggleRecording() {
    if (isRecording) {
        stopRecording();
    } else {
        startRecording();
    }
}

/**
 * Start audio recording
 */
async function startRecording() {
    try {
        const stream = await navigator.mediaDevices.getUserMedia({ audio: true });

        mediaRecorder = new MediaRecorder(stream, {
            mimeType: CONFIG.RECording_FORMAT,
        });

        audioChunks = [];

        mediaRecorder.ondataavailable = (event) => {
            if (event.data.size > 0) {
                audioChunks.push(event.data);
            }
        };

        mediaRecorder.onstop = async () => {
            const audioBlob = new Blob(audioChunks, { type: CONFIG.RECording_FORMAT });
            await sendAudio(audioBlob);
        };

        mediaRecorder.start();
        isRecording = true;
        updateRecordingUI(true);

    } catch (error) {
        console.error('Error accessing microphone:', error);
        alert('Could not access microphone. Please check permissions.');
    }
}

/**
 * Stop audio recording
 */
function stopRecording() {
    if (mediaRecorder && isRecording) {
        mediaRecorder.stop();
        isRecording = false;
        updateRecordingUI(false);
    }
}

/**
 * Update recording UI state
 */
function updateRecordingUI(recording) {
    const btns = [elements.recordBtn, elements.recordBtnMobile];

    btns.forEach(btn => {
        if (!btn) return;

        // Remove existing pulse
        const existingPulse = btn.querySelector('.recording-pulse');
        if (existingPulse) {
            existingPulse.remove();
        }

        if (recording) {
            const pulse = document.createElement('div');
            pulse.className = 'recording-pulse';
            btn.appendChild(pulse);
        }
    });

    // Update waveform
    if (window.WaveformVisualizer) {
        if (recording) {
            window.WaveformVisualizer.startLiveVisualization();
        } else {
            window.WaveformVisualizer.stopLiveVisualization();
        }
    }
}

/**
 * Send audio to API
 */
async function sendAudio(audioBlob) {
    const formData = new FormData();
    formData.append('audio', audioBlob, 'recording.webm');

    try {
        const response = await fetch(`${CONFIG.API_BASE}/sessions/${currentSessionId}/audio/`, {
            method: 'POST',
            body: formData,
        });

        if (response.ok) {
            const data = await response.json();

            // Add user message
            addMessage(data.user_message);

            // Add AI response
            addMessage(data.assistant_message);

            // Scroll to bottom
            scrollToBottom();
        }
    } catch (error) {
        console.error('Error sending audio:', error);

        // Mock response for development
        addMessage({
            role: 'user',
            content: 'Hello, how are you today?',
        });
        addMessage({
            role: 'assistant',
            content: "Hey! I'm doing great, thanks for asking! How about you?",
            translation: '嘿！我很好，谢谢你的关心！你呢？',
        });
        scrollToBottom();
    }
}

/**
 * Add message to chat
 */
function addMessage(message) {
    if (!elements.chatArea) return;

    const messageDiv = document.createElement('div');
    messageDiv.className = `message ${message.role} fade-in`;

    const bubble = document.createElement('div');
    bubble.className = 'message-bubble';

    const content = document.createElement('div');
    content.className = 'message-content';
    content.textContent = message.content;
    bubble.appendChild(content);

    // Add translation for AI messages
    if (message.role === 'assistant' && message.translation) {
        const translation = document.createElement('div');
        translation.className = 'message-translation';
        translation.textContent = message.translation;
        bubble.appendChild(translation);
    }

    // Add grammar tips if available
    if (message.metadata && message.metadata.corrections && message.metadata.corrections.length > 0) {
        const grammarTip = document.createElement('div');
        grammarTip.className = 'grammar-tip';
        grammarTip.innerHTML = `
            <strong>Grammar Tip:</strong> ${message.metadata.corrections[0].explanation}
        `;
        bubble.appendChild(grammarTip);
    }

    messageDiv.appendChild(bubble);
    elements.chatArea.appendChild(messageDiv);
}

/**
 * Scroll chat to bottom
 */
function scrollToBottom() {
    if (elements.chatContent) {
        elements.chatContent.scrollTop = elements.chatContent.scrollHeight;
    }
}

/**
 * End current session
 */
async function endSession() {
    if (!currentSessionId) return;

    try {
        const response = await fetch(`${CONFIG.API_BASE}/sessions/${currentSessionId}/`, {
            method: 'DELETE',
        });

        if (response.ok) {
            const data = await response.json();
            showSummary(data);
        }
    } catch (error) {
        console.error('Error ending session:', error);
        showMockSummary();
    }
}

/**
 * Show summary modal
 */
function showSummary(summaryData) {
    if (!elements.summaryModal || !elements.summaryContent) return;

    elements.summaryModal.classList.remove('hidden');

    if (summaryData && summaryData.summary) {
        elements.summaryContent.innerHTML = formatSummary(summaryData.summary);
    } else {
        elements.summaryContent.innerHTML = `
            <p><strong>Session Duration:</strong> ${calculateSessionDuration()}</p>
            <p><strong>Messages Exchanged:</strong> ${countMessages()}</p>
            <p class="text-center" style="margin-top: 20px;">Detailed summary generation requires AI integration.</p>
        `;
    }
}

/**
 * Show mock summary for development
 */
function showMockSummary() {
    if (!elements.summaryModal || !elements.summaryContent) return;

    elements.summaryModal.classList.remove('hidden');

    elements.summaryContent.innerHTML = `
        <div style="display: flex; flex-direction: column; gap: 16px;">
            <div>
                <h4 style="color: var(--color-primary);">Main Topics</h4>
                <ul style="margin-left: 20px;">
                    <li>Greetings and introductions</li>
                    <li>West Coast expressions</li>
                </ul>
            </div>
            <div>
                <h4 style="color: var(--color-primary);">New Phrases</h4>
                <ul style="margin-left: 20px;">
                    <li>"What's up?" - How are you?</li>
                    <li>"No worries" - No problem</li>
                </ul>
            </div>
            <div>
                <h4 style="color: var(--color-primary);">Grammar Corrections</h4>
                <ul style="margin-left: 20px;">
                    <li>None - Great job!</li>
                </ul>
            </div>
            <div>
                <h4 style="color: var(--color-primary);">Suggestions</h4>
                <p>Keep practicing casual greetings with friends!</p>
            </div>
        </div>
    `;
}

/**
 * Format summary data for display
 */
function formatSummary(summary) {
    let html = '';

    if (summary.main_topics && summary.main_topics.length > 0) {
        html += `<h4 style="color: var(--color-primary);">Main Topics</h4>`;
        html += `<ul style="margin-left: 20px;">`;
        summary.main_topics.forEach(topic => {
            html += `<li>${topic}</li>`;
        });
        html += `</ul>`;
    }

    if (summary.new_phrases && summary.new_phrases.length > 0) {
        html += `<h4 style="color: var(--color-primary); margin-top: 16px;">New Phrases</h4>`;
        html += `<ul style="margin-left: 20px;">`;
        summary.new_phrases.forEach(phrase => {
            html += `<li><strong>${phrase.phrase}</strong> - ${phrase.meaning}</li>`;
        });
        html += `</ul>`;
    }

    if (summary.grammar_errors && summary.grammar_errors.length > 0) {
        html += `<h4 style="color: var(--color-primary); margin-top: 16px;">Grammar Corrections</h4>`;
        html += `<ul style="margin-left: 20px;">`;
        summary.grammar_errors.forEach(error => {
            html += `<li><em>${error.error}</em> → <strong>${error.correction}</strong></li>`;
        });
        html += `</ul>`;
    }

    if (summary.suggestions) {
        html += `<h4 style="color: var(--color-primary); margin-top: 16px;">Suggestions</h4>`;
        html += `<p>${summary.suggestions}</p>`;
    }

    return html || '<p>No summary data available.</p>';
}

/**
 * Calculate session duration
 */
function calculateSessionDuration() {
    const messages = elements.chatArea.querySelectorAll('.message');
    if (messages.length > 1) {
        // Mock duration for now
        return `${Math.ceil(messages.length * 2)} minutes`;
    }
    return '0 minutes';
}

/**
 * Count messages
 */
function countMessages() {
    const messages = elements.chatArea.querySelectorAll('.message');
    return messages.length;
}

/**
 * Hide modal
 */
function hideModal() {
    if (elements.summaryModal) {
        elements.summaryModal.classList.add('hidden');
    }
}

/**
 * Clear current session
 */
function clearSession() {
    currentSessionId = null;
    localStorage.removeItem('currentSessionId');
}

// Export for other modules
window.WNEGA = {
    createNewSession,
    endSession,
    addMessage,
    currentSessionId: () => currentSessionId,
};
