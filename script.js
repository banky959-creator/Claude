// ===== إعدادات المتجر =====
const WHATSAPP_NUMBER = "201000000000"; // غيّر الرقم ده لرقم الواتساب بتاعك (بالصيغة الدولية بدون +)
const CURRENCY = "ج.م";

// ===== رسومات المنتجات (SVG) =====
const G = `<defs>
  <linearGradient id="g{id}" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#f3b27a"/><stop offset=".5" stop-color="#c8743a"/><stop offset="1" stop-color="#7a3a17"/></linearGradient>
  <linearGradient id="h{id}" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#8a4420"/><stop offset=".5" stop-color="#e79a5e"/><stop offset="1" stop-color="#8a4420"/></linearGradient>
</defs>`;

const SHAPES = {
  pot: `<ellipse cx="100" cy="62" rx="64" ry="12" fill="url(#h{id})"/>
    <path d="M36 62 v70 q0 30 64 30 q64 0 64 -30 v-70 z" fill="url(#g{id})"/>
    <path d="M36 72 h-22 q-8 0 -8 8 v4 h30 M164 72 h22 q8 0 8 8 v4 h-30" fill="url(#h{id})"/>
    <path d="M52 80 q-4 40 6 70" stroke="#fff" stroke-width="6" opacity=".25" fill="none" stroke-linecap="round"/>
    <path d="M36 100 h128" stroke="#7a3a17" stroke-width="2" opacity=".4"/>`,
  pan: `<ellipse cx="85" cy="100" rx="70" ry="22" fill="url(#h{id})"/>
    <path d="M15 100 q0 40 70 40 q70 0 70 -40" fill="url(#g{id})"/>
    <rect x="150" y="92" width="48" height="12" rx="6" fill="url(#h{id})" transform="rotate(-10 150 98)"/>
    <ellipse cx="85" cy="100" rx="58" ry="15" fill="#7a3a17" opacity=".35"/>`,
  dallah: `<path d="M92 22 q8 -16 16 0 z" fill="url(#h{id})"/>
    <ellipse cx="100" cy="30" rx="24" ry="7" fill="url(#h{id})"/>
    <path d="M80 32 q-4 32 -24 56 q-20 32 0 88 h88 q20 -56 0 -88 q-20 -24 -24 -56 z" fill="url(#g{id})"/>
    <path d="M60 94 q-40 -16 -52 -56 q-2 -6 5 -5 q20 40 52 44 z" fill="url(#h{id})"/>
    <path d="M144 66 q44 8 36 56 q-4 24 -32 36" fill="none" stroke="url(#h{id})" stroke-width="10" stroke-linecap="round"/>
    <ellipse cx="100" cy="176" rx="50" ry="8" fill="#7a3a17"/>
    <path d="M86 60 q-8 50 -4 104" stroke="#fff" stroke-width="5" opacity=".25" fill="none" stroke-linecap="round"/>`,
  kanaka: `<path d="M70 70 h60 l14 90 q2 12 -12 12 h-64 q-14 0 -12 -12 z" fill="url(#g{id})"/>
    <path d="M100 70 l0 -14 q-36 -4 -60 20" stroke="url(#h{id})" stroke-width="8" fill="none" stroke-linecap="round"/>
    <ellipse cx="100" cy="70" rx="30" ry="6" fill="#f3b27a"/>
    <path d="M80 86 l-6 70" stroke="#fff" stroke-width="5" opacity=".25" stroke-linecap="round"/>`,
  cup: `<path d="M48 60 h88 l-10 100 q-2 12 -14 12 h-40 q-12 0 -14 -12 z" fill="url(#g{id})"/>
    <ellipse cx="92" cy="60" rx="44" ry="9" fill="#f3b27a"/>
    <path d="M134 80 q38 0 34 36 q-4 28 -40 30" fill="none" stroke="url(#h{id})" stroke-width="10" stroke-linecap="round"/>
    <path d="M64 76 l6 80" stroke="#fff" stroke-width="5" opacity=".25" stroke-linecap="round"/>`,
  tray: `<ellipse cx="100" cy="110" rx="90" ry="40" fill="url(#g{id})"/>
    <ellipse cx="100" cy="104" rx="76" ry="30" fill="url(#h{id})" opacity=".6"/>
    <g fill="none" stroke="#7a3a17" stroke-width="2" opacity=".5"><ellipse cx="100" cy="104" rx="50" ry="18"/><ellipse cx="100" cy="104" rx="24" ry="8"/></g>`,
  pitcher: `<path d="M70 40 h56 l-6 20 q30 30 20 90 q-4 22 -40 22 q-36 0 -40 -22 q-10 -60 16 -90 z" fill="url(#g{id})"/>
    <path d="M126 40 l20 -8 l-12 22" fill="url(#h{id})"/>
    <path d="M72 70 q-34 6 -30 46 q4 24 30 30" fill="none" stroke="url(#h{id})" stroke-width="10" stroke-linecap="round"/>
    <path d="M86 70 q-8 40 0 86" stroke="#fff" stroke-width="5" opacity=".25" fill="none" stroke-linecap="round"/>`,
  lantern: `<path d="M100 14 v16" stroke="#7a3a17" stroke-width="3"/><circle cx="100" cy="12" r="6" fill="none" stroke="url(#h{id})" stroke-width="4"/>
    <path d="M80 30 h40 l10 20 h-60 z" fill="url(#h{id})"/>
    <path d="M70 50 h60 q14 50 0 100 h-60 q-14 -50 0 -100 z" fill="url(#g{id})"/>
    <g fill="#fff3d6" opacity=".85"><circle cx="100" cy="80" r="5"/><circle cx="86" cy="100" r="4"/><circle cx="114" cy="100" r="4"/><circle cx="100" cy="120" r="5"/><path d="M100 92 l5 8 l-5 8 l-5 -8z"/></g>
    <path d="M74 150 h52 l-8 16 h-36 z" fill="url(#h{id})"/>`,
  vase: `<path d="M84 30 h32 v20 q40 30 34 80 q-6 40 -50 40 q-44 0 -50 -40 q-6 -50 34 -80 z" fill="url(#g{id})"/>
    <ellipse cx="100" cy="30" rx="20" ry="5" fill="#f3b27a"/>
    <g fill="none" stroke="#7a3a17" stroke-width="2" opacity=".45"><path d="M58 110 q42 18 84 0"/><path d="M62 130 q38 14 76 0"/></g>
    <path d="M76 70 q-14 40 0 84" stroke="#fff" stroke-width="5" opacity=".25" fill="none" stroke-linecap="round"/>`,
};

