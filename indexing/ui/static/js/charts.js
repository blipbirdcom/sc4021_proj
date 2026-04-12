document.addEventListener("DOMContentLoaded", () => {

    // ===== POLARITY =====
    if (window.chartData && window.chartData.labels.length > 0) {
        const ctx1 = document.getElementById("polarityChart");
        if (ctx1) {
            new Chart(ctx1, {
                type: "pie",
                data: {
                    labels: window.chartData.labels,
                    datasets: [{
                        data: window.chartData.data
                    }]
                },
                options: {
                    plugins: {
                        legend: { position: "bottom" }
                    }
                }
            });
        }
    }

    // ===== PLATFORM =====
    if (window.platformChartData && window.platformChartData.labels.length > 0) {
        const ctx2 = document.getElementById("platformChart");
        if (ctx2) {
            new Chart(ctx2, {
                type: "pie",
                data: {
                    labels: window.platformChartData.labels,
                    datasets: [{
                        data: window.platformChartData.data
                    }]
                },
                options: {
                    plugins: {
                        legend: { position: "bottom" }
                    }
                }
            });
        }
    }

});
// AJAX pagination (NO FULL RELOAD)
document.addEventListener("click", async (e) => {

    const link = e.target.closest(".page-link");
    if (!link) return;

    e.preventDefault();

    const res = await fetch(link.href);
    const html = await res.text();

    const parser = new DOMParser();
    const doc = parser.parseFromString(html, "text/html");

    const newResults = doc.querySelector("#results-container");

    if (newResults) {
        document.querySelector("#results-container").innerHTML = newResults.innerHTML;
    }

});
