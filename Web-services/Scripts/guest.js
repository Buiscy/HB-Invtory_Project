const chat_history = document.getElementById("chat_history");
const given_input = document.getElementById("query");
const send_query = document.getElementById("send_message");
let pending_query = false;


async function get_query(event) {
    event.preventDefault();

    if (pending_query) {
        return;
    }
    const message = given_input.value.trim();

    if (message === "") {
        return;
    }

    pending_query = true;
    history_append(message, "human");
    console.log(message);

    let dots = 0;
    const response = history_append("Checking inventory", "ai")
    const loading_timer = setInterval(() => {
        dots = (dots + 1) % 4;
        response.textContent = "Checking inventory" + ".".repeat(dots);
    }, 400);

    try {
        const answer = await get_response(message);
        format_ai_response(response, answer);
        given_input.value = "";
    }
    catch (error) {
        console.log(error);
        response.textContent = "Could not pass Query. Please repeat"
    }
    finally {
        clearInterval(loading_timer);
        chat_history.scrollTop = chat_history.scrollHeight;
        pending_query = false;
    }
    
}

async function get_response(passed) {

    const payload = {
                question: passed
            };

    const server_response = await fetch("http://127.0.0.1:5002/api/v1/query", {
        method: "POST",
        headers: {
            "content-type": "application/json"
        },

        body: JSON.stringify(payload)
    });
    if (!server_response.ok) {
        throw new Error("AI service returned an error")
    };

    const ai_response = await server_response.json();


    const full_response = ai_response.answer;
    return full_response;
}

function history_append (message, sender) {

    const message_element = document.createElement("div");

    message_element.textContent = message;
    message_element.classList.add("chat_message", sender);

    chat_history.append(message_element)
    chat_history.scrollTop = chat_history.scrollHeight;
    return message_element;

}

function format_ai_response(element, message) {
    element.textContent = "";

    const parts = message.split("**");

    for (let i = 0; i < parts.length; i++) {
        if (i % 2 === 0) {
            element.append(parts[i])
        }
        else if ( i === parts.length - 1) {
            element.append("**" + parts[i]);
        }
        else {
            const bold_text = document.createElement("strong");
            bold_text.textContent = parts[i];
            element.append(bold_text);
        }
    }

}

send_query.addEventListener("submit", get_query);