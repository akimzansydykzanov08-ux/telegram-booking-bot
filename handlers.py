from aiogram import Router, F
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Chat, Message
from aiogram.utils.keyboard import InlineKeyboardBuilder, ReplyKeyboardBuilder
from config import ADMIN_ID, SIGN_UP, INFO, CONTACTS
from states import Add_an_entry
from database import add_booking, is_time_busy


router = Router()

@router.message(Command("start"))
async def start_handler(message: Message):
    builder = ReplyKeyboardBuilder()
    builder.button(text=SIGN_UP)
    builder.button(text=INFO)
    builder.button(text=CONTACTS)

    await message.answer("Приветствую\nНажмите записаться что бы начать работу с нами", 
                         reply_markup=builder.as_markup(resize_keyboard=True))

# --- ШАГ 1: ВЫБОР УСЛУГИ ---
@router.message(F.text == SIGN_UP)
async def sign_up_handler(message: Message, state: FSMContext):
    builder = InlineKeyboardBuilder()
    builder.button(text="Стрижка", callback_data="sev_haircat")
    builder.button(text="Маникюр", callback_data="sev_manicur")
    builder.button(text="Массаж", callback_data="sev_massage")
    builder.button(text="❌ Отмена", callback_data="sev_cancel")
    builder.adjust(1)

    await message.answer("Выберите услугу", reply_markup=builder.as_markup())
    await state.set_state(Add_an_entry.waiting_for_service)

# --- ШАГ 2: ЛОВИМ УСЛУГУ -> ВЫВОДИМ ДАТЫ ---
@router.callback_query(Add_an_entry.waiting_for_service)
async def process_choice_service(callback: CallbackQuery, state: FSMContext):
    await callback.answer()

    if callback.data == "sev_cancel":
        await state.clear()
        await callback.message.answer("Запись отменена. Ждем вас в следующий раз! 👋")
        return

    await state.update_data(chosen_servise=callback.data)

    builder = InlineKeyboardBuilder()
    builder.button(text="Сегодня", callback_data="date_today")
    builder.button(text="Завтра", callback_data="date_tommorow")
    builder.button(text="15 июня", callback_data='date_15')
    builder.button(text="16 июня", callback_data="date_16")
    builder.button(text="17 июня", callback_data="date_17")
    builder.button(text="Назад", callback_data="date_cancel")
    builder.adjust(2, 3)

    services = {
        "sev_haircat": "Стрижка",
        "sev_manicur": "Маникюр",
        "sev_massage": "Массаж"
    }
    selected_name = services.get(callback.data, "Неизвестная услуга")

    await callback.message.answer(f"Отлично вы выбрали: {selected_name} \nВыберите дату:", 
                                  reply_markup=builder.as_markup())
    await state.set_state(Add_an_entry.waiting_for_date)

# --- ШАГ 3: ЛОВИМ ДАТУ -> ВЫВОДИМ ВРЕМЯ ---
@router.callback_query(Add_an_entry.waiting_for_date)
async def process_choice_date(callback: CallbackQuery, state: FSMContext):
    await callback.answer()

    if callback.data == "date_cancel":
        builder = InlineKeyboardBuilder()
        builder.button(text="Стрижка", callback_data="sev_haircat")
        builder.button(text="Маникюр", callback_data="sev_manicur")
        builder.button(text="Массаж", callback_data="sev_massage")
        builder.button(text="Отмена", callback_data="sev_cancel")
        builder.adjust(1)

        await callback.message.answer("Возвращаемся назад. Выберите услугу:", reply_markup=builder.as_markup())
        await state.set_state(Add_an_entry.waiting_for_service)
        return

    await state.update_data(chosen_date=callback.data)

    all_times = ["9:00", "10:00", "11:00", "12:00", "15:00", "16:00", "17:00", "18:00"]

    inkb = InlineKeyboardBuilder()

    for t in all_times:
        dates_converter = {
            "date_today": "Сегодня", "date_tommorow": "Завтра", 
            "date_15": "15 июня", "date_16": "16 июня", "date_17": "17 июня"
            }
        current_date_text = dates_converter.get(callback.data, "Неизвестно")

        if is_time_busy(date=current_date_text, time=t):
            inkb.button(text=f"❌ {t}", callback_data=f"busy_{t}")
        else:
            time_id = t.replace(":", "_")
            inkb.button(text=t, callback_data=f"time_{time_id}")

    inkb.adjust(4, 4)

    

    await callback.message.answer("Отлично, осталось выбрать время:", reply_markup=inkb.as_markup())
    await state.set_state(Add_an_entry.waiting_for_time) 

