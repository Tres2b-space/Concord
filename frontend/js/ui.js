/**
 * @fileoverview Concord UI Controller
 * Binds the Swarm state machine to the DOM. Handles animations, toggles,
 * modes, and message rendering.
 */

class ConcordUI {
    constructor(swarm, terminal, voice) {
        this.swarm = swarm;
        this.terminal = terminal;
        this.voice = voice;
        
        // DOM Elements
        this.els = {
            modeButtons: document.querySelectorAll('.mode-btn'),
            agentToggles: document.querySelectorAll('.agent-toggle-item'),
            inputField: document.getElementById('chat-input'),
            sendBtn: document.getElementById('send-btn'),
            chatContainer: document.getElementById('chat-history'),
            memberCount: document.getElementById('member-count')
        };
        
        this.codeStreamed = false;
        this.sessions = [];
        this.activeSessionId = null;
        this.init();
    }

    init() {
        this.initSessions();
        this.bindEvents();
        
        // Setup swarm callbacks
        this.swarm.onStateChange = (agents, state) => this.updateUIState(agents, state);
        this.swarm.onMessage = (msg) => this.renderMessage(msg, 'assistant');
        
        // Initial UI sync
        this.updateUIState(this.swarm.agents, this.swarm.state);
        this.updateActiveModeBtn(this.swarm.activeMode);
        
        // Initialize Swarm Bandwidth Graph
        this.initSpeedGraph();
    }

