const CHAT_WELCOME_HTML = `
    <p>👋 Selamat datang! Silakan tanyakan apa saja tentang rumah sakit Siloam.</p>
    <p class="placeholder-hint">Contoh: "Apakah boleh merokok?" atau "Alamat Siloam Bekasi"</p>
`;

const SEARCH_WELCOME_HTML = `
    <p>🔍 Gunakan pencarian untuk menemukan FAQ yang relevan.</p>
    <p class="placeholder-hint">Hasil akan menampilkan pertanyaan dan jawaban terkait.</p>
`;

const UI = {
    elements: null,

    cacheElements() {
        const $ = (selector) => document.querySelector(selector);
        this.elements = {
            statusIndicator: $(SELECTORS.STATUS_INDICATOR),
            chat: {
                input: $(SELECTORS.CHAT.INPUT),
                button: $(SELECTORS.CHAT.BUTTON),
                results: $(SELECTORS.CHAT.RESULTS),
                markdownToggle: $(SELECTORS.CHAT.MARKDOWN_TOGGLE)
            },
            search: {
                input: $(SELECTORS.SEARCH.INPUT),
                button: $(SELECTORS.SEARCH.BUTTON),
                results: $(SELECTORS.SEARCH.RESULTS),
                maxResults: $(SELECTORS.SEARCH.MAX_RESULTS),
                markdownToggle: $(SELECTORS.SEARCH.MARKDOWN_TOGGLE)
            }
        };
    },

    status: {
        hideTimer: null,

        show(message, type) {
            const indicator = UI.elements.statusIndicator;
            indicator.textContent = message;
            indicator.className = `status-indicator status-${type}`;
            indicator.hidden = false;

            clearTimeout(this.hideTimer);
            this.hideTimer = setTimeout(() => {
                indicator.hidden = true;
            }, CONFIG.STATUS_DISPLAY_MS);
        },

        showHealthy(message = '✅ Server Online') {
            this.show(message, 'healthy');
        },

        showError(message = '❌ Server Error') {
            this.show(message, 'error');
        }
    },

    chat: {
        append(element) {
            const { results } = UI.elements.chat;
            results.appendChild(element);
            Utils.scrollToBottom(results);
            return element;
        },

        addMessage(message, type, enableMarkdown = true) {
            const html = type === 'user'
                ? `<strong>Anda:</strong><br>${Utils.escapeHtml(message)}`
                : `<strong>🤖 Assistant:</strong><br>${Utils.renderMarkdown(message, enableMarkdown)}`;

            return this.append(Utils.createElement('div', {
                className: `${CSS_CLASSES.CHAT_MESSAGE} ${type}-message`,
                html
            }));
        },

        addError(message) {
            return this.append(Utils.createElement('div', {
                className: CSS_CLASSES.ERROR,
                html: `<strong>❌ Error:</strong><br>${Utils.escapeHtml(message)}`
            }));
        },

        addContext(searchResults) {
            return this.append(Utils.createElement('div', {
                className: `${CSS_CLASSES.BOT_MESSAGE} ${CSS_CLASSES.CONTEXT_NOTE}`,
                html: `<strong>📋 Referensi:</strong><br>${searchResults.length} FAQ ditemukan untuk menjawab pertanyaan Anda.`
            }));
        },

        showLoading(message = 'Sedang memproses...') {
            return this.append(Utils.createElement('div', {
                className: CSS_CLASSES.LOADING,
                html: `<div class="${CSS_CLASSES.SPINNER}"></div>${Utils.escapeHtml(message)}`
            }));
        },

        clear() {
            const { results } = UI.elements.chat;
            results.replaceChildren(
                Utils.createElement('div', { className: CSS_CLASSES.PLACEHOLDER, html: CHAT_WELCOME_HTML }),
                this.createSampleButtons()
            );
        },

        createSampleButtons() {
            const container = Utils.createElement('div', { className: CSS_CLASSES.SAMPLE_BUTTONS });
            container.appendChild(Utils.createElement('p', { text: '💡 Coba pertanyaan berikut:' }));

            CONFIG.SAMPLE_QUESTIONS.forEach((question) => {
                const button = Utils.createElement('button', {
                    className: `btn ${CSS_CLASSES.SAMPLE_BTN}`,
                    text: question
                });
                button.type = 'button';
                button.addEventListener('click', () => {
                    UI.elements.chat.input.value = question;
                    App.sendChatMessage();
                });
                container.appendChild(button);
            });

            return container;
        },

        setInputEnabled(enabled) {
            const { input, button } = UI.elements.chat;
            input.disabled = !enabled;
            button.disabled = !enabled;
        }
    },

    search: {
        renderResult(result, enableMarkdown) {
            const address = result.address
                ? `<div class="result-address">📍 ${Utils.escapeHtml(result.address)}</div>`
                : '';

            return `
                <div class="${CSS_CLASSES.SEARCH_RESULT}">
                    <div class="${CSS_CLASSES.QUESTION}">${Utils.renderMarkdown(result.question, enableMarkdown)}</div>
                    <div class="${CSS_CLASSES.ANSWER}">${Utils.renderMarkdown(result.answer, enableMarkdown)}</div>
                    ${address}
                    <div class="result-footer">
                        <div class="${CSS_CLASSES.METADATA}">${Utils.generateMetadataTags(result)}</div>
                        <div class="result-score">${Utils.formatScore(result.score)}</div>
                    </div>
                </div>
            `;
        },

        displayResults(results, enableMarkdown = true) {
            const container = UI.elements.search.results;
            container.innerHTML = results.length === 0
                ? `<div class="${CSS_CLASSES.EMPTY_STATE}">Tidak ada hasil ditemukan.</div>`
                : results.map((result) => this.renderResult(result, enableMarkdown)).join('');
        },

        showLoading(message = 'Mencari...') {
            UI.elements.search.results.innerHTML =
                `<div class="${CSS_CLASSES.LOADING}"><div class="${CSS_CLASSES.SPINNER}"></div>${Utils.escapeHtml(message)}</div>`;
        },

        showError(message) {
            UI.elements.search.results.innerHTML =
                `<div class="${CSS_CLASSES.ERROR}">${Utils.escapeHtml(message)}</div>`;
        },

        clear() {
            UI.elements.search.results.innerHTML =
                `<div class="${CSS_CLASSES.PLACEHOLDER}">${SEARCH_WELCOME_HTML}</div>`;
        },

        setInputEnabled(enabled) {
            const { input, button, maxResults } = UI.elements.search;
            input.disabled = !enabled;
            button.disabled = !enabled;
            maxResults.disabled = !enabled;
        }
    },

    forms: {
        getChatInput() {
            return UI.elements.chat.input.value.trim();
        },

        clearChatInput() {
            UI.elements.chat.input.value = '';
        },

        getSearchInput() {
            return UI.elements.search.input.value.trim();
        },

        getMaxResults() {
            const value = parseInt(UI.elements.search.maxResults.value, 10) || CONFIG.DEFAULT_MAX_RESULTS;
            return Math.max(1, Math.min(CONFIG.MAX_RESULTS_LIMIT, value));
        },

        isChatMarkdownEnabled() {
            return UI.elements.chat.markdownToggle.checked;
        },

        isSearchMarkdownEnabled() {
            return UI.elements.search.markdownToggle.checked;
        }
    },

    init() {
        this.cacheElements();
        this.loadPreferences();
        this.chat.clear();
        this.search.clear();
    },

    loadPreferences() {
        const { chat, search } = this.elements;
        chat.markdownToggle.checked = Utils.storage.get(STORAGE_KEYS.CHAT_MARKDOWN, true);
        search.markdownToggle.checked = Utils.storage.get(STORAGE_KEYS.SEARCH_MARKDOWN, true);
    }
};
