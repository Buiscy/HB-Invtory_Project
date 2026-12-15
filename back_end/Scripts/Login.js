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
    
    //checking login results
    if (login_result.ok){
        log_status_display(3);

        if(login_result.role === "admin"){
            console.log("Admin workspace");
            window.location.href = "admin.html"
        }
        else if(login_result.role === "common"){
            console.log("User workspace");
            window.location.href = "user.html"
        };


    }   else {
        log_status_display(4);

    };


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
}


//server payloading function to check infomation
async function payload (user, password){
    const credentials = {
        username: user,
        password: password
    };
    //to send payloaded credentials to server
    const server_payload = await fetch("/location", {
        method: "POST",
        headers: {
            "content-type": "application/json"
        },
        body: JSON.stringify(credentials)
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
        role: attempt.role,
        user: attempt.user
    };

}

login.addEventListener("submit", login_attempt);