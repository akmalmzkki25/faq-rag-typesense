// Set window.FAQ_API_BASE_URL before this script loads to point the UI at another backend.
const CONFIG = Object.freeze({
    BASE_URL: window.FAQ_API_BASE_URL || 'http://localhost:8000',
    DEFAULT_MAX_RESULTS: 5,
    CHAT_MAX_RESULTS: 8,
    MAX_RESULTS_LIMIT: 20,
    MAX_QUESTION_LENGTH: 500,
    MAX_QUERY_LENGTH: 200,
    HEALTH_TIMEOUT_MS: 5000,
    STATUS_DISPLAY_MS: 3000,
    NOTIFICATION_MS: 3000,
    SAMPLE_QUESTIONS: [
        'Apakah boleh merokok?',
        'Alamat Siloam Bekasi',
        'Jam operasional',
        'Dimana saja cabang rumah sakit Siloam?',
        'Fasilitas yang tersedia'
    ]
});

const MARKDOWN_CONFIG = Object.freeze({
    breaks: true,
    gfm: true,
    headerIds: false,
    mangle: false
});

const SANITIZE_CONFIG = Object.freeze({
    ALLOWED_TAGS: [
        'h1', 'h2', 'h3', 'h4', 'h5', 'h6',
        'p', 'br', 'strong', 'b', 'em', 'i', 'u',
        'ul', 'ol', 'li',
        'blockquote', 'code', 'pre',
        'table', 'thead', 'tbody', 'tr', 'th', 'td',
        'a', 'img',
        'hr', 'mark', 'del', 'ins'
    ],
    ALLOWED_ATTR: ['href', 'src', 'alt', 'title', 'class']
});

const ENDPOINTS = Object.freeze({
    HEALTH: '/health',
    CHAT: '/chat',
    SEARCH: '/search'
});

const SELECTORS = Object.freeze({
    STATUS_INDICATOR: '#status-indicator',
    CHAT: {
        INPUT: '#chat-input',
        BUTTON: '#chat-btn',
        RESULTS: '#chat-results',
        MARKDOWN_TOGGLE: '#markdown-chat'
    },
    SEARCH: {
        INPUT: '#search-input',
        BUTTON: '#search-btn',
        RESULTS: '#search-results',
        MAX_RESULTS: '#max-results',
        MARKDOWN_TOGGLE: '#markdown-search'
    }
});

const CSS_CLASSES = Object.freeze({
    LOADING: 'loading',
    ERROR: 'error',
    CHAT_MESSAGE: 'chat-message',
    BOT_MESSAGE: 'bot-message',
    CONTEXT_NOTE: 'context-note',
    SEARCH_RESULT: 'search-result',
    QUESTION: 'question',
    ANSWER: 'answer',
    METADATA: 'metadata',
    TAG: 'tag',
    SPINNER: 'spinner',
    MARKDOWN_CONTENT: 'markdown-content',
    PLACEHOLDER: 'placeholder',
    EMPTY_STATE: 'empty-state',
    SAMPLE_BUTTONS: 'sample-buttons',
    SAMPLE_BTN: 'sample-btn'
});

const STORAGE_KEYS = Object.freeze({
    CHAT_MARKDOWN: 'chat_markdown_enabled',
    SEARCH_MARKDOWN: 'search_markdown_enabled'
});
