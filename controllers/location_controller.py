from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import Dict, List
from models.models import Country, State, City

class LocationController:
    @staticmethod
    async def get_all_countries(db: AsyncSession) -> List[Country]:
        result = await db.execute(select(Country).order_by(Country.name))
        return result.scalars().all()

    @staticmethod
    async def get_states_for_country(db: AsyncSession, country_id: int) -> List[State]:
        query = select(State).where(State.countryId == country_id).order_by(State.name)
        result = await db.execute(query)
        all_states = result.scalars().all()
        
        unique_states_by_name: Dict[str, State] = {}
        
        for state in all_states:
            unique_states_by_name[state.name] = state
            
        return sorted(list(unique_states_by_name.values()), key=lambda s: s.name)

    @staticmethod
    async def get_cities_for_state(db: AsyncSession, state_id: int) -> List[City]:
        query = select(City).where(City.stateId == state_id).order_by(City.name)
        result = await db.execute(query)
        return result.scalars().all()