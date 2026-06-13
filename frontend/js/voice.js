/**
 * @fileoverview Concord Voice Input Integration
 * Uses webkitSpeechRecognition to provide hands-free task input.
 */

class ConcordVoice {
    constructor(inputFieldId, micButtonId) {
        this.inputField = document.getElementById(inputFieldId);
        this.micButton = document.getElementById(micButtonId);
        
        this.isRecording = false;
        this.recognition = null;
        
        this.onResult = null; // Callback
        
        this.init();
    }

    init() {
        if (!this.micButton || !this.inputField) return;

        const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
        
        if (!SpeechRecognition) {
            console.warn("Speech Recognition API not supported in this browser.");
            this.micButton.style.display = 'none';
            return;
        }

        this.recognition = new SpeechRecognition();
        this.recognition.continuous = CONCORD_CONFIG.voice.continuous;
        this.recognition.interimResults = CONCORD_CONFIG.voice.interimResults;
        this.recognition.lang = CONCORD_CONFIG.voice.language;

        this.recognition.onstart = () => {
            this.isRecording = true;
            this.micButton.classList.add('recording');
            this.inputField.placeholder = "Listening...";
            const wave = document.getElementById('voice-wave-container');
            if (wave) wave.style.display = 'flex';
        };

        this.recognition.onresult = (event) => {
            let finalTranscript = '';
            let interimTranscript = '';

            for (let i = event.resultIndex; i < event.results.length; ++i) {
                if (event.results[i].isFinal) {
                    finalTranscript += event.results[i][0].transcript;
                } else {
                    interimTranscript += event.results[i][0].transcript;
                }
            }

            if (finalTranscript) {
                this.inputField.value += (this.inputField.value ? ' ' : '') + finalTranscript;
            }
            
            // We could show interim transcript in a floating div, but appending to input is intrusive.
        };

        this.recognition.onerror = (event) => {
            console.error("Speech recognition error", event.error);
            this.stopRecording();
            this.inputField.placeholder = "Error processing voice. Try again.";
            const wave = document.getElementById('voice-wave-container');
            if (wave) wave.style.display = 'none';
            setTimeout(() => {
                this.inputField.placeholder = "Type your command or use voice...";
            }, 3000);
        };

        this.recognition.onend = () => {
            this.isRecording = false;
            this.micButton.classList.remove('recording');
            this.inputField.placeholder = "Type your command or use voice...";
            const wave = document.getElementById('voice-wave-container');
            if (wave) wave.style.display = 'none';
            if (this.onResult && this.inputField.value.trim() !== '') {
                // Optionally auto-submit
                // this.onResult(this.inputField.value);
            }
        };

        this.micButton.addEventListener('click', () => {
            this.toggleRecording();
        });
    }

    toggleRecording() {
        if (!this.recognition) return;

        if (this.isRecording) {
            this.stopRecording();
        } else {
            this.startRecording();
        }
    }

    startRecording() {
        try {
            this.recognition.start();
        } catch(e) {
            console.error(e);
        }
    }

    stopRecording() {
        try {
            this.recognition.stop();
        } catch(e) {
            console.error(e);
        }
    }
}

window.ConcordVoice = ConcordVoice;
