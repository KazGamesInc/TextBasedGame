# Text RPG MVP

Mobile-first text RPG MVP with:

- Flutter frontend (`frontend/`)
- FastAPI backend (`backend/`)

## Backend

1. Create virtual environment
2. Install deps: `pip install -r requirements.txt`
3. Run server: `uvicorn app.main:app --reload`

From `backend/`.

## Frontend

1. Install Flutter dependencies: `flutter pub get`
2. Run app: `flutter run`

From `frontend/`.

## API Endpoints

- `POST /register`
- `GET /player/{id}`
- `POST /contract/start`
- `POST /combat/action`
- `POST /use-item`
- `POST /rest`

## Notes

- Android emulator backend URL is configured as `http://10.0.2.2:8000`.
- Combat sessions are in-memory for MVP scope.
