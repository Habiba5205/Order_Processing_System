document.addEventListener("DOMContentLoaded", () => {
    function getCSRFToken() {
        const tokenInput = document.querySelector("[name=csrfmiddlewaretoken]");
        if (tokenInput) return tokenInput.value;

        const match = document.cookie.match(/(?:^|;\s*)csrftoken=([^;]+)/);
        return match ? decodeURIComponent(match[1]) : "";
    }

    // Profile and cart sidepanel
    const content = document.querySelector(".content");
    const sidePanel = document.querySelector(".sidePanel");
    const navBtns = document.querySelectorAll(".header .nav-btn");
    const panels = sidePanel ? sidePanel.querySelectorAll(":scope > div") : [];
    let activeTarget = null;

    navBtns.forEach((btn) => {
        btn.addEventListener("click", () => {
            if(!sidePanel || !content) return;
            const targetId = btn.dataset.target;

            if (activeTarget === targetId && sidePanel.classList.contains("open")) {
                sidePanel.classList.remove("open");
                content.classList.remove("panel-open");
                activeTarget = null;
                return;
            }

            panels.forEach((panel) => panel.classList.add("hidden"));
            const targetPanel = document.getElementById(targetId);
            if (targetPanel) {
                targetPanel.classList.remove("hidden");
                sidePanel.classList.add("open");
                content.classList.add("panel-open");
                activeTarget = targetId;
            }
        });
    });

    const cartPanel = document.getElementById("cartPanel");

    if (cartPanel && cartPanel.dataset.openCart === "true") {
        navBtns.forEach((btn) => {
            if (btn.dataset.target === "cartPanel") {
                btn.click();
            }
        });
    }

    // View details modals
    document.addEventListener("click", (e) => {
        const detailsBtn = e.target.closest(".openDetailsBtn");
        if (!detailsBtn) return;

        const modalId = detailsBtn.dataset.modalId;
        const modal = document.getElementById(modalId);
        if (modal) {
            modal.showModal();
        }
    });

    // Cart quantity POST request to Django
    /*const cartPanel = document.getElementById("cartPanel");
    if (cartPanel) {
        cartPanel.addEventListener("click", async (e) => {
            const plusBtn = e.target.closest(".plusBtn");
            const minusBtn = e.target.closest(".minusBtn");
            if (!plusBtn && !minusBtn) return;

            const cartItem = e.target.closest(".cartItem");
            if (!cartItem) return;

            const isbn = cartItem.dataset.isbn;
            const delta = plusBtn ? 1 : -1;

            const formData = new FormData();
            formData.append("action", "update_cart");
            formData.append("isbn", isbn);
            formData.append("delta", delta);

            try {
                const response = await fetch(window.location.href, {
                    method: "POST",
                    headers: {
                        "X-CSRFToken": getCSRFToken(),
                    },
                    body: formData,
                });

                if (response.ok) {
                    // Reload so Django recalculates totals and removes items at 0
                    window.location.reload();
                }
            } catch (err) {
                console.error("Failed to update cart quantity:", err);
            }
        });
    }
*/
    // Checkout modal and client-side card check
    const checkoutModal = document.getElementById("checkoutModal");
    const checkoutBtn = document.getElementById("checkoutBtn");
    const cancelCheckoutBtn = document.getElementById("cancelCheckoutBtn");
    const checkoutForm = checkoutModal ? checkoutModal.querySelector("form") : null;

    if (checkoutBtn && checkoutModal) {
        checkoutBtn.addEventListener("click", () => checkoutModal.showModal());
    }
    if (cancelCheckoutBtn && checkoutModal) {
        cancelCheckoutBtn.addEventListener("click", () => checkoutModal.close());
    }
    if (checkoutForm) {
        checkoutForm.addEventListener("submit", (e) => {
            const cardNumber = checkoutForm.querySelector("[name='card_number']").value.trim();
            const expiryDate = checkoutForm.querySelector("[name='expiry_date']").value;
            const now = new Date();
            const [expYear, expMonth] = expiryDate.split("-").map(Number);
            const currentYear = now.getFullYear();
            const currentMonth = now.getMonth() + 1;

            const isValidCard = /^\d{16}$/.test(cardNumber);
            const isNotExpired = expYear > currentYear || (expYear === currentYear && expMonth >= currentMonth);

            if(!isValidCard || !expiryDate || !isNotExpired || expMonth < 1 || expMonth > 12) {
                e.preventDefault();
                alert("Please enter a valid 16-digit card number and an unexpired date.");
            }
        });
    }

    // Logout confirmation modal
    const logoutModal = document.getElementById("logoutModal");
    const logoutBtn = document.getElementById("logoutBtn");
    const noBtn = document.getElementById("noBtn");

    if (logoutBtn && logoutModal) {
        logoutBtn.addEventListener("click", () => logoutModal.showModal());
    }
    if (noBtn && logoutModal) {
        noBtn.addEventListener("click", () => logoutModal.close());
    }
        // Close checkout modal when returning to this page
    window.addEventListener("pageshow", () => {
        const checkoutModal = document.getElementById("checkoutModal");

        if (checkoutModal && checkoutModal.open) {
            checkoutModal.close();
        }
    });
});