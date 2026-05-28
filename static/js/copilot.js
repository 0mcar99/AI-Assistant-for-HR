document.addEventListener('DOMContentLoaded', () => {
    const chatForm = document.getElementById('chatForm');
    const userInput = document.getElementById('userInput');
    const chatMessages = document.getElementById('chatMessages');
    const thinkingIndicator = document.getElementById('thinkingIndicator');
    const token = localStorage.getItem('jwt_token');

    if (!token) {
        window.location.href = 'login.html';
        return;
    }

    const appendMessage = (text, sender) => {
        const msgDiv = document.createElement('div');
        msgDiv.className = `feedback-msg feedback-${sender}`;
        msgDiv.style.maxWidth = '80%';
        msgDiv.style.alignSelf = sender === 'ai' ? 'flex-start' : 'flex-end';
        msgDiv.innerHTML = `
            <div style="font-size: 0.75rem; color: var(--text-secondary); margin-bottom: 4px;">${sender === 'ai' ? 'HR Copilot' : 'You'}</div>
            ${text.replace(/\n/g, '<br>')}
        `;
        chatMessages.appendChild(msgDiv);
        chatMessages.scrollTop = chatMessages.scrollHeight;
    };

    window.sendSuggestion = (text) => {
        userInput.value = text;
        chatForm.dispatchEvent(new Event('submit'));
    };

    chatForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        const message = userInput.value.trim();
        if (!message) return;

        // User message
        appendMessage(message, 'hr');
        userInput.value = '';
        
        // Show thinking
        thinkingIndicator.style.display = 'block';

        try {
            const data = await apiCall('/hr-copilot', {
                method: 'POST',
                body: JSON.stringify({ message })
            });

            thinkingIndicator.style.display = 'none';

            if (data) {
                appendMessage(data.response, 'ai');
                if (window.speakText) window.speakText(data.response);
            }
        } catch (error) {
            thinkingIndicator.style.display = 'none';
            const errorMsg = error.message || 'Error connects to server. Please ensure the backend is running.';
            appendMessage(errorMsg, 'ai');
            console.error(error);
        }
    });

    // Profile handling 
    const user = JSON.parse(localStorage.getItem('currentUser') || '{}');
    if (user.email) {
        if (document.getElementById('userEmail')) document.getElementById('userEmail').textContent = user.email;
        if (document.getElementById('userInitial')) document.getElementById('userInitial').textContent = user.email[0].toUpperCase();
    }
});
