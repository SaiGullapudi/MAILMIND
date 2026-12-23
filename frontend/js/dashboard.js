
async function loadDashboard() {

    const message = document.getElementById("dashboardMessage");

    try {
        const response = await fetch("/emails", {
            credentials: "include"
        });

        const data = await response.json();

        if (!response.ok) {
            message.textContent = data.message || "Unable to load dashboard.";
            return;
        }

        const emails = data.emails || [];

        // Total emails
        document.getElementById("totalEmails").textContent =
            emails.length;

        // High and critical priority
        document.getElementById("highPriority").textContent =
            emails.filter(email =>
                ["High", "Critical"].includes(email.priority)
            ).length;

        // Emails requiring action
        document.getElementById("actionRequired").textContent =
            emails.filter(email =>
                email.action_required === true
            ).length;

        // Emails with AI analysis
        document.getElementById("analyzedEmails").textContent =
            emails.filter(email =>
                email.summary && email.summary.trim() !== ""
            ).length;

        message.textContent = "";

    } catch (error) {

        console.error("Dashboard error:", error);
        message.textContent = "Unable to connect to backend.";

    }
    await loadImportantMessages();
}


// Gmail synchronization
const syncBtn = document.getElementById("syncBtn");

if (syncBtn) {

    syncBtn.addEventListener("click", async function () {

        const message = document.getElementById("dashboardMessage");

        syncBtn.disabled = true;
        syncBtn.textContent = "Syncing...";

        message.textContent = "Fetching and analyzing your emails. Please wait.";

        try {

            const response = await fetch("/sync-emails", {
                method: "POST",
                credentials: "include"
            });

            const data = await response.json();

            message.textContent = data.message || "Synchronization completed.";

            if (response.ok && data.success) {

                await loadDashboard();

                // Refresh inbox data if available
                if (typeof loadEmails === "function") {
                    await loadEmails();
                }

                message.textContent =
                    `Successfully synchronized ${data.emails_fetched} emails.`;

            }

        } catch (error) {

            console.error("Sync error:", error);
            message.textContent = "Email synchronization failed.";

        } finally {

            syncBtn.disabled = false;
            syncBtn.textContent = "↻ Sync Gmail";

        }

    });

}


// Logout
async function logoutUser() {

    try {

        await fetch("/logout", {
            method: "POST",
            credentials: "include"
        });

    } catch (error) {

        console.error("Logout error:", error);

    }

    window.location.href = "/";

}


// Sidebar logout button
const logoutBtn = document.getElementById("logoutBtn");

if (logoutBtn) {
    logoutBtn.addEventListener("click", logoutUser);
}


// Settings logout button
const settingsLogoutBtn =
    document.getElementById("settingsLogoutBtn");

if (settingsLogoutBtn) {
    settingsLogoutBtn.addEventListener("click", logoutUser);
}


// Load dashboard initially
loadDashboard();


const composeForm = document.getElementById("composeForm");

if (composeForm) {
    composeForm.addEventListener("submit", async (event) => {
        event.preventDefault();

        const to = document.getElementById("composeTo").value.trim();
        const subject = document.getElementById("composeSubject").value.trim();
        const body = document.getElementById("composeBody").value.trim();

        const message = document.getElementById("composeMessage");
        const sendButton = composeForm.querySelector('button[type="submit"]');

        sendButton.disabled = true;
        sendButton.textContent = "Sending...";
        message.textContent = "Sending email...";

        try {
            const response = await fetch("/send-email", {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                credentials: "include",
                body: JSON.stringify({ to, subject, body })
            });

            const data = await response.json();

            message.textContent = data.message || "Unable to send email.";

            if (response.ok && data.success) {
                composeForm.reset();
            }

        } catch (error) {
            console.error("Send email error:", error);
            message.textContent = "Could not connect to server.";

        } finally {
            sendButton.disabled = false;
            sendButton.textContent = "Send Email ➤";
        }
    });
}


const params = new URLSearchParams(window.location.search);
const gmailStatus = params.get("gmail");

if (gmailStatus === "success") {
    alert("Gmail connected successfully!");
} else if (gmailStatus === "cancelled") {
    alert("Gmail authorization was cancelled.");
} else if (gmailStatus === "error") {
    alert("Gmail connection failed. Please try again.");
}

if (gmailStatus) {
    window.history.replaceState({}, document.title, "/dashboard.html");
}


