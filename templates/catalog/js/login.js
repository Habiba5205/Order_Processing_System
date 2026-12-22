const loginForm = document.getElementById('loginForm');

if (loginForm) {
    loginForm.addEventListener('submit', async function (event) {
        event.preventDefault();

        const username = document.getElementById('username').value.trim();
        const password = document.getElementById('password').value;

        try {
            const response = await fetch('/login', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ username, password })
            });

            const data = await response.json();

            if (response.ok && data.status === 'success') {
                window.location.href = data.redirect_url;
            } else {
                showError(data.message || "Invalid username or password.");
            }
        } catch (error) {
            console.error("Login error:", error);
            showError("Cannot connect to the server. Please check your internet or try again later.");
        }
    });
}