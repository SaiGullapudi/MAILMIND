let recognition;
let isListening = false;

const SpeechRecognition =
    window.SpeechRecognition || window.webkitSpeechRecognition;

if (SpeechRecognition) {

    recognition = new SpeechRecognition();

    recognition.lang = "en-IN";
    recognition.continuous = false;
    recognition.interimResults = false;

    recognition.onstart = function () {

        isListening = true;

        document.getElementById("voiceStatus").textContent =
            "🎙 Listening... Speak your command.";

    };

    recognition.onresult = async function (event) {

        const transcript =
            event.results[0][0].transcript;

        document.getElementById("voiceOutput").textContent =
            "You said: " + transcript;

        document.getElementById("voiceStatus").textContent =
            "Understanding your command...";

        console.log("Voice command:", transcript);

        try {

            const response = await fetch("/process-voice", {

                method: "POST",

                headers: {
                    "Content-Type": "application/json"
                },

                credentials: "include",

                body: JSON.stringify({
                    command: transcript
                })

            });

            const data = await response.json();

            if (!response.ok || !data.success) {

                throw new Error(
                    data.message || "Command processing failed."
                );

            }

            document.getElementById("voiceOutput").textContent =
                "You said: " + transcript +
                "\n\nGemini understood:\n" +
                JSON.stringify(data.command, null, 2);

            document.getElementById("voiceStatus").textContent =
                "✓ Command understood successfully!";

            console.log("Gemini response:", data.command);

        } catch (error) {

            console.error("Voice API error:", error);

            document.getElementById("voiceStatus").textContent =
                "Error: " + error.message;

        }

    };

    recognition.onerror = function (event) {

        document.getElementById("voiceStatus").textContent =
            "Microphone error: " + event.error;

    };

    recognition.onend = function () {

        isListening = false;

    };

} else {

    console.error("Speech recognition is not supported.");

}

function startVoiceAssistant() {

    if (!recognition) {

        alert("Please use Google Chrome.");

        return;

    }

    if (!isListening) {

        recognition.start();

    }

}