    bindEvents() {
        // Mode Buttons
        this.els.modeButtons.forEach(btn => {
            btn.addEventListener('click', (e) => {
                const modeId = btn.getAttribute('data-mode-id');
                this.swarm.setMode(modeId);
                this.updateActiveModeBtn(modeId);
                
                // Sync to active session
                const activeSession = this.sessions.find(s => s.id === this.activeSessionId);
                if (activeSession) {
                    activeSession.mode = modeId;
                    activeSession.activeAgents = Object.keys(this.swarm.agents).filter(k => this.swarm.agents[k].enabled);
                    this.saveSessions();
                    this.renderSessionList();
                }
            });
        });

        // Agent Toggles
        this.els.agentToggles.forEach(toggle => {
            toggle.addEventListener('click', (e) => {
                const agentId = toggle.getAttribute('data-agent-id');
                const isCurrentlyOn = toggle.classList.contains('active');
                this.swarm.toggleAgent(agentId, !isCurrentlyOn);
                
                // Sync to active session
                const activeSession = this.sessions.find(s => s.id === this.activeSessionId);
                if (activeSession) {
                    activeSession.activeAgents = Object.keys(this.swarm.agents).filter(k => this.swarm.agents[k].enabled);
                    this.saveSessions();
                    this.renderSessionList();
                }
            });
        });

        // Chat Input
        if(this.els.sendBtn) {
            this.els.sendBtn.addEventListener('click', () => this.handleSend());
        }
        
        if(this.els.inputField) {
            this.els.inputField.addEventListener('keypress', (e) => {
                if (e.key === 'Enter' && !e.shiftKey) {
                    e.preventDefault();
                    this.handleSend();
                }
            });
        }

        // Collapsible Sidebar Toggles
        const collapseBtn = document.getElementById('collapse-sidebar-btn');
        const expandBtn = document.getElementById('expand-sidebar-btn');
        const appWrapper = document.querySelector('.app-wrapper');
        
        if (collapseBtn && appWrapper) {
            collapseBtn.addEventListener('click', () => {
                appWrapper.classList.add('sidebar-collapsed');
            });
        }
        
        if (expandBtn && appWrapper) {
            expandBtn.addEventListener('click', () => {
                appWrapper.classList.remove('sidebar-collapsed');
            });
        }

        // Code Terminal Header Toggle
        const codeTerminalHeader = document.getElementById('code-terminal-header-btn');
        const codeTerminalPanel = document.getElementById('code-terminal-panel');
        if (codeTerminalHeader && codeTerminalPanel) {
            codeTerminalHeader.addEventListener('click', () => {
                codeTerminalPanel.classList.toggle('collapsed');
            });
        }

        // NIM Model Selection Dropdowns
        const modelSelects = document.querySelectorAll('.model-select-dropdown');
        modelSelects.forEach(select => {
            select.addEventListener('change', (e) => {
                const agentKey = select.getAttribute('data-agent-key');
                const selectedModel = select.value;
                
                // Update agent model name in swarm
                if (this.swarm.agents[agentKey]) {
                    this.swarm.agents[agentKey].model = selectedModel;
                    // Trigger UI update to refresh model badges on toggle items
                    this.updateUIState(this.swarm.agents, this.swarm.state);
                    
                    if (this.terminal) {
                        this.terminal.log(`Agent ${this.swarm.agents[agentKey].name} model set to NIM: ${selectedModel}`, 'info', 'orchestrator');
                    }
                }
            });
            // Initial load sync
            const agentKey = select.getAttribute('data-agent-key');
            if (this.swarm.agents[agentKey]) {
                this.swarm.agents[agentKey].model = select.value;
            }
        });

        // Toggle HTML Preview Panel Button
        const togglePreviewBtn = document.getElementById('toggle-preview-btn');
        const closePreviewBtn = document.getElementById('close-preview-btn');
        const previewPanel = document.getElementById('html-preview-panel');
        if (togglePreviewBtn && previewPanel) {
            togglePreviewBtn.addEventListener('click', () => {
                previewPanel.classList.toggle('collapsed');
            });
        }
        if (closePreviewBtn && previewPanel) {
            closePreviewBtn.addEventListener('click', () => {
                previewPanel.classList.add('collapsed');
            });
        }

        // Toggle Memory Sync Panel Button
        const toggleMemoryBtn = document.getElementById('toggle-memory-btn');
        const closeMemoryBtn = document.getElementById('close-memory-btn');
        const memoryPanel = document.getElementById('memory-panel');
        if (toggleMemoryBtn && memoryPanel) {
            toggleMemoryBtn.addEventListener('click', () => {
                const wasCollapsed = memoryPanel.classList.contains('collapsed');
                memoryPanel.classList.toggle('collapsed');
                if (wasCollapsed) {
                    this.fetchMemory();
                }
            });
        }
        if (closeMemoryBtn && memoryPanel) {
            closeMemoryBtn.addEventListener('click', () => {
                memoryPanel.classList.add('collapsed');
            });
        }

        // HTML Preview Tabs switching
        const tabLive = document.getElementById('tab-live-preview');
        const tabSource = document.getElementById('tab-source-code');
        const containerLive = document.getElementById('preview-iframe-container');
        const containerSource = document.getElementById('preview-source-container');
        if (tabLive && tabSource && containerLive && containerSource) {
            tabLive.addEventListener('click', () => {
                tabLive.classList.add('active');
                tabSource.classList.remove('active');
                containerLive.classList.add('active');
                containerSource.classList.remove('active');
            });
            tabSource.addEventListener('click', () => {
                tabSource.classList.add('active');
                tabLive.classList.remove('active');
                containerSource.classList.add('active');
                containerLive.classList.remove('active');
            });
        }

        // Memory Tabs switching
        const tabUserMem = document.getElementById('tab-user-memory');
        const tabAgentMem = document.getElementById('tab-agent-memory');
        const containerUserMem = document.getElementById('user-memory-container');
        const containerAgentMem = document.getElementById('agent-memory-container');
        if (tabUserMem && tabAgentMem && containerUserMem && containerAgentMem) {
            tabUserMem.addEventListener('click', () => {
                tabUserMem.classList.add('active');
                tabAgentMem.classList.remove('active');
                containerUserMem.classList.add('active');
                containerAgentMem.classList.remove('active');
            });
            tabAgentMem.addEventListener('click', () => {
                tabAgentMem.classList.add('active');
                tabUserMem.classList.remove('active');
                containerAgentMem.classList.add('active');
                containerUserMem.classList.remove('active');
            });
        }

        // Save Memory Button
        const saveMemoryBtn = document.getElementById('save-memory-btn');
        if (saveMemoryBtn) {
            saveMemoryBtn.addEventListener('click', () => this.saveMemory());
        }

        // New Chat Buttons
        const newChatSidebarBtn = document.getElementById('new-chat-sidebar-btn');
        const startNewChatBtn = document.getElementById('start-new-chat-btn');
        if (newChatSidebarBtn) {
            newChatSidebarBtn.addEventListener('click', () => this.createNewSession());
        }
        if (startNewChatBtn) {
            startNewChatBtn.addEventListener('click', () => this.createNewSession());
        }
    }

    handleSend() {
        const text = this.els.inputField.value.trim();
        if (!text) return;
        
        if (this.swarm.state === CONCORD_CONFIG.states.SWARM_WORKING) return;
        
        // Append user message to active session
        const activeSession = this.sessions.find(s => s.id === this.activeSessionId);
        if (activeSession) {
            // Auto-rename session name if it is default name
            if (activeSession.name.startsWith('con-com #') && activeSession.messages.length <= 1) {
                const words = text.split(' ');
                activeSession.name = words.slice(0, 3).join(' ') + (words.length > 3 ? '...' : '');
            }
            activeSession.messages.push({
                sender: 'user',
                text: text,
                timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
            });
            this.saveSessions();
            this.renderSessionList();
        }
        
        // Render user message
        this.renderMessage(text, 'user');
        this.els.inputField.value = '';
        
        // Trigger swarm
        this.swarm.processTask(text);
    }

