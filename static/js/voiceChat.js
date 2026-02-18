/**
 * W-NEGA - Voice Chat Module
 * Handles audio recording, upload, and playback with visualization
 * 
 * Pipeline:
 * 1. Record audio from microphone
 * 2. Upload to backend
 * 3. Backend: STT (SenseVoice) -> AI (DeepSeek/Kimi) -> TTS (IndexTTS2)
 * 4. Receive and play AI response audio
 */

class VoiceChatManager {
    constructor() {
        this.sessionId = null;
        this.isRecording = false;
        this.mediaRecorder = null;
        this.audioChunks = [];
        this.audioContext = null;
        this.analyser = null;
        this.currentAudio = null;
        this.visualizer = null;
        
        // DOM elements
        this.recordBtn = null;
        this.statusText = null;
        
        // Bind methods
        this.toggleRecording = this.toggleRecording.bind(this);
        this.handleKeyDown = this.handleKeyDown.bind(this);
    }
    
    /**
     * Initialize voice chat manager
     */
    initialize(sessionId) {
        this.sessionId = sessionId;
        this.setupEventListeners();
        console.log('[VoiceChat] Initialized with session:', sessionId);
    }
    
    /**
     * Setup event listeners
     */
    setupEventListeners() {
        // Keyboard shortcut: Space to toggle recording
        document.addEventListener('keydown', this.handleKeyDown);
        
        // Click on screen to toggle recording (if not clicking on input)
        document.addEventListener('click', (e) => {
            if (e.target.tagName !== 'INPUT' && e.target.tagName !== 'BUTTON') {
                // Optional: Click to toggle
                // this.toggleRecording();
            }
        });
    }
    
    /**
     * Handle keyboard shortcuts
     */
    handleKeyDown(e) {
        // Space bar to toggle recording
        if (e.code === 'Space' && !e.repeat && e.target.tagName !== 'INPUT') {
            e.preventDefault();
            this.toggleRecording();
        }
    }
    
    /**
     * Toggle recording state
     */
    async toggleRecording() {
        if (this.isRecording) {
            await this.stopRecording();
        } else {
            await this.startRecording();
        }
    }
    
    /**
     * Start recording audio
     */
    async startRecording() {
        try {
            console.log('[VoiceChat] Starting recording...');
            
            // Get microphone access
            const stream = await navigator.mediaDevices.getUserMedia({ 
                audio: {
                    sampleRate: 16000,
                    channelCount: 1,
                    echoCancellation: true,
                    noiseSuppression: true,
                }
            });
            
            // Setup audio context for visualization
            this.setupAudioVisualization(stream);
            
            // Create media recorder
            this.mediaRecorder = new MediaRecorder(stream, {
                mimeType: 'audio/webm;codecs=opus'
            });
            
            this.audioChunks = [];
            
            this.mediaRecorder.ondataavailable = (e) => {
                if (e.data.size > 0) {
                    this.audioChunks.push(e.data);
                }
            };
            
            this.mediaRecorder.onstop = async () => {
                await this.processRecording();
            };
            
            // Start recording
            this.mediaRecorder.start(100); // Collect data every 100ms
            this.isRecording = true;
            
            // Update UI
            this.updateRecordingState(true);
            
            // Start visualization
            if (this.visualizer) {
                this.visualizer.startMicrophoneVisualization(this.analyser, this.dataArray);
            }
            
        } catch (err) {
            console.error('[VoiceChat] Failed to start recording:', err);
            alert('无法访问麦克风，请检查权限设置');
        }
    }
    
    /**
     * Stop recording
     */
    async stopRecording() {
        if (!this.mediaRecorder || this.mediaRecorder.state === 'inactive') {
            return;
        }
        
        console.log('[VoiceChat] Stopping recording...');
        
        // Stop media recorder
        this.mediaRecorder.stop();
        
        // Stop all tracks
        this.mediaRecorder.stream.getTracks().forEach(track => track.stop());
        
        this.isRecording = false;
        this.updateRecordingState(false);
    }
    
    /**
     * Process recorded audio
     */
    async processRecording() {
        try {
            // Create blob from chunks
            const audioBlob = new Blob(this.audioChunks, { type: 'audio/webm' });
            
            console.log('[VoiceChat] Processing audio:', audioBlob.size, 'bytes');
            
            // Convert to WAV format (optional, backend can handle webm)
            // For now, send as webm
            
            // Upload and get response
            await this.sendAudioToServer(audioBlob);
            
        } catch (err) {
            console.error('[VoiceChat] Failed to process recording:', err);
            this.showError('处理录音失败');
        }
    }
    
    /**
     * Send audio to server and handle response
     */
    async sendAudioToServer(audioBlob) {
        if (!this.sessionId) {
            console.error('[VoiceChat] No session ID');
            return;
        }
        
        // Show loading state
        this.showLoading(true);
        
        try {
            // Create form data
            const formData = new FormData();
            formData.append('audio', audioBlob, 'recording.webm');
            
            // Send to backend
            const response = await fetch(`/api/sessions/${this.sessionId}/voice-chat/`, {
                method: 'POST',
                headers: {
                    'X-CSRFToken': this.getCsrfToken(),
                },
                body: formData,
            });
            
            if (!response.ok) {
                const error = await response.json();
                throw new Error(error.error || 'Server error');
            }
            
            const result = await response.json();
            console.log('[VoiceChat] Server response:', result);
            
            // Handle successful response
            await this.handleServerResponse(result);
            
        } catch (err) {
            console.error('[VoiceChat] Upload failed:', err);
            this.showError('发送失败: ' + err.message);
        } finally {
            this.showLoading(false);
        }
    }
    
