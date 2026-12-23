document.addEventListener("DOMContentLoaded", () => {
    // Logout confirmation
    const dialog = document.getElementById("modal");
    const logoutBtn = document.getElementById("logoutBtn");
    const noBtn = document.getElementById("noBtn");

    if (logoutBtn && dialog) {
        logoutBtn.addEventListener("click", () => {
            dialog.showModal();
        });
    }

    if (noBtn && dialog) {
        noBtn.addEventListener("click", () => {
            dialog.close();
        });
    }

    // Dynamic author inputs
    const maxAuthors = 5;
    const copied = document.getElementById("copied");
    const addAuthorBtn = document.getElementById("addAuthor");

    if (copied && addAuthorBtn) {
        let authorCount = document.querySelectorAll(".authorInfo .author-entry").length || 1;
        if (authorCount >= maxAuthors) {
            addAuthorBtn.disabled = true;
        }

        addAuthorBtn.addEventListener("click", () => {
            if (authorCount < maxAuthors) {
                authorCount++;
                const newCopied = copied.cloneNode(true);
                newCopied.removeAttribute("id");

                const label = newCopied.querySelector("legend");
                if (label) {
                    label.textContent = `Author ${authorCount}:`;
                    label.setAttribute("for", `authorName${authorCount}`);
                }

                newCopied.querySelectorAll("input[type='text']").forEach((input) => {
                    input.value = "";
                    input.id = `authorName${authorCount}`;
                    input.name = "authors";
                });

                addAuthorBtn.parentNode.insertBefore(newCopied, addAuthorBtn);

                if (authorCount === maxAuthors) {
                    addAuthorBtn.disabled = true;
                }
            }
        });
    }

    // Search Books - dynamic label update
    const searchRadios = document.querySelectorAll('input[name="searchChoice"]');
    const searchingBy = document.getElementById("searchingBy");

    if (searchRadios.length > 0 && searchingBy) {
        const labels = {
            ISBNSearch: "Enter ISBN:",
            titleSearch: "Enter Title:",
            categorySearch: "Enter Category:",
            authorSearch: "Enter Author:",
            publisherSearch: "Enter Publisher:"
        };

        searchRadios.forEach((radio) => {
            radio.addEventListener("change", () => {
                searchingBy.textContent = labels[radio.value] || "Enter ISBN:";
            });
        });
    }
});