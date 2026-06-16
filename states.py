from aiogram.fsm.state import StatesGroup, State
from aiogram.fsm.context import FSMContext

class Add_an_entry(StatesGroup):
    waiting_for_service = State()
    waiting_for_date = State()
    waiting_for_time = State()
    waiting_for_confirm = State()