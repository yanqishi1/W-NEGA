/**
 * W-NEGA - Audio Recorder Module
 * Handles audio recording using Web Audio API
 */

class AudioRecorder {
    constructor() {
        this.mediaRecorder = null;
        this.audioChunks = [];
        this.isRecording = false;
        this.stream = null;
        this.onDataAvailable = null;
        this.onStop = null;
    }

    /**
     * Initialize the recorder
     */
    async initialize(config = {}) {
        const defaultConfig = {
            mimeType: 'audio/webm',
            sampleRate: 16000,
            ...config,
        };

        try {
            this.stream = await navigator.mediaDevices.getUserMedia({
                audio: {
                    echoCancellation: true,
                    noiseSuppression: true,
                    sampleRate: defaultConfig.sampleRate,
                },
            });

            const options = { mimeType: defaultConfig.mimeType };
            if (!MediaRecorder.isTypeSupported(defaultConfig.mimeType)) {
                options.mimeType = 'audio/webm';
            }

            this.mediaRecorder = new MediaRecorder(this.stream, options);

            this.mediaRecorder.ondataavailable = (event) => {
                if (event.data.size > 0) {
                    this.audioChunks.push(event.data);
                }
                if (this.onDataAvailable) {
                    this.onDataAvailable(event.data);
                }
            };

            this.mediaRecorder.onstop = () => {
                const audioBlob = new Blob(this.audioChunks, {
                    type: this.mediaRecorder.mimeType || 'audio/webm',
                });
                this.audioChunks = [];
                if (this.onStop) {
                    this.onStop(audioBlob);
                }
            };

            return true;
        } catch (error) {
            console.error('Failed to initialize audio recorder:', error);
            throw error;
        }
    }

    /**
     * Start recording
     */
    start() {
        if (this.isRecording) return;

        if (this.mediaRecorder && this.mediaRecorder.state === 'inactive') {
            this.mediaRecorder.start(1000); // Collect data every second
            this.isRecording = true;
            console.log('Recording started');
        }
    }

    /**
     * Stop recording
     */
    stop() {
        if (!this.isRecording) return;

        if (this.mediaRecorder && this.mediaRecorder.state === 'recording') {
            this.mediaRecorder.stop();
            this.isRecording = false;
            console.log('Recording stopped');
        }
    }

    /**
     * Get current recording state
     */
    getState() {
        return this.isRecording;
    }

    /**
     * Get recording duration in seconds
     */
    getDuration() {
        if (this.mediaRecorder && this.stream) {
            // Approximate duration based on audio chunks
            // In production, you'd track start time
            return Date.now() - this.startTime || 0;
        }
        return 0;
    }

    /**
     * Cancel recording without saving
     */
    cancel() {
        if (this.isRecording) {
            this.mediaRecorder.stop();
            this.isRecording = false;
            this.audioChunks = [];
        }
    }

    /**
     * Clean up resources
     */
    dispose() {
        if (this.stream) {
            this.stream.getTracks().forEach(track => track.stop());
        }
        this.mediaRecorder = null;
        this.stream = null;
    }
}

// Create singleton instance
const audioRecorder = new AudioRecorder();

// Export
window.AudioRecorderModule = audioRecorder;