    updateActiveModeBtn(modeId) {
        this.els.modeButtons.forEach(btn => {
            if (btn.getAttribute('data-mode-id') === modeId) {
                btn.classList.add('active');
            } else {
                btn.classList.remove('active');
            }
        });
    }

    updateUIState(agents, swarmState) {
        let activeCount = 0;
        
        // Update Agent Toggles and Latency Panels
        for (const [key, agent] of Object.entries(agents)) {
            // Toggle
            const toggle = document.querySelector(`.agent-toggle-item[data-agent-id="${key}"]`);
            if (toggle) {
                if (agent.enabled) {
                    toggle.classList.add('active');
                    activeCount++;
                } else {
                    toggle.classList.remove('active');
                }

                // Update or create model badge label
                let modelBadge = toggle.querySelector('.agent-model-badge');
                if (!modelBadge) {
                    modelBadge = document.createElement('span');
                    modelBadge.className = 'agent-model-badge';
                    toggle.appendChild(modelBadge);
                }
                const modelStr = String(agent.model || '');
                const parts = modelStr.split('/');
                const shortName = parts[parts.length - 1].replace('-instruct', '').replace('-it', '');
                modelBadge.textContent = shortName;
            }
            
            // Latency Panel Update
            const latVal = document.querySelector(`#lat-${key} .lat-val`);
            if (latVal) {
                if (!agent.enabled) {
                    latVal.textContent = 'Off';
                    latVal.style.color = 'rgba(255,255,255,0.4)';
                } else if (agent.state === 'thinking') {
                    latVal.textContent = '...';
                    latVal.style.color = '#2ecc71';
                } else if (agent.state === 'completed') {
                    // Fake latency for the UI
                    const lat = ((agent.processingTimeRange[0] + agent.processingTimeRange[1]) / 2 / 1000).toFixed(1);
                    latVal.textContent = lat + 's';
                    latVal.style.color = '#fff';
                } else {
                    latVal.textContent = 'Idle';
                    latVal.style.color = '#fff';
                }
            }
        }
        
        // Update member count
        if (this.els.memberCount) {
            this.els.memberCount.textContent = `${activeCount} members`;
        }
        
        const activeSpaceMembers = document.querySelector('.space-item.active .space-members');
        if (activeSpaceMembers) {
            activeSpaceMembers.textContent = `${activeCount} members`;
        }

        // Update orbiting agents
        const enabledAgents = Object.entries(agents).filter(([_, agent]) => agent.enabled);
        const N = enabledAgents.length;
        const glowRing = document.querySelector('.glow-ring');
        if (glowRing) {
            // Remove old orbiter elements
            const oldOrbiters = glowRing.querySelectorAll('.orbiting-agent');
            oldOrbiters.forEach(el => el.remove());
            // Remove static dots if they exist
            const oldDots = glowRing.querySelectorAll('.glow-dot');
            oldDots.forEach(el => el.remove());
            
            enabledAgents.forEach(([key, agent], index) => {
                const angle = (360 / N) * index;
                const orbiter = document.createElement('div');
                orbiter.className = 'orbiting-agent';
                orbiter.style.setProperty('--angle-start', `${angle}deg`);
                orbiter.style.setProperty('--agent-color', agent.color || '#2ecc71');
                orbiter.textContent = agent.name.charAt(0).toUpperCase();
                glowRing.appendChild(orbiter);
            });
        }

        // Update collaboration text
        const collabText = document.querySelector('.collab-text');
        if (collabText) {
            collabText.textContent = `${activeCount} agents turned on`;
        }

        // Update avatar stack in the chat header
        const avatarStack = document.querySelector('.avatar-stack');
        if (avatarStack) {
            avatarStack.innerHTML = '';
            
            // Add user initials (first letter: T)
            const userAvatar = document.createElement('div');
            userAvatar.className = 'avatar-text';
            userAvatar.style.background = 'rgba(255, 255, 255, 0.1)';
            userAvatar.textContent = 'T';
            avatarStack.appendChild(userAvatar);

            enabledAgents.forEach(([key, agent]) => {
                const avatar = document.createElement('div');
                avatar.className = 'avatar-text';
                avatar.style.background = agent.color || '#2ecc71';
                avatar.textContent = agent.name.charAt(0).toUpperCase();
                avatarStack.appendChild(avatar);
            });
        }

        // Check Coding Agent state and stream code
        if (swarmState === CONCORD_CONFIG.states.SWARM_WORKING) {
            const codingAgent = agents.coding;
            if (codingAgent && codingAgent.enabled && codingAgent.state === 'thinking') {
                if (!this.codeStreamed) {
                    this.codeStreamed = true;
                    // Slide UP code terminal panel
                    const panel = document.getElementById('code-terminal-panel');
                    if (panel) {
                        panel.classList.remove('collapsed');
                    }
                    // Stream code
                    this.streamCodeIntoTerminal();
                }
            }
        } else if (swarmState === CONCORD_CONFIG.states.SWARM_IDLE) {
            this.codeStreamed = false;
        }
    }

