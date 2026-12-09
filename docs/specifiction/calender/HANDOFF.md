# Calendar Feature — Stage Handoff

## Stage 2: Calendar Models Implementation — COMPLETED

- Domain Entities (`lib/features/calender/domain/entity/`): `calendar_day_entity.dart`, `calendar_month_entity.dart`, `calendar_week_entity.dart`, `calendar_day_detail_entity.dart`.
- Data Models (`lib/features/calender/data/model/`): `calendar_day_model.dart`, `calendar_month_model.dart`, `calendar_week_model.dart`, `calendar_day_detail_model.dart`.
- Tests (`test/features/calender/calendar_model_entity_test.dart`): 4/4 passed.

---

## Stage 3: Calendar Repository / Streams — COMPLETED

### Status

- **Domain Params, Repository Contract & UseCases:** Implemented with `Either<AppFailure, Entity>` async return contracts.
- **Data RemoteDataSource & RepositoryImpl:** Implemented using shared `DioClient` and `DioClient.mapDioException` error mapping.
- **Scope Compliance:** No Cubit/Bloc, UI/widgets, GetIt DI modifications, backend changes, or database migrations were made.

### Files Created in Stage 3

- **Domain Params (`lib/features/calender/domain/params/`):**
  - `calendar_params.dart` (`GetCalendarMonthParams`, `GetCalendarWeekParams`, `GetCalendarDayParams`, `ManualDayCompletionParams`)
- **Domain Repository (`lib/features/calender/domain/repository/`):**
  - `calendar_repository.dart` (`CalendarRepository`)
- **Domain UseCases (`lib/features/calender/domain/usecases/`):**
  - `get_calendar_month_usecase.dart` (`GetCalendarMonthUseCase`, validates `month` 1–12 & `year` 1970–2100)
  - `get_calendar_week_usecase.dart` (`GetCalendarWeekUseCase`)
  - `get_calendar_day_usecase.dart` (`GetCalendarDayUseCase`)
  - `mark_day_completed_usecase.dart` (`MarkDayCompletedUseCase`)
  - `undo_manual_completion_usecase.dart` (`UndoManualCompletionUseCase`)
- **Data Sources (`lib/features/calender/data/datasource/`):**
  - `calendar_remote_datasource.dart` (`CalendarRemoteDataSource`)
  - `calendar_remote_datasource_impl.dart` (`CalendarRemoteDataSourceImpl`)
- **Data Repository (`lib/features/calender/data/repository/`):**
  - `calendar_repository_impl.dart` (`CalendarRepositoryImpl`)
- **Unit Tests (`test/features/calender/`):**
  - `calendar_repository_test.dart`

### API Endpoints Used

- `GET /api/v1/calendar/month?year=&month=`
- `GET /api/v1/calendar/week?date=YYYY-MM-DD`
- `GET /api/v1/calendar/day?date=YYYY-MM-DD`
- `PUT /api/v1/calendar/days/{YYYY-MM-DD}/manual-completion`
- `DELETE /api/v1/calendar/days/{YYYY-MM-DD}/manual-completion`

### Stream Decisions & Rationale

- No artificial `Stream` wrappers, polling, or WebSockets were added around REST HTTP requests. All operations return `Future<Either<AppFailure, T>>`, matching `ProfileRepository`, `DashboardRepository`, and `TaskRepository` conventions.

### Known Issues & Unresolved Dependencies

- Backend `daymark-backend/app/modules/calendar/` (`router.py`, `schemas.py`, `service.py`, `repository.py`) and PostgreSQL `manual_day_completions` table are not yet implemented.
- GetIt DI registrations for Calendar (`CalendarRemoteDataSource`, `CalendarRepository`, and UseCases) remain deferred until Presentation/DI integration is approved.

### Next Steps — Stage 4: Tests — COMPLETED

1. Added `test/features/calender/calendar_usecases_params_test.dart` covering `GetCalendarMonthParams` boundary validation (month 1–12, year 1970–2100), `Equatable` value equality across all Calendar params, and delegation/validation behavior for all 5 Calendar UseCases (`GetCalendarMonthUseCase`, `GetCalendarWeekUseCase`, `GetCalendarDayUseCase`, `MarkDayCompletedUseCase`, `UndoManualCompletionUseCase`).
2. Verified all Calendar tests (`flutter test test/features/calender/`: 12/12 passed), formatting (`dart format test/features/calender/calendar_usecases_params_test.dart`), and static analysis (`flutter analyze lib/features/calender/ test/features/calender/`: No issues found!).

