# Travel Planning Portal

A small web app to plan trips, build an itinerary and track the budget.

## Features
- Create and delete trips with dates and budget
- Suggested destinations
- Day-wise activities with time and cost
- Planned cost and remaining budget

## Requirements
Python 3.8 or newer. No packages to install.

## Run
    python app.py

Open http://127.0.0.1:8000 in a browser. Data is saved in `travel.db`.

## Test
    python -m unittest -v

## Files
| File | Purpose |
|---|---|
| app.py | Web server and pages |
| db.py | Database and validation |
| test_app.py | Tests |

## Limits
For one user on your own computer. No login, booking or payment.
