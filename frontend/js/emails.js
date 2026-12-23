
let allEmails = [];

async function loadEmails() {

    const emailList = document.getElementById("emailList");

    try {

        const response = await fetch("/emails", {
            credentials: "include"
        });

        const data = await response.json();

        if (!response.ok) {
            emailList.textContent = data.message || "Unable to load emails.";
            return;
        }

        allEmails = data.emails || [];

        displayEmails(allEmails);

    } catch (error) {

        console.error(error);
        emailList.textContent = "Unable to connect to server.";

    }
}


function displayEmails(emails) {

    const emailList = document.getElementById("emailList");

    emailList.innerHTML = "";

    if (emails.length === 0) {
        emailList.innerHTML = "<p>No emails found.</p>";
        return;
    }

    emails.forEach((email, index) => {

        const card = document.createElement("div");
        card.className = "email-card";

        const priorityClass =
            `priority-${(email.priority || "low").toLowerCase()}`;

        const sender = document.createElement("p");
        sender.textContent = `From: ${email.sender || "Unknown"}`;

        const subject = document.createElement("h3");
        subject.textContent = email.subject || "No Subject";

        const meta = document.createElement("div");
        meta.className = "email-meta";

        const category = document.createElement("span");
        category.className = "email-badge";
        category.textContent = email.category || "Uncategorized";

        const priority = document.createElement("span");
        priority.className = `email-badge ${priorityClass}`;
        priority.textContent = email.priority || "Unknown";

        meta.append(category, priority);

        const summary = document.createElement("p");
        summary.textContent =
            email.summary || "No summary available.";

        const relevance = document.createElement("p");
        relevance.textContent =
            `Relevance Score: ${email.relevance_score ?? "N/A"}`;

        const action = document.createElement("p");
        action.textContent = email.action_required
            ? "Action Required"
            : "No Action Required";

        // Entity extraction button
        const extractButton = document.createElement("button");
        extractButton.textContent = "Extract Details";
        extractButton.className = "primary-btn";

        const resultBox = document.createElement("div");
        resultBox.className = "entity-result";
        resultBox.style.marginTop = "15px";

        extractButton.addEventListener("click", () => {
            extractEmailDetails(email, resultBox, extractButton);
        });

        card.append(
            sender,
            subject,
            meta,
            summary,
            relevance,
            action,
            extractButton,
            resultBox
        );

        emailList.appendChild(card);

    });

}


// Extract entities from an individual email
async function extractEmailDetails(email, resultBox, button) {

    button.disabled = true;
    button.textContent = "Extracting...";

    resultBox.textContent = "Analyzing email with AI...";

    try {

        const emailContent = `
Sender: ${email.sender || "Unknown"}
Subject: ${email.subject || "No Subject"}

Email Content:
${email.body || email.email_body || email.content || email.snippet || email.summary || ""}
`;

        const response = await fetch("/extract-entities", {

            method: "POST",

            headers: {
                "Content-Type": "application/json"
            },

            credentials: "include",

            body: JSON.stringify({
                email: emailContent
            })

        });

        const data = await response.json();

        if (!response.ok || !data.success) {
            throw new Error(data.message || "Extraction failed.");
        }

        displayEntityResults(data.entities, resultBox);

        button.textContent = "Extract Again";

    } catch (error) {

        console.error("Entity extraction error:", error);

        resultBox.textContent = "Error: " + error.message;

        button.textContent = "Try Again";

    } finally {

        button.disabled = false;

    }

}


// Display extracted information
function displayEntityResults(entities, resultBox) {

    resultBox.innerHTML = "";

    const heading = document.createElement("h4");
    heading.textContent = "AI Extracted Information";

    resultBox.appendChild(heading);

    const fields = [
        ["Person Names", entities.person_names],
        ["Organizations", entities.organization_names],
        ["Dates / Deadlines", entities.dates],
        ["Reference Numbers", entities.reference_numbers],
        ["Requested Actions", entities.requested_actions],
        ["Amounts", entities.amounts]
    ];

    fields.forEach(([label, values]) => {

        const row = document.createElement("p");

        row.textContent =
            `${label}: ${
                Array.isArray(values) && values.length
                    ? values.join(", ")
                    : "Not found"
            }`;

        resultBox.appendChild(row);

    });

}


function filterEmails() {

    const search =
        document.getElementById("searchInput").value.toLowerCase();

    const priority =
        document.getElementById("priorityFilter").value;

    const category =
        document.getElementById("categoryFilter").value;

    const filtered = allEmails.filter(email => {

        const matchesSearch =
            (email.subject || "").toLowerCase().includes(search) ||
            (email.sender || "").toLowerCase().includes(search) ||
            (email.summary || "").toLowerCase().includes(search);

        const matchesPriority =
            priority === "All" || email.priority === priority;

        const matchesCategory =
            category === "All" || email.category === category;

        return matchesSearch && matchesPriority && matchesCategory;

    });

    displayEmails(filtered);

}


document.getElementById("searchInput")
    .addEventListener("input", filterEmails);

document.getElementById("priorityFilter")
    .addEventListener("change", filterEmails);

document.getElementById("categoryFilter")
    .addEventListener("change", filterEmails);

loadEmails();
