document.addEventListener("DOMContentLoaded", function () {
    const dateElement = document.getElementById("currentDate");
    if (dateElement) {
        dateElement.textContent = new Intl.DateTimeFormat("en-IN", {
            day: "2-digit", month: "short", year: "numeric"
        }).format(new Date());
    }

    const toggle = document.getElementById("menuToggle");
    const sidebar = document.getElementById("sidebar");
    const overlay = document.getElementById("sidebarOverlay");

    function closeSidebar() {
        sidebar?.classList.remove("sidebar-open");
        overlay?.classList.remove("overlay-visible");
        toggle?.setAttribute("aria-expanded", "false");
    }

    toggle?.setAttribute("aria-controls", "sidebar");
    toggle?.setAttribute("aria-expanded", "false");
    toggle?.addEventListener("click", function () {
        const isOpen = sidebar?.classList.toggle("sidebar-open");
        overlay?.classList.toggle("overlay-visible", isOpen);
        toggle.setAttribute("aria-expanded", String(Boolean(isOpen)));
    });
    overlay?.addEventListener("click", closeSidebar);

    document.querySelectorAll(".sidebar .nav-item").forEach(function (link) {
        link.addEventListener("click", closeSidebar);
    });

    const search = document.getElementById("globalSearch");
    document.addEventListener("keydown", function (event) {
        const activeTag = document.activeElement?.tagName;
        if (event.key === "/" && !["INPUT", "TEXTAREA", "SELECT"].includes(activeTag)) {
            event.preventDefault();
            search?.focus();
        }
        if (event.key === "Escape") closeSidebar();
    });

    if (search) {
        search.addEventListener("input", function () {
            const query = search.value.trim().toLowerCase();
            document.querySelectorAll("[data-search]").forEach(function (element) {
                element.hidden = Boolean(query) && !element.dataset.search.toLowerCase().includes(query);
            });
        });
        search.addEventListener("keydown", function (event) {
            if (event.key !== "Enter") return;
            const query = search.value.trim().toLowerCase();
            if (!query) return;
            const match = Array.from(document.querySelectorAll(".sidebar .nav-item")).find(function (link) {
                return link.textContent.trim().toLowerCase().includes(query);
            });
            if (match) window.location.assign(match.href);
        });
    }

    document.querySelectorAll(".alert").forEach(function (alert) {
        alert.classList.add("shadow-sm");
    });

    if (!window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
        document.querySelectorAll(".dashboard-card").forEach(function (card, index) {
            card.style.animation = `page-enter .38s ease ${Math.min(index * 55, 275)}ms both`;
        });
    }
});
