/**
 * @fileoverview Concord AI System Configuration
 * This file contains all the global configurations, constants, mode settings,
 * agent parameters, color mappings, and operational defaults for the Concord swarm.
 * It is designed to be highly extensible and robust for enterprise-grade applications.
 */

const CONCORD_CONFIG = {
    /**
     * System metadata
     */
    system: {
        name: "Concord AI Orchestration",
        version: "2.5.0-production",
        environment: "production",
        logLevel: "debug",
        telemetryEnabled: false,
        maxRetries: 3,
        timeoutMs: 30000,
        defaultLatencyBufferMs: 2000
    },

    /**
     * Color mapping for logic as requested.
     * These will be utilized across JS for inline styles and Canvas rendering if needed.
     */
    colors: {
        planner: "#235347", // Medium green (Shade 4)
        research: "#163832", // Dark green (Shade 3)
        coding: "#0B2B26", // Very dark green (Shade 2)
        explainer: "#051F20", // Darkest green (Shade 1)
        voiceListening: "#235347",
        idle: "#0B2B26", 
        thinking: "#163832", 
        completed: "#235347", 
        error: "#ff4c4c",
        textDefault: "#ffffff",
        backgroundDefault: "#051F20",
        glassBackground: "rgba(5, 31, 32, 0.7)",
        glassBorder: "rgba(35, 83, 71, 0.2)"
    },

    /**
     * Operational Modes (6 Total)
     */
    modes: [
        {
            id: "mode-full-swarm",
            name: "🧠 Full Swarm",
            description: "Engages all agents for deep, comprehensive problem solving. Best for complex architecture.",
            latencyEstimate: "~30s",
            activeAgents: ["planner", "research", "coding", "explainer"],
            priority: "high"
        },
        {
            id: "mode-coder",
            name: "💻 Coder Mode",
            description: "Prioritizes the Coding and Planner agents for rapid prototyping and software engineering.",
            latencyEstimate: "~10s",
            activeAgents: ["planner", "coding"],
            priority: "high"
        },
        {
            id: "mode-researcher",
            name: "🔍 Researcher",
            description: "Deep dive into web search and literature to synthesize accurate facts.",
            latencyEstimate: "~15s",
            activeAgents: ["planner", "research", "explainer"],
            priority: "medium"
        },
        {
            id: "mode-architect",
            name: "🏗️ Architect",
            description: "System design mode, focusing on planning and explainer outputs without direct coding.",
            latencyEstimate: "~12s",
            activeAgents: ["planner", "explainer"],
            priority: "medium"
        },
        {
            id: "mode-analyst",
            name: "📊 Analyst",
            description: "Data analysis mode, leveraging research and coding for data manipulation scripts.",
            latencyEstimate: "~20s",
            activeAgents: ["planner", "research", "coding"],
            priority: "medium"
        },
        {
            id: "mode-quick",
            name: "⚡ Quick",
            description: "Bypasses planner and directly engages the explainer for immediate Q&A.",
            latencyEstimate: "~2s",
            activeAgents: ["explainer"],
            priority: "low"
        }
    ],

    /**
     * Agent Configurations (4 Total)
     */
    agents: {
        planner: {
            id: "agent-planner",
            name: "Planner",
            model: "405B",
            role: "Deconstructs tasks into manageable steps and assigns them to specialized agents.",
            capabilities: ["Task Decomposition", "Dependency Mapping", "Constraint Analysis"],
            color: "#235347",
            defaultEnabled: true,
            processingTimeRange: [1000, 3000]
        },
        research: {
            id: "agent-research",
            name: "Research",
            model: "253B",
            role: "Browses the web, queries databases, and synthesizes factual context.",
            capabilities: ["Web Search", "Document Parsing", "Fact Verification"],
            color: "#163832",
            defaultEnabled: true,
            processingTimeRange: [3000, 7000]
        },
        coding: {
            id: "agent-coding",
            name: "Coding",
            model: "72B",
            role: "Generates, reviews, and refactors code snippets. Executes sandbox tests.",
            capabilities: ["Code Generation", "Syntax Checking", "Test Execution", "Refactoring"],
            color: "#0B2B26",
            defaultEnabled: true,
            processingTimeRange: [2000, 6000]
        },
        explainer: {
            id: "agent-explainer",
            name: "Explainer",
            model: "70B",
            role: "Translates complex outputs into natural language and generates final Markdown responses.",
            capabilities: ["Summarization", "Markdown Generation", "Clarity Checking"],
            color: "#051F20",
            defaultEnabled: true,
            processingTimeRange: [1000, 2500]
        }
    },

    /**
     * Output Display Configuration
     */
    display: {
        typingAnimation: {
            enabled: true,
            type: "word", // "character" or "word"
            baseDelayMs: 20,
            varianceMs: 15
        },
        terminal: {
            enabled: true,
            maxLines: 100,
            autoScroll: true,
            showTimestamps: true
        },
        markdown: {
            parseHeaders: true,
            parseBold: true,
            parseItalic: true,
            parseLists: true,
            parseCodeBlocks: true,
            sanitizeHtml: true
        }
    },

    /**
     * Voice Recognition Configuration
     */
    voice: {
        enabled: true,
        language: "en-US",
        continuous: false,
        interimResults: true,
        activationBeep: true,
        deactivationBeep: true
    },

    /**
     * API Endpoints (Mocked for zero-build frontend)
     */
    api: {
        baseUrl: (window.location.protocol === 'file:' || !window.location.host) ? "http://localhost:8000" : "",
        endpoints: {
            submitTask: "/swarm/task",
            getStatus: "/swarm/status",
            getLogs: "/swarm/logs",
            cancelTask: "/swarm/cancel"
        }
    },

    /**
     * Default state constants
     */
    states: {
        AGENT_IDLE: "idle",
        AGENT_THINKING: "thinking",
        AGENT_COMPLETED: "completed",
        AGENT_ERROR: "error",
        SWARM_IDLE: "idle",
        SWARM_WORKING: "working",
        SWARM_FINISHED: "finished"
    }
};

window.CONCORD_CONFIG = CONCORD_CONFIG;
