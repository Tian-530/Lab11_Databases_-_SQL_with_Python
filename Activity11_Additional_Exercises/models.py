from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin

db = SQLAlchemy()

class User(UserMixin, db.Model):
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(150), unique=True, nullable=False)
    password = db.Column(db.String(256), nullable=False)
    display_name = db.Column(db.String(50), nullable=True)      # profile: display name
    image_filename = db.Column(db.String(255), nullable=True)   # profile: uploaded picture

    def __repr__(self):
        return f'<User {self.email}>'
