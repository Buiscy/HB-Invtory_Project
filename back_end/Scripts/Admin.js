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

//data fetch
let data_cache = null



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

    
        const json_data = JSON.stringify(payload)
        const received_data = JSON.parse(json_data)


        //simulating backend
        if (operation === "new_user") {
            console.log(received_data.name);
            console.log(received_data.password);
            console.log(received_data.branch_id);
        }
        else if (operation === "change_pass") {
            console.log(received_data.user_id);
            console.log(received_data.password);
        }
        else if (operation === "change_branch") {
            console.log(received_data.user_id);
            console.log(received_data.branch_id);
        }
        else if (operation === "change_status") {
            console.log(received_data.user_id);
            console.log(received_data.status);
        }
}

async function fetch_data() {

    const fetch_users = await fetch("Scripts/Test%20Json/Test.json");
    data_cache = await fetch_users.json();

}

user_reassign.addEventListener("change", reveal_options);
creation_form.addEventListener("submit", assign_user);
status_option.addEventListener("click", reveal_options);
password_option.addEventListener("click", reveal_options);
branch_option.addEventListener("click", reveal_options);
password_form.addEventListener("submit", reassign_password);
branch_form.addEventListener("submit", reassign_branch);
status_active.addEventListener("click", set_status)
status_inactive.addEventListener("click", set_status)


async function page_start() {
    await fetch_data();
    populate_table();
    populate_reassign_branch();
    assign_branch();
    reassign_user();
}
page_start();