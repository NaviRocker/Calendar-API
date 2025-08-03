from fastapi import FastAPI, Request, Response
from fastapi.responses import FileResponse
from pydantic import BaseModel
import uuid
import os
from datetime import datetime
import pytz

app = FastAPI()

ICS_FOLDER = "./ics_files"
os.makedirs(ICS_FOLDER, exist_ok=True)


class Event(BaseModel):
    event_id: str
    start_time: str  # "11:45 AM"
    end_time: str    # "12:15 PM"
    title: str
    description: str
    event_url: str


class ScheduleRequest(BaseModel):
    events: list[Event]


def to_ics_datetime(time_str: str, date_str: str = "2025-10-14"):
    dt = datetime.strptime(f"{date_str} {time_str}", "%Y-%m-%d %I:%M %p")
    return dt.astimezone(pytz.utc).strftime("%Y%m%dT%H%M%SZ")


@app.post("/calendar/invite")
async def generate_invite(schedule: ScheduleRequest, request: Request):
    filename = f"{uuid.uuid4()}.ics"
    filepath = os.path.join(ICS_FOLDER, filename)

    ics_events = ""
    for event in schedule.events:
        ics_events += f"""BEGIN:VEVENT
UID:{event.event_id}@itc.com
DTSTAMP:{datetime.utcnow().strftime('%Y%m%dT%H%M%SZ')}
DTSTART:{to_ics_datetime(event.start_time)}
DTEND:{to_ics_datetime(event.end_time)}
SUMMARY:{event.title}
DESCRIPTION:{event.description}
URL;VALUE=URI:{event.event_url}
END:VEVENT
"""

    ics_data = f"""BEGIN:VCALENDAR
VERSION:2.0
PRODID:-//ITC Vegas//Schedule Export//EN
CALSCALE:GREGORIAN
METHOD:PUBLISH
{ics_events}END:VCALENDAR
"""

    with open(filepath, "w") as f:
        f.write(ics_data)

    base_url = str(request.base_url).rstrip("/")
    download_url = f"{base_url}/calendar/download/{filename}"

    return {
        "status": "success",
        "download_url": download_url
    }


@app.get("/calendar/download/{filename}")
async def download_ics(filename: str):
    filepath = os.path.join(ICS_FOLDER, filename)
    if not os.path.isfile(filepath):
        return Response(status_code=404, content="ICS file not found.")
    return FileResponse(
        filepath,
        media_type="text/calendar",
        filename="itc_schedule.ics"
    )
