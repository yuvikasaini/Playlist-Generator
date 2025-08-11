from typing import Optional
from sqlmodel import Field, SQLModel, create_engine, Session, select

# Define the User model with all the columns
class User(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    username: str = Field(index=True)
    age: Optional[int] = Field(default=None)
    gender: Optional[str] = Field(default=None)
    favorite_genre: Optional[str] = Field(default=None)
    preferred_mood: Optional[str] = Field(default=None)

# Create a file-based SQLite database
engine = create_engine("sqlite:///database.db")

def create_db_and_tables():
    print("Creating database and tables...")
    SQLModel.metadata.create_all(engine)
    print("Database and tables created.")

def add_user(session: Session, username: str, age: Optional[int] = None, gender: Optional[str] = None, favorite_genre: Optional[str] = None, preferred_mood: Optional[str] = None):
    # Check if a user with the same username already exists
    existing_user = session.exec(select(User).where(User.username == username)).first()
    if existing_user:
        print(f"User '{username}' already exists. Skipping.")
        return existing_user

    print(f"Adding new user: '{username}'")
    user = User(
        username=username,
        age=age,
        gender=gender,
        favorite_genre=favorite_genre,
        preferred_mood=preferred_mood
    )
    session.add(user)
    session.commit()
    session.refresh(user)
    return user

if __name__ == "__main__":
    create_db_and_tables()

    with Session(engine) as session:
        # Correctly pass arguments using keywords for all users
        add_user(session, username="Yuvika", age=21, gender="Female", favorite_genre="rock")
        add_user(session, username="Agasthya", age=56, gender="Male", favorite_genre="pop")
        add_user(session, username="Sneha", age=38, gender="Female", favorite_genre="pop")
        add_user(session, username="Shanaya", age=17, gender="Female", favorite_genre="hiphop")
        add_user(session, username="Amit", age=67, gender="Male", favorite_genre="country")
        add_user(session, username="Meenal", age=46, gender="Female", favorite_genre="r&b")
        add_user(session, username="Kabir", age=30, gender="Male", favorite_genre="rock")
        add_user(session, username="Sita", age=70, gender="Female", favorite_genre="blue")
        add_user(session, username="Kishor", age=27, gender="Male", favorite_genre="pop")
        add_user(session, username="Dev", age=34, gender="Male", favorite_genre="rap")

    print("\nSample users added to the database.")