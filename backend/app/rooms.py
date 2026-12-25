"""Search rooms and add a room."""
from datetime import date
from typing import Literal

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from sqlalchemy import select

from app.database import SessionLocal
from app.models import Listing

router = APIRouter()

DISTRICTS = {
    'Almaty': ['Alatau', 'Almaly', 'Auezov', 'Bostandyk', 'Medeu', 'Nauryzbay', 'Turksib', 'Zhetysu'],
    'Astana': ['Almaty district', 'Baikonyr', 'Nura', 'Saraishyk', 'Saryarka', 'Yesil'],
}


class NewRoom(BaseModel):
    title: str = Field(min_length=3, max_length=80)
    description: str = Field('', max_length=500)
    gender: Literal['woman', 'man']
    city: str
    district: str
    room_type: Literal['Private room', 'Shared room', 'Whole flat']
    rent: int = Field(gt=0, le=5000000)
    deposit: int = Field(ge=0, le=5000000)
    utilities_included: bool
    places: int = Field(ge=1, le=10)
    available_from: date
    min_stay_months: int = Field(ge=1, le=24)


@router.get('/rooms')
def rooms_page():
    return FileResponse('app/static/rooms.html')


@router.get('/rooms/new')
def new_room_page():
    return FileResponse('app/static/new_room.html')


@router.get('/districts')
def districts():
    return DISTRICTS


@router.get('/listings')
def search_rooms(
    gender: str,
    city: str,
    district: str | None = None,
    room_type: str | None = None,
    max_rent: int | None = None,
    move_in: date | None = None,
):
    query = select(Listing).where(Listing.gender == gender, Listing.city == city)
    if district:
        query = query.where(Listing.district == district)
    if room_type:
        query = query.where(Listing.room_type == room_type)
    if max_rent:
        query = query.where(Listing.rent <= max_rent)
    if move_in:
        query = query.where(Listing.available_from <= move_in)
    query = query.order_by(Listing.rent, Listing.created_at).limit(50)
    with SessionLocal() as db:
        return db.scalars(query).all()


@router.post('/listings', status_code=201)
def add_room(room: NewRoom):
    if room.district not in DISTRICTS.get(room.city, []):
        raise HTTPException(422, 'This district is not in this city.')
    with SessionLocal() as db:
        db.add(Listing(**room.model_dump()))
        db.commit()
    return {'status': 'saved'}
