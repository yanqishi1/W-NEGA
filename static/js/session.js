/**
 * W-NEGA - Session Module
 * Handles session management (create, end, summary)
 */

class SessionManager {
    constructor() {
        this.currentSession = null;
        this.sessionHistory = this.loadHistory();
    }

    /**
     * Create a new session
     */
    async create() {
        try {
            const response = await fetch('/api/sessions/', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
            });

            if (response.ok) {
                const data = await response.json();
                this.currentSession = data.session;

                // Store in localStorage
                localStorage.setItem('currentSessionId', data.session.session_id);

                // Clear chat
                if (window.ChatManager) {
                    window.ChatManager.clear();
                }

                return data.session;
            } else {
                // Mock session for development
                this.createMockSession();
                return this.createMockSession();
            }
        } catch (error) {
            console.error('Error creating session:', error);
            return this.createMockSession();
        }
    }

    /**
     * Create mock session for development
     */
    createMockSession() {
        const mockSession = {
            session_id: `mock-${Date.now()}`,
            status: 'active',
            created_at: new Date().toISOString(),
            greeting: {
                text: "Hello~, I'm W-NEGA~~~",
                translation: "你好，我是 W-NEGA~~~",
            },
        };

        this.currentSession = mockSession;
        localStorage.setItem('currentSessionId', mockSession.session_id);

        // Clear chat and add greeting
        if (window.ChatManager) {
            window.ChatManager.clear();
        }

        return mockSession;
    }

    /**
     * Get current session
     */
    getCurrent() {
        if (!this.currentSession) {
            const sessionId = localStorage.getItem('currentSessionId');
            if (sessionId) {
                this.currentSession = { session_id: sessionId };
            }
        }
        return this.currentSession;
    }

    /**
     * End current session
     */
    async end() {
        const session = this.getCurrent();
        if (!session) return;

        try {
            const response = await fetch(`/api/sessions/${session.session_id}/`, {
                method: 'DELETE',
            });

            if (response.ok) {
                const data = await response.json();
                this.sessionHistory.unshift(data);
                this.saveHistory();

                // Clear current session
                this.clearCurrent();

                return data;
            }
        } catch (error) {
            console.error('Error ending session:', error);
            this.endMockSession();
            return this.endMockSession();
        }
    }

    /**
     * End mock session
     */
    endMockSession() {
        const session = this.getCurrent();
        if (session) {
            // Add to history
            this.sessionHistory.unshift({
                session_id: session.session_id,
                ended_at: new Date().toISOString(),
                messages_count: window.ChatManager?.getMessageCount() || 0,
                summary: {
                    main_topics: ['Greetings', 'West Coast expressions'],
                    new_phrases: [
                        { phrase: "What's up?", meaning: "How are you?" },
                        { phrase: "No worries", meaning: "No problem" },
                    ],
                    grammar_errors: [],
                    suggestions: "Keep practicing!",
                },
            });

            this.saveHistory();
            this.clearCurrent();
        }

        return this.getCurrent();
    }

    /**
     * Get session history
     */
    async getHistory() {
        try {
            const response = await fetch('/api/sessions/');

            if (response.ok) {
                const sessions = await response.json();
                this.sessionHistory = sessions;
                return sessions;
            }
        } catch (error) {
            console.error('Error fetching history:', error);
            return this.loadHistory();
        }
    }

    /**
     * Load history from localStorage
     */
    loadHistory() {
        const stored = localStorage.getItem('sessionHistory');
        if (stored) {
            return JSON.parse(stored);
        }

        // Mock history for demo
        return [
            {
                session_id: 'demo-1',
                started_at: new Date(Date.now() - 86400000).toISOString(),
                ended_at: new Date(Date.now() - 82800000).toISOString(),
                messages_count: 8,
                summary: {
                    main_topics: ['Greetings'],
                    new_phrases: [{ phrase: "What's up?", meaning: "How are you?" }],
                    grammar_errors: [],
                    suggestions: "Great start!",
                },
            },
            {
                session_id: 'demo-2',
                started_at: new Date(Date.now() - 172800000).toISOString(),
                ended_at: new Date(Date.now() - 169200000).toISOString(),
                messages_count: 15,
                summary: {
                    main_topics: ['West Coast slang'],
                    new_phrases: [
                        { phrase: "Stoked", meaning: "Excited" },
                        { phrase: "Hella", meaning: "Very/Many" },
                    ],
                    grammar_errors: [
                        { error: "I go to beach", correction: "I went to the beach" },
                    ],
                    suggestions: "Practice past tense more!",
                },
            },
        ];
    }

    /**
     * Save history to localStorage
     */
    saveHistory() {
        localStorage.setItem('sessionHistory', JSON.stringify(this.sessionHistory));
    }

    /**
     * Clear current session
     */
    clearCurrent() {
        this.currentSession = null;
        localStorage.removeItem('currentSessionId');

        if (window.ChatManager) {
            window.ChatManager.clear();
        }
    }

    /**
     * Get session summary
     */
    async getSummary(sessionId) {
        try {
            const response = await fetch(`/api/sessions/${sessionId}/summary/`);

            if (response.ok) {
                return await response.json();
            }
        } catch (error) {
            console.error('Error fetching summary:', error);
            return null;
        }
    }

    /**
     * Format duration
     */
    formatDuration(start, end) {
        const startTime = new Date(start);
        const endTime = new Date(end);
        const durationMs = endTime - startTime;
        const minutes = Math.floor(durationMs / 60000);
        const seconds = Math.floor((durationMs % 60000) / 1000);

        if (seconds > 0) {
            return `${minutes} min ${seconds} sec`;
        }
        return `${minutes} min`;
    }

    /**
     * Format time
     */
    formatTime(dateString) {
        const date = new Date(dateString);
        const now = new Date();
        const diff = now - date;
        const days = Math.floor(diff / (1000 * 60 * 60 * 24));

        if (days === 0) {
            return `Today ${date.toLocaleTimeString('en-US', { hour: '2-digit', minute: '2-digit' })}`;
        } else if (days === 1) {
            return `Yesterday ${date.toLocaleTimeString('en-US', { hour: '2-digit', minute: '2-digit' })}`;
        } else {
            return date.toLocaleDateString('en-US', { month: 'short', day: 'numeric' });
        }
    }

    /**
     * Get session duration in minutes
     */
    getDurationInMinutes(session) {
        if (!session.started_at || !session.ended_at) {
            return 0;
        }
        const start = new Date(session.started_at);
        const end = new Date(session.ended_at);
        return Math.round((end - start) / 60000);
    }

    /**
     * Format session for history display
     */
    formatForHistory(session) {
        const duration = this.getDurationInMinutes(session);
        const timeStr = this.formatTime(session.started_at);

        let description = 'Practice session';
        if (session.summary && session.summary.main_topics) {
            description = session.summary.main_topics.slice(0, 2).join(', ');
        }

        let messagesCount = session.messages_count || 0;
        let grammarCount = 0;

        if (session.summary) {
            if (session.summary.new_phrases) {
                messagesCount = session.summary.new_phrases.length;
            }
            if (session.summary.grammar_errors) {
                grammarCount = session.summary.grammar_errors.length;
            }
        }

        return {
            id: session.session_id,
            time: timeStr,
            duration: duration,
            description: description,
            messagesCount: messagesCount,
            grammarCount: grammarCount,
        };
    }
}

// Create singleton instance
const sessionManager = new SessionManager();

// Export
window.SessionManager = sessionManager;