    streamCodeIntoTerminal() {
        const pre = document.getElementById('code-terminal-pre');
        if (!pre) return;
        
        const MOCK_SANDBOX_CODE = `/**
 * Concord Swarm Code Sandbox
 * Environment: Node.js v18.0
 * Security Policy: Sandbox execution restricted
 */

class SwarmSandbox {
    constructor() {
        this.agents = ['planner', 'research', 'coding', 'explainer'];
        this.status = 'active';
    }

    async runTests() {
        console.log("-> Starting Sandbox execution graph...");
        for(const agent of this.agents) {
            console.log(\`-> Initializing sandbox node for \${agent}... OK\`);
            await new Promise(r => setTimeout(r, 100));
        }
        console.log("-> All sandbox unit tests passed successfully.");
        return true;
    }
}

const sandbox = new SwarmSandbox();
sandbox.runTests();`;

        pre.textContent = '';
        let i = 0;
        const speed = 10; // ms per character
        
        const typeChar = () => {
            if (i < MOCK_SANDBOX_CODE.length) {
                pre.textContent += MOCK_SANDBOX_CODE.charAt(i);
                i++;
                const body = document.querySelector('.code-terminal-body');
                if (body) {
                    body.scrollTop = body.scrollHeight;
                }
                setTimeout(typeChar, speed);
            }
        };
        
        typeChar();
    }

    async renderMessage(rawText, sender) {
        // Save assistant message to active session
        if (sender === 'assistant') {
            const activeSession = this.sessions.find(s => s.id === this.activeSessionId);
            if (activeSession) {
                activeSession.messages.push({
                    sender: 'assistant',
                    text: rawText,
                    timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
                });
                this.saveSessions();
            }
        }

        const msgDiv = document.createElement('div');
        msgDiv.className = `message ${sender}-message`;
        
        const avatar = document.createElement('div');
        avatar.className = 'msg-avatar avatar-text';
        avatar.innerHTML = sender === 'user' ? 'TU' : 'AI';
        
        const contentDiv = document.createElement('div');
        contentDiv.className = 'message-content markdown-body';
        
        msgDiv.appendChild(avatar);
        msgDiv.appendChild(contentDiv);
        
        this.els.chatContainer.appendChild(msgDiv);
        
        if (sender === 'user') {
            contentDiv.textContent = rawText;
            this.scrollToBottom();
        } else {
            // Assistant message: parse markdown and type it out
            const htmlContent = window.ConcordMarkdown.parse(rawText);
            
            if (CONCORD_CONFIG.display.typingAnimation.enabled) {
                await this.typeHTML(contentDiv, htmlContent);
            } else {
                contentDiv.innerHTML = htmlContent;
            }
            
            // Check for HTML blocks to render in Live Preview
            const htmlBlock = this.extractHtmlBlock(rawText);
            if (htmlBlock) {
                const iframe = document.getElementById('preview-iframe');
                const srcTextarea = document.getElementById('preview-source');
                if (iframe) iframe.srcdoc = htmlBlock;
                if (srcTextarea) srcTextarea.value = htmlBlock;
                
                // Auto-expand preview panel
                const previewPanel = document.getElementById('html-preview-panel');
                if (previewPanel && previewPanel.classList.contains('collapsed')) {
                    previewPanel.classList.remove('collapsed');
                }
            }
            
            this.scrollToBottom();
        }
    }

