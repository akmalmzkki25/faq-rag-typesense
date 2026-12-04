const Utils = {
    initMarkdown() {
        marked.setOptions(MARKDOWN_CONFIG);
    },

    // Model output is rendered as markdown and sanitized before it reaches the DOM.
    renderMarkdown(text, enableMarkdown = true) {
        if (!enableMarkdown) {
            return this.escapeHtml(text);
        }

        try {
            const clean = DOMPurify.sanitize(marked.parse(text), SANITIZE_CONFIG);
            return `<div class="${CSS_CLASSES.MARKDOWN_CONTENT}">${clean}</div>`;
        } catch (error) {
            console.error('Markdown rendering failed:', error);
            return this.escapeHtml(text);
        }
    },

    escapeHtml(text) {
        const div = document.createElement('div');
        div.textContent = text ?? '';
        return div.innerHTML;
    },

    // `html` must already be escaped or sanitized; use `text` for raw strings.
    createElement(tag, { className, html, text } = {}) {
        const element = document.createElement(tag);
        if (className) element.className = className;
        if (html !== undefined) element.innerHTML = html;
        if (text !== undefined) element.textContent = text;
        return element;
    },

    validateInput(value, { maxLength = 1000 } = {}) {
        const trimmed = (value || '').trim();

        if (trimmed.length === 0) {
            return { valid: false, message: 'Input tidak boleh kosong' };
        }
        if (trimmed.length > maxLength) {
            return { valid: false, message: `Maksimal ${maxLength} karakter` };
        }
        return { valid: true, value: trimmed };
    },

    scrollToBottom(element) {
        if (element) {
            element.scrollTop = element.scrollHeight;
        }
    },

    showNotification(message, type = 'info', duration = CONFIG.NOTIFICATION_MS) {
        const notification = this.createElement('div', {
            className: `notification notification-${type}`,
            text: message
        });
        document.body.appendChild(notification);
        setTimeout(() => notification.remove(), duration);
        return notification;
    },

    generateMetadataTags(result) {
        const tags = [
            ['🏥', result.hospital_name],
            ['📍', result.city],
            ['🗺️', result.province],
            ['📋', result.source]
        ];

        return tags
            .filter(([, value]) => value)
            .map(([icon, value]) => `<span class="${CSS_CLASSES.TAG}">${icon} ${this.escapeHtml(value)}</span>`)
            .join('');
    },

    // Typesense text_match scores are large integers; bucket them into a 5-star scale.
    formatScore(score) {
        if (!score) return 'N/A';
        if (score > 1e15) return '★★★★★';
        if (score > 1e10) return '★★★★☆';
        if (score > 1e5) return '★★★☆☆';
        return '★★☆☆☆';
    },

    storage: {
        set(key, value) {
            try {
                localStorage.setItem(key, JSON.stringify(value));
            } catch (error) {
                console.error('Failed to save preference:', error);
            }
        },

        get(key, defaultValue = null) {
            try {
                const item = localStorage.getItem(key);
                return item === null ? defaultValue : JSON.parse(item);
            } catch (error) {
                console.error('Failed to read preference:', error);
                return defaultValue;
            }
        }
    }
};
