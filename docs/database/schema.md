# Схема базы данных Business Metrics Analyzer

СУБД: PostgreSQL (по умолчанию, `postgresql+psycopg2://…@localhost:5432/business_metrics`). Модели описаны в `src/models/` (SQLAlchemy 2.0), схема создаётся миграциями Alembic из `migrations/versions/`.

## 1. ER-диаграмма

![ER-диаграмма](./er_diagram.png)

Ссылка на файл: [./er_diagram.png](./er_diagram.png)

Схема состоит из 10 таблиц: 8 сущностей и 2 связующие таблицы для связей «многие ко многим».

## 2. Таблицы

### roles

Справочник ролей пользователей.

| Колонка | Тип | Ограничения | Описание |
|---|---|---|---|
| id | INTEGER | PK, AUTOINCREMENT | Идентификатор |
| role_name | VARCHAR(50) | UNIQUE, NOT NULL | Название роли (director, manager, analyst, admin) |

### users

Пользователи системы.

| Колонка | Тип | Ограничения | Описание |
|---|---|---|---|
| id | INTEGER | PK, AUTOINCREMENT | Идентификатор |
| user_name | VARCHAR(50) | UNIQUE, NOT NULL | Логин |
| user_email | VARCHAR(100) | UNIQUE, NOT NULL | Электронная почта |
| password_hash | VARCHAR(255) | NOT NULL | Хэш пароля |
| role_id | INTEGER | FK → roles.id, NOT NULL, ON DELETE RESTRICT | Роль пользователя |
| created_date | TIMESTAMP WITH TIME ZONE | NOT NULL, DEFAULT now() | Дата создания |

### categories

Справочник категорий товаров.

| Колонка | Тип | Ограничения | Описание |
|---|---|---|---|
| id | INTEGER | PK, AUTOINCREMENT | Идентификатор |
| category_name | VARCHAR(100) | UNIQUE, NOT NULL | Название категории |

### products

Товары.

| Колонка | Тип | Ограничения | Описание |
|---|---|---|---|
| id | INTEGER | PK, AUTOINCREMENT | Идентификатор |
| product_name | VARCHAR(100) | UNIQUE, NOT NULL | Название товара |
| product_price | NUMERIC(10,2) | NOT NULL, CHECK (product_price >= 0) | Цена |
| category_id | INTEGER | FK → categories.id, NOT NULL, ON DELETE RESTRICT | Категория |
| description | VARCHAR | NULL | Описание (добавлено миграцией `cad48ad8368f`) |

### sales

Записи о продажах.

| Колонка | Тип | Ограничения | Описание |
|---|---|---|---|
| id | INTEGER | PK, AUTOINCREMENT | Идентификатор продажи |
| sale_revenue | NUMERIC(12,2) | NOT NULL, CHECK (sale_revenue >= 0) | Выручка |
| sale_date | DATE | NOT NULL | Дата продажи |
| sale_cost | NUMERIC(12,2) | NOT NULL, CHECK (sale_cost >= 0) | Себестоимость |
| user_id | INTEGER | FK → users.id, NOT NULL, ON DELETE RESTRICT | Менеджер, оформивший продажу |

### sale_content

Состав продажи (связь «многие ко многим» между продажами и товарами).

| Колонка | Тип | Ограничения | Описание |
|---|---|---|---|
| sale_id | INTEGER | PK (составной), FK → sales.id, ON DELETE CASCADE | Продажа |
| product_id | INTEGER | PK (составной), FK → products.id, ON DELETE RESTRICT | Товар |

### metric_settings

Настройки метрик.

| Колонка | Тип | Ограничения | Описание |
|---|---|---|---|
| id | INTEGER | PK, AUTOINCREMENT | Идентификатор |
| metric_name | VARCHAR(100) | UNIQUE, NOT NULL | Название метрики |
| metric_formula | VARCHAR(400) | NOT NULL | Формула расчёта |
| metric_use | BOOLEAN | NOT NULL | Признак активности метрики (по умолчанию `True` задаётся на стороне модели) |

### kpis

Рассчитанные значения KPI за период (кэш расчётов).

| Колонка | Тип | Ограничения | Описание |
|---|---|---|---|
| id | INTEGER | PK, AUTOINCREMENT | Идентификатор |
| kpi_start | DATE | NOT NULL | Начало периода |
| kpi_finish | DATE | NOT NULL, CHECK (kpi_finish >= kpi_start) | Конец периода |
| kpi_value | NUMERIC(12,4) | NOT NULL | Значение показателя |
| metric_id | INTEGER | FK → metric_settings.id, NOT NULL, ON DELETE RESTRICT | Метрика |

### reports

Сгенерированные отчёты.

