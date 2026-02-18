/**
 * W-NEGA - Audio Visualizer Module
 * Handles audio waveform visualization using Canvas API
 */

class AudioVisualizer {
    constructor(containerId) {
        this.container = document.getElementById(containerId);
        this.canvas = null;
        this.ctx = null;
        this.animationId = null;
        this.isLive = false;
        this.audioContext = null;
        this.analyser = null;
        this.dataArray = null;
        this.source = null;
    }

    /**
     * Initialize the visualizer
     */
    async initialize() {
        if (!this.container) {
            console.error('Visualizer container not found');
            return;
        }

        // Create canvas
        this.canvas = document.createElement('canvas');
        this.canvas.width = this.container.clientWidth;
        this.canvas.height = this.container.clientHeight;
        this.canvas.style.width = '100%';
        this.canvas.style.height = '100%';
        this.container.innerHTML = '';
        this.container.appendChild(this.canvas);

        this.ctx = this.canvas.getContext('2d');

        // Initialize empty visualization
        this.drawIdleWaveform();

        window.addEventListener('resize', () => this.handleResize());
    }

    /**
     * Handle window resize
     */
    handleResize() {
        if (this.canvas && this.container) {
            this.canvas.width = this.container.clientWidth;
            this.canvas.height = this.container.clientHeight;
            this.drawIdleWaveform();
        }
    }

    /**
     * Draw idle waveform (placeholder)
     */
    drawIdleWaveform() {
        const { width, height } = this.canvas;
        const centerY = height / 2;
        const barWidth = 4;
        const gap = 4;
        const numBars = Math.floor(width / (barWidth + gap));

        this.ctx.clearRect(0, 0, width, height);

        // Draw random height bars for demo
        for (let i = 0; i < numBars; i++) {
            const x = i * (barWidth + gap);
            const barHeight = Math.random() * height * 0.6 + 20;
            const y = centerY - barHeight / 2;

            // Create gradient
            const gradient = this.ctx.createLinearGradient(0, y, 0, y + barHeight);
            gradient.addColorStop(0, '#1565C0');
            gradient.addColorStop(1, '#0D47A1');

            this.ctx.fillStyle = gradient;
            this.ctx.fillRect(x, y, barWidth, barHeight);
        }

        // Add label
        this.ctx.fillStyle = '#757575';
        this.ctx.font = '14px Inter';
        this.ctx.textAlign = 'center';
        this.ctx.fillText('Audio Waveform', width / 2, height - 10);
    }

    /**
     * Visualize audio data
     */
    visualize(audioElement) {
        if (!this.audioContext) {
            this.audioContext = new (window.AudioContext || window.webkitAudioContext)();
            this.analyser = this.audioContext.createAnalyser();
            this.source = this.audioContext.createMediaElementSource(audioElement);
            this.source.connect(this.analyser);
            this.analyser.connect(this.audioContext.destination);

            this.analyser.fftSize = 256;
            const bufferLength = this.analyser.frequencyBinCount;
            this.dataArray = new Uint8Array(bufferLength);
        }

        this.startAnimation();
    }

    /**
     * Visualize from media stream (for recording)
     */
    visualizeStream(stream) {
        if (!this.audioContext) {
            this.audioContext = new (window.AudioContext || window.webkitAudioContext)();
            this.analyser = this.audioContext.createAnalyser();
            this.source = this.audioContext.createMediaStreamSource(stream);
            this.source.connect(this.analyser);

            this.analyser.fftSize = 256;
            const bufferLength = this.analyser.frequencyBinCount;
            this.dataArray = new Uint8Array(bufferLength);
        }

        this.startAnimation();
    }

    /**
     * Start live visualization for recording
     */
    startLiveVisualization() {
        this.isLive = true;
        this.drawLiveWaveform();
    }

    /**
     * Stop live visualization
     */
    stopLiveVisualization() {
        this.isLive = false;
        if (this.animationId) {
            cancelAnimationFrame(this.animationId);
        }
        this.drawIdleWaveform();
    }

    /**
     * Draw live waveform
     */
    drawLiveWaveform() {
        const { width, height } = this.canvas;
        const centerY = height / 2;
        const barWidth = 6;
        const gap = 4;
        const numBars = Math.floor(width / (barWidth + gap));

        const animate = () => {
            if (!this.isLive) return;

            this.ctx.clearRect(0, 0, width, height);

            for (let i = 0; i < numBars; i++) {
                const x = i * (barWidth + gap);
                // Simulate audio data with random values
                const intensity = Math.random();
                const barHeight = intensity * height * 0.8 + 10;
                const y = centerY - barHeight / 2;

                const hue = 210 + intensity * 20;
                this.ctx.fillStyle = `hsl(${hue}, 70%, 45%)`;
                this.ctx.fillRect(x, y, barWidth, barHeight);
            }

            this.animationId = requestAnimationFrame(animate);
        };

        this.animationId = requestAnimationFrame(animate);
    }

    /**
     * Start animation loop
     */
    startAnimation() {
        const { width, height } = this.canvas;

        const animate = () => {
            this.analyser.getByteFrequencyData(this.dataArray);
            this.ctx.clearRect(0, 0, width, height);

            const barWidth = (width / this.dataArray.length) * 2.5;
            let x = 0;

            for (let i = 0; i < this.dataArray.length; i++) {
                const barHeight = (this.dataArray[i] / 255) * height * 0.8;
                const y = (height - barHeight) / 2;

                const gradient = this.ctx.createLinearGradient(0, y, 0, y + barHeight);
                gradient.addColorStop(0, '#1565C0');
                gradient.addColorStop(1, '#FF6F00');

                this.ctx.fillStyle = gradient;
                this.ctx.fillRect(x, y, barWidth, barHeight);

                x += barWidth + 1;
            }

            if (this.isLive) {
                this.animationId = requestAnimationFrame(animate);
            }
        };

        animate();
    }

    /**
     * Stop animation
     */
    stopAnimation() {
        if (this.animationId) {
            cancelAnimationFrame(this.animationId);
        }
    }

    /**
     * Reset to initial state
     */
    reset() {
        this.stopAnimation();
        this.stopLiveVisualization();
        this.drawIdleWaveform();
    }

    /**
     * Clean up
     */
    dispose() {
        this.stopAnimation();
        this.stopLiveVisualization();

        if (this.source) {
            this.source.disconnect();
        }
        if (this.audioContext) {
            this.audioContext.close();
        }
    }
}

// Create singleton instance
let waveformVisualizer = null;

// Initialize when DOM is ready
document.addEventListener('DOMContentLoaded', () => {
    const container = document.getElementById('waveformContainer');
    if (container) {
        waveformVisualizer = new AudioVisualizer('waveformContainer');
        waveformVisualizer.initialize();
    }
});

// Export
window.WaveformVisualizer = waveformVisualizer;
