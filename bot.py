import asyncio
import logging
from aiogram import Bot, Dispatcher, Router, F
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.filters.callback_data import CallbackData
from aiogram.types import (
    Message,
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
)

# ====== CONFIG ======
BOT_TOKEN = "8644612906:AAEZwGZDNRW2QlVUUVYGu6VYKJvkw-dt78M"
ADMIN_ID = 8667399619  # replace with real admin telegram id
REVIEWS_URL = "https://t.me/your_reviews_channel"
TGK_URL = "https://t.me/your_channel"

# ====== RITUALS DATA ======
RITUALS = {
    1: {
        "name": "Ритуал на любовь",
        "description": "Мощный ритуал на привлечение любви и гармонизацию отношений. "
                       "Работа со свечами и личными предметами.",
        "base_price": 3000,
    },
    2: {
        "name": "Ритуал на удачу",
        "description": "Ритуал для привлечения удачи в делах, бизнесе и повседневной жизни. "
                       "Используются травы и заговоры.",
        "base_price": 2500,
    },
    3: {
        "name": "Ритуал на финансовый поток",
        "description": "Открытие денежных каналов, снятие блоков на богатство, "
                       "привлечение клиентов и прибыли.",
        "base_price": 4000,
    },
    4: {
        "name": "Ритуал снятия негатива",
        "description": "Чистка от порчи, сглаза, родовых программ и негативных привязок. "
                       "Полная диагностика включена.",
        "base_price": 3500,
    },
    5: {
        "name": "Расклад Таро (1 вопрос)",
        "description": "Подробный расклад на классической колоде Таро по одному вопросу. "
                       "Развёрнутая трактовка.",
        "base_price": 1500,
    },
}

URGENCY = {
    "fast": ("запись (срочная)", 500),
    "day": ("запись (в течении дня)", 250),
    "week": ("запись (в течение 1-3 дней)", 0),
}

# ====== FSM ======
class OrderStates(StatesGroup):
    browsing = State()
    booking = State()


# ====== CALLBACK DATA ======
class MenuCB(CallbackData, prefix="menu"):
    action: str  # rituals, taro, main


class RitualCB(CallbackData, prefix="rit"):
    action: str  # info, choose, book
    ritual_id: int


class UrgencyCB(CallbackData, prefix="urg"):
    tier: str
    ritual_id: int


# ====== KEYBOARDS ======
def main_menu_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="прайс на ритуалы",
                              callback_data=MenuCB(action="rituals").pack())],
        [InlineKeyboardButton(text="прайс на таро",
                              callback_data=MenuCB(action="taro").pack())],
        [InlineKeyboardButton(text="отзывы", url=REVIEWS_URL)],
        [InlineKeyboardButton(text="тгк", url=TGK_URL)],
    ])


def rituals_list_kb() -> InlineKeyboardMarkup:
    rows = []
    for rid in RITUALS:
        rows.append([InlineKeyboardButton(
            text=f"{rid}. {RITUALS[rid]['name']} — {RITUALS[rid]['base_price']} руб",
            callback_data=RitualCB(action="info", ritual_id=rid).pack(),
        )])
    rows.append([InlineKeyboardButton(text="назад",
                                      callback_data=MenuCB(action="main").pack())])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def ritual_short_kb(ritual_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="подробнее",
                              callback_data=RitualCB(action="info_full", ritual_id=ritual_id).pack())],
        [InlineKeyboardButton(text="выбрать",
                              callback_data=RitualCB(action="book", ritual_id=ritual_id).pack())],
        [InlineKeyboardButton(text="обратно к списку",
                              callback_data=MenuCB(action="rituals").pack())],
    ])


def ritual_full_kb(ritual_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="выбрать ритуал",
                              callback_data=RitualCB(action="book", ritual_id=ritual_id).pack())],
        [InlineKeyboardButton(text="обратно к списку",
                              callback_data=MenuCB(action="rituals").pack())],
    ])


def urgency_kb(ritual_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="запись (срочная) + 500 руб",
                              callback_data=UrgencyCB(tier="fast", ritual_id=ritual_id).pack())],
        [InlineKeyboardButton(text="запись ( в течении дня) + 250 руб",
                              callback_data=UrgencyCB(tier="day", ritual_id=ritual_id).pack())],
        [InlineKeyboardButton(text="запись ( в течение 1-3 дней) + 0 руб",
                              callback_data=UrgencyCB(tier="week", ritual_id=ritual_id).pack())],
        [InlineKeyboardButton(text="обратно к списку",
                              callback_data=MenuCB(action="rituals").pack())],
    ])


# ====== ROUTER ======
router = Router()


@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext):
    await state.clear()
    await message.answer(
        "Добро пожаловать! ✨\n\n"
        "Здесь вы можете заказать ритуалы и расклады Таро.\n"
        "Выберите интересующий раздел:",
        reply_markup=main_menu_kb(),
    )


@router.callback_query(MenuCB.filter(F.action == "main"))
async def back_to_main(call: CallbackQuery, state: FSMContext):
    await state.clear()
    await call.message.edit_text(
        "Главное меню. Выберите раздел:",
        reply_markup=main_menu_kb(),
    )
    await call.answer()


