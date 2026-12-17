//Hidden elements
const reveal_buttons = document.getElementById("hidden_user_buttons");
const reveal_branch = document.getElementById("hidden_branch_change");
const reveal_pass = document.getElementById("hidden_password_change");
const reveal_status = document.getElementById("hidden_status_change");

//option elements
const password_box = document.getElementById("password_change");
const branch_box = document.getElementById("branch_change");

const branch_option = document.getElementById("Change_branch");
const password_option = document.getElementById("Change_password");
const status_option = document.getElementById("Change_status");

// Containers
const user_table = document.getElementById("user_table");
const creation_form = document.getElementById("creation");
const password_form = document.getElementById("password_change_form");
const branch_form = document.getElementById("branch_change_form");


//assignment
const branch_assign = document.getElementById("branch_assignment");
const user_assign = document.getElementById("user_assignment");
const password_assign = document.getElementById("password_assignment");
const status_active = document.getElementById("status_active");
const status_inactive = document.getElementById("status_inactive");


//reassignment
const branch_reassign = document.getElementById("branch_change");
const user_reassign = document.getElementById("exist_user");
const password_reassign = document.getElementById("password_change");

//buttons
const logout = document.getElementById("log_out");

//data fetch
let data_cache = null

//token
const session = sessionStorage.getItem("token");


function reveal_options(event) {

    password_box.value = "";
    branch_box.value = "";
    if (event.currentTarget.id === user_reassign.id) {
        reveal_buttons.hidden = false;
        reveal_status.hidden = true;
        reveal_branch.hidden = true;
        reveal_pass.hidden = true;
    }

    else if (event.currentTarget.id === status_option.id) {
        reveal_status.hidden = false;
        reveal_branch.hidden = true;
        reveal_pass.hidden = true;
    }

    else if (event.currentTarget.id === password_option.id) {
        reveal_status.hidden = true;
        reveal_branch.hidden = true;
        reveal_pass.hidden = false;
    }

    else if (event.currentTarget.id === branch_option.id) {
        reveal_status.hidden = true;
        reveal_branch.hidden = false;
        reveal_pass.hidden = true;
    }

    else {
        return;
    }
}

function populate_table() {
    
    const data = data_cache;
    user_table.textContent ="";

    for (const user of data.users) {
        const row = document.createElement("tr");

        const id_cell = document.createElement("td");
        const name_cell = document.createElement("td");
        const role_cell = document.createElement("td");
        const branch_cell = document.createElement("td");
        const status_cell = document.createElement("td");

        const found_branch = data.branch.find(branch => branch.id === user.branch_id);


        id_cell.textContent = user.id;
        name_cell.textContent = user.name;
        role_cell.textContent = user.role;
        if (found_branch !== undefined) {
            branch_cell.textContent = found_branch.name;
        }
        else {
            branch_cell.textContent = "N/A";
        }
        
        status_cell.textContent = user.status;

        row.appendChild(id_cell)
        row.appendChild(name_cell)
        row.appendChild(role_cell)
        row.appendChild(branch_cell)
        row.appendChild(status_cell)
        user_table.appendChild(row);
        
    }

    console.log(data.users);
    console.log(data.branch);
}

//Assignments
function assign_branch () {
    const data = data_cache;
    branch_assign.options.length = 1;

    for (const branch of data.branch) {
        const branch_id = document.createElement("option")
        branch_id.value = branch.id;
        branch_id.textContent = branch.name;

        branch_assign.appendChild(branch_id)
    }
}

function assign_user (event) {
    //username creation function
    event.preventDefault();
    const username = user_assign.value;
    const password = password_assign.value;
    const id_branch = Number(branch_assign.value);

    const payload = {
        name: username,
        password: password,
        branch_id: id_branch
    };

    send_data("new_user", payload);
}

//Reassignments
function populate_reassign_branch () {
    const data = data_cache;
    branch_reassign.options.length = 1;

    for (const branch of data.branch) {
        const branch_id = document.createElement("option");
        branch_id.value = branch.id;
        branch_id.textContent = branch.name;

        branch_reassign.appendChild(branch_id);
    }
}

function reassign_branch (event) {
    event.preventDefault();

    const user_id = Number(user_reassign.value);
    const new_branch = Number(branch_reassign.value);

    const payload = {
        user_id: user_id,
        branch_id: new_branch
    };
    send_data("change_branch", payload);
}

function reassign_user () {
    const data = data_cache;
    user_reassign.options.length = 1;

    for (const user of data.users) {
        const user_id = document.createElement("option")
        user_id.value = user.id;
        user_id.textContent = user.name;

        user_reassign.appendChild(user_id)
    }
}

function reassign_password (event) {
    event.preventDefault();

    const user_id = Number(user_reassign.value);
    const password = password_reassign.value;

    const payload = {
        user_id: user_id,
        password: password
    };

    send_data("change_pass", payload);
}