| Колонка | Тип | Ограничения | Описание |
|---|---|---|---|
| id | INTEGER | PK, AUTOINCREMENT | Идентификатор |
| report_type | VARCHAR(50) | NOT NULL | Тип отчёта |
| report_start | DATE | NOT NULL | Начало периода отчёта |
| report_finish | DATE | NOT NULL, CHECK (report_finish >= report_start) | Конец периода отчёта |
| file_path | VARCHAR(255) | NOT NULL | Путь к файлу отчёта |
| user_id | INTEGER | FK → users.id, NOT NULL, ON DELETE RESTRICT | Пользователь, создавший отчёт |

### report_content

Состав отчёта (связь «многие ко многим» между отчётами и KPI).

| Колонка | Тип | Ограничения | Описание |
|---|---|---|---|
| report_id | INTEGER | PK (составной), FK → reports.id, ON DELETE CASCADE | Отчёт |
| kpi_id | INTEGER | PK (составной), FK → kpis.id, ON DELETE CASCADE | KPI |

## 3. Связи

| Родительская таблица | Дочерняя таблица | Тип | Ключ | При удалении родителя |
|---|---|---|---|---|
| roles | users | 1:N | users.role_id → roles.id | RESTRICT |
| categories | products | 1:N | products.category_id → categories.id | RESTRICT |
| users | sales | 1:N | sales.user_id → users.id | RESTRICT |
| users | reports | 1:N | reports.user_id → users.id | RESTRICT |
| metric_settings | kpis | 1:N | kpis.metric_id → metric_settings.id | RESTRICT |
| sales | products | N:M | через sale_content | CASCADE для sale_id, RESTRICT для product_id |
| reports | kpis | N:M | через report_content | CASCADE для обоих ключей |

Соответствие бизнес-правилам:

- один менеджер имеет много продаж: `users` → `sales` (1:N);
- один товар может входить во многие продажи, а продажа может содержать несколько товаров: `sale_content` (N:M);
- KPI рассчитываются за период и сохраняются в `kpis` для кэширования;
- отчёт ссылается на создавшего его пользователя (`reports.user_id`) и на KPI, вошедшие в него (`report_content`).

## 4. Индексы и ограничения целостности

Отдельных индексов, кроме создаваемых автоматически, в схеме нет. PostgreSQL автоматически строит индексы для первичных ключей и ограничений `UNIQUE`:

| Таблица | Индекс | Назначение |
|---|---|---|
| все таблицы | PRIMARY KEY (id), для связующих таблиц — составной PK | Быстрый доступ по ключу, запрет дублей |
| roles | UNIQUE (role_name) | Уникальность названия роли |
| users | UNIQUE (user_name), UNIQUE (user_email) | Уникальность логина и почты |
| categories | UNIQUE (category_name) | Уникальность названия категории |
| products | UNIQUE (product_name) | Уникальность названия товара |
| metric_settings | UNIQUE (metric_name) | Уникальность названия метрики |

Ограничения CHECK:

| Таблица | Ограничение | Условие |
|---|---|---|
| products | price_non_negative | product_price >= 0 |
| sales | revenue_non_negative | sale_revenue >= 0 |
| sales | cost_non_negative | sale_cost >= 0 |
| kpis | period_valid | kpi_finish >= kpi_start |
| reports | period_valid | report_finish >= report_start |

Возможное улучшение при росте объёма данных: индекс на `sales.sale_date`, так как почти все аналитические запросы (`src/queries.py`) фильтруют продажи по периоду.

## 5. Нормализация (3НФ)

- **1НФ:** все атрибуты атомарны, у каждой таблицы есть первичный ключ.
- **2НФ:** составные ключи только у связующих таблиц `sale_content` и `report_content`; неключевых атрибутов в них нет, поэтому частичных зависимостей нет.
- **3НФ:** повторяющиеся значения вынесены в справочники: роли (`roles`) и категории (`categories`), метрики хранятся в `metric_settings`, а `kpis` ссылается на них по `metric_id`. Транзитивных зависимостей неключевых атрибутов нет.

## 6. Миграции

| Ревизия | Описание | Дата |
|---|---|---|
| 14e71712654c | Создание начальных таблиц (10 таблиц) | 2026-12-02 |
| cad48ad8368f | Добавление колонки `products.description` | 2026-12-02 |

Основные команды:

```
alembic upgrade head      # применить все миграции
alembic downgrade -1      # откатить последнюю
alembic history           # список ревизий
```

## 7. Тестовые данные

Скрипт `scripts/seed_data.py` (Faker, `seed = 42`) создаёт: 4 роли, 5 категорий, 10 пользователей, 20 товаров, 4 метрики, 500 продаж за январь–июнь 2026 (по 1–4 товара в продаже), KPI по каждому месяцу (revenue, profitability, avg_check) и по одному отчёту на месяц. Данные воспроизводимы: после `python scripts/reset_db.py` повторный запуск даёт ту же контрольную сумму выручки.

```
python scripts/reset_db.py --yes   # очистка данных
python scripts/seed_data.py        # наполнение
```