    /**
     * Highly complex HTML typing animator.
     * Parses the HTML string into a DOM structure, then reconstructs it
     * node by node with a delay, simulating a seamless typing effect
     * that respects HTML tags and syntax highlighted code blocks.
     */
    async typeHTML(container, htmlString) {
        const tempDiv = document.createElement('div');
        tempDiv.innerHTML = htmlString;
        
        // Recursive function to clone node structure without text, then type text
        const processNode = async (sourceNode, targetParent) => {
            if (sourceNode.nodeType === Node.TEXT_NODE) {
                const text = sourceNode.textContent;
                const textNode = document.createTextNode('');
                targetParent.appendChild(textNode);
                
                // Type characters or words
                const chunks = CONCORD_CONFIG.display.typingAnimation.type === 'word' 
                             ? text.split(/(?<=\s)/) 
                             : text.split('');
                             
                for (let i = 0; i < chunks.length; i++) {
                    textNode.textContent += chunks[i];
                    this.scrollToBottom();
                    await new Promise(r => setTimeout(r, CONCORD_CONFIG.display.typingAnimation.baseDelayMs + (Math.random() * CONCORD_CONFIG.display.typingAnimation.varianceMs)));
                }
            } else if (sourceNode.nodeType === Node.ELEMENT_NODE) {
                const el = document.createElement(sourceNode.tagName);
                // Copy attributes
                for (let i = 0; i < sourceNode.attributes.length; i++) {
                    const attr = sourceNode.attributes[i];
                    // Skip inline event handlers for security, though we trust our own markdown parser
                    if(!attr.name.startsWith('on')) {
                        el.setAttribute(attr.name, attr.value);
                    }
                }
                
                // If it's a code block header (has copy button), just dump it instantly to avoid weirdness
                if (el.classList.contains('code-block-header')) {
                    el.innerHTML = sourceNode.innerHTML;
                    // re-attach event listener since innerHTML kills it, or use global
                    targetParent.appendChild(el);
                } else {
                    targetParent.appendChild(el);
                    for (let i = 0; i < sourceNode.childNodes.length; i++) {
                        await processNode(sourceNode.childNodes[i], el);
                    }
                }
            }
        };

        for (let i = 0; i < tempDiv.childNodes.length; i++) {
            await processNode(tempDiv.childNodes[i], container);
        }
    }

    scrollToBottom() {
        if (this.els.chatContainer) {
            this.els.chatContainer.scrollTop = this.els.chatContainer.scrollHeight;
        }
    }

    initSpeedGraph() {
        const canvas = document.getElementById('speed-graph-canvas');
        if (!canvas) return;

        const ctx = canvas.getContext('2d');
        const maxPoints = 20;
        const downData = Array(maxPoints).fill(8);
        const upData = Array(maxPoints).fill(1.8);

        const resizeCanvas = () => {
            const rect = canvas.parentNode.getBoundingClientRect();
            canvas.width = rect.width - 16; // accounting for 8px padding on both sides
            canvas.height = rect.height - 16;
        };

        const drawGraph = () => {
            const w = canvas.width;
            const h = canvas.height;
            ctx.clearRect(0, 0, w, h);

            // Grid lines
            ctx.strokeStyle = 'rgba(255, 255, 255, 0.05)';
            ctx.lineWidth = 1;
            for (let y = 15; y < h; y += 20) {
                ctx.beginPath();
                ctx.moveTo(0, y);
                ctx.lineTo(w, y);
                ctx.stroke();
            }

            const drawPath = (data, strokeColor, fillColor) => {
                ctx.beginPath();
                const step = w / (maxPoints - 1);
                
                for (let i = 0; i < data.length; i++) {
                    const x = i * step;
                    // Assume max value is ~30 MB/s for download, ~10 MB/s for upload
                    const val = data[i];
                    const y = h - (val / 30) * (h - 10) - 5;
                    
                    if (i === 0) {
                        ctx.moveTo(x, y);
                    } else {
                        const prevX = (i - 1) * step;
                        const prevVal = data[i - 1];
                        const prevY = h - (prevVal / 30) * (h - 10) - 5;
                        const cpX1 = prevX + step / 2;
                        const cpY1 = prevY;
                        const cpX2 = prevX + step / 2;
                        const cpY2 = y;
                        ctx.bezierCurveTo(cpX1, cpY1, cpX2, cpY2, x, y);
                    }
                }
                ctx.strokeStyle = strokeColor;
                ctx.lineWidth = 2;
                ctx.stroke();

                // Fill area
                ctx.lineTo(w, h);
                ctx.lineTo(0, h);
                ctx.closePath();
                ctx.fillStyle = fillColor;
                ctx.fill();
            };

            // Draw upload speed first (behind)
            drawPath(upData, '#163832', 'rgba(22, 56, 50, 0.2)');
            // Draw download speed (front)
            drawPath(downData, '#235347', 'rgba(35, 83, 71, 0.35)');
        };

        const updateSpeeds = () => {
            const isWorking = this.swarm && this.swarm.state === CONCORD_CONFIG.states.SWARM_WORKING;
            
            // Fluctuating bandwidth: higher speed during active collaboration state
            const baseDown = isWorking ? 18.0 : 8.0;
            const baseUp = isWorking ? 6.0 : 1.5;
            
            const currentDown = Math.max(1, baseDown + (Math.random() - 0.5) * 6);
            const currentUp = Math.max(0.2, baseUp + (Math.random() - 0.5) * 2);
            
            const downValEl = document.getElementById('download-speed-val');
            const upValEl = document.getElementById('upload-speed-val');
            if (downValEl) downValEl.textContent = `${currentDown.toFixed(1)} MB/s`;
            if (upValEl) upValEl.textContent = `${currentUp.toFixed(1)} MB/s`;

            downData.push(currentDown);
            downData.shift();
            upData.push(currentUp);
            upData.shift();

            drawGraph();
        };

        // Resize & initialize
        resizeCanvas();
        window.addEventListener('resize', () => {
            resizeCanvas();
            drawGraph();
        });

        // Run interval loop
        setInterval(updateSpeeds, 1000);
        updateSpeeds();
    }
}