function set_status(event) {
    event.preventDefault();
    const user_id = Number(user_reassign.value);
    let status;

    if (event.currentTarget.id === status_active.id) {
        status = "active"
    }
    else if (event.currentTarget.id === status_inactive.id){
        status = "inactive"
    }
    else {
        return;
    }
    const payload = {
        user_id: user_id,
        status: status
    }
    send_data("change_status", payload)
}

//REST data functions
async function send_data(operation, payload) {

    if (session === null) {
        log_out_now();
        return;
    }
    let endpoint;
    let method;
    let body;
        //interchange
        if (operation === "new_user") {
            endpoint = "http://localhost:8000/users";
            method = "POST"
            body = {
                name: payload.name,
                password: payload.password,
                branch_id: payload.branch_id
            }
        }
        else if (operation === "change_pass") {
            endpoint = "http://localhost:8000/users/" + payload.user_id;
            method = "PATCH"
            body = {
                password: payload.password
            }
        }
        else if (operation === "change_branch") {
            endpoint = "http://localhost:8000/users/" + payload.user_id;
            method = "PATCH"
            body = {
                branch_id: payload.branch_id
            }
        }
        else if (operation === "change_status") {
            endpoint = "http://localhost:8000/users/" + payload.user_id;
            method = "PATCH"
            body = {
                status: payload.status
            }
        }
    let server_response;
        try {
        server_response = await fetch(endpoint, {
            method: method,
            headers: {
            "Authorization": "Bearer " + session,
            "Content-Type": "application/json"
        },
        body: JSON.stringify(body)
        });
        }
        catch (error) {
            console.error("Connection failed:", error);
            alert("Unable to confirm operation. Check the current data before trying again.");
            return false;
            }
        

    if (!check_auth(server_response)) {
        return false;
    }

    if (!server_response.ok) {
    const error_data = await server_response.json();
    console.error("Operation failed:", error_data.detail);
    return false;
    }

    console.log("Operation successful:", operation);

     if (await fetch_data()) {
        populate_table();
        reassign_user();
     }

    return true;
    
}

async function fetch_data() {

    const fetch_users = await fetch_get("http://localhost:8000/users");

    if (fetch_users === null || !check_auth(fetch_users)) {
        return false;
    }
        const fetch_branches = await fetch_get("http://localhost:8000/branches");

    if (fetch_branches === null || !check_auth(fetch_branches)) {
        return false;
    }

    if (!fetch_branches.ok || !fetch_users.ok) {
        console.error("failed retrieval");
        return false;
    }
    else {
        const users = await fetch_users.json();
        const branches = await fetch_branches.json();
        data_cache = {
            users: users,
            branch: branches
        };
        return true;
    }

}
async function verify_token(token) {
    const server_response = await fetch_get("http://localhost:8000/me", token);

    if (server_response === null) {
        return undefined;
    }
    if (!server_response.ok) {
        return false;
    }

    const user_data = await server_response.json();
    
    if (user_data.role === "admin") {
        return true;
    }
    else {
        return false;
    }
}

function log_out_now () {
    sessionStorage.removeItem("token");
    window.location.href = "login.html"
}
function check_auth(response) {
    if (response.status === 401) {
        log_out_now();
        return false;
    }
    return true;
}

async function fetch_get(endpoint, token = session) {
    for (let attempt = 1; attempt <= 3; attempt++) {
        try {
            const response = await fetch(endpoint, {
                method: "GET",
                headers: {
                    "Authorization": "Bearer " + token
                }
            });
            return response;
        }
        catch (error) {
            console.error("Connection failed. Attempt:", attempt)
        }
    }
    return null
}

user_reassign.addEventListener("change", reveal_options);
creation_form.addEventListener("submit", assign_user);
status_option.addEventListener("click", reveal_options);
password_option.addEventListener("click", reveal_options);
branch_option.addEventListener("click", reveal_options);
password_form.addEventListener("submit", reassign_password);
branch_form.addEventListener("submit", reassign_branch);
status_active.addEventListener("click", set_status);
status_inactive.addEventListener("click", set_status);
logout.addEventListener("click", log_out_now)



async function page_start() {
    
    console.log("admin startup begining, checking token")
    if (session === null) {
        console.log("Token does not exist");
    }
    else {
        console.log("token exists:", session !== null);
    }

    if (session === null) {
    log_out_now();
    return;
    }

    const verification = await verify_token(session);

    if (verification === undefined) {
        alert("Unable to connect to the server. Please refresh to try again.");
        return;
    }

    if (verification === false) {
        log_out_now();
        return;
    }

    if (!(await fetch_data())) {
    return;
    }
    populate_table();
    populate_reassign_branch();
    assign_branch();
    reassign_user();
}
page_start();