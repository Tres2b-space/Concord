/**
 * @fileoverview Concord Application Entry Point
 * Initializes the Swarm, Terminal, Voice module, and binds them to the UI.
 */

document.addEventListener('DOMContentLoaded', () => {
    try {
        console.log(`Initializing ${CONCORD_CONFIG.system.name} v${CONCORD_CONFIG.system.version}...`);

        // 1. Initialize Terminal
        const terminal = new window.ConcordTerminal('terminal-container');
        
        // 2. Initialize Swarm State Machine
        const swarm = new window.ConcordSwarm();
        swarm.setTerminal(terminal);
        
        // 3. Initialize Voice Recognition
        const voice = new window.ConcordVoice('chat-input', 'mic-btn');
        
        // 4. Initialize UI Controller
        const ui = new window.ConcordUI(swarm, terminal, voice);
        
        // UI controller handles session loading and welcome messages on init.
    } catch (err) {
        const errorBanner = document.getElementById('js-debug-error-banner') || document.createElement('div');
        errorBanner.id = 'js-debug-error-banner';
        errorBanner.style.position = 'fixed';
        errorBanner.style.top = '0';
        errorBanner.style.left = '0';
        errorBanner.style.width = '100%';
        errorBanner.style.background = '#ff4c4c';
        errorBanner.style.color = '#fff';
        errorBanner.style.padding = '16px';
        errorBanner.style.zIndex = '99999';
        errorBanner.style.fontFamily = 'monospace';
        errorBanner.style.fontSize = '14px';
        errorBanner.style.lineHeight = '1.5';
        errorBanner.style.whiteSpace = 'pre-wrap';
        errorBanner.innerHTML = '<strong>App Init Error:</strong> ' + err.message + '<br>Stack: ' + err.stack;
        document.body.appendChild(errorBanner);
        console.error(err);
    }
});