@router.callback_query(MenuCB.filter(F.action == "rituals"))
async def show_rituals(call: CallbackQuery, state: FSMContext):
    await state.set_state(OrderStates.browsing)
    text = "<b>Прайс на ритуалы</b>\n\n"
    for rid, r in RITUALS.items():
        text += f"<b>{rid}.</b> {r['name']} — {r['base_price']} руб\n"
    text += "\nОтправьте номер ритуала или выберите кнопкой ниже."
    await call.message.edit_text(text, reply_markup=rituals_list_kb())
    await call.answer()


@router.callback_query(MenuCB.filter(F.action == "taro"))
async def show_taro(call: CallbackQuery, state: FSMContext):
    await state.set_state(OrderStates.browsing)
    taro_items = {rid: r for rid, r in RITUALS.items() if "Таро" in r["name"] or "таро" in r["name"]}
    if not taro_items:
        text = "Раздел Таро скоро будет дополнен."
    else:
        text = "<b>Прайс на таро</b>\n\n"
        for rid, r in taro_items.items():
            text += f"<b>{rid}.</b> {r['name']} — {r['base_price']} руб\n"
        text += "\nОтправьте номер для подробностей."
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="назад", callback_data=MenuCB(action="main").pack())],
    ])
    await call.message.edit_text(text, reply_markup=kb)
    await call.answer()


@router.message(OrderStates.browsing, F.text.regexp(r"^\d+$"))
async def ritual_by_number(message: Message, state: FSMContext):
    rid = int(message.text)
    if rid not in RITUALS:
        await message.answer("Ритуал с таким номером не найден.")
        return
    r = RITUALS[rid]
    await message.answer(
        f"<b>{r['name']}</b>\nСтоимость: {r['base_price']} руб",
        reply_markup=ritual_short_kb(rid),
    )


@router.message(F.text.regexp(r"^\d+$"))
async def ritual_by_number_any(message: Message, state: FSMContext):
    rid = int(message.text)
    if rid not in RITUALS:
        return
    r = RITUALS[rid]
    await state.set_state(OrderStates.browsing)
    await message.answer(
        f"<b>{r['name']}</b>\nСтоимость: {r['base_price']} руб",
        reply_markup=ritual_short_kb(rid),
    )


@router.callback_query(RitualCB.filter(F.action == "info"))
async def ritual_info_short(call: CallbackQuery, callback_data: RitualCB):
    rid = callback_data.ritual_id
    r = RITUALS.get(rid)
    if not r:
        await call.answer("Не найдено", show_alert=True)
        return
    await call.message.edit_text(
        f"<b>{r['name']}</b>\nСтоимость: {r['base_price']} руб",
        reply_markup=ritual_short_kb(rid),
    )
    await call.answer()


@router.callback_query(RitualCB.filter(F.action == "info_full"))
async def ritual_info_full(call: CallbackQuery, callback_data: RitualCB):
    rid = callback_data.ritual_id
    r = RITUALS.get(rid)
    if not r:
        await call.answer("Не найдено", show_alert=True)
        return
    await call.message.edit_text(
        f"<b>{r['name']}</b>\n\n{r['description']}\n\nБазовая стоимость: {r['base_price']} руб",
        reply_markup=ritual_full_kb(rid),
    )
    await call.answer()


@router.callback_query(RitualCB.filter(F.action == "book"))
async def book_ritual(call: CallbackQuery, callback_data: RitualCB, state: FSMContext):
    rid = callback_data.ritual_id
    r = RITUALS.get(rid)
    if not r:
        await call.answer("Не найдено", show_alert=True)
        return
    await state.set_state(OrderStates.booking)
    await state.update_data(ritual_id=rid)
    await call.message.edit_text(
        f"Вы выбрали: <b>{r['name']}</b>\n"
        f"Базовая стоимость: {r['base_price']} руб\n\n"
        f"Выберите срочность записи:",
        reply_markup=urgency_kb(rid),
    )
    await call.answer()


@router.callback_query(UrgencyCB.filter())
async def process_urgency(call: CallbackQuery, callback_data: UrgencyCB,
                          state: FSMContext, bot: Bot):
    rid = callback_data.ritual_id
    tier = callback_data.tier
    r = RITUALS.get(rid)
    if not r or tier not in URGENCY:
        await call.answer("Ошибка", show_alert=True)
        return

    tier_label, tier_price = URGENCY[tier]
    total = r["base_price"] + tier_price

    user = call.from_user
    username = f"@{user.username}" if user.username else "(без username)"

    # Notify admin
    admin_text = (
        "🔔 <b>Новая заявка</b>\n\n"
        f"Клиент: {username}\n"
        f"ID: <code>{user.id}</code>\n"
        f"Ритуал: {r['name']}\n"
        f"Срочность: {tier_label}\n"
        f"Итоговая цена: <b>{total} руб</b>"
    )
    try:
        await bot.send_message(ADMIN_ID, admin_text)
    except Exception as e:
        logging.exception("Не удалось отправить заявку админу: %s", e)

    # Notify user
    await call.message.edit_text(
        f"✅ Заявка отправлена!\n\n"
        f"Ритуал: <b>{r['name']}</b>\n"
        f"Срочность: {tier_label}\n"
        f"Итого: <b>{total} руб</b>\n\n"
        f"С вами скоро свяжутся для уточнения деталей.",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="назад",
                                  callback_data=MenuCB(action="main").pack())],
        ]),
    )
    await state.clear()
    await call.answer("Заявка принята")


# ====== MAIN ======
async def main():
    logging.basicConfig(level=logging.INFO)
    bot = Bot(token=BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    dp = Dispatcher(storage=MemoryStorage())
    dp.include_router(router)
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
