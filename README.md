# Property Revenue Dashboard: bug fixes

Each property management company sees the revenue of its own properties, for all time or for one month.

## What was wrong

| Report | Cause | Fix |
| --- | --- | --- |
| **Client A:** March totals are wrong | The backend could not connect to the database and silently returned made-up numbers. There was also no way to pick a month. The monthly code existed but was never used, and it ignored time zones, so a check-in at 00:30 on 1 March in Paris would have counted as February. | Numbers come from the database, there is a month filter, and months start at midnight in the property's own time zone. |
| **Client B:** sees another company's numbers after a refresh | Both companies have a property with the id `prop-001`, and the cache key was only the property id. Whoever opened it first filled the cache for both. | The company is part of the cache key, and another company's property returns 404. |
| **Finance:** totals are off by a few cents | Totals were converted to floats and rounded again in the browser. | Decimals all the way, rounded once on the final sum. |

Fixed along the way: the property menu listed both companies' properties, the "12%" growth badge was hardcoded, an error message never went away, and a refresh logged people out.

## Run it

```bash
docker compose up --build
```

- Dashboard: http://localhost:3000 (test accounts are in [ASSIGNMENT.md](ASSIGNMENT.md))
- API docs: http://localhost:8000/docs
- Tests: `docker compose exec backend python -m pytest`

Expected totals. All sample bookings are in March 2024, so March and all time are the same:

| Company | Property | Revenue (USD) | Bookings |
| --- | --- | --- | --- |
| Sunset | Beach House Alpha | 2,250.00 | 4 |
| Sunset | City Apartment Downtown | 4,975.50 | 4 |
| Sunset | Country Villa Estate | 6,100.50 | 2 |
| Ocean | Lakeside Cottage | 1,776.50 | 4 |
| Ocean | Mountain Lodge Beta | 0.00 | 0 |
| Ocean | Urban Loft Modern | 3,256.00 | 3 |

## Key decisions

- **The company comes only from the login.** The browser cannot choose it. An account without a company gets 403.
- **No made-up numbers.** If the database is down, the API returns 503 and the page shows an error.
- **A booking counts in the month of its check-in**, in the property's local time.
- **Money travels as text** (`"2250.00"`), because a JSON number becomes a float in the browser. Half a cent rounds up.
- **Small changes in the existing structure.** The only new package is pytest.

## Trade-offs

- A stay that crosses two months counts fully in the check-in month. It is not split by night.
- Everything is shown in USD, the only currency in the sample data. Other currencies would be added up as dollars.
- Overlapping bookings are all counted. Nothing checks for double bookings.
- Totals are cached, so a new booking can take up to 5 minutes to show.
- The tests cover month boundaries, rounding, cache separation and API errors. The SQL was checked by hand against the sample data.

## With more time

- Remove the `mock-token-123` shortcut in `backend/app/database.py`. It gives access to Sunset's data without a login and must not reach production.
- Tests against a real Postgres, and a browser test that signs in with both accounts.
- Revenue split by night and by currency.
- Keep the dashboard working when Redis is down.

## How AI was used

I worked with Claude Code. I set the rules (small steps, existing patterns, no unneeded libraries) and approved the plan before any code was written. Claude helped trace the bugs, wrote the fixes and tests from that plan, and ran the checks.
