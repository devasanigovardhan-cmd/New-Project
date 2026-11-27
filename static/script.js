
let transactions = [];
let analysis = {};
let charts = {};

const money = value =>
    "₹" + Number(value || 0).toLocaleString("en-IN", {
        minimumFractionDigits: 2,
        maximumFractionDigits: 2
    });

const $ = id => document.getElementById(id);

const todayLocal = () => {
    const d = new Date();
    return [
        d.getFullYear(),
        String(d.getMonth() + 1).padStart(2, "0"),
        String(d.getDate()).padStart(2, "0")
    ].join("-");
};

const titles = {
    dashboard: "Financial Overview",
    transactions: "Transactions",
    analytics: "Financial Analytics",
    budgets: "Budget Management"
};

function showPage(page) {
    document.querySelectorAll(".page").forEach(el => {
        el.classList.toggle("active", el.id === page);
    });

    document.querySelectorAll(".nav-link").forEach(el => {
        el.classList.toggle("active", el.dataset.page === page);
    });

    $("page-title").textContent = titles[page];
    if (page === "analytics" || page === "dashboard") {
        setTimeout(renderCharts, 50);
    }
}

document.querySelectorAll(".nav-link").forEach(button => {
    button.addEventListener("click", () => {
        showPage(button.dataset.page);
    });
});

function notify(message, error = false) {
    const box = $("message");
    box.textContent = message;
    box.className = error ? "message error" : "message";
    box.hidden = false;

    setTimeout(() => {
        box.hidden = true;
    }, 4500);
}

async function api(url, options = {}) {
    const response = await fetch(url, options);
    const data = await response.json();

    if (!response.ok) {
        throw new Error(data.error || "Request failed");
    }

    return data;
}

async function loadData() {
    try {
        const [transactionData, analyticsData] = await Promise.all([
            api("/api/transactions"),
            api("/api/analytics")
        ]);

        transactions = transactionData;
        analysis = analyticsData;

        renderDashboard();
        renderTransactions();
        renderAnalytics();
        renderBudgets();
        renderCharts();
    } catch (error) {
        notify(error.message, true);
    }
}

function renderDashboard() {
    $("total-income").textContent = money(analysis.income);
    $("total-expenses").textContent = money(analysis.expenses);
    $("balance").textContent = money(analysis.balance);
    $("savings-rate").textContent =
        (analysis.savings_rate || 0) + "%";

    renderTable("recent-transactions", transactions.slice(0, 5), false);
}

function renderTransactions() {
    const search = $("search").value.toLowerCase();
    const filter = $("type-filter").value;

    const filtered = transactions.filter(t => {
        const matchesSearch = (
            t.category + " " + t.description + " " + t.date
        ).toLowerCase().includes(search);

        const matchesType = filter === "All" || t.type === filter;

        return matchesSearch && matchesType;
    });

    renderTable("all-transactions", filtered, true);
}

function renderTable(elementId, data, actions) {
    const tbody = $(elementId);
    tbody.innerHTML = "";

    if (!data.length) {
        const row = tbody.insertRow();
        const cell = row.insertCell();
        cell.colSpan = actions ? 6 : 5;
        cell.className = "empty";
        cell.textContent = "No transactions found";
        return;
    }

    data.forEach(t => {
        const row = tbody.insertRow();

        function addCell(value, className = "") {
            const cell = row.insertCell();
            cell.textContent = value;
            if (className) cell.className = className;
            return cell;
        }

        addCell(t.date);
        addCell(t.category);
        addCell(t.description || "-");

        const typeCell = row.insertCell();
        const tag = document.createElement("span");
        tag.className = "tag " + t.type.toLowerCase();
        tag.textContent = t.type;
        typeCell.appendChild(tag);

        addCell(
            (t.type === "Income" ? "+" : "-") + money(t.amount),
            t.type === "Income" ? "green" : "red"
        );

        if (actions) {
            const cell = row.insertCell();

            const edit = document.createElement("button");
            edit.className = "action-btn";
            edit.textContent = "Edit";
            edit.addEventListener("click", () => editTransaction(t.id));

            const del = document.createElement("button");
            del.className = "action-btn delete";
            del.textContent = "Delete";
            del.addEventListener("click", () => removeTransaction(t.id));

            cell.append(edit, del);
        }
    });
}

function openTransactionModal() {
    $("transaction-form").reset();
    $("transaction-id").value = "";
    $("transaction-date").value = todayLocal();
    $("modal-title").textContent = "Add Transaction";
    $("transaction-modal").classList.add("open");
}

function closeTransactionModal() {
    $("transaction-modal").classList.remove("open");
}

function editTransaction(id) {
    const t = transactions.find(item => item.id === id);
    if (!t) return;

    $("transaction-id").value = t.id;
    $("transaction-date").value = t.date;
    $("transaction-type").value = t.type;
    $("transaction-category").value = t.category;
    $("transaction-amount").value = t.amount;
    $("transaction-description").value = t.description || "";
    $("modal-title").textContent = "Edit Transaction";

    $("transaction-modal").classList.add("open");
}

$("transaction-form").addEventListener("submit", async event => {
    event.preventDefault();

    const id = $("transaction-id").value;

    const payload = {
        date: $("transaction-date").value,
        type: $("transaction-type").value,
        category: $("transaction-category").value,
        amount: Number($("transaction-amount").value),
        description: $("transaction-description").value
    };

    try {
        await api(
            id ? `/api/transactions/${id}` : "/api/transactions",
            {
                method: id ? "PUT" : "POST",
                headers: {"Content-Type": "application/json"},
                body: JSON.stringify(payload)
            }
        );

        closeTransactionModal();
        await loadData();
        notify(id ? "Transaction updated!" : "Transaction added!");
    } catch (error) {
        notify(error.message, true);
    }
});

