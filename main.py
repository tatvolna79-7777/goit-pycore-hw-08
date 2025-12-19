"""
Завдання: додати функціонал збереження адресної книги на диск та відновлення з диска.
Для домашнього завдання з модуля 7 необхідно вибрати pickle протокол серіалізації/десеріалізації 
даних та реалізувати методи, які дозволять зберегти всі дані у файл і завантажити їх із файлу.

Головна мета, щоб застосунок не втрачав дані після виходу із застосунку та при запуску відновлював
їх з файлу. Повинна зберігатися адресна книга з якою ми працювали на попередньому сеансі.

Необхідно реалізувати функціонал для збереження стану AddressBook у файл при закритті програми 
і відновлення стану при її запуску.

Застосунок дозволяє:
- додавати та редагувати контакти
- зберігати телефони та дні народження
- показувати найближчі дні народження
- автоматично відновлювати дані між сесіями

Серіалізація реалізована за допомогою pickle.
"""
from collections import UserDict
from datetime import datetime, timedelta
from typing import List, Optional, Dict
import pickle


# ========================================
#               FIELD CLASSES
# ========================================

class Field:
    """
    Базовий клас для всіх полів адресної книги.

    Атрибути:
        value (str): Значення поля.
    """

    def __init__(self, value: str):
        """
        Ініціалізує поле.

        Args:
            value (str): Значення поля.
        """
        self.value = value

    def __str__(self) -> str:
        """
        Повертає рядкове представлення поля.

        Returns:
            str: Значення поля.
        """
        return self.value


class Name(Field):
    """
    Поле імені контакту.

    Ім'я не може бути порожнім.
    """

    def __init__(self, value: str):
        """
        Ініціалізує ім'я контакту.

        Args:
            value (str): Ім'я контакту.

        Raises:
            ValueError: Якщо ім'я порожнє.
        """
        if not value.strip():
            raise ValueError("Ім'я контакту не може бути порожнім.")
        super().__init__(value)


class Phone(Field):
    """
    Поле номера телефону.

    Номер має містити рівно 10 цифр.
    """

    def __init__(self, value: str):
        """
        Ініціалізує номер телефону.

        Args:
            value (str): Номер телефону.

        Raises:
            ValueError: Якщо номер некоректний.
        """
        if not (value.isdigit() and len(value) == 10):
            raise ValueError("Номер телефону має містити рівно 10 цифр.")
        super().__init__(value)


class Birthday(Field):
    """
    Поле дня народження.

    Формат: DD.MM.YYYY
    """

    def __init__(self, value: str):
        """
        Ініціалізує день народження.

        Args:
            value (str): Дата у форматі DD.MM.YYYY.

        Raises:
            ValueError: Якщо формат дати неправильний.
        """
        try:
            datetime.strptime(value, "%d.%m.%Y")
        except ValueError as exc:
            raise ValueError("Дата повинна бути у форматі DD.MM.YYYY.") from exc
        super().__init__(value)


# ========================================
#               RECORD
# ========================================

class Record:
    """
    Запис одного контакту адресної книги.

    Атрибути:
        name (Name): Ім'я контакту.
        phones (List[Phone]): Список номерів телефону.
        birthday (Optional[Birthday]): День народження.
    """

    def __init__(self, name: str):
        """
        Створює новий запис контакту.

        Args:
            name (str): Ім'я контакту.
        """
        self.name = Name(name)
        self.phones: List[Phone] = []
        self.birthday: Optional[Birthday] = None

    def add_phone(self, phone: str) -> None:
        """
        Додає номер телефону до контакту.

        Args:
            phone (str): Номер телефону.

        Raises:
            ValueError: Якщо номер вже існує.
        """
        if self.find_phone(phone):
            raise ValueError(f"Номер {phone} вже існує.")
        self.phones.append(Phone(phone))

    def edit_phone(self, old: str, new: str) -> None:
        """
        Замінює існуючий номер телефону.

        Args:
            old (str): Старий номер.
            new (str): Новий номер.

        Raises:
            ValueError: Якщо старий номер не знайдено або новий вже існує.
        """
        target = self.find_phone(old)
        if not target:
            raise ValueError(f"Номер {old} не знайдено.")
        if self.find_phone(new):
            raise ValueError(f"Номер {new} вже існує.")
        self.phones[self.phones.index(target)] = Phone(new)

    def add_birthday(self, birthday: str) -> None:
        """
        Додає день народження контакту.

        Args:
            birthday (str): Дата у форматі DD.MM.YYYY.
        """
        self.birthday = Birthday(birthday)

    def find_phone(self, phone: str) -> Optional[Phone]:
        """
        Шукає номер телефону у контакті.

        Args:
            phone (str): Номер телефону.

        Returns:
            Optional[Phone]: Знайдений номер або None.
        """
        return next((p for p in self.phones if p.value == phone), None)

    def __str__(self) -> str:
        """
        Повертає рядкове представлення контакту.

        Returns:
            str: Інформація про контакт.
        """
        phones = "; ".join(p.value for p in self.phones) or "—"
        birthday = self.birthday.value if self.birthday else "—"
        return f"{self.name.value}: телефони: {phones}, день народження: {birthday}"


# ========================================
#             ADDRESS BOOK
# ========================================

