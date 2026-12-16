const user_table = document.getElementById("user_table");

// Stock checking
const check_form = document.getElementById("Check_stock");
const check_product = document.getElementById("check_product");
const stock_result = document.getElementById("stock_result");

// Stock adjustment
const adjust_form = document.getElementById("adjust_stock");
const adjust_product = document.getElementById("adjust_product");
const stock_quantity = document.getElementById("stock_quantity");
const adjust_result = document.getElementById("adjust_result");

// Logout
const logout = document.getElementById("log_out");

// Data cache
let data_cache = null;

// Token
const session = sessionStorage.getItem("token");

// User information
const assigned_branch = document.getElementById("assigned_branch");
const role = document.getElementById("role");
const current_user = document.getElementById("current_user");
let user_cache = null;







//functions

//Token handling Functions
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

async function verify_token(token) {
    const server_response = await fetch_get("http://localhost:8000/me", token)
    
    if (server_response === null) {
        return undefined;
    }
    if (!server_response.ok) {
        return null;
    }
    
    const user_data = await server_response.json();
    
    if (user_data.role === "common") {
        return user_data;
    }
    else {
        return null;
    }
}


//Data handling
async function fetch_data() {

    const fetch_branches = await fetch_get("http://localhost:8000/branches");

    if (fetch_branches === null || !check_auth(fetch_branches)) {
    return false;
    }

    const fetch_stock = await fetch_get("http://localhost:8000/branches/" + user_cache.branch_id + "/stock");

    if (fetch_stock === null || !check_auth(fetch_stock)) {
        return false;
    }

    if (!fetch_branches.ok || !fetch_stock.ok) {
        console.error("Failed inventory retrieval")
        return false;
    }
    const branches = await fetch_branches.json();
    const stock = await fetch_stock.json();

    data_cache = {
        branch: branches,
        stock: stock
    };
    return true;
}

async function send_data(id, payload) {

    if (session === null) {
        log_out_now();
        return false;
    }

    const endpoint = "http://localhost:8000/stock/" + id + "/adjust";

    let server_response;

    try {
        server_response = await fetch(endpoint, {
            method: "POST",
            headers: {
                "Authorization": "Bearer " + session,
                "Content-Type": "application/json"
            },
            body: JSON.stringify(payload)
        });
    }
    catch (error) {
        console.error("Connection failed:", error);
        alert("Unable to confirm adjustment. Check current stock before trying again.");
        return false;
    }

    if (!check_auth(server_response)) {
        return false;
    }

    if (!server_response.ok) {
        const error_data = await server_response.json();
        console.error("Adjustment failed:", error_data.detail);
        return false;
    }
    return true;
}

//populating stock table
function populate_table() {
    
    const data = data_cache;
    user_table.textContent ="";

    for (const product of data.stock) {
        const row = document.createElement("tr");

        const prod_id_cell = document.createElement("td");
        const name_cell = document.createElement("td");
        const Quant_cell = document.createElement("td");

        prod_id_cell.textContent = product.prod_id;
        name_cell.textContent = product.name;
        Quant_cell.textContent = product.stock;


        row.appendChild(prod_id_cell)
        row.appendChild(name_cell)
        row.appendChild(Quant_cell)
        user_table.appendChild(row);
        
    }
}
function populate_products() {
    const data = data_cache;
    check_product.options.length = 1;
    adjust_product.options.length = 1;

    for (const product of data.stock) {
        const check_option = document.createElement("option")
        const adjust_option = document.createElement("option")

        check_option.value = product.id;
        check_option.textContent = product.name;

        adjust_option.value = product.id;
        adjust_option.textContent = product.name;

        check_product.appendChild(check_option)
        adjust_product.appendChild(adjust_option)
    }
}

async function check_stock (event) {
    event.preventDefault();

    const selected_id = Number(check_product.value);
    if (!(await fetch_data())) {
        stock_result.textContent = "Unable to update current stock";
        return;
    }
    populate_table();

    const found_product = data_cache.stock.find(
    product => product.id === selected_id
    );
    if (found_product !== undefined) {
        stock_result.textContent = found_product.name +
            ": " + found_product.stock + " units available.";
    }
    else {
        stock_result.textContent = "Product not found";
    }
}

async function adjust_stock(event) {
    event.preventDefault();
    
    const selected_id = Number(adjust_product.value);
    const quantity = Number(stock_quantity.value);
    const action = event.submitter.value;
    let delta;



    if (action === "add") {
        delta = quantity;
    }
    else if (action === "remove"){
        delta = -quantity;
    }
    else {
        console.log("How the hell did you trigger this?")
        return;
    }
    const payload = {
        delta: delta
    };
    if (await send_data(selected_id, payload)) {
        adjust_result.textContent = "Stock Adjustment Completed"
        if (await fetch_data()) {
            populate_table();
        }
    }
    else {
        adjust_result.textContent = "Issue with Adjustment"
    }



}


async function page_start() {

    if (session === null) {
        log_out_now();
        return;
    }
    user_cache = await verify_token(session);

    if (user_cache === undefined) {
        alert("Unable to connect to the server. Please refresh to try again")
        return;
    }
    if (user_cache === null) {
        log_out_now();
        return;
    }

    role.textContent = user_cache.role;
    current_user.textContent = user_cache.name;
    if (!(await fetch_data())) {
        return;
    }
    const found_branch = data_cache.branch.find( 
        branch => branch.id === user_cache.branch_id
    );

    if (found_branch !== undefined) {
    assigned_branch.textContent = found_branch.name;
    }
    else {
        assigned_branch.textContent = "Unknown branch";
    }
    populate_table();
    populate_products();
}

adjust_form.addEventListener("submit", adjust_stock);
logout.addEventListener("click", log_out_now)
check_form.addEventListener("submit", check_stock);

page_start();