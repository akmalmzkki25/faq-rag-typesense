const API = {
    // Always resolves to { success, data?, error?, status }.
    async request(endpoint, options = {}) {
        const url = `${CONFIG.BASE_URL}${endpoint}`;
        const config = {
            ...options,
            headers: { 'Content-Type': 'application/json', ...options.headers }
        };

        try {
            const response = await fetch(url, config);
            const data = await response.json().catch(() => null);

            if (!response.ok) {
                return {
                    success: false,
                    error: this.errorMessage(data, response),
                    status: response.status
                };
            }
            return { success: true, data, status: response.status };
        } catch (error) {
            const message = error.name === 'AbortError'
                ? 'Connection timeout'
                : `Tidak dapat terhubung ke server di ${CONFIG.BASE_URL}`;
            console.error(`API request to ${endpoint} failed:`, error);
            return { success: false, error: message, status: 0 };
        }
    },

    // FastAPI returns a string detail for HTTPException and a list for validation errors.
    errorMessage(data, response) {
        const detail = data && data.detail;
        if (Array.isArray(detail)) {
            return detail.map((item) => item.msg).join('; ');
        }
        return detail || `HTTP ${response.status}: ${response.statusText}`;
    },

    async sendChat(question, maxResults = CONFIG.CHAT_MAX_RESULTS) {
        const validation = Utils.validateInput(question, { maxLength: CONFIG.MAX_QUESTION_LENGTH });
        if (!validation.valid) {
            return { success: false, error: validation.message };
        }

        return this.request(ENDPOINTS.CHAT, {
            method: 'POST',
            body: JSON.stringify({ question: validation.value, max_results: maxResults })
        });
    },

    async searchFAQ(query, maxResults = CONFIG.DEFAULT_MAX_RESULTS) {
        const validation = Utils.validateInput(query, { maxLength: CONFIG.MAX_QUERY_LENGTH });
        if (!validation.valid) {
            return { success: false, error: validation.message };
        }

        const params = new URLSearchParams({
            query: validation.value,
            max_results: String(maxResults)
        });
        return this.request(`${ENDPOINTS.SEARCH}?${params}`, { method: 'POST' });
    },

    async checkHealth(timeoutMs = CONFIG.HEALTH_TIMEOUT_MS) {
        const controller = new AbortController();
        const timeoutId = setTimeout(() => controller.abort(), timeoutMs);
        try {
            return await this.request(ENDPOINTS.HEALTH, { method: 'GET', signal: controller.signal });
        } finally {
            clearTimeout(timeoutId);
        }
    }
};
