# ДЗ 6.1. Регистрация и вход по email

Модель пользователя находится в `users/models.py`. Вместо имени пользователя используется уникальный email. Номер телефона обязателен только для суперпользователя.

## Локальный запуск

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

Откройте [Swagger](http://127.0.0.1:8000/swagger/) и нажмите **Try it out** у нужного метода.

1. `POST /api/v1/users/register/` создаёт пользователя. Укажите `email` и `password` длиной от 8 символов. Поле `phone_number` можно удалить из запроса. Если передаёте номер, укажите `996` и ещё 9 цифр, например `996700123456`. Допускается знак `+` в начале.
2. `POST /api/v1/users/login/` принимает тот же email и пароль и возвращает `token`.

Для входа в [админку](http://127.0.0.1:8000/admin/) создайте суперпользователя командой `python manage.py createsuperuser`. Django запросит email, телефон и пароль.

Запуск тестов — `python manage.py test`.

По умолчанию проект работает локально с SQLite. Чтобы сохранять сессии админки между перезапусками, задайте постоянный `DJANGO_SECRET_KEY` в окружении.