# --- ШАГ 4: ЛОВИМ ВРЕМЯ -> ПОКАЗЫВАЕМ ЧЕК НА ПРОВЕРКУ + КНОПКИ ПОДТВЕРЖДЕНИЯ ---
@router.callback_query(Add_an_entry.waiting_for_time)
async def process_service_time(callback: CallbackQuery, state: FSMContext):
    
    # 1. ПРОВЕРКА: Если в callback_data есть текст "busy_" — значит юзер нажал на занятое время!
    if "busy_" in callback.data:
        # Показываем жесткое всплывающее окно (alert) с кнопкой ОК посреди экрана
        await callback.answer(
            text="🛑 Это время уже занято другим клиентом!\nПожалуйста, выберите другое свободное время.", 
            show_alert=True
        )
        return # Намертво останавливаем хэндлер, код ниже НЕ выполнится!

    # Если время свободное, то код спокойно идет дальше:
    await callback.answer()
    
    # Нормализуем callback_data (если пришло "time_9_00", превращаем обратно в "time_9" для твоего словаря)
    fixed_callback_data = callback.data.split("_")[0] + "_" + callback.data.split("_")[1] # соберет "time_9"
    
    # Сохраняем техническое время в черновик FSM
    await state.update_data(chosen_time=fixed_callback_data)

    user_data = await state.get_data()

    services = {"sev_haircat": "Стрижка", "sev_manicur": "Маникюр", "sev_massage": "Массаж"}
    dates = {"date_today": "Сегодня", "date_tommorow": "Завтра", "date_15": "15 июня", "date_16": "16 июня", "date_17": "17 июня"}
    
    # Добавим новые варианты в словарь времени, чтобы "time_9_00" тоже переводилось корректно
    times = {
        "time_9": "9:00", "time_9_00": "9:00",
        "time_10": "10:00", "time_10_00": "10:00",
        "time_11": "11:00", "time_11_00": "11:00",
        "time_12": "12:00", "time_12_00": "12:00",
        "time_15": "15:00", "time_15_00": "15:00",
        "time_16": "16:00", "time_16_00": "16:00",
        "time_17": "17:00", "time_17_00": "17:00",
        "time_18": "18:00", "time_18_00": "18:00"
    }

    final_service = services.get(user_data.get("chosen_servise"), "Неизвестно")
    final_date = dates.get(user_data.get("chosen_date"), "Неизвестно")
    final_time = times.get(user_data.get("chosen_time"), "Неизвестно")

    confirm_kb = InlineKeyboardBuilder()
    confirm_kb.button(text="✅ Подтвердить", callback_data="chs_yes")
    confirm_kb.button(text="❌ Отменить", callback_data="chs_no")
    confirm_kb.adjust(2)

    await callback.message.answer(
        f"📋 <b>Проверьте ваши данные для записи:</b>\n\n"
        f"🔹 Услуга: {final_service}\n"
        f"📅 Дата: {final_date}\n"
        f"🕒 Время: {final_time}\n\n"
        f"Всё верно? Нажмите кнопку для подтверждения 👇",
        reply_markup=confirm_kb.as_markup()
    )

    await state.set_state(Add_an_entry.waiting_for_confirm)
@router.callback_query(Add_an_entry.waiting_for_confirm)
async def process_service_confirm(callback: CallbackQuery, state: FSMContext):
    await callback.answer()

    if callback.data == "chs_yes":

        user_data = await state.get_data()
        user_name = callback.from_user.full_name

        services = {"sev_haircat": "Стрижка", "sev_manicur": "Маникюр", "sev_massage": "Массаж"}
        dates = {"date_today": "Сегодня", "date_tommorow": "Завтра", "date_15": "15 июня", "date_16": "16 июня", "date_17": "17 июня"}
        times = {"time_9": "9:00", "time_10": "10:00", "time_11": "11:00", "time_12": "12:00", "time_15": "15:00", "time_16": "16:00", "time_17": "17:00", "time_18": "18:00"}

        final_service = services.get(user_data.get("chosen_servise"), "Неизвестно")
        final_date = dates.get(user_data.get("chosen_date"), "Неизвестно")
        final_time = times.get(user_data.get("chosen_time"), "Неизвестно")
        

        add_booking(
            name = user_name,
            service=final_service,
            date=final_date,
            time=final_time)

        await callback.message.answer("🎉 <b>Вы успешно записались!</b>\n\nЖдем вас! Если планы изменятся, дайте знать. 😊")


        admin_text = (f"🚨 <b>НОВАЯ ЗАПИСЬ В СИСТЕМЕ!</b> 🚨\n\n"
        f"👤 <b>Клиент:</b> {user_name}\n"
        f"✂️ <b>Услуга:</b> {final_service}\n"
        f"📅 <b>Дата:</b> {final_date}\n"
        f"🕒 <b>Время:</b> {final_time}\n\n"
        f"⚙️ <i>Статус: Автоматически добавлено в базу данных.</i>")

        await callback.bot.send_message(chat_id=ADMIN_ID, text=admin_text)

    
    elif callback.data == "chs_no":
        await callback.message.answer("❌ Запись отменена. Вы можете начать заново, когда будет удобно.")

    await state.clear()

@router.message(F.text==INFO)
async def for_us_handler(message: Message):
    await message.answer("""👋 О нашей студии
    Мы — команда профессионалов, влюблённых в своё дело! Уже более 3 лет мы создаем
    стильные стрижки, безупречный маникюр и дарим полное расслабление на сеансах
    массажа.
    Почему выбирают нас:
    🔥 Топовые мастера с опытом от 5 лет
    🧼 100% стерильность и безопасность
    ☕️ Уютная атмосфера, вкусный кофе и забота о каждом клиенте!
    Красота рождается здесь. Ждем вас в гости! ✨
    """)

@router.message(F.text==CONTACTS)
async def contacts_handler(message: Message):
    await message.answer("""📞 Наши контакты
    Всегда рады ответить на ваши вопросы и видеть вас в гостях!
    📍 Адрес: ул. Красивая, д. 15 (вход со двора)
    🕒 Режим работы: ежедневно с 09:00 до 21:00
    📱 Телефон: +7 (999) 123-45-67
    💬 Администратор в Telegram: @admin_beauty_bot
    🗺️ Как добраться: 5 минут пешком от метро «Центральная».
    Приходите, у нас есть парковка! 🚗"""
                         )