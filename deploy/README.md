# Deployment Guide — Ortholog Finder Tool v3

## Hosting: fogorvosa.hu (shared hosting with Phusion Passenger)

### Server paths

```
/home/fogorvosa/
├── ortholog-backend/              # FastAPI Python backend
│   ├── app/                       # Application code
│   ├── data/ortholog.db           # SQLite database (608 MB)
│   ├── passenger_wsgi.py          # Passenger WSGI entry point
│   ├── requirements.txt           # Python dependencies
│   └── tmp/                       # Passenger restart trigger
│       └── restart.txt
├── dulzoltan.hu/
│   └── ortholog-tool/             # Frontend static build
│       ├── index.html
│       ├── assets/
│       └── .htaccess              # SPA routing + API proxy
```

### Deployment steps

#### 1. Backend (Python/FastAPI)

```bash
# On server: create directory
mkdir -p /home/fogorvosa/ortholog-backend/tmp

# Upload backend code (via FTP/SFTP/rsync)
# Upload: app/, data/ortholog.db, passenger_wsgi.py, requirements.txt

# If Python virtualenv exists:
pip install -r requirements.txt
```

#### 2. Frontend (React static build)

```bash
# Local: build
cd frontend && npm run build

# Upload dist/ contents to:
# /home/fogorvosa/dulzoltan.hu/ortholog-tool/
```

#### 3. Passenger configuration

Create `.htaccess` in `dulzoltan.hu/ortholog-tool/api/`:
```apache
PassengerAppRoot /home/fogorvosa/ortholog-backend
PassengerBaseURI /ortholog-tool/api
PassengerPython /home/fogorvosa/virtualenv/ortholog-backend/3.x/bin/python
PassengerAppType wsgi
PassengerStartupFile passenger_wsgi.py
```

#### 4. Restart

```bash
touch /home/fogorvosa/ortholog-backend/tmp/restart.txt
```

### URLs

- Frontend: https://dulzoltan.hu/ortholog-tool/
- API: https://dulzoltan.hu/ortholog-tool/api/v1/
- Health: https://dulzoltan.hu/ortholog-tool/api/health

### Notes

- SQLite is fine for single-user / low-concurrency use
- For PostgreSQL migration: change OFT_DATABASE_URL in environment
- The 608 MB ortholog.db needs to be uploaded (too large for git)
