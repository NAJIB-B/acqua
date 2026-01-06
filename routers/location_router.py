from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List
from shared_logging import get_service_logger
logger = get_service_logger("auth-service")


from database import get_intaris_db
from controllers.location_controller import LocationController
from controllers.user_controller import UserController
from schemas.auth_schemas import CountryResponse, StateResponse, CityResponse



router = APIRouter(prefix="/auth/location", tags=["Location"])


@router.get("/countries", response_model=List[CountryResponse])
async def get_all_countries(db: AsyncSession = Depends(get_intaris_db)):
    """Retrieve a list of all countries."""
    countries = await LocationController.get_all_countries(db)
    return countries

@router.get("/countries/{country_id}/states", response_model=List[StateResponse])
async def get_states_by_country(
    country_id: int, db: AsyncSession = Depends(get_intaris_db)
):
    """Retrieve all states for a specific country."""
    states = await LocationController.get_states_for_country(db, country_id)
    if not states:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="No states found for this country."
        )
    return states

@router.get("/states/{state_id}/cities", response_model=List[CityResponse])
async def get_cities_by_state(
    state_id: int, db: AsyncSession = Depends(get_intaris_db)
):
    """Retrieve all cities for a specific state."""
    cities = await LocationController.get_cities_for_state(db, state_id)
    if not cities:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="No cities found for this state."
        )
    return cities