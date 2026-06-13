/**
 * @fileoverview Concord Simulated Terminal Output
 * Renders a mock terminal window within the UI for displaying logs,
 * agent communications, and mock execution outputs.
 */

class ConcordTerminal {
    constructor(containerId) {
        this.container = document.getElementById(containerId);
        if (!this.container) return;
        
        this.logHistory = [];
        this.isTyping = false;
        
        this.initDOM();
    }

    initDOM() {
        this.container.innerHTML = `
            <div class="terminal-header">
                <div class="terminal-controls">
                    <span class="ctrl-btn close"></span>
                    <span class="ctrl-btn minimize"></span>
                    <span class="ctrl-btn expand"></span>
                </div>
                <div class="terminal-title">concord-agent-swarm ~ /usr/bin/zsh</div>
            </div>
            <div class="terminal-body" id="terminal-body-${this.container.id}">
                <div class="terminal-line"><span class="term-prompt">concord@sys:~$</span> <span class="term-text">Initializing Concord Swarm Engine v2.5.0...</span></div>
            </div>
        `;
        this.body = document.getElementById(`terminal-body-${this.container.id}`);
    }

    /**
     * Add a log entry with typing effect
     */
    async log(message, type = 'info', source = 'system') {
        const timestamp = new Date().toISOString().split('T')[1].slice(0, 12);
        
        let colorClass = 'term-info';
        if (type === 'error') colorClass = 'term-error';
        if (type === 'success') colorClass = 'term-success';
        if (type === 'warning') colorClass = 'term-warning';
        
        let prefix = `[${timestamp}] [${source.toUpperCase()}]`;
        
        const line = document.createElement('div');
        line.className = 'terminal-line';
        
        const prefixSpan = document.createElement('span');
        prefixSpan.className = 'term-prefix';
        prefixSpan.textContent = prefix + ' ';
        
        const textSpan = document.createElement('span');
        textSpan.className = `term-text ${colorClass}`;
        
        line.appendChild(prefixSpan);
        line.appendChild(textSpan);
        
        this.body.appendChild(line);
        
        // Ensure not exceeding max lines
        if (this.body.children.length > CONCORD_CONFIG.display.terminal.maxLines) {
            this.body.removeChild(this.body.firstChild);
        }
        
        this.scrollToBottom();
        
        // Typing effect for the log
        await this.typeText(textSpan, message);
    }

    /**
     * Instantly add multiple lines
     */
    appendBulk(lines, type = 'info', source = 'system') {
        lines.forEach(msg => {
            const timestamp = new Date().toISOString().split('T')[1].slice(0, 12);
            let colorClass = `term-${type}`;
            const line = document.createElement('div');
            line.className = 'terminal-line';
            line.innerHTML = `<span class="term-prefix">[${timestamp}] [${source.toUpperCase()}] </span><span class="term-text ${colorClass}">${this.escape(msg)}</span>`;
            this.body.appendChild(line);
        });
        this.scrollToBottom();
    }

    typeText(element, text) {
        return new Promise(resolve => {
            let i = 0;
            const speed = 5; // ms per char for terminal
            
            const type = () => {
                if (i < text.length) {
                    element.textContent += text.charAt(i);
                    i++;
                    this.scrollToBottom();
                    setTimeout(type, speed + (Math.random() * 5));
                } else {
                    resolve();
                }
            };
            type();
        });
    }

    scrollToBottom() {
        if (CONCORD_CONFIG.display.terminal.autoScroll) {
            this.body.scrollTop = this.body.scrollHeight;
        }
    }

    clear() {
        this.body.innerHTML = '';
        this.log('Terminal cleared.', 'success');
    }

    escape(str) {
        return str.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
    }
}

window.ConcordTerminal = ConcordTerminal;