async function loadSentEmails() {
    const container = document.getElementById("sentContent");

    if (!container) return;

    container.innerHTML = "<p>Loading sent emails...</p>";

    try {
        const response = await fetch("/sent-emails", {
            credentials: "include"
        });

        const data = await response.json();

        if (!response.ok || !data.success) {
            container.textContent =
                data.message || "Unable to load sent emails.";
            return;
        }

        container.innerHTML = "";

        if (data.sent_emails.length === 0) {
            container.innerHTML = "<p>No sent emails found.</p>";
            return;
        }

        data.sent_emails.forEach(email => {
            const card = document.createElement("div");
            card.className = "email-card";

            const recipient = document.createElement("p");
            recipient.textContent = "To: " + (email.to || "Unknown");

            const subject = document.createElement("h3");
            subject.textContent = email.subject || "(No Subject)";

            const snippet = document.createElement("p");
            snippet.textContent = email.snippet || "No preview available.";

            const date = document.createElement("small");

            if (email.date) {
                const parsedDate = new Date(email.date);
                date.textContent = isNaN(parsedDate)
                    ? email.date
                    : parsedDate.toLocaleString();
            }

            card.append(recipient, subject, snippet, date);
            container.appendChild(card);
        });

    } catch (error) {
        console.error("Sent emails error:", error);
        container.textContent = "Unable to connect to server.";
    }
}


let editingDraftId = null;

// Save or update a draft
const saveDraftBtn = document.getElementById("saveDraftBtn");

if (saveDraftBtn) {
    saveDraftBtn.addEventListener("click", async () => {

        const recipient = document.getElementById("composeTo").value.trim();
        const subject = document.getElementById("composeSubject").value.trim();
        const body = document.getElementById("composeBody").value.trim();

        const message = document.getElementById("composeMessage");

        saveDraftBtn.disabled = true;
        message.textContent = "Saving draft...";

        try {
            const url = editingDraftId
                ? `/drafts/${editingDraftId}`
                : "/drafts";

            const response = await fetch(url, {
                method: editingDraftId ? "PUT" : "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                credentials: "include",
                body: JSON.stringify({
                    recipient,
                    subject,
                    body
                })
            });

            const data = await response.json();

            message.textContent = data.message || "Unable to save draft.";

            if (response.ok && data.success) {
                editingDraftId = null;
                document.getElementById("composeForm").reset();
                loadDrafts();
            }

        } catch (error) {
            console.error(error);
            message.textContent = "Unable to connect to server.";
        } finally {
            saveDraftBtn.disabled = false;
        }
    });
}


// Load saved drafts
async function loadDrafts() {

    const container = document.getElementById("draftContent");

    if (!container) return;

    container.innerHTML = "<p>Loading drafts...</p>";

    try {
        const response = await fetch("/drafts", {
            credentials: "include"
        });

        const data = await response.json();

        if (!response.ok || !data.success) {
            container.textContent = data.message || "Unable to load drafts.";
            return;
        }

        container.innerHTML = "";

        if (data.drafts.length === 0) {
            container.innerHTML = "<p>No saved drafts found.</p>";
            return;
        }

        data.drafts.forEach(draft => {

            const card = document.createElement("div");
            card.className = "email-card";

            const recipient = document.createElement("p");
            recipient.textContent = "To: " + (draft.recipient || "Not specified");

            const subject = document.createElement("h3");
            subject.textContent = draft.subject || "(No Subject)";

            const body = document.createElement("p");
            body.textContent = draft.body || "(Empty draft)";

            const editButton = document.createElement("button");
            editButton.textContent = "Edit";

            editButton.addEventListener("click", () => {
                editingDraftId = draft.draft_id;

                document.getElementById("composeTo").value = draft.recipient || "";
                document.getElementById("composeSubject").value = draft.subject || "";
                document.getElementById("composeBody").value = draft.body || "";

                document.querySelector('[data-view="compose"]').click();
            });

            const deleteButton = document.createElement("button");
            deleteButton.textContent = "Delete";

            deleteButton.addEventListener("click", async () => {

                if (!confirm("Delete this draft?")) return;

                const deleteResponse = await fetch(
                    `/drafts/${draft.draft_id}`,
                    {
                        method: "DELETE",
                        credentials: "include"
                    }
                );

                const deleteData = await deleteResponse.json();

                if (deleteResponse.ok && deleteData.success) {
                    loadDrafts();
                } else {
                    alert(deleteData.message || "Unable to delete draft.");
                }
            });

            card.append(recipient, subject, body, editButton, deleteButton);
            container.appendChild(card);
        });

    } catch (error) {
        console.error(error);
        container.textContent = "Unable to connect to server.";
    }
}


