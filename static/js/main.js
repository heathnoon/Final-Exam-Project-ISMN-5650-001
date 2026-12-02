document.addEventListener("DOMContentLoaded", function () {

    const searchInput = document.getElementById("equipmentSearch");
    const equipmentTable = document.getElementById("equipmentTable");

    if (searchInput && equipmentTable) {

        searchInput.addEventListener("input", function () {

            const searchTerm = searchInput.value.toLowerCase();
            const rows = equipmentTable.querySelectorAll("tbody tr");

            rows.forEach(function (row) {

                const rowText = row.textContent.toLowerCase();

                row.style.display = rowText.includes(searchTerm)
                    ? ""
                    : "none";

            });

        });

    }

});