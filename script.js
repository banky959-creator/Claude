// ===== إعدادات المتجر =====
const WHATSAPP_NUMBER = "201000000000"; // غيّر الرقم ده لرقم الواتساب بتاعك (بالصيغة الدولية بدون +)
const CURRENCY = "ج.م";
const SHIPPING = 60;           // سعر الشحن
const FREE_SHIP_OVER = 1500;   // شحن مجاني فوق المبلغ ده
const SIZES = ["S", "M", "L", "XL", "XXL"];

// ===== الألوان =====
const COLORS = {
  black:  { name: "أسود",  hex: "#1e1e1f" },
  gray:   { name: "رمادي", hex: "#8d8d90" },
  beige:  { name: "بيج",   hex: "#d9c3a5" },
  copper: { name: "نحاسي", hex: "#b8692f" },
  olive:  { name: "زيتي",  hex: "#5d6340" },
  navy:   { name: "كحلي",  hex: "#24304a" },
  white:  { name: "أوف وايت", hex: "#ece6dc" },
};

// ===== رسومات اللبس (SVG) =====
function shade(hex, amt) {
  const n = parseInt(hex.slice(1), 16);
  const c = (v) => Math.max(0, Math.min(255, v + amt));
  return "#" + [c(n >> 16), c((n >> 8) & 255), c(n & 255)].map((v) => v.toString(16).padStart(2, "0")).join("");
}

function garment(type, hex, logo = true) {
  const dark = shade(hex, -28), darker = shade(hex, -50), light = shade(hex, 22);
  const ink = parseInt(hex.slice(1, 3), 16) > 150 ? "#2a2420" : "#e8a06a";
  const body = `
    <path d="M58 52 L20 70 L4 150 q-2 8 6 10 l22 6 q8 2 10 -6 l10 -52 V206 q0 8 8 8 h88 q8 0 8 -8 V114 l10 52 q2 8 10 6 l22 -6 q8 -2 6 -10 L180 70 L142 52 Z" fill="${hex}"/>
    <path d="M52 112 V206 q0 8 8 8 h12 V100 z" fill="${dark}" opacity=".35"/>
    <rect x="52" y="196" width="96" height="18" rx="6" fill="${dark}"/>
    <path d="M4 150 l38 12 -2 10 -38 -12z M196 150 l-38 12 2 10 38 -12z" fill="${dark}"/>
    <path d="M60 60 q10 60 6 136" stroke="${light}" stroke-width="5" opacity=".35" fill="none" stroke-linecap="round"/>`;
  const crewNeck = `<path d="M72 46 q28 22 56 0 l14 6 q-42 34 -84 0 z" fill="${dark}"/>`;
  const hood = `
    <path d="M62 56 q-12 -44 38 -50 q50 6 38 50 q-38 22 -76 0z" fill="${dark}"/>
    <path d="M74 54 q4 -30 26 -32 q22 2 26 32 q-26 14 -52 0z" fill="${darker}"/>
    <path d="M92 66 v34 M108 66 v34" stroke="${light}" stroke-width="3" stroke-linecap="round"/>
    <circle cx="92" cy="102" r="3" fill="${light}"/><circle cx="108" cy="102" r="3" fill="${light}"/>
    <path d="M70 150 h60 l8 34 h-76 z" fill="${dark}" opacity=".55"/>`;
  const mark = logo
    ? `<text x="100" y="${type === "hoodie" ? 136 : 118}" text-anchor="middle" font-family="Bebas Neue, Arial" font-size="${type === "hoodie" ? 16 : 22}" letter-spacing="2" fill="${ink}">COPPER WEAR</text>`
    : "";
  return `<svg viewBox="0 0 200 220">${body}${type === "hoodie" ? hood : crewNeck}${mark}</svg>`;
}

// ===== المنتجات =====
const PRODUCTS = [
  { id: 1, name: "هودي إيسنشال", type: "hoodie", price: 950, old: 1150, colors: ["black", "gray", "copper", "navy"], tag: "خصم" },
  { id: 2, name: "هودي أوفرسايز", type: "hoodie", price: 1100, colors: ["beige", "olive", "black"], tag: "الأكثر مبيعًا" },
  { id: 3, name: "هودي زيب", type: "hoodie", price: 1200, colors: ["gray", "navy", "black"], tag: "جديد", zip: true },
  { id: 4, name: "كرونك كلاسيك", type: "crew", price: 750, colors: ["white", "beige", "black", "copper"], tag: "" },
  { id: 5, name: "كرونك أوفرسايز", type: "crew", price: 850, old: 990, colors: ["olive", "gray", "navy"], tag: "خصم" },
  { id: 6, name: "كرونك بيسك", type: "crew", price: 650, colors: ["black", "white", "gray"], tag: "جديد", plain: true },
];