// Load Outbox emails

async function loadOutbox() {

    const container = document.getElementById("outboxContent");

    if (!container) return;

    container.innerHTML = "<p>Loading Outbox...</p>";

    try {
        const response = await fetch("/outbox", {
            credentials: "include"
        });

        const data = await response.json();

        if (!response.ok || !data.success) {
            container.textContent =
                data.message || "Unable to load Outbox.";
            return;
        }

        container.innerHTML = "";

        if (data.outbox.length === 0) {
            container.innerHTML = "<p>No emails in Outbox.</p>";
            return;
        }

        data.outbox.forEach(email => {

            const card = document.createElement("div");
            card.className = "email-card";

            const recipient = document.createElement("p");
            recipient.textContent = "To: " + email.recipient;

            const subject = document.createElement("h3");
            subject.textContent = email.subject || "(No Subject)";

            const body = document.createElement("p");
            body.textContent = email.body || "";

            const status = document.createElement("span");
            status.className =
                "email-badge priority-" + email.status;
            status.textContent =
                email.status.toUpperCase();

            const date = document.createElement("small");
            date.textContent = email.created_at
                ? new Date(email.created_at).toLocaleString()
                : "";

            card.append(recipient, subject, body, status, date);

            // Retry button for failed emails
            if (email.status === "failed") {

                const retryBtn = document.createElement("button");

                retryBtn.textContent = "Retry";
                retryBtn.className = "retry-btn";

                retryBtn.addEventListener("click", async () => {

                    if (!confirm(
                        "Retry sending this email? Check Gmail Sent first to avoid duplicate emails."
                    )) {
                        return;
                    }

                    retryBtn.disabled = true;
                    retryBtn.textContent = "Retrying...";

                    try {

                        const retryResponse = await fetch(
                            `/outbox/${email.outbox_id}/retry`,
                            {
                                method: "POST",
                                credentials: "include"
                            }
                        );

                        const retryData = await retryResponse.json();

                        alert(
                            retryData.message ||
                            "Retry operation completed."
                        );

                        await loadOutbox();

                    } catch (error) {

                        console.error("Retry error:", error);

                        alert("Unable to retry email.");

                        retryBtn.disabled = false;
                        retryBtn.textContent = "Retry";
                    }
                });

                card.appendChild(retryBtn);
            }

            // Show error message if available
            if (email.error_message) {

                const error = document.createElement("p");
                error.textContent =
                    "Error: " + email.error_message;

                card.appendChild(error);
            }

            container.appendChild(card);
        });

    } catch (error) {

        console.error("Outbox error:", error);

        container.textContent =
            "Unable to connect to server.";
    }
}


async function loadImportantMessages() {

    const container = document.getElementById("dashboardDeadlines");

    if (!container) return;

    container.innerHTML = "<p>Loading important messages...</p>";

    try {

        const response = await fetch("/important-messages", {
            credentials: "include"
        });

        const data = await response.json();

        if (!response.ok || !data.success) {
            container.textContent =
                data.message || "Unable to load important messages.";
            return;
        }

        container.innerHTML = "";

        if (data.important_messages.length === 0) {
            container.innerHTML =
                "<p class='empty-state'>No important messages found.</p>";
            return;
        }

        data.important_messages.forEach(email => {

            const card = document.createElement("div");
            card.className = "important-email-card";

            const subject = document.createElement("h3");
            subject.textContent = email.subject || "(No Subject)";

            const sender = document.createElement("p");
            sender.textContent = "From: " + email.sender;

            const priority = document.createElement("span");
            priority.className =
                "email-badge priority-" + email.priority.toLowerCase();

            priority.textContent = email.priority;

            const reason = document.createElement("p");
            reason.textContent =
                email.important_reason || "Important email.";

            const deadline = document.createElement("p");

            if (email.deadline) {

                const parsedDate = new Date(email.deadline);

                deadline.textContent = "Deadline: " +
                    (isNaN(parsedDate)
                        ? email.deadline
                        : parsedDate.toLocaleDateString());

                deadline.style.fontWeight = "bold";

            } else {

                deadline.textContent = "No deadline specified";
            }

            card.append(
                subject,
                sender,
                priority,
                reason,
                deadline
            );

            container.appendChild(card);

        });

    } catch (error) {

        console.error("Important messages error:", error);

        container.textContent =
            "Unable to connect to server.";
    }
}

