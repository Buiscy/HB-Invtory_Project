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
    window.location.href = "index.html"
}
logout.addEventListener("click", log_out_now)

async function verify_token(token) {
    const server_response = await fetch("http://localhost:8000/me", {
        method: "GET",
        headers: {
            "Authorization": "Bearer " + token
        }
    });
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

    const fetch_branches = await fetch("http://localhost:8000/branches", {
        method: "GET",
        headers: {
            "Authorization": "Bearer " + session
        }
    });

    const fetch_stock = await fetch(
        "http://localhost:8000/branches/" + user_cache.branch_id + "/stock", {
        method: "GET",
        headers: {
            "Authorization": "Bearer " + session
        }
    });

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



async function page_start() {

    if (session === null) {
        log_out_now();
        return;
    }
    user_cache = await verify_token(session);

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
}

page_start();