const products = [
    { id: "diet_coke", name: "Diet Coke", price: 50, icon: "🥤" },
    { id: "maggi", name: "Maggi", price: 15, icon: "🍜" },
    { id: "kitkat", name: "KitKat", price: 30, icon: "🍫" },
    { id: "oreo", name: "Oreo", price: 10, icon: "🍪" }
];

const container = document.getElementById("products");

container.innerHTML = products.map(product => `
    <article class="product" id="${product.id}">
        <div class="product-art"><img src="/static/img/${product.id}.png" alt="${product.name}"></div>
        <h3>${product.name}</h3>
        <div class="product-details">
            <span>₹${product.price}.00</span>
            <span>Qty: <b id="qty-${product.id}">0</b></span>
        </div>
    </article>
`).join("");

// SmartShelf live cart synchronization

const money = amount => `₹${Number(amount).toFixed(2)}`;

function showOffline() {
    document.querySelector(".status").textContent =
        "● AI offline";

    document.querySelector(".note").textContent =
        "Waiting for the SmartShelf AI system.";

    document.getElementById("checkout").disabled = true;

    products.forEach(product => {
        document.getElementById(`qty-${product.id}`)
            .textContent = "—";
    });

    document.getElementById("cart-items").innerHTML =
        '<p class="empty">Live cart unavailable.</p>';

    document.getElementById("item-count").textContent = "—";
    document.getElementById("bill-total").textContent = "—";
}


function renderReceipt(state) {
    const section = document.getElementById("receipt");
    const receipt = state.receipt;

    if (!state.checkout_completed || !receipt) {
        section.hidden = true;
        return;
    }

    section.hidden = false;

    document.getElementById("receipt-id").textContent =
        receipt.bill_id;

    document.getElementById("receipt-date").textContent =
        new Date(receipt.created_at * 1000).toLocaleString();

    document.getElementById("receipt-items").innerHTML =
        receipt.items.map(item => `
            <div class="receipt-row">
                <span>${item.product_name} × ${item.quantity}</span>
                <strong>${money(item.subtotal)}</strong>
            </div>
        `).join("");

    document.getElementById("receipt-total").textContent =
        money(receipt.total);
}

async function syncCart() {
    try {
        const response = await fetch("/api/cart", {
            cache: "no-store",
            signal: AbortSignal.timeout(3000)
        });

        if (!response.ok) {
            throw new Error("API unavailable");
        }

        const state = await response.json();

        if (!state.online) {
            showOffline();
            return;
        }

        const items = state.items || {};

        products.forEach(product => {
            const quantity = items[product.id] || 0;
            const qtyElement = document.getElementById(
                `qty-${product.id}`
            );

            qtyElement.textContent = quantity;

            document.getElementById(product.id)
                .classList.toggle("in-cart", quantity > 0);
        });

        const cartRows = products
            .filter(product => (items[product.id] || 0) > 0)
            .map(product => `
                <div class="cart-row">
                    <span>
                        ${product.name}
                        × ${items[product.id]}
                    </span>
                    <strong>
                        ${money(product.price * items[product.id])}
                    </strong>
                </div>
            `).join("");

        document.getElementById("cart-items").innerHTML =
            cartRows || '<p class="empty">Your shopping bag is empty.</p>';

        document.getElementById("item-count").textContent =
            state.item_count;

        document.getElementById("bill-total").textContent =
            money(state.total);

        const status = document.querySelector(".status");
        const note = document.querySelector(".note");

        if (state.checkout_completed) {
            status.textContent = "● Checkout complete";
            note.textContent = "Restock shelf for the next session.";
        } else if (!state.system_ready) {
            status.textContent = "● Preparing shelf";
            note.textContent = "Waiting for all eight products.";
        } else if (state.stabilizing) {
            status.textContent = "● Updating bag";
            note.textContent = "Confirming product movement...";
        } else {
            status.textContent = "● Live session";
            note.textContent = "Your bag updates automatically as you shop.";
        }

        latestState = state;
        renderReceipt(state);

        document.getElementById("checkout").disabled =
            checkoutPending ||
            !state.system_ready ||
            state.stabilizing ||
            state.checkout_completed ||
            state.item_count === 0;

    } catch (error) {
        showOffline();
    } finally {
        setTimeout(syncCart, 500);
    }
}


let latestState = null;
let checkoutPending = false;

document.getElementById("checkout").addEventListener("click", async () => {
    if (checkoutPending || !latestState) return;

    checkoutPending = true;
    const button = document.getElementById("checkout");
    button.disabled = true;
    button.textContent = "Processing checkout...";

    try {
        const response = await fetch("/api/checkout", {
            method: "POST",
            headers: {"Content-Type": "application/json"},
            body: JSON.stringify({
                session_id: latestState.session_id,
                items: latestState.items
            })
        });

        const result = await response.json();

        if (!response.ok) {
            throw new Error(result.detail || "Checkout failed.");
        }

        for (let i = 0; i < 24; i++) {
            await new Promise(resolve => setTimeout(resolve, 500));

            const r = await fetch("/api/cart", {cache: "no-store"});
            const state = await r.json();
            const outcome = state.checkout_result;

            if (outcome && outcome.request_id === result.request_id) {
                if (!outcome.success) {
                    throw new Error(outcome.message || "Checkout rejected.");
                }

                renderReceipt(state);
                document.getElementById("receipt")
                    .scrollIntoView({behavior: "smooth"});
                return;
            }
        }

        throw new Error("Checkout confirmation timed out. Check the AI terminal before retrying.");

    } catch (error) {
        alert(error.message);
    } finally {
        checkoutPending = false;
        button.textContent = "Proceed to checkout";
    }
});

syncCart();

