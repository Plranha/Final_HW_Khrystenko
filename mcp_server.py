import hmac
import json
import os

from mcp.server.fastmcp import FastMCP
from tools_legacy import (
    get_weather as weather, search_flights as flights, find_hotels as hotels,
    calculate_budget as budget, book_hotel as booking,
)

mcp = FastMCP("travel-assistant")
RESOURCE_URI = "travel://guide"


def response(status, **data):
    return json.dumps({"status": status, **data}, ensure_ascii=False)


def invoke(tool, params):
    try:
        result = tool.invoke(params)
        if str(result).startswith("Помилка:") or "відсутні" in str(result):
            return response("error", error=str(result))
        return response("success", data=str(result), data_source="mock")
    except Exception as exc:
        return response("error", error=f"{type(exc).__name__}: {exc}")


@mcp.tool()
def get_weather(city: str, days: int = 1) -> str:
    """Отримати демонстраційний прогноз погоди міста на 1–7 днів. Місто англійською; результат не є поточним прогнозом."""
    return invoke(weather, {"city": city, "days": days})


@mcp.tool()
def search_flights(origin: str, destination: str, date: str) -> str:
    """Оцінити умовну ціну перельоту в USD у один бік. Потрібні різні міста та дата YYYY-MM-DD не в минулому."""
    return invoke(flights, {"origin": origin, "destination": destination, "date": date})


@mcp.tool()
def find_hotels(city: str, max_price: float, nights: int = 1) -> str:
    """Оцінити демонстраційне проживання у місті в USD. Додатня максимальна ціна за ніч, 1–14 ночей."""
    return invoke(hotels, {"city": city, "max_price": max_price, "nights": nights})


@mcp.tool()
def calculate_budget(flight_cost: float, hotel_cost_per_night: float,
                     nights: int, daily_food: float = 50.0) -> str:
    """Розрахувати загальний бюджет із невід'ємних вартостей перельоту, ночівлі та харчування на день. Валюта USD."""
    return invoke(budget, {"flight_cost": flight_cost, "hotel_cost_per_night": hotel_cost_per_night,
                           "nights": nights, "daily_food": daily_food})


@mcp.tool()
def book_hotel(hotel_name: str, check_in: str, nights: int, total_cost: float,
               approval_token: str = "") -> str:
    """Ризикова операція: лише симуляція бронювання. Після погодження оператором; дата YYYY-MM-DD, 1–14 ночей, додатня ціна."""
    expected = os.getenv("MCP_APPROVAL_TOKEN")
    if not expected or not hmac.compare_digest(expected.encode(), approval_token.encode()):
        return response("error", error="Потрібне підтвердження оператора.")
    return invoke(booking, {"hotel_name": hotel_name, "check_in": check_in,
                            "nights": nights, "total_cost": total_cost})


@mcp.resource(RESOURCE_URI)
def travel_guide() -> str:
    """Read-only довідник: обмеження туристичних даних і правила безпечної відповіді."""
    return ("Ціни, погода та бронювання у цьому асистенті демонстраційні. "
            "Перед реальною поїздкою уточнюйте чинні тарифи, правила в'їзду та графік на офіційних сайтах. "
            "Бронювання не здійснюється без підтвердження оператора; платежі не проводяться.")


@mcp.prompt()
def travel_reply(topic: str) -> str:
    """Шаблон довідкової відповіді: коротко українською, з джерелами бази знань і без вигаданих фактів."""
    return (f"Тема: {topic}. Дай рекомендації українською, посилайся на ідентифікатори "
            "знайдених документів бази знань. Не вигадуй ціни чи актуальні правила.")


if __name__ == "__main__":
    mcp.run(transport="stdio")
