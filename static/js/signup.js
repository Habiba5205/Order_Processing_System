function showError(message) {
    const errorMessage = document.getElementById('errorMessage');
    if (!errorMessage) return;

    errorMessage.innerText = message;
    errorMessage.style.color = "#c20000";
    errorMessage.hidden = false;

    setTimeout(() => {
        errorMessage.innerText = "";
        errorMessage.hidden = true;
    }, 5000);
}

const signupForm = document.getElementById('signupForm');

if (signupForm) {
    signupForm.addEventListener('submit',  function (e) {
        //e.preventDefault();

        const password = document.getElementById('password').value;
        const confirmPassword = document.getElementById('confirmPassword').value;

        if (password !== confirmPassword) {
            e.preventDefault();
            showError("Passwords do not match.");
            return;
        }
  /*
        const formData = {
            username: document.getElementById('username').value.trim(),
            password: password,
            fname: document.getElementById('fname').value.trim(),
            lname: document.getElementById('lname').value.trim(),
            email: document.getElementById('email').value.trim(),
            phone: document.getElementById('phone').value.trim(),
            address: document.getElementById('address').value.trim()
        };

        try {
            const response = await fetch('/signup', { // Change back to '/' if your backend uses '/'
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(formData)
            });

            const result = await response.json();

            if (response.ok) {
                window.location.href = '/catalog/login/';
            } else {
                showError(result.message || "Signup failed.");
            }
        } catch (error) {
            console.error("Signup error:", error);
            showError("Unable to connect to the server. Please try again.");
        }
     */
    });
    
}