### Stage 5: Presentation, DI & Route Integration — COMPLETED

- **Presentation Layer (`lib/features/calender/presentation/`):**
  - `cubit/calendar_state.dart` (`CalendarViewMode`, `CalendarState`, `CalendarInitial`, `CalendarLoading`, `CalendarLoaded`, `CalendarSubmitting`, `CalendarError`)
  - `cubit/calendar_cubit.dart` (`CalendarCubit` managing Month/Week/Day views, Monday–Sunday week navigation, month navigation, date selection, manual completion & undo, refresh, and `AppFailure` error states)
  - `widgets/calendar_day_state_badge.dart` (`CalendarDayStateBadge` for all 5 day states and `manual` vs. `automatic` completion source)
  - `widgets/calendar_month_view.dart` (`CalendarMonthView` with Monday–Sunday headers and independent current vs. selected date indicators)
  - `widgets/calendar_week_view.dart` (`CalendarWeekView` with Monday–Sunday 7-day strip and daily progress)
  - `widgets/calendar_day_detail_view.dart` (`CalendarDayDetailView` with selected-date summary, task list, `manualCompletionAt`, and manual completion / undo controls)
  - `pages/calendar_page.dart` (`CalendarPage` with view switcher, navigation controls, loading/error/retry states, pull-to-refresh, and `GlobalSnackbar` feedback)
- **DI & Navigation Integration:**
  - `lib/core/get_it/get_injection.dart`: Registered `CalendarRemoteDataSource`, `CalendarRepository`, all 5 Calendar UseCases, and `CalendarCubit`.
  - `lib/core/routes/router.dart`: Replaced `FeaturePlaceholderPage` on `RouteNames.calendar` (`AppRoutes.calendar`) with `BlocProvider<CalendarCubit>` + `CalendarPage`; `MainNavigationShell` (5 tabs) preserved unchanged.
- **Verification Results:**
  - `dart format lib/features/calender/ lib/core/get_it/get_injection.dart lib/core/routes/router.dart test/features/calender/`: Clean.
  - `flutter analyze`: `No issues found!`.
  - `flutter test test/features/calender/`: **16/16 tests passed** (`calendar_model_entity_test.dart`, `calendar_repository_test.dart`, `calendar_usecases_params_test.dart`, `calendar_cubit_test.dart`, `calendar_page_test.dart`).
  - `flutter test` (full suite): **72/72 tests passed**.
- **Remaining Gaps (External to Flutter Frontend):**
  - Backend `daymark-backend/app/modules/calendar/` and PostgreSQL `manual_day_completions` table remain to be implemented in the backend repository.

### Stage 6: Backend Audit & API Contract Verification — COMPLETED

- **Backend Audit:**
- Confirmed app/modules/calendar/ does not exist.
- No Calendar API endpoints or Pydantic schemas implemented.
- main.py does not register a Calendar router.
- **API Contract Verification:**
- Verified all 5 Flutter Calendar endpoint paths.
- All 5 endpoints currently return 404 Not Found.
- Identified response-field naming mismatches between Flutter and backend SPEC.
- **Database Audit:**
- manual_day_completions table and migration are missing.
- Migration 005_create_manual_day_completions.sql required.
- **Existing Backend Logic:**
- Authentication, timezone, productivity calculations and task response contracts inspected.
- Existing ProductivityService and ProductivityRepository can be reused.
- **Recommended Implementation:**
- Create Calendar backend module, migration, router registration and integration tests.
- Implement all 5 endpoints using existing backend architecture.
- **Audit Conclusion:**
- Flutter frontend: Compliant.
- FastAPI Calendar backend: Not implemented.
- Root cause of 404 Not Found: Missing backend Calendar endpoints.
- **Next Stage:**
- Stage 7: Backend Implementation — COMPLETED.

---

### Stage 7: Backend Implementation — COMPLETED

- **Database Migration:**
  - Created `migrations/005_create_manual_day_completions.sql` (`manual_day_completions` table with `UNIQUE (user_id, local_date)` and `manual_day_completions_user_date_idx`).
  - Applied migration `005` to both `daymark_db` and `daymark_test_db` (via `tests/conftest.py`).