window.ConcordUI = ConcordUI;

// =========================================================
// ADDITIONAL CAPABILITIES (SESSIONS & MEMORY & HTML PREVIEW)
// =========================================================
Object.assign(ConcordUI.prototype, {
    initSessions() {
        this.loadSessions();
        if (this.sessions.length === 0) {
            // Populate default sessions
            this.sessions = [
                {
                    id: 'session-sustainable-tech',
                    name: 'test_con-com',
                    topic: 'Topic: The Future of Sustainable Technology',
                    mode: 'mode-full-swarm',
                    activeAgents: ['planner', 'research', 'coding', 'explainer'],
                    messages: [
                        { sender: 'assistant', text: `### Welcome to Concord AI Orchestration\nConcord uses a *swarm intelligence* approach where specialized agents collaborate to solve your tasks.\n\n**Getting Started:**\n1. Select an **Operational Mode** from the top bar.\n2. Toggle specific agents in the sidebar.\n3. Type a task or use the microphone.\n\nSystem is ready. Latency ~2s.`, timestamp: '10:42 AM' }
                    ]
                },
                {
                    id: 'session-coder',
                    name: 'Coder\'s con-com',
                    topic: 'Topic: Sandbox Simulation Optimization',
                    mode: 'mode-coder',
                    activeAgents: ['planner', 'coding'],
                    messages: [
                        { sender: 'assistant', text: `### Coder Workspace\nPlanner and Coding agents are ready to assist with programming tasks, debugging, and optimizations.`, timestamp: '10:45 AM' }
                    ]
                },
                {
                    id: 'session-research-hub',
                    name: 'Research Hub',
                    topic: 'Topic: Swarm FTS5 Retrieval',
                    mode: 'mode-researcher',
                    activeAgents: ['planner', 'research', 'explainer'],
                    messages: [
                        { sender: 'assistant', text: `### Research Agent Ready\nAsk me to search the web, fetch documents, and verify facts.`, timestamp: '10:48 AM' }
                    ]
                }
            ];
            this.saveSessions();
        }
        
        const savedActiveId = localStorage.getItem('concord_active_session_id');
        if (savedActiveId && this.sessions.some(s => s.id === savedActiveId)) {
            this.switchSession(savedActiveId);
        } else {
            this.switchSession(this.sessions[0].id);
        }
    },

    saveSessions() {
        localStorage.setItem('concord_sessions', JSON.stringify(this.sessions));
    },
    
    loadSessions() {
        try {
            const raw = localStorage.getItem('concord_sessions');
            this.sessions = raw ? JSON.parse(raw) : [];
            if (!Array.isArray(this.sessions)) {
                this.sessions = [];
            }
            // Validate each session structure to prevent runtime errors from stale/broken schemas
            this.sessions = this.sessions.filter(session => {
                return session && typeof session === 'object' && session.id && session.name;
            }).map(session => {
                if (!Array.isArray(session.messages)) {
                    session.messages = [];
                } else {
                    // Safe-migrate message element fields: content -> text
                    session.messages = session.messages.map(msg => {
                        if (msg && typeof msg === 'object') {
                            return {
                                sender: msg.sender || 'assistant',
                                text: String(msg.text || msg.content || ''),
                                timestamp: msg.timestamp || new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
                            };
                        }
                        return null;
                    }).filter(Boolean);
                }
                if (!session.mode) {
                    session.mode = 'mode-full-swarm';
                }
                if (!Array.isArray(session.activeAgents)) {
                    session.activeAgents = ['planner', 'research', 'coding', 'explainer'];
                }
                return session;
            });
        } catch (e) {
            console.error('Error loading sessions:', e);
            this.sessions = [];
        }
    },

    renderSessionList() {
        const container = document.getElementById('previous-chats-container');
        if (!container) return;
        
        container.innerHTML = '';
        this.sessions.forEach(session => {
            const item = document.createElement('div');
            item.className = `space-item ${session.id === this.activeSessionId ? 'active' : ''}`;
            item.setAttribute('data-session-id', session.id);
            
            // Icon SVG based on mode or default
            let iconSvg = `<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"></path></svg>`;
            if (session.mode === 'mode-coder') {
                iconSvg = `<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="16 18 22 12 16 6"></polyline><polyline points="8 6 2 12 8 18"></polyline></svg>`;
            } else if (session.mode === 'mode-researcher') {
                iconSvg = `<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="11" cy="11" r="8"></circle><line x1="21" y1="21" x2="16.65" y2="16.65"></line></svg>`;
            } else if (session.mode === 'mode-full-swarm') {
                iconSvg = `<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M2 3h6a4 4 0 0 1 4 4v14a3 3 0 0 0-3-3H2z"></path><path d="M22 3h-6a4 4 0 0 0-4 4v14a3 3 0 0 1 3-3h7z"></path></svg>`;
            }
            
            item.innerHTML = `
                <div class="space-icon">${iconSvg}</div>
                <div class="space-info" style="flex-grow: 1;">
                    <div class="space-name">${session.name}</div>
                    <div class="space-members">${session.activeAgents ? session.activeAgents.length : 0} members</div>
                </div>
                <button class="delete-session-btn" title="Delete Chat">
                    <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polyline points="3 6 5 6 21 6"></polyline><path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"></path></svg>
                </button>
            `;
            
            // Switch session event
            item.addEventListener('click', (e) => {
                if (e.target.closest('.delete-session-btn')) {
                    this.deleteSession(session.id);
                    e.stopPropagation();
                    return;
                }
                this.switchSession(session.id);
            });
            
            container.appendChild(item);
        });
    },

    switchSession(id) {
        this.activeSessionId = id;
        localStorage.setItem('concord_active_session_id', id);
        
        const session = this.sessions.find(s => s.id === id);
        if (!session) return;
        
        const chatTitle = document.querySelector('.chat-title-row h3');
        if (chatTitle) chatTitle.textContent = session.name;
        
        const chatTopic = document.querySelector('.chat-topic');
        if (chatTopic) chatTopic.textContent = session.topic || 'Topic: Swarm Discussion';
        
        // Update mode & agents in swarm
        if (session.mode) {
            this.swarm.activeMode = session.mode;
            this.updateActiveModeBtn(session.mode);
        }
        if (session.activeAgents && this.swarm.agents) {
            for (const key of Object.keys(this.swarm.agents)) {
                this.swarm.agents[key].enabled = session.activeAgents.includes(key);
            }
            this.updateUIState(this.swarm.agents, this.swarm.state);
        }
        
        // Re-render chat history
        if (this.els.chatContainer) {
            this.els.chatContainer.innerHTML = '';
            
            const termContainer = document.createElement('div');
            termContainer.id = 'terminal-container';
            termContainer.style.display = 'none';
            this.els.chatContainer.appendChild(termContainer);
            
            if (this.terminal) {
                this.terminal.container = termContainer;
                this.terminal.initDOM();
            }
            
            if (session.messages) {
                session.messages.forEach(msg => {
                    this.renderMessageDirect(msg.text, msg.sender, msg.timestamp);
                });
            }
            
            this.scrollToBottom();
        }
        
        this.renderSessionList();
    },

    renderMessageDirect(text, sender, timestamp) {
        const msgText = String(text || '');
        const msgDiv = document.createElement('div');
        msgDiv.className = `message ${sender}-message`;
        
        const avatar = document.createElement('div');
        avatar.className = 'msg-avatar avatar-text';
        avatar.innerHTML = sender === 'user' ? 'TU' : 'AI';
        
        const contentDiv = document.createElement('div');
        contentDiv.className = 'message-content markdown-body';
        
        msgDiv.appendChild(avatar);
        msgDiv.appendChild(contentDiv);
        
        this.els.chatContainer.appendChild(msgDiv);
        
        if (sender === 'user') {
            contentDiv.textContent = msgText;
        } else {
            contentDiv.innerHTML = window.ConcordMarkdown.parse(msgText);
            
            const htmlBlock = this.extractHtmlBlock(msgText);
            if (htmlBlock) {
                const iframe = document.getElementById('preview-iframe');
                const srcTextarea = document.getElementById('preview-source');
                if (iframe) iframe.srcdoc = htmlBlock;
                if (srcTextarea) srcTextarea.value = htmlBlock;
            }
        }
    },

    createNewSession() {
        const id = 'session-' + Date.now();
        const num = this.sessions.length + 1;
        const name = `con-com #${num}`;
        const newSession = {
            id: id,
            name: name,
            topic: 'Topic: New Swarm Workspace',
            mode: this.swarm.activeMode,
            activeAgents: Object.keys(this.swarm.agents).filter(k => this.swarm.agents[k].enabled),
            messages: [
                { sender: 'assistant', text: `### New con-com started\nType a task to initiate the swarm. Select the mode and toggle active agents on the sidebar/toggles panels.`, timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }) }
            ]
        };
        
        this.sessions.push(newSession);
        this.saveSessions();
        this.switchSession(id);
    },

    deleteSession(id) {
        if (this.sessions.length <= 1) {
            alert('Cannot delete the last remaining chat session.');
            return;
        }
        
        const idx = this.sessions.findIndex(s => s.id === id);
        if (idx === -1) return;
        
        this.sessions.splice(idx, 1);
        this.saveSessions();
        
        if (this.activeSessionId === id) {
            const newActiveId = this.sessions[Math.max(0, idx - 1)].id;
            this.switchSession(newActiveId);
        } else {
            this.renderSessionList();
        }
    },

    extractHtmlBlock(text) {
        const regex = /```html\s*([\s\S]*?)```/i;
        const match = text.match(regex);
        if (match && match[1]) {
            return match[1].trim();
        }
        if (text.includes('<html') || (text.includes('<!DOCTYPE html>') && text.includes('</html>'))) {
            return text;
        }
        return null;
    },

    async fetchMemory() {
        const userArea = document.getElementById('user-memory-input');
        const agentArea = document.getElementById('agent-memory-input');
        if (!userArea || !agentArea) return;
        
        if (this.terminal) this.terminal.log('Fetching memory logs from backend...', 'info', 'orchestrator');
        
        try {
            const res = await fetch(`${CONCORD_CONFIG.api.baseUrl}/api/v1/memory`);
            if (!res.ok) throw new Error('API error');
            const data = await res.json();
            
            userArea.value = data.user || '';
            agentArea.value = data.agent_memory || '';
            
            if (this.terminal) this.terminal.log('Memory layers loaded successfully.', 'success', 'orchestrator');
        } catch (e) {
            if (this.terminal) this.terminal.log('Memory fetch failed (backend offline).', 'warning', 'orchestrator');
            userArea.value = '# USER PROFILE\n\nNo profile loaded. Running in offline/mock mode.';
            agentArea.value = '# SYSTEM MEMORY\n\nNo memory loaded. Running in offline/mock mode.';
        }
    },

    async saveMemory() {
        const userArea = document.getElementById('user-memory-input');
        const agentArea = document.getElementById('agent-memory-input');
        const saveBtn = document.getElementById('save-memory-btn');
        if (!userArea || !agentArea) return;
        
        const userVal = userArea.value;
        const agentVal = agentArea.value;
        
        if (this.terminal) this.terminal.log('Syncing memory updates to backend...', 'info', 'orchestrator');
        if (saveBtn) {
            saveBtn.textContent = 'Syncing...';
            saveBtn.disabled = true;
        }
        
        try {
            await fetch(`${CONCORD_CONFIG.api.baseUrl}/api/v1/memory/user?content=${encodeURIComponent(userVal)}`, { method: 'POST' });
            await fetch(`${CONCORD_CONFIG.api.baseUrl}/api/v1/memory/agent?content=${encodeURIComponent(agentVal)}`, { method: 'POST' });
            
            if (this.terminal) this.terminal.log('Memory synced successfully.', 'success', 'orchestrator');
            if (saveBtn) {
                saveBtn.textContent = 'Synced!';
                saveBtn.style.backgroundColor = '#2ecc71';
                setTimeout(() => {
                    saveBtn.textContent = 'Save Memory Changes';
                    saveBtn.style.backgroundColor = '';
                    saveBtn.disabled = false;
                }, 1500);
            }
        } catch (e) {
            if (this.terminal) this.terminal.log('Memory sync failed (backend offline).', 'error', 'orchestrator');
            if (saveBtn) {
                saveBtn.textContent = 'Sync Failed (Offline)';
                saveBtn.style.backgroundColor = '#ff4c4c';
                setTimeout(() => {
                    saveBtn.textContent = 'Save Memory Changes';
                    saveBtn.style.backgroundColor = '';
                    saveBtn.disabled = false;
                }, 1500);
            }
        }
    }
});

window.ConcordUI = ConcordUI;
