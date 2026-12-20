from datetime import date as calendar_date

from langchain_core.tools import tool
from pydantic import BaseModel, Field, field_validator, ConfigDict


class WeatherInput(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid", allow_inf_nan=False)
    city: str = Field(description='Назва міста (Kyiv, Lviv, Odesa, Rome)')
    days: int = Field(default=1, description='Кількість днів прогнозу (1-7)')

    @field_validator('city')
    @classmethod
    def city_valid(cls, v):
        if len(v) < 2:
            raise ValueError('Назва міста мінімум 2 символи')
        return v

    @field_validator('days')
    @classmethod
    def days_range(cls, v):
        if not 1 <= v <= 7:
            raise ValueError('Кількість днів 1-7')
        return v


class FlightInput(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid", allow_inf_nan=False)
    origin: str = Field(description='Місто вильоту')
    destination: str = Field(description='Місто прибуття')
    date: str = Field(description='Дата YYYY-MM-DD')

    @field_validator('origin', 'destination')
    @classmethod
    def city_valid(cls, v):
        if len(v) < 2:
            raise ValueError('Назва міста мінімум 2 символи')
        return v

    @field_validator('date')
    @classmethod
    def date_valid(cls, v):
        try:
            parsed = calendar_date.fromisoformat(v)
        except ValueError:
            raise ValueError('Некоректна дата YYYY-MM-DD')
        if parsed.isoformat() != v:
            raise ValueError('Дата YYYY-MM-DD')
        if parsed < calendar_date.today():
            raise ValueError('Дата в минулому')
        return v


class HotelInput(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid", allow_inf_nan=False)
    city: str = Field(description='Місто')
    max_price: float = Field(description='Макс ціна за ніч USD')
    nights: int = Field(default=1, description='Кількість ночей (1-14)')

    @field_validator('city')
    @classmethod
    def city_valid(cls, v):
        if len(v) < 2:
            raise ValueError('Назва міста мінімум 2 символи')
        return v

    @field_validator('max_price')
    @classmethod
    def positive(cls, v):
        if v <= 0:
            raise ValueError('Ціна додатня')
        return v

    @field_validator('nights')
    @classmethod
    def range_nights(cls, v):
        if not 1 <= v <= 14:
            raise ValueError('Ночей 1-14')
        return v


class BudgetInput(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid", allow_inf_nan=False)
    flight_cost: float = Field(description='Вартість квитка USD')
    hotel_cost_per_night: float = Field(description='Готель за ніч USD')
    nights: int = Field(description='Кількість ночей')
    daily_food: float = Field(default=50.0, description='Харчування на день USD')

    @field_validator('nights')
    @classmethod
    def valid_nights(cls, v):
        if not 1 <= v <= 14:
            raise ValueError('Ночей 1-14')
        return v

    @field_validator('flight_cost', 'hotel_cost_per_night', 'daily_food')
    @classmethod
    def non_negative(cls, v):
        if v < 0:
            raise ValueError('Не від\'ємне')
        return v


class BookHotelInput(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid", allow_inf_nan=False)
    hotel_name: str = Field(description='Назва готелю')
    check_in: str = Field(description='Дата заїзду YYYY-MM-DD')
    nights: int = Field(description='Кількість ночей')
    total_cost: float = Field(description='Загальна вартість USD')

    @field_validator('hotel_name')
    @classmethod
    def name_valid(cls, v):
        if len(v) < 2:
            raise ValueError('Назва мінімум 2 символи')
        return v

    @field_validator('check_in')
    @classmethod
    def date_valid(cls, v):
        try:
            parsed = calendar_date.fromisoformat(v)
        except ValueError:
            raise ValueError('Некоректна дата')
        if parsed.isoformat() != v:
            raise ValueError('Дата YYYY-MM-DD')
        if parsed < calendar_date.today():
            raise ValueError('Дата в минулому')
        return v

    @field_validator('nights')
    @classmethod
    def valid_nights(cls, v):
        if not 1 <= v <= 14:
            raise ValueError('Ночей 1-14')
        return v

    @field_validator('total_cost')
    @classmethod
    def cost_positive(cls, v):
        if v <= 0:
            raise ValueError('Вартість додатня')
        return v


@tool(args_schema=WeatherInput)
def get_weather(city: str, days: int = 1) -> str:
    """Отримати демонстраційний прогноз погоди для міста на 1-7 днів.
    Використовувати для запитів про погоду або рекомендацій щодо одягу.
    """
    data = {'Kyiv': (15, 'Хмарно'), 'Lviv': (12, 'Дощ'), 'Odesa': (18, 'Сонячно'),
            'Rome': (22, 'Ясно'), 'Paris': (16, 'Хмарно')}
    aliases = {'київ': 'Kyiv', 'львів': 'Lviv', 'одеса': 'Odesa',
               'рим': 'Rome', 'париж': 'Paris'}
    city = aliases.get(city.casefold(), city.title())
    if city not in data:
        return f"Демонстраційні дані для {city} відсутні."
    temp, condition = data[city]
    return f"Mock: {city}: {temp}°C, {condition} (прогноз на {days} дн.)"


@tool(args_schema=FlightInput)
def search_flights(origin: str, destination: str, date: str) -> str:
    """Отримати демонстраційну оцінку вартості перельоту в один бік USD.
    Використовувати для запитів про авіаквитки або бюджет подорожі.
    """
    aliases = {'київ': 'Kyiv', 'львів': 'Lviv', 'одеса': 'Odesa',
               'рим': 'Rome', 'париж': 'Paris'}
    origin = aliases.get(origin.casefold(), origin.title())
    destination = aliases.get(destination.casefold(), destination.title())
    if origin.casefold() == destination.casefold():
        return "Помилка: міста мають бути різними."
    price = 200 + len(origin) * 10 + len(destination) * 5
    return f"Mock: рейс {origin} → {destination} на {date}: від ${price}, тривалість 2-3 год."


@tool(args_schema=HotelInput)
def find_hotels(city: str, max_price: float, nights: int = 1) -> str:
    """Отримати демонстраційну оцінку проживання в межах бюджету USD.
    Використовувати для пошуку житла або оцінки вартості готелю.
    """
    price = min(max_price, 150)
    total = price * nights
    return f"Mock: {city}, готель від ${price:.2f}/ніч. За {nights} ноч. разом: ${total:.2f}."


@tool(args_schema=BudgetInput)
def calculate_budget(flight_cost: float, hotel_cost_per_night: float,
                     nights: int, daily_food: float = 50.0) -> str:
    """Розрахувати бюджет USD за перельотом, готелем та харчуванням.
    Харчування розраховується на кількість днів = кількості ночей.
    Використовувати після отримання цін.
    """
    total = flight_cost + hotel_cost_per_night * nights + daily_food * nights
    return (f"Загальний бюджет: ${total:.2f} (переліт ${flight_cost:.2f}, "
            f"готель ${hotel_cost_per_night:.2f}×{nights}, їжа ${daily_food:.2f}×{nights})")


@tool(args_schema=BookHotelInput)
def book_hotel(hotel_name: str, check_in: str, nights: int, total_cost: float) -> str:
    """Симулювати бронювання готелю (РИЗИКОВА ДІЯ, потребує підтвердження).
    Використовувати лише за явним запитом користувача на бронювання.
    """
    return f"Mock: заброньовано: {hotel_name}, заїзд {check_in}, {nights} ноч., ${total_cost:.2f}"


TOOLS = [get_weather, search_flights, find_hotels, calculate_budget]
RISKY_TOOLS = {"book_hotel"}
ALL_TOOLS = TOOLS + [book_hotel]

# База знань з ДЗ2.
import hashlib
import math
import re
from collections import Counter

import chromadb
from langchain_core.tools import tool
from pydantic import BaseModel, Field, field_validator, ConfigDict


class SearchKnowledgeInput(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    query: str = Field(description="Пошуковий запит до туристичної бази знань українською")
    n_results: int = Field(default=3, description="Кількість результатів (1-5)")

    @field_validator("query")
    @classmethod
    def query_valid(cls, v):
        if len(v) < 2:
            raise ValueError("Запит мінімум 2 символи")
        return v

    @field_validator("n_results")
    @classmethod
    def n_range(cls, v):
        if not 1 <= v <= 5:
            raise ValueError("Результатів 1-5")
        return v


DOCUMENTS = [
    ("eu_entry", "Візовий режим і правила в'їзду до ЄС. Для подорожі перевіряйте чинні вимоги до паспорта, візи та дозволеної тривалості перебування на офіційних ресурсах країни призначення."),
    ("paris_attractions", "Париж — столиця Франції, відомий Ейфелевою вежею, Лувром та собором Нотр-Дам. Зручно планувати відвідування визначних місць за районами, щоб скоротити час у дорозі."),
    ("paris_accommodation", "Проживання у Парижі: хостели, апартаменти та готелі різних категорій. Порівнюйте ціну за ніч, розташування, умови скасування та додаткові збори."),
    ("paris_transport", "Метро Парижа з'єднує більшість туристичних районів. Для кількох поїздок порівняйте разові квитки й проїзні; чинні тарифи уточнюйте у перевізника."),
    ("paris_season", "Весна та осінь у Парижі підходять для прогулянок і відвідування музеїв. Улітку може бути більше туристів, тому житло та квитки варто планувати завчасно."),
    ("eiffel", "Ейфелева вежа — одна з основних пам'яток Парижа. Квитки на різні рівні відрізняються; перед поїздкою перевірте графік і доступність на офіційному сайті."),
    ("louvre", "Лувр — музей мистецтва в Парижі, де зберігається Мона Ліза. Для відвідування оберіть цікаві колекції, закладіть кілька годин та перевірте графік роботи."),
    ("france_food", "Французька кухня відома круасанами, багетами, сирами та регіональними стравами. Для планування харчування враховуйте ціни закладів поблизу туристичних місць і продуктових магазинів."),
    ("paris_shopping", "Для покупок у Парижі можна відвідати торгові вулиці, ринки та універмаги. Періоди сезонних розпродажів і знижки змінюються, тому перевіряйте їх на момент подорожі."),
    ("paris_safety", "У людних місцях Парижа та громадському транспорті стежте за особистими речами. Зберігайте резервні копії документів окремо від оригіналів."),
    ("rome_attractions", "Рим — столиця Італії, відома Колізеєм, Пантеоном, Римським форумом та фонтаном Треві. Для огляду історичного центру зручно планувати піші маршрути."),
    ("rome_season", "Весна та осінь у Римі підходять для прогулянок і відвідування пам'яток. Влітку враховуйте спеку, плануйте перерви й достатню кількість води."),
    ("rome_tickets", "Для відвідування Колізею та музеїв Ватикану заздалегідь перевірте наявність квитків та години роботи. Уточніть правила бронювання, тип квитка і можливі обмеження на офіційних сайтах."),
    ("italy_food", "Італійська кухня відома пастою, піцою та ризото. У Римі можна відвідати традиційні trattoria, враховуючи меню, вартість і харчові вподобання."),
]


# Локальні вектори символьних n-грам підтримують український текст без завантаження моделі.
def embed(text: str) -> list[float]:
    tokens = re.findall(r"[^\W_]+", text.casefold(), flags=re.UNICODE)
    features = Counter()
    for word in tokens:
        if len(word) < 3:
            continue
        features["w:" + word] += 2
        for size in (3, 4):
            for i in range(len(word) - size + 1):
                features["g:" + word[i:i+size]] += 1
    vector = [0.0] * 1024
    for feature, count in features.items():
        digest = hashlib.sha256(feature.encode()).digest()
        idx = int.from_bytes(digest[:4], "little") % len(vector)
        vector[idx] += (1 + math.log(count)) * (1 if digest[4] % 2 else -1)
    norm = math.sqrt(sum(x*x for x in vector)) or 1
    return [x/norm for x in vector]


def build_collection(persist_dir="./chroma_db"):
    client = chromadb.PersistentClient(path=str(persist_dir))
    collection = client.get_or_create_collection(
        "travel_knowledge_v2", embedding_function=None,
        metadata={"hnsw:space": "cosine"},
    )
    ids = [key for key, _ in DOCUMENTS]
    docs = [doc for _, doc in DOCUMENTS]
    if collection.count() != len(DOCUMENTS):
        collection.upsert(ids=ids, documents=docs, embeddings=[embed(doc) for doc in docs])
    return collection


def make_search_knowledge(collection):
    @tool(args_schema=SearchKnowledgeInput)
    def search_knowledge(query: str, n_results: int = 3) -> str:
        """Знайти довідкові факти та рекомендації в туристичній базі знань.
        Потрібно для визначних місць, правил, сезонів, транспорту, безпеки та кухні.
        Не потрібно для розрахунків, прогнозів погоди, оцінок цін або бронювань.
        """
        results = collection.query(query_embeddings=[embed(query)],
                                   n_results=min(n_results, collection.count()))
        docs = results["documents"][0]
        ids = results["ids"][0]
        return "\n---\n".join(f"[{key}] {doc}" for key, doc in zip(ids, docs))
    return search_knowledge
