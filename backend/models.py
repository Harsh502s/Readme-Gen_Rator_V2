from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

db = SQLAlchemy()

class UserEntry(db.Model):
    """
    Database model to store user-generated entries.
    This corresponds to the 'user_entries' table.
    """
    __tablename__ = 'user_entries'

    id = db.Column(db.Integer, primary_key=True)
    github_link = db.Column(db.String(255), nullable=False, unique=True)
    model_chosen = db.Column(db.String(100), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def __repr__(self):
        return f"<UserEntry id={self.id} github_link='{self.github_link}' model_chosen='{self.model_chosen}'>"