const TYPE_NAME = { hoodie: "هودي", crew: "كرونك" };
const fmt = (n) => `${n.toLocaleString("ar-EG")} ${CURRENCY}`;
const $ = (s, el = document) => el.querySelector(s);
const art = (p, color) => {
  let svg = garment(p.type, COLORS[color].hex, !p.plain);
  if (p.zip) svg = svg.replace("</svg>", `<path d="M100 64 V212" stroke="${shade(COLORS[color].hex, -60)}" stroke-width="3"/></svg>`).replace(/<path d="M70 150 h60 l8 34 h-76 z"[^>]*>/, "").replace(/<path d="M70 150[^>]*>/, "");
  return svg;
};

// حالة الاختيار لكل منتج (لون + مقاس)
const pick = {};
PRODUCTS.forEach((p) => (pick[p.id] = { color: p.colors[0], size: "M" }));

// ===== عرض المنتجات =====
const grid = $("#productGrid");

function cardHTML(p, i) {
  const s = pick[p.id];
  return `
    <article class="product" data-id="${p.id}" style="animation-delay:${i * 60}ms">
      <div class="product__img">
        ${p.tag ? `<span class="product__tag ${p.tag === "خصم" ? "product__tag--sale" : ""}">${p.tag}</span>` : ""}
        ${art(p, s.color)}
      </div>
      <div class="product__body">
        <div class="product__top">
          <div>
            <h3 class="product__name">${p.name}</h3>
            <span class="product__cat">${TYPE_NAME[p.type]} • قطن ٤٠٠ جرام</span>
          </div>
          <span class="price">${fmt(p.price)}${p.old ? `<del>${fmt(p.old)}</del>` : ""}</span>
        </div>
        <span class="label">اللون: <b>${COLORS[s.color].name}</b></span>
        <div class="swatches">
          ${p.colors.map((c) => `<button class="swatch ${c === s.color ? "is-active" : ""}" style="background:${COLORS[c].hex}" data-color="${c}" aria-label="${COLORS[c].name}" title="${COLORS[c].name}"></button>`).join("")}
        </div>
        <span class="label">المقاس:</span>
        <div class="sizes-row">
          ${SIZES.map((z) => `<button class="size ${z === s.size ? "is-active" : ""}" data-size="${z}">${z}</button>`).join("")}
        </div>
        <button class="add-btn" data-add>أضف للسلة</button>
      </div>
    </article>`;
}

let currentFilter = "all";
function renderProducts() {
  const list = currentFilter === "all" ? PRODUCTS : PRODUCTS.filter((p) => p.type === currentFilter);
  grid.innerHTML = list.map(cardHTML).join("");
}

function refreshCard(card) {
  const p = PRODUCTS.find((x) => x.id === +card.dataset.id);
  const tmp = document.createElement("div");
  tmp.innerHTML = cardHTML(p, 0);
  const fresh = tmp.firstElementChild;
  fresh.style.animation = "none";
  card.replaceWith(fresh);
}

$("#filters").addEventListener("click", (e) => {
  const btn = e.target.closest(".chip");
  if (!btn) return;
  document.querySelectorAll(".chip").forEach((c) => c.classList.toggle("is-active", c === btn));
  currentFilter = btn.dataset.filter;
  renderProducts();
});

grid.addEventListener("click", (e) => {
  const card = e.target.closest(".product");
  if (!card) return;
  const id = +card.dataset.id;
  const sw = e.target.closest("[data-color]");
  const sz = e.target.closest("[data-size]");
  if (sw) { pick[id].color = sw.dataset.color; refreshCard(card); }
  else if (sz) { pick[id].size = sz.dataset.size; refreshCard(card); }
  else if (e.target.closest("[data-add]")) addToCart(id, pick[id].color, pick[id].size);
});

// ===== السلة =====
let cart = [];
try { cart = JSON.parse(localStorage.getItem("cw-wear-cart")) || []; } catch { cart = []; }
const saveCart = () => { try { localStorage.setItem("cw-wear-cart", JSON.stringify(cart)); } catch {} };
const keyOf = (c) => `${c.id}-${c.color}-${c.size}`;

function addToCart(id, color, size) {
  const item = cart.find((c) => c.id === id && c.color === color && c.size === size);
  item ? item.qty++ : cart.push({ id, color, size, qty: 1 });
  saveCart();
  renderCart();
  const p = PRODUCTS.find((x) => x.id === id);
  toast(`تمت إضافة ${p.name} (${COLORS[color].name} • ${size}) للسلة`);
  const b = $("#cartOpen");
  b.classList.remove("bump"); void b.offsetWidth; b.classList.add("bump");
}

function changeQty(key, d) {
  const item = cart.find((c) => keyOf(c) === key);
  if (!item) return;
  item.qty += d;
  if (item.qty <= 0) cart = cart.filter((c) => c !== item);
  saveCart();
  renderCart();
}

function totals() {
  const items = cart
    .map((c) => ({ ...c, p: PRODUCTS.find((p) => p.id === c.id) }))
    .filter((x) => x.p && COLORS[x.color]);
  const sub = items.reduce((s, i) => s + i.qty * i.p.price, 0);
  const ship = sub === 0 || sub >= FREE_SHIP_OVER ? 0 : SHIPPING;
  return { items, sub, ship, total: sub + ship };
}

function renderCart() {
  const { items, sub, ship, total } = totals();
  const count = items.reduce((s, i) => s + i.qty, 0);
  $("#cartCount").textContent = count.toLocaleString("ar-EG");
  $("#cartShip").textContent = sub === 0 ? "—" : ship === 0 ? "مجاني 🎉" : fmt(ship);
  $("#cartTotal").textContent = fmt(total);
  $("#cartItems").innerHTML = items.length
    ? items.map((i) => `
      <li class="cart-item">
        <div class="cart-item__img">${art(i.p, i.color)}</div>
        <div>
          <div class="cart-item__name">${i.p.name}</div>
          <div class="cart-item__meta">${COLORS[i.color].name} • مقاس ${i.size}</div>
          <div class="cart-item__price">${fmt(i.p.price)}</div>
          <div class="qty">
            <button data-key="${keyOf(i)}" data-d="1" aria-label="زيادة">+</button>
            <span>${i.qty.toLocaleString("ar-EG")}</span>
            <button data-key="${keyOf(i)}" data-d="-1" aria-label="نقصان">−</button>
          </div>
        </div>
        <button class="cart-item__remove" data-key="${keyOf(i)}" data-d="-${i.qty}" aria-label="حذف">✕</button>
      </li>`).join("")
    : `<li class="cart__empty">السلة فاضية لسه 🛍️<br>اختار قطعتك من المتجر.</li>`;
}

$("#cartItems").addEventListener("click", (e) => {
  const b = e.target.closest("[data-key]");
  if (b) changeQty(b.dataset.key, +b.dataset.d);
});

function toggleCart(open) {
  $("#cart").classList.toggle("is-open", open);
  $("#overlay").classList.toggle("is-open", open);
  $("#cart").setAttribute("aria-hidden", String(!open));
}
$("#cartOpen").addEventListener("click", () => toggleCart(true));
$("#cartClose").addEventListener("click", () => toggleCart(false));
$("#overlay").addEventListener("click", () => toggleCart(false));
document.addEventListener("keydown", (e) => e.key === "Escape" && toggleCart(false));

$("#checkout").addEventListener("click", () => {
  const { items, sub, ship, total } = totals();
  if (!items.length) return toast("السلة فاضية!");
  const lines = items.map((i) => `• ${i.p.name} — ${COLORS[i.color].name} — مقاس ${i.size} × ${i.qty} = ${fmt(i.p.price * i.qty)}`);
  const msg = `أهلًا كوبر وير 👋\nعايز أطلب:\n${lines.join("\n")}\n\nالمجموع: ${fmt(sub)}\nالشحن: ${ship ? fmt(ship) : "مجاني"}\nالإجمالي: ${fmt(total)}`;
  window.open(`https://wa.me/${WHATSAPP_NUMBER}?text=${encodeURIComponent(msg)}`, "_blank");
});

// ===== القائمة في الموبايل =====
$("#menuBtn").addEventListener("click", () => {
  $("#nav").classList.toggle("is-open");
  $("#menuBtn").classList.toggle("is-open");
});
document.querySelectorAll("#nav a").forEach((a) =>
  a.addEventListener("click", () => {
    $("#nav").classList.remove("is-open");
    $("#menuBtn").classList.remove("is-open");
  })
);

// ===== الفورمات =====
$("#newsletter").addEventListener("submit", (e) => {
  e.preventDefault();
  e.target.reset();
  toast("تم الاشتراك! كود الخصم: WEAR10 🎉");
});
$("#contactForm").addEventListener("submit", (e) => {
  e.preventDefault();
  e.target.reset();
  toast("شكرًا لتواصلك! هنرد عليك في أقرب وقت.");
});

// ===== Toast =====
let tt;
function toast(text) {
  const t = $("#toast");
  t.textContent = text;
  t.classList.add("is-show");
  clearTimeout(tt);
  tt = setTimeout(() => t.classList.remove("is-show"), 2600);
}

// ===== ظهور العناصر مع السكرول =====
const io = new IntersectionObserver((entries) => {
  entries.forEach((en) => {
    if (en.isIntersecting) { en.target.classList.add("is-visible"); io.unobserve(en.target); }
  });
}, { threshold: 0.12 });
document.querySelectorAll(".section__head, .feature, .about__text, .about__media, .review, .table-wrap, .contact > *")
  .forEach((el) => { el.classList.add("reveal"); io.observe(el); });

// ===== تشغيل =====
$("#heroArt").innerHTML = garment("hoodie", COLORS.black.hex);
$("#aboutArt").innerHTML = garment("crew", COLORS.beige.hex) + garment("hoodie", COLORS.copper.hex);
$("#year").textContent = new Date().getFullYear().toLocaleString("ar-EG", { useGrouping: false });
renderProducts();
renderCart();
