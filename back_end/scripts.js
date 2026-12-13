const status_login = document.getElementById("log_stat");
const username_login = document.getElementById("user");
const password_login = document.getElementById("pass");
const login = document.getElementById("login");

async function login_attempt(event){
    event.preventDefault();

    const user = username_login.value.trim();
    const password = password_login.value;

    if (user === "" || password === ""){
        log_status_display(1);
        return;
    }
    log_status_display(2);
    const login_result = await payload(user, password);
    
    if (login_result.ok){
        log_status_display(3);
    }   else {
        log_status_display(4);
    };


}

function log_status_display(type){
    if(type === 1){
        status_login.textContent = "Please fill all fields";
    }
    if(type === 2){
        status_login.textContent = "Attempting  login...";
    }
    if(type === 3){
        status_login.textContent = "login successful";
    }
    if(type === 4){
        status_login.textContent = "Invalid details";
    }
}

async function payload (user, password){
    const credentials = {
        username: user,
        password: password
    };
    const server_payload = await fetch("/location", {
        method: "POST",
        headers: {
            "content-type": "application/json"
        },
        body: JSON.stringify(credentials)
    });

    if (!server_payload.ok) {
        return {
            ok: false,
            status: server_payload.status
        }
    }
    const attempt = server_payload;

    return attempt;

}

login.addEventListener("submit", login_attempt);