function art(shape, id) {
  return `<svg viewBox="0 0 200 190">${(G + SHAPES[shape]).replaceAll("{id}", id)}</svg>`;
}

// ===== المنتجات =====
const PRODUCTS = [
  { id: 1, name: "حلة نحاس مبطنة", cat: "cookware", shape: "pot", price: 1450, old: 1700, desc: "حلة نحاس سميك مبطنة بالقصدير، مثالية للطبخ البطيء.", tag: "خصم" },
  { id: 2, name: "طاسة نحاس", cat: "cookware", shape: "pan", price: 980, desc: "توزيع حرارة متساوي ويد نحاس متينة.", tag: "" },
  { id: 3, name: "دلة قهوة عربية", cat: "coffee", shape: "dallah", price: 1250, desc: "دلة منقوشة يدويًا بتصميم تراثي أصيل.", tag: "الأكثر مبيعًا" },
  { id: 4, name: "كنكة قهوة تركي", cat: "coffee", shape: "kanaka", price: 320, desc: "كنكة نحاس بيد طويلة لأحلى وش قهوة.", tag: "" },
  { id: 5, name: "مج نحاس", cat: "serving", shape: "cup", price: 280, old: 350, desc: "مج نحاس نقي للمشروبات الباردة والسموذي.", tag: "خصم" },
  { id: 6, name: "صينية تقديم منقوشة", cat: "serving", shape: "tray", price: 890, desc: "صينية دائرية بنقوش إسلامية محفورة يدويًا.", tag: "" },
  { id: 7, name: "إبريق ماية", cat: "serving", shape: "pitcher", price: 760, desc: "إبريق نحاس للماية بسعة ١.٥ لتر.", tag: "جديد" },
  { id: 8, name: "فانوس نحاس", cat: "decor", shape: "lantern", price: 640, desc: "فانوس مخرّم بيعكس نور دافي وظلال ساحرة.", tag: "" },
  { id: 9, name: "فازة ديكور", cat: "decor", shape: "vase", price: 540, desc: "فازة نحاس بلمسة عتيقة تزين أي ركن.", tag: "جديد" },
];

const CATS = { cookware: "أواني طبخ", coffee: "قهوة وشاي", serving: "تقديم", decor: "ديكور" };

const fmt = (n) => `${n.toLocaleString("ar-EG")} ${CURRENCY}`;
const $ = (s) => document.querySelector(s);

// ===== عرض المنتجات =====
const grid = $("#productGrid");

