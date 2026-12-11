SKILLSWAP - DEPLOYMENT PACKAGE

This folder contains the Flask application prepared for hosted deployment.
The .env file and local database credentials were intentionally NOT included.

Files:
- app.py
- templates/ and static/
- requirements.txt
- schema.sql

Hosting environment variables to configure:
- DATABASE_URL = connection string from your hosted PostgreSQL database
- SECRET_KEY = a long, random private value

Before first use:
1. Create a PostgreSQL database with your hosting provider.
2. Run schema.sql once in that database.
3. Set DATABASE_URL and SECRET_KEY in the hosting dashboard.
4. Build command: pip install -r requirements.txt
5. Start command: gunicorn app:app

Do not commit .env files or passwords to GitHub.
