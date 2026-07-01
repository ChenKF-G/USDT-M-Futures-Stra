from sqlalchemy.orm import Session
from app.models.strategy import Strategy

def create_strategy(db: Session, data):
    obj = Strategy(**data.dict(), status="active")
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return obj

def get_strategies(db: Session):
    return db.query(Strategy).all()