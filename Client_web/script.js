const response = document.getElementById("ai_rep");
const prev_mes = document.getElementById("hum_mes");
const given_input = document.getElementById("query");
const send_query = document.getElementById("send_message");


async function get_query(event) {
    event.preventDefault();

    const message = given_input.value.trim();

    if (message === "") {
        return;
    }

    prev_mes.textContent = message;
    console.log(message);

    response.textContent = await get_response(message);
    
    given_input.value = "";
}

async function get_response(passed) {
    const ai_tag = "Agent received: ";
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
    const ai_response = await server_response.json();


    const full_response = ai_tag + ai_response.answer;
    return full_response;
}

send_query.addEventListener("submit", get_query);