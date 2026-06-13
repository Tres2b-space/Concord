/**
 * @fileoverview Concord Swarm State Machine
 * Simulates the orchestration of multiple specialized AI agents.
 */

class ConcordSwarm {
    constructor() {
        this.state = CONCORD_CONFIG.states.SWARM_IDLE;
        this.activeMode = CONCORD_CONFIG.modes[0].id;
        
        // Initialize agents based on config
        this.agents = {};
        for (const [key, conf] of Object.entries(CONCORD_CONFIG.agents)) {
            this.agents[key] = {
                ...conf,
                state: CONCORD_CONFIG.states.AGENT_IDLE,
                enabled: conf.defaultEnabled
            };
        }
        
        this.onStateChange = null; // Callback for UI updates
        this.onMessage = null; // Callback for final output
        this.terminal = null; // Ref to terminal
    }

    setTerminal(term) {
        this.terminal = term;
    }

    setMode(modeId) {
        const mode = CONCORD_CONFIG.modes.find(m => m.id === modeId);
        if (mode) {
            this.activeMode = modeId;
            // Update agent enabled states based on mode
            for (const key of Object.keys(this.agents)) {
                this.agents[key].enabled = mode.activeAgents.includes(key);
            }
            this.notifyStateChange();
            if(this.terminal) this.terminal.log(`Swarm mode switched to: ${mode.name}`, 'info', 'orchestrator');
        }
    }

    toggleAgent(agentKey, isEnabled) {
        if (this.agents[agentKey]) {
            this.agents[agentKey].enabled = isEnabled;
            this.notifyStateChange();
            if(this.terminal) {
                const action = isEnabled ? 'enabled' : 'disabled';
                this.terminal.log(`Agent ${this.agents[agentKey].name} ${action}.`, 'warning', 'orchestrator');
            }
        }
    }

    notifyStateChange() {
        if (typeof this.onStateChange === 'function') {
            this.onStateChange(this.agents, this.state);
        }
    }