- **Backend Module (`app/modules/calendar/`):**
  - `__init__.py`
  - `schemas.py`: `CalendarDaySummaryResponse`, `CalendarMonthResponse`, `CalendarWeekResponse`, `CalendarDayDetailResponse` (aligned 1:1 with Flutter `CalendarDaySummaryModel`, `CalendarMonthModel`, `CalendarWeekModel`, `CalendarDayDetailModel`).
  - `repository.py`: `CalendarRepository` using Psycopg 3 raw parameterized SQL (`get_manual_completions_map`, `get_manual_completion_at`, `upsert_manual_completion`, `delete_manual_completion`, `get_current_day_overdue_count`).
  - `service.py`: `CalendarService` reusing `ProductivityService`, `ProductivityRepository.get_daily_aggregates`, and `TaskService.list_tasks`. Enforces approved day-state precedence (`no_scheduled_tasks` > `manual` > `automatic` >= 80% > `missed` > `pending` > `partial`) and manual-completion validation (422 for future dates or dates with no eligible tasks; idempotent upsert).
  - `router.py`: Registers all 5 authenticated endpoints under `/api/v1/calendar`.
- **Router Registration & Test Setup:**
  - `app/main.py`: Registered `calendar_router`.
  - `tests/conftest.py`: Added `005_create_manual_day_completions.sql` execution and `manual_day_completions` cleanup.
- **Verification Results:**
  - `tests/test_calendar.py`: 4/4 integration tests passed.
  - Full backend suite (`PYTHONPATH=. .venv/bin/pytest -v`): **28/28 passed**.
- **Remaining Gaps:**
  - None for Calendar backend or Flutter frontend.

---

### Performance Test 1: Calendar Feature Verification — COMPLETED

- **Verification Results (Backend):**
  - Calendar backend tests (`tests/test_calendar.py`): **4 passed, 0 failed**.
  - Full backend test suite (`PYTHONPATH=. .venv/bin/pytest -v`): **41 passed, 0 failed**.
  - Existing Starlette deprecation warning concerning `httpx` / `httpx2`.
- **Scope & State:** No files modified, created, or deleted during verification.

---

### Calendar Module QA, Bug Fixing & Test Coverage (Stages 5–7) — COMPLETED

- **Files Modified (Backend):**
  - `tests/test_calendar.py`: Added `test_calendar_task_lifecycle_reopen_due_date_move_and_soft_delete` and `test_calendar_validation_boundaries_and_counts` (reopen, `due_date` move, soft-delete, `422` validation, leap-year/month/week boundaries, current-day `overdue_tasks`, and cancelled exclusion).
- **Verification Results:**
  - `PYTHONPATH=. .venv/bin/pytest -v tests/test_calendar.py`: **6 passed, 0 failed**.
  - `PYTHONPATH=. .venv/bin/pytest -v`: **43 passed, 0 failed** (1 pre-existing `StarletteDeprecationWarning` in `fastapi/testclient.py:1`).
- **Unresolved Limitation:** `GET /api/v1/calendar/day` (`CalendarDayDetailResponse`) returns summary/history and tasks in a single payload; no API contract change was made.

---

### Calendar API Contract Resolution (Partial Failures & `completion_source`) — COMPLETED

- **Files Modified (Backend):**
  - `docs/specifiction/calender/spec.md`: Documented canonical `completion_source` values (`manual`, `automatic`, `none`).
  - `app/modules/calendar/schemas.py`: Added `CalendarSectionError(code, message)` and updated `CalendarDayDetailResponse` with nullable `summary`, default-empty `tasks`, `history_error`, and `tasks_error`.
  - `app/modules/calendar/service.py`: Isolated history (`_build_day_summaries` + `get_manual_completion_at`) and task (`_task_service.list_tasks`) DB failures into `CALENDAR_HISTORY_UNAVAILABLE` / `CALENDAR_TASKS_UNAVAILABLE`, raising `DatabaseUnavailableError` (`503`) if both or timezone lookup fail, while propagating `AppError`/unexpected non-DB exceptions cleanly.
  - `tests/test_calendar.py`: Added `test_calendar_day_partial_failures_and_error_isolation` (full success, history-only failure `200`, tasks-only failure `200`, both failing `503`, `AppError` propagation `400`).
- **Verification Results:**
  - `PYTHONPATH=. .venv/bin/pytest -v tests/test_calendar.py`: **7 passed, 0 failed**.
  - `PYTHONPATH=. .venv/bin/pytest -v`: **44 passed, 0 failed** (1 pre-existing `StarletteDeprecationWarning` in `fastapi/testclient.py:1`).
- **Remaining Limitation:** `GET /api/v1/calendar/day` remains a single endpoint with additive `history_error`/`tasks_error` fields rather than separate endpoints; no database migrations were added.