function renderProducts(filter = "all") {
  const list = filter === "all" ? PRODUCTS : PRODUCTS.filter((p) => p.cat === filter);
  grid.innerHTML = list.map((p, i) => `
    <article class="product" style="animation-delay:${i * 60}ms">
      <div class="product__img">
        ${p.tag ? `<span class="product__tag ${p.tag === "خصم" ? "product__tag--sale" : ""}">${p.tag}</span>` : ""}
        ${art(p.shape, "p" + p.id)}
      </div>
      <div class="product__body">
        <span class="product__cat">${CATS[p.cat]}</span>
        <h3 class="product__name">${p.name}</h3>
        <p class="product__desc">${p.desc}</p>
        <div class="product__foot">
          <span class="price">${fmt(p.price)}${p.old ? `<del>${fmt(p.old)}</del>` : ""}</span>
          <button class="add-btn" data-add="${p.id}" aria-label="أضف ${p.name} للسلة">+</button>
        </div>
      </div>
    </article>`).join("");
}

$("#filters").addEventListener("click", (e) => {
  const btn = e.target.closest(".chip");
  if (!btn) return;
  document.querySelectorAll(".chip").forEach((c) => c.classList.toggle("is-active", c === btn));
  renderProducts(btn.dataset.filter);
});

grid.addEventListener("click", (e) => {
  const btn = e.target.closest("[data-add]");
  if (btn) addToCart(+btn.dataset.add);
});

// ===== السلة =====
let cart = [];
try { cart = JSON.parse(localStorage.getItem("cw-cart")) || []; } catch { cart = []; }

function saveCart() {
  try { localStorage.setItem("cw-cart", JSON.stringify(cart)); } catch {}
}

function addToCart(id) {
  const item = cart.find((c) => c.id === id);
  item ? item.qty++ : cart.push({ id, qty: 1 });
  saveCart();
  renderCart();
  const p = PRODUCTS.find((x) => x.id === id);
  toast(`تمت إضافة "${p.name}" للسلة`);
  const b = $("#cartOpen");
  b.classList.remove("bump"); void b.offsetWidth; b.classList.add("bump");
}

function changeQty(id, d) {
  const item = cart.find((c) => c.id === id);
  if (!item) return;
  item.qty += d;
  if (item.qty <= 0) cart = cart.filter((c) => c.id !== id);
  saveCart();
  renderCart();
}

function renderCart() {
  const items = cart.map((c) => ({ ...PRODUCTS.find((p) => p.id === c.id), qty: c.qty })).filter((x) => x.name);
  const count = items.reduce((s, i) => s + i.qty, 0);
  const total = items.reduce((s, i) => s + i.qty * i.price, 0);
  $("#cartCount").textContent = count.toLocaleString("ar-EG");
  $("#cartTotal").textContent = fmt(total);
  $("#cartItems").innerHTML = items.length
    ? items.map((i) => `
      <li class="cart-item">
        <div class="cart-item__img">${art(i.shape, "c" + i.id)}</div>
        <div>
          <div class="cart-item__name">${i.name}</div>
          <div class="cart-item__price">${fmt(i.price)}</div>
          <div class="qty">
            <button data-qty="${i.id}" data-d="1" aria-label="زيادة">+</button>
            <span>${i.qty.toLocaleString("ar-EG")}</span>
            <button data-qty="${i.id}" data-d="-1" aria-label="نقصان">−</button>
          </div>
        </div>
        <button class="cart-item__remove" data-qty="${i.id}" data-d="-${i.qty}" aria-label="حذف">🗑</button>
      </li>`).join("")
    : `<li class="cart__empty">السلة فاضية لسه 🛒<br>ضيف منتجات من التشكيلة.</li>`;
}

$("#cartItems").addEventListener("click", (e) => {
  const b = e.target.closest("[data-qty]");
  if (b) changeQty(+b.dataset.qty, +b.dataset.d);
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
  if (!cart.length) return toast("السلة فاضية!");
  const lines = cart.map((c) => {
    const p = PRODUCTS.find((x) => x.id === c.id);
    return `• ${p.name} × ${c.qty} = ${fmt(p.price * c.qty)}`;
  });
  const total = cart.reduce((s, c) => s + c.qty * PRODUCTS.find((p) => p.id === c.id).price, 0);
  const msg = `مرحبًا كوبر وير 👋\nعايز أطلب:\n${lines.join("\n")}\n\nالإجمالي: ${fmt(total)}`;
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
  toast("تم الاشتراك! كود الخصم: COPPER10 🎉");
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
document.querySelectorAll(".section__head, .feature, .about__text, .about__media, .care__step, .review, .contact > *")
  .forEach((el) => { el.classList.add("reveal"); io.observe(el); });

// ===== تشغيل =====
$("#year").textContent = new Date().getFullYear().toLocaleString("ar-EG", { useGrouping: false });
renderProducts();
renderCart();