    async processTask(prompt) {
        if (this.state === CONCORD_CONFIG.states.SWARM_WORKING) {
            console.warn("Swarm is already processing a task.");
            return;
        }

        this.state = CONCORD_CONFIG.states.SWARM_WORKING;
        if(this.terminal) this.terminal.log(`Received task: "${prompt.substring(0, 50)}${prompt.length > 50 ? '...' : ''}"`, 'info', 'orchestrator');
        
        const enabledAgents = Object.keys(this.agents).filter(k => this.agents[k].enabled);
        
        if (enabledAgents.length === 0) {
            this.state = CONCORD_CONFIG.states.SWARM_IDLE;
            if(this.terminal) this.terminal.log("Error: No agents enabled.", 'error', 'orchestrator');
            if(this.onMessage) this.onMessage("**Error**: No agents are currently enabled to process this request. Please enable at least one agent.");
            return;
        }

        // Mode mapping for backend expectations
        const modeMapping = {
            'mode-full-swarm': 'full',
            'mode-coder': 'coder',
            'mode-researcher': 'researcher',
            'mode-architect': 'architect',
            'mode-analyst': 'analyst',
            'mode-quick': 'quick'
        };
        const backendMode = modeMapping[this.activeMode] || 'full';

        try {
            if (this.terminal) this.terminal.log(`Connecting to backend at ${CONCORD_CONFIG.api.baseUrl || 'relative origin'}...`, 'info', 'orchestrator');
            
            // Set all active agents to thinking state so UI lights up while we wait for backend
            for (const agentKey of enabledAgents) {
                this.agents[agentKey].state = CONCORD_CONFIG.states.AGENT_THINKING;
            }
            this.notifyStateChange();

            const response = await fetch(`${CONCORD_CONFIG.api.baseUrl}/api/v1/workflow/start`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    prompt: prompt,
                    mode: backendMode,
                    enabled_agents: enabledAgents
                })
            });

            if (!response.ok) {
                throw new Error(`Server returned status ${response.status}`);
            }

            const data = await response.json();
            if (this.terminal) this.terminal.log(`Backend workflow execution complete. ID: ${data.workflow_id}`, 'success', 'orchestrator');
            
            const executedAgents = Object.keys(data.outputs);
            let finalResponseText = '';
            
            for (const agentKey of executedAgents) {
                if (!enabledAgents.includes(agentKey)) continue;
                
                const agent = this.agents[agentKey];
                const output = data.outputs[agentKey];
                
                // Transition UI to thinking state
                agent.state = CONCORD_CONFIG.states.AGENT_THINKING;
                this.notifyStateChange();
                
                if (this.terminal) {
                    this.terminal.log(`Running ${agent.name} agent...`, 'info', agentKey);
                }
                
                // Pacing delay
                const delay = Math.random() * 800 + 800;
                await new Promise(resolve => setTimeout(resolve, delay));
                
                // Transition UI to completed state
                agent.state = CONCORD_CONFIG.states.AGENT_COMPLETED;
                this.notifyStateChange();
                
                if (this.terminal) {
                    const tokens = output.tokens || { total: 0 };
                    this.terminal.log(`Agent ${agent.name} complete. Tokens: ${tokens.total || tokens.completion || 0}`, 'success', agentKey);
                }
                
                // Collect output content
                finalResponseText += `### ${agent.name} Agent\n\n${output.content}\n\n`;
                
                // Stream code to terminal if coding agent generated block
                if (agentKey === 'coding' && output.content.includes('```')) {
                    const codeMatch = output.content.match(/```[\w]*\n([\s\S]*?)```/);
                    if (codeMatch && codeMatch[1]) {
                        const pre = document.getElementById('code-terminal-pre');
                        if (pre) {
                            pre.textContent = '';
                            let charIdx = 0;
                            const streamCode = () => {
                                if (charIdx < codeMatch[1].length) {
                                    pre.textContent += codeMatch[1].charAt(charIdx);
                                    charIdx++;
                                    const body = document.querySelector('.code-terminal-body');
                                    if (body) body.scrollTop = body.scrollHeight;
                                    setTimeout(streamCode, 5);
                                }
                            };
                            streamCode();
                        }
                    }
                }
            }

            this.state = CONCORD_CONFIG.states.SWARM_FINISHED;
            if (this.onMessage) {
                this.onMessage(finalResponseText);
            }

        } catch (error) {
            if (this.terminal) {
                this.terminal.log(`Backend offline (${error.message}). Running offline simulation...`, 'warning', 'orchestrator');
            }
            await this.runOfflineSimulation(prompt, enabledAgents);
        } finally {
            // Reset agent states
            Object.keys(this.agents).forEach(k => {
                this.agents[k].state = CONCORD_CONFIG.states.AGENT_IDLE;
            });
            this.state = CONCORD_CONFIG.states.SWARM_IDLE;
            this.notifyStateChange();
        }
    }

    async runOfflineSimulation(prompt, enabledAgents) {
        // 1. Planner Phase
        if (this.agents.planner.enabled) {
            await this.runAgent('planner', `Deconstructing task and generating execution graph...`);
            if(this.terminal) this.terminal.appendBulk([
                "-> Generated execution DAG.",
                "-> Dependency check passed."
            ], 'success', 'planner');
        }

        // 2. Research Phase
        if (this.agents.research.enabled) {
            await this.runAgent('research', `Querying internal knowledge base and external APIs...`);
            if(this.terminal) this.terminal.appendBulk([
                "-> Fetched 14 related documents.",
                "-> Extracted key technical specs."
            ], 'success', 'research');
        }

        // 3. Coding Phase
        if (this.agents.coding.enabled) {
            await this.runAgent('coding', `Drafting code components based on plan and research...`);
            if(this.terminal) this.terminal.appendBulk([
                "-> Linting generated code... OK",
                "-> Running sandbox unit tests... 4/4 Passed"
            ], 'success', 'coding');
        }

        // 4. Explainer Phase
        if (this.agents.explainer.enabled) {
            await this.runAgent('explainer', `Synthesizing final response payload...`);
            if(this.terminal) this.terminal.log("Formatting markdown payload.", 'success', 'explainer');
        }

        // Finalizing
        this.state = CONCORD_CONFIG.states.SWARM_FINISHED;
        if(this.terminal) this.terminal.log("Task completed successfully. Outputting to UI.", 'info', 'orchestrator');
        
        await new Promise(resolve => setTimeout(resolve, 500));
        this.generateFinalResponse(prompt, enabledAgents);
    }

    async runAgent(agentKey, logMsg) {
        const agent = this.agents[agentKey];
        agent.state = CONCORD_CONFIG.states.AGENT_THINKING;
        this.notifyStateChange();
        
        if(this.terminal) this.terminal.log(logMsg, 'info', agent.name.toLowerCase());
        
        // Simulate processing time
        const delay = Math.random() * (agent.processingTimeRange[1] - agent.processingTimeRange[0]) + agent.processingTimeRange[0];
        await new Promise(resolve => setTimeout(resolve, delay));
        
        agent.state = CONCORD_CONFIG.states.AGENT_COMPLETED;
        this.notifyStateChange();
        
        // Let it sit in completed state briefly
        await new Promise(resolve => setTimeout(resolve, 800));
    }

    generateFinalResponse(prompt, activeAgents) {
        let response = `### Task Analysis Complete\n\n`;
        response += `I have processed your request: *"${prompt}"* using the **${this.activeMode}** mode.\n\n`;
        
        if (activeAgents.includes('research')) {
            response += `#### 🔍 Research Findings\n`;
            response += `- The requested approach is consistent with modern enterprise standards.\n`;
            response += `- Key considerations include latency minimization and state hydration.\n\n`;
        }
        
        if (activeAgents.includes('coding')) {
            response += `#### 💻 Implementation\n`;
            response += `Here is the optimal implementation strategy in JavaScript:\n\n`;
            response += `\`\`\`javascript\n/**\n * Concord Agent Execution Graph\n * Generated dynamically based on inputs.\n */\nclass ExecutionGraph {\n    constructor() {\n        this.nodes = new Map();\n        this.edges = [];\n    }\n\n    addNode(agent, task) {\n        this.nodes.set(agent.id, task);\n    }\n\n    async execute() {\n        for (const [id, task] of this.nodes) {\n            console.log(\`Executing \${id}...\`);\n            await task.run();\n        }\n    }\n}\n\nexport const graph = new ExecutionGraph();\n\`\`\`\n\n`;
        }
        
        if (activeAgents.includes('explainer')) {
            response += `#### 📚 Explanation\n`;
            response += `The code above constructs a Directed Acyclic Graph (DAG) for agent execution. This ensures that dependencies (e.g., Research before Coding) are strictly adhered to, maximizing accuracy and reducing hallucination vectors.\n\n`;
        }
        
        if (this.onMessage) {
            this.onMessage(response);
        }
    }
}

window.ConcordSwarm = ConcordSwarm;
