
// ================= LOGIN =================

const loginForm = document.getElementById("loginForm");

if (loginForm) {

    loginForm.addEventListener("submit", async function(event) {

        event.preventDefault();

        const email = document.getElementById("email").value;
        const password = document.getElementById("password").value;
        const message = document.getElementById("message");
        const loginBtn = document.getElementById("loginBtn");

        loginBtn.disabled = true;
        loginBtn.textContent = "Logging in...";
        message.textContent = "";

        try {

            const response = await fetch("/login", {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                credentials: "include",
                body: JSON.stringify({ email, password })
            });

            const data = await response.json();

            console.log("Login status:", response.status);
            console.log("Login response:", data);

            if (response.ok && data.success) {
                message.style.color = "green";
                message.textContent = "Login successful!";
                window.location.href = "dashboard.html";
            } else {
                message.style.color = "red";
                message.textContent = data.message || "Invalid login credentials.";
            }

        } catch (error) {
            console.error(error);
            message.style.color = "red";
            message.textContent = "Unable to connect to server.";
        }

        loginBtn.disabled = false;
        loginBtn.textContent = "Login";

    });

}


// ================= REGISTRATION =================

const registerForm = document.getElementById("registerForm");

if (registerForm) {

    registerForm.addEventListener("submit", async function(event) {

        event.preventDefault();

        const name = document.getElementById("name").value;
        const email = document.getElementById("email").value;
        const password = document.getElementById("password").value;

        const message = document.getElementById("message");
        const registerBtn = document.getElementById("registerBtn");

        registerBtn.disabled = true;
        registerBtn.textContent = "Creating account...";
        message.textContent = "";

        try {

            const response = await fetch("/register", {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                credentials: "include",
                body: JSON.stringify({ name, email, password })
            });

            const data = await response.json();

            console.log("Registration status:", response.status);
            console.log("Registration response:", data);

            if (response.ok && data.success) {

                message.style.color = "green";
                message.textContent = "Registration successful! Please login.";

                registerForm.reset();

            } else {

                message.style.color = "red";
                message.textContent = data.message || "Registration failed.";

            }

        } catch (error) {

            console.error(error);
            message.style.color = "red";
            message.textContent = "Unable to connect to server.";

        }

        registerBtn.disabled = false;
        registerBtn.textContent = "Create Account";

    });

}