async function removeTransaction(id) {
    if (!confirm("Delete this transaction?")) return;

    try {
        await api(`/api/transactions/${id}`, {
            method: "DELETE"
        });
        await loadData();
        notify("Transaction deleted");
    } catch (error) {
        notify(error.message, true);
    }
}

$("search").addEventListener("input", renderTransactions);
$("type-filter").addEventListener("change", renderTransactions);

$("csv-file").addEventListener("change", async event => {
    const file = event.target.files[0];
    if (!file) return;

    const formData = new FormData();
    formData.append("file", file);

    try {
        const result = await api("/api/upload", {
            method: "POST",
            body: formData
        });
        await loadData();
        notify(result.message);
    } catch (error) {
        notify(error.message, true);
    }

    event.target.value = "";
});

$("budget-form").addEventListener("submit", async event => {
    event.preventDefault();

    const payload = {
        category: $("budget-category").value,
        amount: Number($("budget-amount").value)
    };

    try {
        await api("/api/budgets", {
            method: "POST",
            headers: {"Content-Type": "application/json"},
            body: JSON.stringify(payload)
        });

        $("budget-form").reset();
        await loadData();
        notify("Budget saved successfully!");
    } catch (error) {
        notify(error.message, true);
    }
});

function renderAnalytics() {
    $("monthly-income").textContent = money(analysis.monthly_income);
    $("monthly-expenses").textContent = money(analysis.monthly_expenses);
    $("prediction").textContent = money(analysis.prediction);

    const container = $("insights");
    container.innerHTML = "";

    (analysis.insights || []).forEach(insight => {
        const div = document.createElement("div");
        div.className = "insight";
        div.textContent = "✦ " + insight;
        container.appendChild(div);
    });
}

function renderBudgets() {
    const container = $("budget-list");
    container.innerHTML = "";

    if (!analysis.budgets || !analysis.budgets.length) {
        container.textContent = "No budgets set yet.";
        return;
    }

    analysis.budgets.forEach(b => {
        const item = document.createElement("div");
        item.className = "budget-item";

        const top = document.createElement("div");
        top.className = "budget-top";

        const name = document.createElement("strong");
        name.textContent = b.category;

        const value = document.createElement("span");
        value.textContent = `${money(b.spent)} / ${money(b.limit)}`;

        top.append(name, value);

        const progress = document.createElement("div");
        progress.className = "progress";

        const fill = document.createElement("div");
        fill.className = "progress-fill" +
            (b.percentage > 100 ? " danger" : "");
        fill.style.width = Math.min(b.percentage, 100) + "%";

        progress.appendChild(fill);
        item.append(top, progress);
        container.appendChild(item);
    });
}

function createChart(id, type, labels, datasets, options = {}) {
    const canvas = $(id);
    if (!canvas || typeof Chart === "undefined") return;

    if (charts[id]) {
        charts[id].destroy();
    }

    charts[id] = new Chart(canvas, {
        type,
        data: {labels, datasets},
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    labels: {color: "#b7c2d8"}
                }
            },
            scales: type === "doughnut" ? {} : {
                x: {
                    ticks: {color: "#95a2bb"},
                    grid: {color: "#263047"}
                },
                y: {
                    beginAtZero: true,
                    ticks: {color: "#95a2bb"},
                    grid: {color: "#263047"}
                }
            },
            ...options
        }
    });
}

function renderCharts() {
    const monthly = analysis.monthly || {};
    const months = Object.keys(monthly).sort();

    const income = months.map(m => monthly[m].income);
    const expenses = months.map(m => monthly[m].expenses);

    createChart("monthlyChart", "bar", months, [
        {
            label: "Income",
            data: income,
            backgroundColor: "#22c55e",
            borderRadius: 5
        },
        {
            label: "Expenses",
            data: expenses,
            backgroundColor: "#8b5cf6",
            borderRadius: 5
        }
    ]);

    createChart("trendChart", "line", months, [
        {
            label: "Expenses",
            data: expenses,
            borderColor: "#a78bfa",
            backgroundColor: "rgba(139,92,246,.15)",
            fill: true,
            tension: 0.35
        }
    ]);

    const categories = analysis.categories || {};
    const names = Object.keys(categories);
    const values = Object.values(categories);

    const colors = [
        "#8b5cf6", "#22c55e", "#f59e0b",
        "#38bdf8", "#fb7185", "#14b8a6",
        "#e879f9", "#f97316", "#64748b", "#6366f1"
    ];

    const pieData = [{
        data: values.length ? values : [1],
        backgroundColor: values.length ? colors : ["#303951"],
        borderWidth: 0,
        hoverOffset: 6
    }];

    const pieLabels = names.length ? names : ["No expenses"];

    createChart(
        "categoryChart", "doughnut", pieLabels, pieData,
        {cutout: "68%"}
    );

    createChart(
        "analyticsCategoryChart", "doughnut",
        pieLabels, pieData,
        {cutout: "60%"}
    );
}

$("today").textContent = new Date().toLocaleDateString("en-IN", {
    day: "numeric",
    month: "short",
    year: "numeric"
});

$("transaction-date").value = todayLocal();

$("transaction-modal").addEventListener("click", event => {
    if (event.target.id === "transaction-modal") {
        closeTransactionModal();
    }
});

loadData();
