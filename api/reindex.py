from sqlalchemy import select

import ai
from db import SessionLocal
from models import Course

if __name__ == "__main__":
    with SessionLocal() as db:
        courses = db.scalars(select(Course).order_by(Course.id)).all()
        changed = sum(ai.refresh_embedding(db, course) for course in courses)
    print(f"{changed} of {len(courses)} embeddings updated (model {ai.model_name()})")
