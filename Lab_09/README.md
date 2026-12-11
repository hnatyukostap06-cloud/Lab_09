# Лабораторна робота №9 — Інтернет-магазин

Варіант 3. Продовження REST API інтернет-магазину з ЛР №8: збережено FastAPI,
SQLAlchemy, SQLite, Pydantic і додано профілювання, кеш статистики категорій
та порівняння оптимізацій.

## Можливості магазину

- додавання товару, пошук за SKU/назвою/категорією та фільтрація за категорією;
- загальна вартість залишків і найдорожчий товар;
- безпечне оновлення ціни/кількості та кешування статистики категорій з інвалідацією;
- FastAPI CRUD, транзакційна покупка, пагінація та HTTPX batch endpoint з ЛР №8;
- `GET /categories/{category_id}/statistics` з кешем і перевіреною інвалідацією;
- Python-loop, NumPy, `ThreadPoolExecutor` і `ProcessPoolExecutor` реалізації вартості залишків;
- окрема демонстрація `multiprocessing.Process`, I/O-імпорту через потоки та race condition з/без `Lock`;
- серійний benchmark 10 000, 100 000 і 1 000 000 записів, 1/2/4 workers, п'ять повторів;
- профілювання `cProfile` і пам'яті `tracemalloc`.

## Встановлення й перевірка

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".[dev,charts]"
python -m pytest
```

NumPy встановлюється як основна залежність. API запускається так:

```powershell
uvicorn store_api.api:app --app-dir src --reload
```

Swagger UI: `http://127.0.0.1:8000/docs`.

## Експерименти

```powershell
python -m online_store.benchmark
python -m online_store.profiling --size 100000
python -m online_store.visualize
python -c "from online_store.parallel import run_threading_demo; print(run_threading_demo())"
```

Результати записуються у `results/benchmark.csv` і `results/cprofile.txt`.
Графіки зберігаються в `results/execution_time.png` і `results/speedup.png`.
Для графіків встановіть необов'язкову залежність: `python -m pip install -e ".[charts]"`.
П'ять повторів виконуються на прогрітих реалізаціях. Підготовка numeric arrays
та початковий запуск thread/process pool фіксуються окремо як `setup_seconds`.
`speedup` порівнює сталий час операції з baseline; `speedup_single_call`
додатково враховує одноразову підготовку/запуск, а `speedup_repeated` —
амортизує її на п'ять повторів.

## Структура

- `src/online_store/models.py` — товар і статистика категорії.
- `src/online_store/store.py` — бізнес-операції та cache invalidation.
- `src/online_store/analytics.py` — Python loops, NumPy та генерація наборів даних.
- `src/online_store/parallel.py` — потоки, процеси, синхронізація та JSON I/O.
- `src/online_store/benchmark.py` — повторюваний benchmark і CSV.
- `src/online_store/profiling.py` — `cProfile` та `tracemalloc`.
- `src/store_api/` — REST API з ЛР №8, статистика категорій із кешем та аналітика на ORM-моделях.
- `tests/` — API, кеш, базові функції, потоки й процеси.
- `results/` — CSV benchmark, профіль `cProfile` та графіки.
- `REPORT.md` — звіт з вимірюваннями й відповідями на контрольні запитання.
- `docs/` — знімки Swagger UI та відповідей API.
- `Lab 9 Python.docx` — оформлений звіт Word за зразком ЛР №8.
