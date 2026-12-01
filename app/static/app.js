// Общие функции для всех страниц: запросы к API, сообщения, меню, перевод интерфейса.

const token = () => localStorage.getItem("token");

// ---------- язык интерфейса ----------
const LANGS = { ru: "RU", kk: "ҚАЗ", en: "EN" };
const LOCALES = { ru: "ru-RU", kk: "kk-KZ", en: "en-GB" };
let lang = localStorage.getItem("lang");
if (!(lang in LANGS)) lang = "ru";
const LOCALE = LOCALES[lang];

// Перевод по русской фразе-ключу: tr("Корзина ({n})", { n: 3 }).
// Нет перевода (или язык русский) — вернётся сама фраза. {имя} заменяется значением из params.
function tr(text, params = {}) {
  const table = typeof DICT !== "undefined" ? DICT[lang] : null;
  const translated = (table && table[text]) || text;
  return translated.replace(/\{(\w+)\}/g, (_, key) => (key in params ? params[key] : `{${key}}`));
}

// Переводит то, что уже лежит в странице: текстовые узлы и подсказки в полях (placeholder)
function translateDom(root = document.body) {
  if (lang === "ru") return;
  const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
  for (let node = walker.nextNode(); node; node = walker.nextNode()) {
    const text = node.nodeValue.trim();
    if (text && !["SCRIPT", "STYLE"].includes(node.parentElement.tagName)) {
      const translated = tr(text);
      if (translated !== text) node.nodeValue = node.nodeValue.replace(text, translated);
    }
  }
  root.querySelectorAll("[placeholder]").forEach((el) => { el.placeholder = tr(el.placeholder); });
}

// Переключатель языка: запоминаем выбор и перезагружаем страницу
function renderLangSwitcher() {
  const select = document.getElementById("lang");
  Object.entries(LANGS).forEach(([code, label]) => select.add(new Option(label, code)));
  select.value = lang;
  select.addEventListener("change", () => {
    localStorage.setItem("lang", select.value);
    location.reload();
  });
}

// ---------- вспомогательные функции ----------
// Экранирование: всё, что пришло с сервера, вставляется в HTML только через esc()
const esc = (s) => String(s).replace(/[&<>"']/g, (c) =>
  ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

// 1490 -> «1 490 ₸», 0 -> «Бесплатно»
const money = (n) => (n === 0 ? tr("Бесплатно") : n.toLocaleString(LOCALE) + " ₸");

// «★ 4.5 (12)» или «нет оценок»; stars(4) -> «★★★★☆»
const ratingText = (t) => (t.rating === null ? tr("нет оценок") : `★ ${t.rating} (${t.reviews_count})`);
const stars = (n) => "★".repeat(n) + "☆".repeat(5 - n);

// 187 секунд -> «3:07»
const fmtTime = (s) => Math.floor(s / 60) + ":" + String(s % 60).padStart(2, "0");

// Обёртка над fetch: добавляет JWT и язык, превращает ошибки API в исключения с понятным текстом
async function api(path, { json, ...options } = {}) {
  const headers = { "Accept-Language": lang };
  if (token()) headers.Authorization = "Bearer " + token();
  if (json !== undefined) {
    headers["Content-Type"] = "application/json";
    options.body = JSON.stringify(json);
  }
  const res = await fetch("/api" + path, { ...options, headers });

  if (res.status === 401 && path !== "/auth/login") {
    localStorage.removeItem("token");
    location.href = "/login";
    throw new Error(tr("Требуется вход"));
  }
  if (res.status === 204) return null;

  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(errorText(data, res.status));
  return data;
}

// Названия полей в сообщениях об ошибках ввода
const FIELDS = { username: "Логин", password: "Пароль", quantity: "Количество", rating: "Оценка", comment: "Комментарий" };

// Ошибка валидации (422) одним предложением на языке интерфейса
function validationText(e) {
  const rules = {
    missing: "обязательное поле",
    string_too_short: "слишком короткое значение (минимум {min_length})",
    string_too_long: "слишком длинное значение (максимум {max_length})",
    string_pattern_mismatch: "недопустимые символы",
    greater_than_equal: "значение не меньше {ge}",
    less_than_equal: "значение не больше {le}",
    int_parsing: "нужно целое число",
  };
  const field = e.loc[e.loc.length - 1];
  const name = FIELDS[field] ? tr(FIELDS[field]) : field;
  return name + ": " + (rules[e.type] ? tr(rules[e.type], e.ctx || {}) : e.msg);
}

// 422 приходит списком ошибок Pydantic, остальные ошибки — строкой в detail (её переводит сервер)
function errorText(data, status) {
  if (Array.isArray(data.detail)) return data.detail.map(validationText).join("; ");
  return data.detail || tr("Ошибка {status}", { status });
}

function notify(text, ok = false) {
  const el = document.getElementById("msg");
  el.textContent = text;
  el.className = (ok ? "ok" : "err") + " show";
  setTimeout(() => el.classList.remove("show"), 4000);
}

function logout() {
  localStorage.removeItem("token");
  location.href = "/";
}

async function renderNav() {
  const box = document.getElementById("nav-links");
  if (!token()) {
    box.innerHTML = `<a href="/login">${tr("Войти")}</a>`;
    return;
  }
  const [me, cart] = await Promise.all([api("/auth/me"), api("/cart")]);
  box.innerHTML = `<a href="/cart">${tr("Корзина ({n})", { n: cart.count })}</a>
    <a href="/profile">${tr("Кабинет: {name}", { name: esc(me.username) })}</a><a href="#" onclick="logout()">${tr("Выйти")}</a>`;
}

document.documentElement.lang = lang;
renderLangSwitcher();
translateDom();
document.title = tr(document.title);
renderNav();