class AddressBook(UserDict):
    """
    Адресна книга контактів з автозбереженням.

    Атрибути:
        data (dict): Контакти.
        _filename (str): Файл збереження.
    """

    def __init__(self, filename: str = "addressbook.pkl"):
        """
        Ініціалізує адресну книгу.

        Args:
            filename (str): Ім'я файлу збереження.
        """
        super().__init__()
        self._filename = filename

    def _autosave(self) -> None:
        """Зберігає адресу книгу у файл."""
        with open(self._filename, "wb") as file:
            pickle.dump(self, file)

    @staticmethod
    def load(filename: str = "addressbook.pkl") -> "AddressBook":
        """
        Завантажує адресну книгу з файлу.

        Args:
            filename (str): Ім'я файлу.

        Returns:
            AddressBook: Завантажена або нова адресна книга.
        """
        try:
            with open(filename, "rb") as file:
                book = pickle.load(file)
                #book._filename = filename
                return book
        except FileNotFoundError:
            return AddressBook(filename)

    def find(self, name: str) -> Optional[Record]:
        """
        Шукає контакт за іменем.

        Args:
            name (str): Ім'я контакту.

        Returns:
            Optional[Record]: Контакт або None.
        """
        return self.data.get(name.lower())

    def add_contact(self, name: str, phone: str) -> None:
        """
        Додає контакт або номер телефону.

        Args:
            name (str): Ім'я.
            phone (str): Номер телефону.
        """
        record = self.find(name)
        if not record:
            record = Record(name)
            self.data[name.lower()] = record
        record.add_phone(phone)
        self._autosave()

    def change_phone(self, name: str, old: str, new: str) -> None:
        """
        Змінює номер телефону контакту.

        Args:
            name (str): Ім'я контакту.
            old (str): Старий номер.
            new (str): Новий номер.
        """
        record = self.find(name)
        if not record:
            raise ValueError("Контакт не знайдено.")
        record.edit_phone(old, new)
        self._autosave()

    def add_birthday(self, name: str, birthday: str) -> None:
        """
        Додає день народження контакту.

        Args:
            name (str): Ім'я контакту.
            birthday (str): Дата народження.
        """
        record = self.find(name)
        if not record:
            raise ValueError("Контакт не знайдено.")
        record.add_birthday(birthday)
        self._autosave()

    def get_upcoming_birthdays(self, days: int = 7) -> List[Dict[str, str]]:
        """
        Повертає контакти з найближчими днями народження.

        Args:
            days (int): Кількість днів наперед.

        Returns:
            List[Dict[str, str]]: Список контактів.
        """
        today = datetime.today().date()
        result = []

        for record in self.data.values():
            if not record.birthday:
                continue

            date = datetime.strptime(record.birthday.value, "%d.%m.%Y").date()
            date = date.replace(year=today.year)

            if date < today:
                date = date.replace(year=today.year + 1)

            if date.weekday() >= 5:
                date += timedelta(days=7 - date.weekday())

            if 0 <= (date - today).days <= days:
                result.append({
                    "name": record.name.value,
                    "congratulation_date": date.strftime("%d.%m.%Y"),
                })

        return result


# ========================================
#             DECORATOR
# ========================================

def input_error(func):
    """
    Декоратор для обробки типових помилок введення.
    """
    def wrapper(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except (IndexError, AttributeError):
            return "Помилка: неправильні аргументи."
        except ValueError as exc:
            return f"Помилка: {exc}"
    return wrapper


# ========================================
#           COMMAND HANDLERS
# ========================================

@input_error
def add_contact(args, book: AddressBook):
    """Команда додавання контакту."""
    name, phone = args
    book.add_contact(name, phone)
    return "Контакт збережено."


@input_error
def change_contact(args, book: AddressBook):
    """Команда зміни номера телефону."""
    name, old, new = args
    book.change_phone(name, old, new)
    return "Номер змінено."


@input_error
def show_phones(args, book: AddressBook):
    """Команда показу номерів телефону."""
    record = book.find(args[0])
    return ", ".join(p.value for p in record.phones) or "Немає номерів."


@input_error
def add_birthday(args, book: AddressBook):
    """Команда додавання дня народження."""
    name, date = args
    book.add_birthday(name, date)
    return "День народження додано."

@input_error
def show_birthdays(args, book: AddressBook):
    """
    Обробник команди 'birthdays'.

    Показує список контактів з найближчими днями народження.
    За замовчуванням — 7 днів.
    """
    days = int(args[0]) if args else 7
    upcoming = book.get_upcoming_birthdays(days)

    if not upcoming:
        return "Найближчих днів народження немає."

    return "\n".join(
        f"{item['name']}: {item['congratulation_date']}"
        for item in upcoming
    )

@input_error
def show_all(_args, book: AddressBook):
    """Команда показу всіх контактів."""
    return "\n".join(str(r) for r in book.data.values()) or "Адресна книга порожня."



# ========================================
#                 MAIN
# ========================================

def parse_input(user_input: str):
    """
    Парсить введену команду.

    Args:
        user_input (str): Ввід користувача.

    Returns:
        tuple: Команда та аргументи.
    """
    parts = user_input.split()
    return (parts[0].lower(), parts[1:]) if parts else ("", [])


def main():
    """Точка входу в програму."""
    book = AddressBook.load()
    print("Вітаю! Я — ваш помічник 📒")

    while True:
        command, args = parse_input(input(">>> ").strip())

        if command in ("exit", "close"):
            print("До зустрічі!")
            break
        elif command == "add":
            print(add_contact(args, book))
        elif command == "change":
            print(change_contact(args, book))
        elif command == "phone":
            print(show_phones(args, book))
        elif command == "add-birthday":
            print(add_birthday(args, book))
        elif command == "all":
            print(show_all(args, book))
        elif command == "birthdays":
            print(show_birthdays(args, book))
        else:
            print("Невідома команда.")


if __name__ == "__main__":
    main()
