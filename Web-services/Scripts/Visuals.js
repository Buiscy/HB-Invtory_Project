const table_searches = document.querySelectorAll(".table_search");

function search () {
    for (const search of table_searches) {

        const table_body = document.getElementById(search.dataset.table);
        const apply_filter = () => filter_rows(search, table_body);

        if (table_body === null) {
            continue;
        }
        apply_filter();

        search.addEventListener("input", apply_filter);
        

        new MutationObserver(apply_filter).observe(table_body, {
            childList: true
        });
    }
}

function filter_rows(search, table_body) {
    const query = search.value.trim().toLowerCase();

    for (const row of table_body.rows) {
        const row_text = row.textContent.toLowerCase();

        row.hidden = !row_text.includes(query);
     }
}
search();