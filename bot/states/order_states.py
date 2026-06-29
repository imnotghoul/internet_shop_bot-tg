from aiogram.fsm.state import State, StatesGroup


class OrderForm(StatesGroup):
    customer_name = State()
    phone = State()
    city = State()
    address = State()
    comment = State()
    promo_code = State()
    confirmation = State()


class SearchForm(StatesGroup):
    query = State()
