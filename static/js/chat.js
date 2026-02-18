/**
 * W-NEGA - Chat Module
 * Handles chat interface and message display
 */

class ChatManager {
    constructor() {
        this.messages = [];
        this.chatArea = null;
        this.autoScroll = true;
    }

    /**
     * Initialize chat manager
     */
    initialize() {
        this.chatArea = document.getElementById('chatArea');
    }

    /**
     * Add a message to the chat
     */
    addMessage(message) {
        if (!this.chatArea) {
            this.chatArea = document.getElementById('chatArea');
        }

        const messageDiv = this.createMessageElement(message);
        this.chatArea.appendChild(messageDiv);
        this.messages.push(message);

        this.scrollToBottom();

        // Store in session storage
        this.saveToSessionStorage(message);
    }

    /**
     * Create message DOM element
     */
    createMessageElement(message) {
        const wrapper = document.createElement('div');
        wrapper.className = `message ${message.role} fade-in`;

        const bubble = document.createElement('div');
        bubble.className = 'message-bubble';

        // Content
        const content = document.createElement('div');
        content.className = 'message-content';
        content.textContent = message.content;
        bubble.appendChild(content);

        // Translation for AI messages
        if (message.role === 'assistant' && message.translation) {
            const translation = document.createElement('div');
            translation.className = 'message-translation';
            translation.textContent = message.translation;
            bubble.appendChild(translation);
        }

        // Metadata (corrections, slangs)
        if (message.metadata) {
            this.addMetadataToBubble(bubble, message.metadata);
        }

        // Audio play button (if audio available)
        if (message.audio_url || message.audio_file_path) {
            const audioBtn = this.createAudioButton(message.audio_url || message.audio_file_path);
            bubble.appendChild(audioBtn);
        }

        wrapper.appendChild(bubble);
        return wrapper;
    }

    /**
     * Add metadata (corrections, slangs) to bubble
     */
    addMetadataToBubble(bubble, metadata) {
        // Grammar corrections
        if (metadata.corrections && metadata.corrections.length > 0) {
            const correctionsDiv = document.createElement('div');
            correctionsDiv.className = 'grammar-tip';
            correctionsDiv.innerHTML = `<strong>Tip:</strong> ${metadata.corrections[0].explanation}`;
            bubble.appendChild(correctionsDiv);
        }

        // Slang explanations
        if (metadata.slangs && metadata.slangs.length > 0) {
            const slangsDiv = document.createElement('div');
            slangsDiv.className = 'slang-tip';
            slangsDiv.innerHTML = `
                <strong>"${metadata.slangs[0].phrase}"</strong> — ${metadata.slangs[0].meaning}
            `;
            bubble.appendChild(slangsDiv);
        }
    }

    /**
     * Create audio play button
     */
    createAudioButton(audioUrl) {
        const btn = document.createElement('button');
        btn.className = 'audio-play-btn';
        btn.innerHTML = '🔊';
        btn.style.cssText = 'background: rgba(0,0,0,0.1); border-radius: 50%; width: 24px; height: 24px; margin-top: 4px; cursor: pointer;';

        btn.addEventListener('click', () => {
            this.playAudio(audioUrl);
        });

        return btn;
    }

    /**
     * Play audio
     */
    playAudio(audioUrl) {
        const audio = new Audio(audioUrl);
        audio.play();

        // Update waveform if available
        if (window.WaveformVisualizer) {
            const visualizer = window.WaveformVisualizer;
            if (visualizer) {
                audio.addEventListener('loadedmetadata', () => {
                    visualizer.visualize(audio);
                });
            }
        }
    }

    /**
     * Scroll chat to bottom
     */
    scrollToBottom() {
        const chatContent = document.getElementById('chatContent');
        if (chatContent && this.autoScroll) {
            chatContent.scrollTop = chatContent.scrollHeight;
        }
    }

    /**
     * Save message to session storage
     */
    saveToSessionStorage(message) {
        const storageKey = `messages_${window.WNEGA?.currentSessionId() || 'default'}`;
        const stored = JSON.parse(localStorage.getItem(storageKey) || '[]');
        stored.push(message);
        localStorage.setItem(storageKey, JSON.stringify(stored));
    }

    /**
     * Load messages from session storage
     */
    loadFromSessionStorage() {
        const storageKey = `messages_${window.WNEGA?.currentSessionId() || 'default'}`;
        const stored = localStorage.getItem(storageKey);
        if (stored) {
            return JSON.parse(stored);
        }
        return [];
    }

    /**
     * Clear chat
     */
    clear() {
        if (this.chatArea) {
            this.chatArea.innerHTML = '';
        }
        this.messages = [];

        const storageKey = `messages_${window.WNEGA?.currentSessionId() || 'default'}`;
        localStorage.removeItem(storageKey);
    }

    /**
     * Get message count
     */
    getMessageCount() {
        return this.messages.length;
    }

    /**
     * Get messages by role
     */
    getMessagesByRole(role) {
        return this.messages.filter(msg => msg.role === role);
    }
}

// Create singleton instance
const chatManager = new ChatManager();

// Initialize when DOM is ready
document.addEventListener('DOMContentLoaded', () => {
    chatManager.initialize();

    // Load saved messages if any
    const savedMessages = chatManager.loadFromSessionStorage();
    if (savedMessages.length > 0) {
        savedMessages.forEach(msg => chatManager.addMessage(msg));
    }
});

// Export
window.ChatManager = chatManager;
