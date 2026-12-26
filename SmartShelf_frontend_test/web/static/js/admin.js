const money = value => `₹${Number(value).toFixed(2)}`;

const set = (id, value) => {
    document.getElementById(id).textContent = value;
};

function renderChart(id, data, key, format) {
    const maximum = Math.max(1, ...data.map(p => p[key]));

    document.getElementById(id).innerHTML = data.map(p => `
        <div class="bar-row">
            <div class="bar-label">
                <span>${p.name}</span>
                <strong>${format(p[key])}</strong>
            </div>
            <div class="bar-track">
                <div class="bar-fill"
                     style="width:${p[key] / maximum * 100}%">
                </div>
            </div>
        </div>
    `).join("");
}

async function loadDashboard() {
    try {
        const response = await fetch("/api/admin", {
            cache: "no-store"
        });

        if (!response.ok) {
            throw new Error("API unavailable");
        }

        const data = await response.json();

        set("revenue", money(data.summary.revenue));
        set("transactions", data.summary.transactions);
        set("units", data.units_sold);
        set("average", money(data.summary.average_bill));
        set("stock", data.total_stock);

        const leaders = data.sales.filter(
            p => p.units > 0 &&
            p.units === data.sales[0].units
        );

        set("bestseller",
            leaders.map(p => p.name).join(", ") || "—"
        );

        renderChart(
            "sales-chart", data.sales,
            "units", v => `${v} units`
        );

        renderChart(
            "revenue-chart", data.sales,
            "revenue", money
        );

        document.getElementById("inventory").innerHTML =
            data.inventory.map(p => `
                <tr>
                    <td>${p.name}</td>
                    <td>${money(p.price)}</td>
                    <td>${p.stock}</td>
                    <td>${p.display_quantity}</td>
                    <td class="${p.stock > 10 ? 'good' : 'low'}">
                        ${p.stock > 10 ? 'In stock' :
                          p.stock > 0 ? 'Low stock' : 'Out of stock'}
                    </td>
                </tr>
            `).join("");

        document.getElementById("history").innerHTML =
            data.transactions.map(t => `
                <tr>
                    <td>${t.bill_id}</td>
                    <td>${t.transaction_date}</td>
                    <td>${money(t.total_amount)}</td>
                    <td class="good">Completed</td>
                </tr>
            `).join("") ||
            '<tr><td colspan="4">No transactions yet.</td></tr>';

        set("status", "● Database connected");

    } catch (error) {
        set("status", "● Connection unavailable");
    } finally {
        setTimeout(loadDashboard, 2000);
    }
}

loadDashboard();

// SmartShelf Market Basket Analysis

const percent = value =>
    `${(Number(value) * 100).toFixed(2)}%`;

async function loadBasketAnalysis() {
    try {
        const response = await fetch(
            "/api/basket-analysis",
            {cache: "no-store"}
        );

        if (!response.ok) {
            throw new Error("Analysis unavailable");
        }

        const data = await response.json();

        set("basket-count", data.transaction_count);
        set("itemset-count", data.frequent_itemsets.length);
        set("rule-count", data.rules.length);

        document.getElementById("frequent-itemsets").innerHTML =
            data.frequent_itemsets.map(item => `
                <tr>
                    <td>${item.products.join(" + ")}</td>
                    <td>${percent(item.support)}</td>
                </tr>
            `).join("") ||
            '<tr><td colspan="2">No frequent combinations yet.</td></tr>';

        document.getElementById("association-rules").innerHTML =
            data.rules.map(rule => `
                <tr>
                    <td>${rule.antecedent.join(" + ")}</td>
                    <td>${rule.consequent.join(" + ")}</td>
                    <td>${percent(rule.support)}</td>
                    <td>${percent(rule.confidence)}</td>
                    <td class="${rule.lift > 1 ? 'good' : ''}">
                        ${Number(rule.lift).toFixed(2)}
                    </td>
                </tr>
            `).join("") ||
            '<tr><td colspan="5">No association rules yet.</td></tr>';

        set("basket-note",
            `Analysis based on ${data.transaction_count} recorded shopping baskets. ` +
            "Prototype demonstration data; not validated consumer purchasing trends."
        );

    } catch (error) {
        set("basket-note", "Market basket analysis unavailable.");
    } finally {
        setTimeout(loadBasketAnalysis, 5000);
    }
}

loadBasketAnalysis();
