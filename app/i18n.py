SUPPORTED = ("ru", "kk", "en")

# Сообщения API: ключом служит русский текст, который стоит в коде (HTTPException).
# Для русского языка перевод не нужен. Если перевода нет, клиент получит исходный текст.
MESSAGES = {
    "Имя пользователя уже занято": {
        "kk": "Бұл пайдаланушы аты бос емес", "en": "This username is already taken"},
    "Неверный логин или пароль": {
        "kk": "Логин немесе құпия сөз қате", "en": "Invalid username or password"},
    "Недействительный токен": {
        "kk": "Жарамсыз токен", "en": "Invalid token"},
    "Требуется роль администратора": {
        "kk": "Әкімші рөлі қажет", "en": "Administrator role required"},
    "Объект не найден": {
        "kk": "Нысан табылмады", "en": "Object not found"},
    "Такая категория уже существует": {
        "kk": "Мұндай санат бұрыннан бар", "en": "This category already exists"},
    "В категории есть тесты, сначала удалите или перенесите их": {
        "kk": "Санатта тесттер бар, алдымен оларды жойыңыз немесе көшіріңіз",
        "en": "The category has tests: delete or move them first"},
    "Минимальная цена больше максимальной": {
        "kk": "Ең төмен баға ең жоғары бағадан артық", "en": "Minimum price is greater than maximum price"},
    "Этого теста нет в корзине": {
        "kk": "Бұл тест себетте жоқ", "en": "This test is not in the cart"},
    "Корзина пуста": {
        "kk": "Себет бос", "en": "The cart is empty"},
    "Это не ваш заказ": {
        "kk": "Бұл сіздің тапсырысыңыз емес", "en": "This is not your order"},
    "В тесте пока нет вопросов": {
        "kk": "Тестте әзірге сұрақтар жоқ", "en": "This test has no questions yet"},
    "Нет доступных попыток: добавьте тест в корзину и оформите заказ": {
        "kk": "Қолжетімді әрекеттер жоқ: тестті себетке қосып, тапсырыс беріңіз",
        "en": "No attempts left: add the test to the cart and place an order"},
    "Это не ваша попытка": {
        "kk": "Бұл сіздің әрекетіңіз емес", "en": "This is not your attempt"},
    "Попытка уже завершена": {
        "kk": "Әрекет аяқталған", "en": "The attempt is already finished"},
    "Время вышло, попытка засчитана с нулевым результатом": {
        "kk": "Уақыт аяқталды, әрекет нөлдік нәтижемен есептелді",
        "en": "Time is up: the attempt was recorded with a zero score"},
    "Оценить тест можно после прохождения хотя бы одной попытки": {
        "kk": "Тестті кемінде бір әрекеттен кейін бағалауға болады",
        "en": "You can rate a test after completing at least one attempt"},
    "У вас нет отзыва на этот тест": {
        "kk": "Бұл тестке пікіріңіз жоқ", "en": "You have no review for this test"},
    # сообщение самого FastAPI (английское), его тоже переводим
    "Not authenticated": {"ru": "Вход не выполнен", "kk": "Жүйеге кірмегенсіз"},
}


def pick_language(header: str | None) -> str:
    """Выбирает язык по заголовку Accept-Language: первый из поддерживаемых, иначе русский."""
    for part in (header or "").split(","):
        code = part.split(";")[0].strip().lower()[:2]
        if code in SUPPORTED:
            return code
    return "ru"


def translate(text: str, lang: str) -> str:
    """Переводит сообщение. Если перевода нет, возвращает исходный текст."""
    return MESSAGES.get(text, {}).get(lang, text)