const App = {
    async init() {
        Utils.initMarkdown();
        UI.init();
        this.bindEvents();
        await this.checkServerHealth();
    },

    bindEvents() {
        const { chat, search } = UI.elements;

        chat.button.addEventListener('click', () => this.sendChatMessage());
        search.button.addEventListener('click', () => this.searchFAQ());
        chat.input.addEventListener('keydown', (event) => this.submitOnEnter(event, () => this.sendChatMessage()));
        search.input.addEventListener('keydown', (event) => this.submitOnEnter(event, () => this.searchFAQ()));

        chat.markdownToggle.addEventListener('change', () => {
            Utils.storage.set(STORAGE_KEYS.CHAT_MARKDOWN, chat.markdownToggle.checked);
        });
        search.markdownToggle.addEventListener('change', () => {
            Utils.storage.set(STORAGE_KEYS.SEARCH_MARKDOWN, search.markdownToggle.checked);
        });

        document.addEventListener('keydown', (event) => this.handleShortcut(event));
        document.addEventListener('visibilitychange', () => {
            if (!document.hidden) this.checkServerHealth();
        });
    },

    submitOnEnter(event, action) {
        if (event.key === 'Enter' && !event.shiftKey) {
            event.preventDefault();
            action();
        }
    },

    // Ctrl/Cmd + "/" focuses search, + Enter focuses chat, + K clears both panels.
    handleShortcut(event) {
        if (!(event.ctrlKey || event.metaKey)) return;

        const shortcuts = {
            '/': () => UI.elements.search.input.focus(),
            Enter: () => UI.elements.chat.input.focus(),
            k: () => this.clearAll()
        };
        const action = shortcuts[event.key];
        if (action) {
            event.preventDefault();
            action();
        }
    },

    async checkServerHealth() {
        const result = await API.checkHealth();
        if (result.success) {
            UI.status.showHealthy();
        } else {
            UI.status.showError('❌ Server Offline');
        }
    },

    async sendChatMessage() {
        const question = UI.forms.getChatInput();
        if (!question) {
            Utils.showNotification('Silakan masukkan pertanyaan terlebih dahulu', 'warning');
            return;
        }

        const enableMarkdown = UI.forms.isChatMarkdownEnabled();
        UI.chat.addMessage(question, 'user', false);
        UI.forms.clearChatInput();
        UI.chat.setInputEnabled(false);
        const loadingElement = UI.chat.showLoading();

        try {
            const result = await API.sendChat(question);
            if (!result.success) {
                UI.chat.addError(result.error || 'Terjadi kesalahan saat memproses pertanyaan');
                return;
            }

            UI.chat.addMessage(result.data.answer, 'bot', enableMarkdown);
            if (result.data.search_results.length > 0) {
                UI.chat.addContext(result.data.search_results);
            }
        } finally {
            loadingElement.remove();
            UI.chat.setInputEnabled(true);
        }
    },

    async searchFAQ() {
        const query = UI.forms.getSearchInput();
        if (!query) {
            Utils.showNotification('Silakan masukkan kata kunci pencarian', 'warning');
            return;
        }

        UI.search.showLoading();
        UI.search.setInputEnabled(false);

        try {
            const result = await API.searchFAQ(query, UI.forms.getMaxResults());
            if (result.success) {
                UI.search.displayResults(result.data, UI.forms.isSearchMarkdownEnabled());
            } else {
                UI.search.showError(result.error || 'Terjadi kesalahan saat melakukan pencarian');
            }
        } finally {
            UI.search.setInputEnabled(true);
        }
    },

    clearAll() {
        UI.chat.clear();
        UI.search.clear();
        Utils.showNotification('Interface telah dibersihkan', 'info');
    }
};

document.addEventListener('DOMContentLoaded', () => App.init());
