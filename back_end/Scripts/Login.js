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
    try {
        const login_result = await payload(user, password);
        

        //checking login results
        if (login_result.ok){
            const user_results = await get_user(login_result.token);

            if (!user_results.ok) {
                log_status_display(4);
                return;
            }
            else if (user_results.ok) {
                sessionStorage.setItem("token", login_result.token);
                log_status_display(3);

                if(user_results.role === "admin"){
                    console.log("Admin workspace");
                    window.location.href = "admin.html"
                }
                else if(user_results.role === "common"){
                    console.log("User workspace");
                    window.location.href = "user.html"
                };
            }
        }   
        else {
            log_status_display(4);
        }
    }
    catch (error) {
        console.error("Login connection failed:", error)
        log_status_display(5);
    }

}

//for updating login status display quickly in a call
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
    if (type ===5) {
        status_login.textContent = "Unable to connect to the server. Please try again.";
    }
}


//server payloading function to check infomation
async function payload (user, password){
    const credentials = new URLSearchParams({
        username: user,
        password: password
    });
    //to send payloaded credentials to server
    const server_payload = await fetch("http://localhost:8000/auth/login", {
        method: "POST",
        headers: {
            "content-type": "application/x-www-form-urlencoded"
        },
        body: credentials
    });

    //check return is not false
    if (!server_payload.ok) {
        return {
            ok: false,
            status: server_payload.status
        }
    }
    //gather both returned role and user as well as server status to confirm.
    const attempt = await server_payload.json();
    return {
        ok: server_payload.ok,
        status: server_payload.status,
        token: attempt.access_token
    };

}

async function get_user(token) {
    const server_response = await fetch("http://localhost:8000/me", {
        method: "GET",
        headers: {
            "Authorization": "Bearer " + token
        }
    });
    if (!server_response.ok) {
        return {
        ok: false,
        status: server_response.status
            };
    }
    else if (server_response.ok) {
        const return_payload = await server_response.json();
        return {
            ok: server_response.ok,
            status: server_response.status,
            id: return_payload.id,
            role: return_payload.role,
            name: return_payload.name,
            branch_id: return_payload.branch_id
        }
    }
}

login.addEventListener("submit", login_attempt);