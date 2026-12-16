# Вариант 1. «Последняя коробка»

Сервис резервирования товаров для магазина. Резервирует товар, отменяет резервы и показывает доступные остатки. Python 3.12, FastAPI, состояние хранится в памяти процесса

SHA коммита:
0ab066b0f877a1eaec5d692461a08346e3a9a81e

## Установка

```bash
git clone https://github.com/rvs2set/lab-last-box
cd lab-last-box
python3.12 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
python -m pip install -r requirements-dev.txt
```

Версии зависимостей зафиксированы в `requirements-dev.txt`

## Запуск сервера

```bash
python -m uvicorn app:app
```

Сервер на `http://127.0.0.1:8000`. Начальные остатки берутся из `examples/config.json` (`{"stock":{"A":5}}`). Свой файл можно задать переменной окружения:

```bash
APP_CONFIG=/path/to/config.json python -m uvicorn app:app
```

## Тесты и линтер

```bash
python -m pytest -q
ruff check .
```

## Демонстрационные запросы

Выполнять по порядку на  запущенном сервере

1. Начальное состояние:
```bash
curl -i http://127.0.0
```
Ответ: `200`, тело `{"available":{"A":5},"active_ids":[]}`

2. Зарезервировать все 5 единиц:
```bash
curl -i -X POST http://127.0.0 \
  -H "Content-Type: application/json" \
  -d '{"id":"r1","sku":"A","quantity":5}'
```
Ответ: `201`, тело `{"id":"r1"}`

3. Попытка зарезервировать ещё одну единицу под другим ID:
```bash
curl -i -X POST http://127.0.0 \
  -H "Content-Type: application/json" \
  -d '{"id":"r2","sku":"A","quantity":1}'
```
Ответ: `409`, тело `{"detail":"insufficient_stock"}`

4. Состояние не изменилось:
```bash
curl -i http://127.0.0
```
Ответ: `200`, тело `{"available":{"A":0},"active_ids":["r1"]}`

5. Отменить первый резерв:
```bash
curl -i -X DELETE http://127.0.0
```
Ответ: `204`, тело пустое

6. Повторить резерв `r2`:
```bash
curl -i -X POST http://127.0.0 \
  -H "Content-Type: application/json" \
  -d '{"id":"r2","sku":"A","quantity":1}'
```
Ответ: `201`, тело `{"id":"r2"}`

7. Итоговое состояние:
```bash
curl -i http://127.0.0
```
Ответ: `200`, тело `{"available":{"A":4},"active_ids":["r2"]}`

## Коды ошибок

| Операция | Статус | detail |
|---|---|---|
| резерв | 409 | `duplicate_id` |
| резерв | 404 | `unknown_sku` |
| резерв | 422 | `invalid_quantity` |
| резерв | 409 | `insufficient_stock` |
| отмена | 404 | `not_active` |

Запрос без обязательного поля или с некорректным JSON даёт 422 со стандартным телом FastAPI.

## GitHub Actions

- Запуск с ошибкой: https://github.com/rvs2set/lab-last-box/actions/runs/49331724685
- Запуск после исправления: https://github.com/rvs2set/lab-last-box/actions/runs/49332183639
