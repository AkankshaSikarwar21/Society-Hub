document.addEventListener("DOMContentLoaded", function () {
    document.querySelectorAll(".count-up").forEach(function (element) {
        if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
        const target = Number(element.textContent) || 0;
        if (target === 0) return;
        const duration = 650;
        const started = performance.now();
        element.textContent = "0";
        function tick(now) {
            const progress = Math.min((now - started) / duration, 1);
            element.textContent = String(Math.round(target * (1 - Math.pow(1 - progress, 3))));
            if (progress < 1) requestAnimationFrame(tick);
        }
        requestAnimationFrame(tick);
    });

    document.querySelectorAll(".bar-chart").forEach(function (chart) {
        const bars = Array.from(chart.querySelectorAll(".chart-bar"));
        if (!bars.length) return;
        const values = bars.map(function (bar) { return Number(bar.dataset.value) || 0; });
        const maximum = Math.max(...values, 1);
        bars.forEach(function (bar, index) {
            const height = values[index] === 0 ? 5 : Math.max(12, (values[index] / maximum) * 88);
            bar.style.setProperty("--chart-height", height + "%");
            bar.title = String(values[index]);
        });
        if (values.every(function (value) { return value === 0; })) {
            chart.insertAdjacentHTML("afterend", '<div class="chart-empty"><i class="bi bi-bar-chart me-1"></i>No data available for this period.</div>');
        }
    });

    document.querySelectorAll(".md-bar-chart").forEach(function (chart) {
        const bars = Array.from(chart.querySelectorAll(".md-bar"));
        if (!bars.length) return;
        const values = bars.map(function (bar) { return Number(bar.dataset.value) || 0; });
        const maximum = Math.max(...values, 1);
        bars.forEach(function (bar, index) {
            const height = values[index] === 0 ? 5 : Math.max(12, (values[index] / maximum) * 88);
            bar.style.setProperty("--chart-height", height + "%");
            bar.title = String(values[index]);
        });
        if (values.every(function (value) { return value === 0; })) {
            chart.insertAdjacentHTML("afterend", '<div class="md-empty"><i class="bi bi-bar-chart"></i><strong>No collection data</strong><span>No completed payments for this period.</span></div>');
        }
    });

    document.querySelectorAll(".md-donut").forEach(function (donut) {
        const values = [
            Number(donut.dataset.open) || 0,
            Number(donut.dataset.assigned) || 0,
            Number(donut.dataset.progress) || 0,
            Number(donut.dataset.resolved) || 0,
            Number(donut.dataset.closed) || 0,
        ];
        const total = values.reduce(function (sum, value) { return sum + value; }, 0);
        const totalLabel = donut.querySelector("[data-donut-total]");
        if (totalLabel) totalLabel.textContent = String(total);
        if (total === 0) {
            donut.style.setProperty("--donut", "#e9eef7 0 100%");
            return;
        }
        let current = 0;
        const colors = ["#fb7185", "#6366f1", "#f59e0b", "#14b8a6", "#94a3b8"];
        const segments = values.map(function (value, index) {
            const start = current;
            current += (value / total) * 100;
            return colors[index] + " " + start + "% " + current + "%";
        });
        donut.style.setProperty("--donut", segments.join(","));
    });

    document.querySelectorAll(".complaint-donut").forEach(function (donut) {
        const values = [
            Number(donut.dataset.open) || 0,
            Number(donut.dataset.assigned) || 0,
            Number(donut.dataset.progress) || 0,
            Number(donut.dataset.resolved) || 0,
            Number(donut.dataset.closed) || 0,
        ];
        const total = values.reduce(function (sum, value) { return sum + value; }, 0);
        const totalLabel = donut.querySelector("[data-donut-total]");
        if (totalLabel) totalLabel.textContent = String(total);
        if (total === 0) {
            donut.style.setProperty("--donut", "#e9eef7 0 100%");
            return;
        }
        let current = 0;
        const colors = ["#fb7185", "#6366f1", "#f59e0b", "#14b8a6", "#94a3b8"];
        const segments = values.map(function (value, index) {
            const start = current;
            current += (value / total) * 100;
            return colors[index] + " " + start + "% " + current + "%";
        });
        donut.style.setProperty("--donut", segments.join(","));
    });
});