    /**
     * Handle server response
     */
    async handleServerResponse(result) {
        if (!result.success) {
            this.showError(result.error || '处理失败');
            return;
        }
        
        // Display user message (transcribed)
        if (result.user_message && window.ChatManager) {
            window.ChatManager.addMessage({
                role: 'user',
                content: result.user_message.text,
            });
        }
        
        // Display assistant message
        if (result.assistant_message) {
            const assistantMsg = {
                role: 'assistant',
                content: result.assistant_message.text,
                translation: result.assistant_message.translation,
                metadata: {
                    corrections: result.assistant_message.corrections || [],
                    slangs: result.assistant_message.slangs || [],
                },
                audio_url: result.assistant_message.audio_url,
            };
            
            if (window.ChatManager) {
                window.ChatManager.addMessage(assistantMsg);
            }
            
            // Play audio response
            if (result.assistant_message.audio_url) {
                await this.playAudioResponse(result.assistant_message.audio_url);
            }
        }
    }
    
    /**
     * Play audio response with visualization
     */
    async playAudioResponse(audioUrl) {
        try {
            // Ensure full URL
            const fullUrl = audioUrl.startsWith('http') ? audioUrl : window.location.origin + audioUrl;
            
            console.log('[VoiceChat] Playing audio:', fullUrl);
            
            // Create audio element
            this.currentAudio = new Audio(fullUrl);
            
            // Wait for audio to be ready
            await new Promise((resolve, reject) => {
                this.currentAudio.addEventListener('canplaythrough', resolve, { once: true });
                this.currentAudio.addEventListener('error', reject, { once: true });
                this.currentAudio.load();
            });
            
            // Setup visualization for playback
            if (this.visualizer) {
                this.visualizer.startPlaybackVisualization(this.currentAudio);
            }
            
            // Play audio
            await this.currentAudio.play();
            
            // Handle audio end
            this.currentAudio.addEventListener('ended', () => {
                console.log('[VoiceChat] Audio playback ended');
                if (this.visualizer) {
                    this.visualizer.stopVisualization();
                }
            }, { once: true });
            
        } catch (err) {
            console.error('[VoiceChat] Playback failed:', err);
        }
    }
    
    /**
     * Send text message (for text input mode)
     */
    async sendTextMessage(text) {
        if (!this.sessionId || !text.trim()) {
            return;
        }
        
        this.showLoading(true);
        
        try {
            const response = await fetch(`/api/sessions/${this.sessionId}/voice-chat/`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': this.getCsrfToken(),
                },
                body: JSON.stringify({ text: text.trim() }),
            });
            
            if (!response.ok) {
                const error = await response.json();
                throw new Error(error.error || 'Server error');
            }
            
            const result = await response.json();
            await this.handleServerResponse(result);
            
        } catch (err) {
            console.error('[VoiceChat] Text message failed:', err);
            this.showError('发送失败: ' + err.message);
        } finally {
            this.showLoading(false);
        }
    }
    
    /**
     * Setup audio visualization
     */
    setupAudioVisualization(stream) {
        this.audioContext = new (window.AudioContext || window.webkitAudioContext)();
        this.analyser = this.audioContext.createAnalyser();
        const source = this.audioContext.createMediaStreamSource(stream);
        source.connect(this.analyser);
        
        this.analyser.fftSize = 128;
        this.analyser.smoothingTimeConstant = 0.8;
        
        const bufferLength = this.analyser.frequencyBinCount;
        this.dataArray = new Uint8Array(bufferLength);
    }
    
    /**
     * Update UI for recording state
     */
    updateRecordingState(isRecording) {
        // Update visualizer state if available
        if (window.voiceVisualizer) {
            if (isRecording) {
                window.voiceVisualizer.isRecording = true;
            } else {
                window.voiceVisualizer.isRecording = false;
            }
        }
        
        // Dispatch custom event
        document.dispatchEvent(new CustomEvent('recordingStateChange', {
            detail: { isRecording }
        }));
    }
    
    /**
     * Show/hide loading state
     */
    showLoading(show) {
        document.dispatchEvent(new CustomEvent('loadingStateChange', {
            detail: { isLoading: show }
        }));
    }
    
    /**
     * Show error message
     */
    showError(message) {
        console.error('[VoiceChat] Error:', message);
        document.dispatchEvent(new CustomEvent('voiceChatError', {
            detail: { message }
        }));
    }
    
    /**
     * Get CSRF token from cookies
     */
    getCsrfToken() {
        const name = 'csrftoken';
        let cookieValue = null;
        if (document.cookie && document.cookie !== '') {
            const cookies = document.cookie.split(';');
            for (let i = 0; i < cookies.length; i++) {
                const cookie = cookies[i].trim();
                if (cookie.substring(0, name.length + 1) === (name + '=')) {
                    cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
                    break;
                }
            }
        }
        return cookieValue;
    }
    
    /**
     * Set visualizer instance
     */
    setVisualizer(visualizer) {
        this.visualizer = visualizer;
    }
    
    /**
     * Cleanup resources
     */
    dispose() {
        if (this.mediaRecorder && this.mediaRecorder.state !== 'inactive') {
            this.mediaRecorder.stop();
        }
        
        if (this.currentAudio) {
            this.currentAudio.pause();
            this.currentAudio = null;
        }
        
        if (this.audioContext) {
            this.audioContext.close();
        }
        
        document.removeEventListener('keydown', this.handleKeyDown);
    }
}

// Create singleton instance
const voiceChatManager = new VoiceChatManager();

// Export
window.VoiceChatManager = voiceChatManager;
