from aiogram.fsm.state import State, StatesGroup


class AddProductForm(StatesGroup):
    name = State()
    description = State()
    category = State()
    price = State()
    size = State()
    stock_quantity = State()
    photo = State()


class EditProductForm(StatesGroup):
    price = State()
    stock = State()
