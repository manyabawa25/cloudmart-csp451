const API_BASE = '/api/v1';
let allProducts = [];

document.addEventListener('DOMContentLoaded', () => {
    loadProducts();
    loadCart();
});

function showSection(section) {
    document.querySelectorAll('.section').forEach(s => s.classList.remove('active'));
    document.querySelectorAll('.nav-link').forEach(l => l.classList.remove('active'));
    document.getElementById(`${section}-section`).classList.add('active');
    const idx = section === 'shop' ? 0 : section === 'cart' ? 1 : 2;
    document.querySelectorAll('.nav-link')[idx].classList.add('active');
    if (section === 'cart') loadCart();
    if (section === 'orders') loadOrders();
}

async function loadProducts() {
    try {
        const res = await fetch(`${API_BASE}/products`);
        allProducts = await res.json();
        renderProducts(allProducts);
        loadCategories();
    } catch {
        document.getElementById('products-grid').innerHTML = '<p class="empty-message">Could not load products.</p>';
    }
}

function renderProducts(products) {
    const grid = document.getElementById('products-grid');
    if (!products.length) { grid.innerHTML = '<p class="empty-message">No products found.</p>'; return; }
    grid.innerHTML = products.map(p => `
        <div class="product-card">
            <div class="product-image"><img src="${p.image_url || 'https://img.icons8.com/3d-fluency/94/box.png'}" alt="${p.name}" onerror="this.src='https://img.icons8.com/3d-fluency/94/box.png'"></div>
            <div class="product-info">
                <div class="product-category">${p.category}</div>
                <div class="product-name">${p.name}</div>
                <div class="product-desc">${p.description}</div>
                <div class="product-footer">
                    <span class="product-price">$${p.price.toFixed(2)}</span>
                    <button class="btn btn-primary" onclick="addToCart('${p.id}')">+ Add</button>
                </div>
            </div>
        </div>`).join('');
}

async function loadCategories() {
    try {
        const res = await fetch(`${API_BASE}/categories`);
        const cats = await res.json();
        document.getElementById('category-filters').innerHTML =
            `<button class="filter-btn active" onclick="filterProducts(event,'all')">All</button>` +
            cats.map(c => `<button class="filter-btn" onclick="filterProducts(event,'${c}')">${c}</button>`).join('');
    } catch {}
}

function filterProducts(event, category) {
    document.querySelectorAll('.filter-btn').forEach(b => b.classList.remove('active'));
    event.target.classList.add('active');
    renderProducts(category === 'all' ? allProducts : allProducts.filter(p => p.category === category));
}

async function addToCart(productId) {
    try {
        const res = await fetch(`${API_BASE}/cart/items`, {
            method: 'POST', headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({product_id: productId, quantity: 1})
        });
        const data = await res.json();
        if (res.ok) { showToast(`Added ${data.item.product_name} to cart!`); updateCartBadge(); }
        else showToast(`Error: ${data.detail}`);
    } catch { showToast('Network error'); }
}

async function loadCart() {
    try {
        const res = await fetch(`${API_BASE}/cart`);
        const items = await res.json();
        renderCart(items);
        document.getElementById('cart-badge').textContent = items.length;
    } catch {}
}

function renderCart(items) {
    const container = document.getElementById('cart-items');
    const summary = document.getElementById('cart-summary');
    if (!items.length) { container.innerHTML = '<p class="empty-message">Your cart is empty!</p>'; summary.style.display = 'none'; return; }
    let total = 0;
    container.innerHTML = items.map(item => { total += item.subtotal; return `
        <div class="cart-item">
            <div class="cart-item-info"><div class="cart-item-name">${item.product_name}</div><div class="cart-item-meta">Qty: ${item.quantity} x $${item.price.toFixed(2)}</div></div>
            <div class="cart-item-subtotal">$${item.subtotal.toFixed(2)}</div>
            <button class="btn btn-danger" onclick="removeFromCart('${item.id}')">x</button>
        </div>`; }).join('');
    document.getElementById('cart-total').textContent = `$${total.toFixed(2)}`;
    summary.style.display = 'block';
}

async function removeFromCart(itemId) {
    await fetch(`${API_BASE}/cart/items/${itemId}`, {method: 'DELETE'});
    showToast('Item removed'); loadCart();
}

async function updateCartBadge() {
    const res = await fetch(`${API_BASE}/cart`);
    const items = await res.json();
    document.getElementById('cart-badge').textContent = items.length;
}

async function placeOrder() {
    try {
        const res = await fetch(`${API_BASE}/orders`, {method: 'POST', headers: {'Content-Type': 'application/json'}});
        const data = await res.json();
        if (res.ok) { showToast('Order placed successfully!'); loadCart(); showSection('orders'); }
        else showToast(`Error: ${data.detail}`);
    } catch { showToast('Network error'); }
}

async function loadOrders() {
    try {
        const res = await fetch(`${API_BASE}/orders`);
        const orders = await res.json();
        const container = document.getElementById('orders-list');
        if (!orders.length) { container.innerHTML = '<p class="empty-message">No orders yet.</p>'; return; }
        container.innerHTML = orders.map(o => `
            <div class="order-card">
                <div class="order-header"><span class="order-id">Order #${o.id.substring(0,8)}</span><span class="order-status">${o.status}</span></div>
                <div class="order-items">${o.items.map(i => `<div class="order-item-row"><span>${i.product_name} x${i.quantity}</span><span>$${i.subtotal.toFixed(2)}</span></div>`).join('')}</div>
                <div class="order-footer"><span>${new Date(o.created_at).toLocaleString()}</span><span class="order-total">$${o.total.toFixed(2)}</span></div>
            </div>`).join('');
    } catch {}
}

function showToast(msg) {
    const t = document.getElementById('toast');
    t.textContent = msg; t.classList.add('show');
    setTimeout(() => t.classList.remove('show'), 3000);
}
