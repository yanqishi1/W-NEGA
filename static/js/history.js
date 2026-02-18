/**
 * W-NEGA - History Page Script
 * Loads and displays conversation history
 */

document.addEventListener('DOMContentLoaded', async () => {
    const sessionList = document.getElementById('sessionList');
    if (!sessionList) return;

    try {
        // Fetch sessions from API
        const response = await fetch('/api/sessions/');
        let sessions = [];

        if (response.ok) {
            sessions = await response.json();
        } else {
            // Use mock data for development
            sessions = getMockSessions();
        }

        // Render session cards
        renderSessionCards(sessions);
    } catch (error) {
        console.error('Error loading history:', error);
        sessionList.innerHTML = `
            <div style="text-align: center; color: var(--color-text-secondary); padding: 40px;">
                <p>Unable to load session history.</p>
                <button onclick="location.reload()" style="margin-top: 16px;" class="action-btn primary">Retry</button>
            </div>
        `;
    }
});

/**
 * Get mock sessions for development
 */
function getMockSessions() {
    return [
        {
            session_id: 'mock-1',
            started_at: new Date(Date.now() - 3600000).toISOString(),
            ended_at: new Date(Date.now() - 3000000).toISOString(),
            messages_count: 8,
            greeting_played: true,
            summary: {
                main_topics: ['Greetings', 'Introductions'],
                new_phrases: [
                    { phrase: "What's up?", meaning: "How are you?" },
                ],
                grammar_errors: [],
                suggestions: "Good progress!",
            },
        },
        {
            session_id: 'mock-2',
            started_at: new Date(Date.now() - 172800000).toISOString(),
            ended_at: new Date(Date.now() - 156000000).toISOString(),
            messages_count: 15,
            greeting_played: true,
            summary: {
                main_topics: ['West Coast slang', 'Idioms'],
                new_phrases: [
                    { phrase: "Stoked", meaning: "Excited/Stoked" },
                    { phrase: "Hella", meaning: "Very/Many" },
                ],
                grammar_errors: [
                    { error: "I go to beach", correction: "I went to the beach" },
                ],
                suggestions: "Practice past tense!",
            },
        },
        {
            session_id: 'mock-3',
            started_at: new Date(Date.now() - 432000000).toISOString(),
            ended_at: new Date(Date.now() - 415200000).toISOString(),
            messages_count: 22,
            greeting_played: true,
            summary: {
                main_topics: ['Past tense', 'Prepositions'],
                new_phrases: [
                    { phrase: "Chill out", meaning: "Relax" },
                ],
                grammar_errors: [
                    { error: "I have been to California", correction: "I have been to California" },
                ],
                suggestions: "Keep working on prepositions!",
            },
        },
    ];
}

/**
 * Render session cards
 */
function renderSessionCards(sessions) {
    const sessionList = document.getElementById('sessionList');
    if (!sessionList) return;

    sessionList.innerHTML = '';

    sessions.forEach(session => {
        const card = createSessionCard(session);
        sessionList.appendChild(card);
    });
}

/**
 * Create session card element
 */
function createSessionCard(session) {
    const card = document.createElement('div');
    card.className = 'session-card fade-in';

    const { formattedTime, formattedDuration, description, messagesCount, grammarCount } = formatSessionData(session);

    card.innerHTML = `
        <div class="session-header">
            <span class="session-time">${formattedTime}</span>
            <span class="session-duration">${formattedDuration}</span>
        </div>
        <p class="session-description">${description}</p>
        <p class="session-meta">${messagesCount} messages | ${grammarCount} grammar corrections</p>
    `;

    // Add click handler to view session details
    card.addEventListener('click', () => {
        // Navigate to chat with session ID
        // For now, just create a new chat
        window.location.href = '/chat/';
    });

    return card;
}

/**
 * Format session data for display
 */
function formatSessionData(session) {
    const startTime = new Date(session.started_at);
    const endTime = session.ended_at ? new Date(session.ended_at) : new Date();
    const durationMs = endTime - startTime;
    const minutes = Math.round(durationMs / 60000);

    // Format time string
    const now = new Date();
    const diffDays = Math.floor((now - startTime) / (1000 * 60 * 60 * 24));

    let formattedTime;
    if (diffDays === 0) {
        formattedTime = `Today - ${startTime.toLocaleTimeString('en-US', { hour: '2-digit', minute: '2-digit' })}`;
    } else if (diffDays === 1) {
        formattedTime = `Yesterday - ${startTime.toLocaleTimeString('en-US', { hour: '2-digit', minute: '2-digit' })}`;
    } else {
        formattedTime = startTime.toLocaleDateString('en-US', { month: 'short', day: 'numeric' });
    }

    const formattedDuration = `${minutes} min`;

    let description = 'Practice session';
    let messagesCount = session.messages_count || 0;
    let grammarCount = 0;

    // Extract from summary if available
    if (session.summary) {
        if (session.summary.main_topics && session.summary.main_topics.length > 0) {
            description = session.summary.main_topics.join(', ');
        }
        if (session.summary.new_phrases && session.summary.new_phrases.length > 0) {
            messagesCount = session.summary.new_phrases.length;
        }
        if (session.summary.grammar_errors) {
            grammarCount = session.summary.grammar_errors.length;
        }
    }

    return {
        formattedTime,
        formattedDuration,
        description,
        messagesCount,
        grammarCount,
    };
}
